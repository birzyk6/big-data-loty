#!/usr/bin/env bash
# Lokalny, jednowęzłowy HDFS do demonstracji. Dane pozostają po zatrzymaniu.
set -euo pipefail
: "${HADOOP_HOME:?Wskaż katalog instalacji Hadoop}"
: "${JAVA_HOME:?Wskaż katalog JDK 11}"
ROOT="${FLIGHTS_STATE:-$PWD/.state}/hdfs"
export HADOOP_CONF_DIR="$ROOT/conf" HADOOP_LOG_DIR="$ROOT/log" HADOOP_PID_DIR="$ROOT/pid"
mkdir -p "$HADOOP_CONF_DIR" "$HADOOP_LOG_DIR" "$HADOOP_PID_DIR"
HDFS="$HADOOP_HOME/bin/hdfs"
case "${1:-}" in
  start)
    python3 - "$ROOT" <<'PY'
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

root = Path(sys.argv[1]).resolve()
settings = {
    "core-site": {"fs.defaultFS": "hdfs://127.0.0.1:19000", "hadoop.tmp.dir": str(root / "tmp")},
    "hdfs-site": {
        "dfs.replication": "1", "dfs.namenode.name.dir": (root / "namenode").as_uri(),
        "dfs.datanode.data.dir": (root / "datanode").as_uri(),
        "dfs.namenode.http-address": "127.0.0.1:19870",
        "dfs.datanode.address": "127.0.0.1:19866", "dfs.datanode.http.address": "127.0.0.1:19864",
        "dfs.datanode.ipc.address": "127.0.0.1:19867", "dfs.datanode.hostname": "127.0.0.1",
    },
    "mapred-site": {"mapreduce.framework.name": "local", "mapreduce.local.map.tasks.maximum": "3"},
}
for name, values in settings.items():
    config = ET.Element("configuration")
    for key, value in values.items():
        prop = ET.SubElement(config, "property")
        ET.SubElement(prop, "name").text = key
        ET.SubElement(prop, "value").text = value
    ET.ElementTree(config).write(root / "conf" / f"{name}.xml", encoding="utf-8")
PY
    if [[ ! -d "$ROOT/namenode" ]]; then "$HDFS" namenode -format -nonInteractive; fi
    cp "$HADOOP_HOME/etc/hadoop/log4j.properties" "$HADOOP_CONF_DIR/"
    for daemon in namenode datanode; do
      if ! "$HDFS" --daemon status "$daemon" 2>&1 | grep -q "is running"; then
        "$HDFS" --daemon start "$daemon"
      fi
    done
    "$HDFS" dfsadmin -safemode wait
    "$HDFS" dfsadmin -report
    ;;
  stop)
    "$HDFS" --daemon stop datanode
    "$HDFS" --daemon stop namenode
    ;;
  *) echo "Użycie: ./hdfs.sh start|stop" >&2; exit 2 ;;
esac
