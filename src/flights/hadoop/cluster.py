"""Run a single-node HDFS and submit a Hadoop Streaming job."""

import bz2
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import zipapp
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from pathlib import Path
from uuid import uuid4
from xml.etree import ElementTree

from dotenv import dotenv_values

from flights.models import MonthlyResult

# Preserve existing HDFS input files from the original project.
INPUT_DIR = "/loty/dane"


class Hadoop:
    def __init__(self) -> None:
        settings = {
            key: value
            for key, value in dotenv_values(".env", interpolate=False).items()
            if key in {"HADOOP_HOME", "JAVA_HOME", "FLIGHTS_STATE"} and value
        }
        self.env = {**settings, **os.environ}
        if not self.env.get("HADOOP_HOME") or not self.env.get("JAVA_HOME"):
            raise ValueError("Set HADOOP_HOME and JAVA_HOME in the environment or .env.")
        self.home = Path(self.env["HADOOP_HOME"]).resolve()
        self.root = (Path(self.env.get("FLIGHTS_STATE", ".state")) / "hdfs").resolve()
        self.conf = self.root / "conf"
        self.env.update(
            HADOOP_CONF_DIR=str(self.conf),
            HADOOP_LOG_DIR=str(self.root / "log"),
            HADOOP_PID_DIR=str(self.root / "pid"),
        )

    def _hdfs(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [self.home / "bin/hdfs", *args],
            env=self.env,
            text=True,
            stdout=subprocess.PIPE,
            check=check,
        )

    def start(self) -> None:
        with ExitStack() as cleanup:
            self._start(cleanup)
            cleanup.pop_all()

    @contextmanager
    def running(self) -> Iterator[None]:
        """Stop only the daemons started for this run, including on failure."""
        with ExitStack() as cleanup:
            self._start(cleanup)
            yield

    def _start(self, cleanup: ExitStack) -> None:
        for folder in (self.conf, self.root / "log", self.root / "pid"):
            folder.mkdir(parents=True, exist_ok=True)
        sites = {
            "core-site": {
                "fs.defaultFS": "hdfs://127.0.0.1:19000",
                "hadoop.tmp.dir": str(self.root / "tmp"),
            },
            "hdfs-site": {
                "dfs.replication": "1",
                "dfs.namenode.name.dir": (self.root / "namenode").as_uri(),
                "dfs.datanode.data.dir": (self.root / "datanode").as_uri(),
                "dfs.namenode.http-address": "127.0.0.1:19870",
                "dfs.datanode.address": "127.0.0.1:19866",
                "dfs.datanode.http.address": "127.0.0.1:19864",
                "dfs.datanode.ipc.address": "127.0.0.1:19867",
                "dfs.datanode.hostname": "127.0.0.1",
            },
            "mapred-site": {
                "mapreduce.framework.name": "local",
                "mapreduce.local.map.tasks.maximum": "3",
            },
        }
        for site, properties in sites.items():
            config = ElementTree.Element("configuration")
            for name, value in properties.items():
                entry = ElementTree.SubElement(config, "property")
                ElementTree.SubElement(entry, "name").text = name
                ElementTree.SubElement(entry, "value").text = value
            ElementTree.ElementTree(config).write(self.conf / f"{site}.xml", encoding="utf-8")
        shutil.copyfile(self.home / "etc/hadoop/log4j.properties", self.conf / "log4j.properties")
        if not (self.root / "namenode").exists():
            self._hdfs("namenode", "-format", "-nonInteractive")
        for daemon in ("namenode", "datanode"):
            status = self._hdfs("--daemon", "status", daemon, check=False)
            if "is running as process" not in status.stdout:
                self._hdfs("--daemon", "start", daemon)
                cleanup.callback(self._hdfs, "--daemon", "stop", daemon)
        self._hdfs("dfsadmin", "-safemode", "wait")
        print(self._hdfs("dfsadmin", "-report").stdout)

    def stop(self) -> None:
        for daemon in ("datanode", "namenode"):
            self._hdfs("--daemon", "stop", daemon)

    def _upload(self, archive: Path) -> str:
        with archive.open("rb") as file:
            digest = hashlib.file_digest(file, "sha256").hexdigest()
        destination = f"{INPUT_DIR}/{digest}-{archive.stem}"
        if self._hdfs("dfs", "-test", "-e", destination, check=False).returncode == 0:
            return destination
        staging = f"{destination}.tmp-{uuid4().hex}"
        try:
            with (
                bz2.open(archive, "rb") as data,
                subprocess.Popen(
                    [self.home / "bin/hdfs", "dfs", "-put", "-", staging],
                    stdin=subprocess.PIPE,
                    env=self.env,
                ) as process,
            ):
                assert process.stdin is not None
                with process.stdin:
                    shutil.copyfileobj(data, process.stdin, length=1024 * 1024)
                if process.wait():
                    raise RuntimeError(f"HDFS upload failed for {archive.name}")
            self._hdfs("dfs", "-mv", staging, destination)
        except Exception:
            self._hdfs("dfs", "-rm", "-f", staging, check=False)
            if self._hdfs("dfs", "-test", "-e", destination, check=False).returncode:
                raise
        return destination

    def process(self, archives: list[Path], output: Path) -> None:
        if not archives or len({a.name for a in archives}) != len(archives):
            raise ValueError("Pass at least one annual file and each year only once.")
        for archive in archives:
            if not re.fullmatch(r"\d{4}\.csv\.bz2", archive.name) or not archive.is_file():
                raise ValueError(f"Invalid annual archive: {archive}")
        self._hdfs("dfs", "-mkdir", "-p", INPUT_DIR)
        inputs = []
        for archive in archives:
            inputs.extend(["-input", self._upload(archive)])
        (streaming_jar,) = (self.home / "share/hadoop/tools/lib").glob("hadoop-streaming-*.jar")
        job = f"/flights/jobs/{uuid4().hex}"
        with tempfile.TemporaryDirectory(prefix="flights-job-") as directory:
            archive_path = Path(directory) / "flight-workers.pyz"
            zipapp.create_archive(
                Path(__file__).parent,
                archive_path,
                main="streaming.worker:main",
                filter=lambda path: (
                    path.parts[0] == "streaming" and "__pycache__" not in path.parts
                ),
            )
            # Hadoop stages its local cache links in the working directory.
            run_dir = Path(directory) / "run"
            run_dir.mkdir()
            subprocess.run(
                [
                    self.home / "bin/hadoop",
                    "jar",
                    streaming_jar,
                    "-D",
                    "mapreduce.job.reduces=1",
                    "-files",
                    str(archive_path),
                    *inputs,
                    "-output",
                    job,
                    "-mapper",
                    "python3 flight-workers.pyz map",
                    "-reducer",
                    "python3 flight-workers.pyz reduce",
                ],
                cwd=run_dir,
                env=self.env,
                check=True,
            )
        rows = self._hdfs("dfs", "-cat", f"{job}/part-*").stdout.splitlines()
        header = ",".join(MonthlyResult.model_fields)
        output.write_text(header + "\n" + "".join(row.rstrip("\t") + "\n" for row in rows))
