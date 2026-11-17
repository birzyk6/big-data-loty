"""Download Data Expo annual files and verify their checksums."""

import hashlib
import json
import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import TypedDict

API = "https://dataverse.harvard.edu/api"
DOI = "doi:10.7910/DVN/HG7NV7"


class AnnualFile(TypedDict):
    id: int
    filename: str
    md5: str


def md5(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "md5").hexdigest()


def download(info: AnnualFile, folder: Path) -> None:
    target = folder / info["filename"]
    expected = info["md5"]
    if target.exists() and md5(target) == expected:
        print(f"Verified {target}")
        return
    with NamedTemporaryFile(dir=folder, delete=False) as temp:
        temporary = Path(temp.name)
    try:
        subprocess.run(
            [
                "curl",
                "-fLsS",
                "--retry",
                "3",
                "-o",
                str(temporary),
                f"{API}/access/datafile/{info['id']}",
            ],
            check=True,
        )
        if md5(temporary) != expected:
            raise ValueError(f"Checksum mismatch for {target.name}")
        temporary.replace(target)
        print(f"Downloaded {target}")
    finally:
        temporary.unlink(missing_ok=True)


def download_years(years: list[int], folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    metadata = subprocess.check_output(
        ["curl", "-fLsS", "--retry", "3", f"{API}/datasets/:persistentId/?persistentId={DOI}"]
    )
    files = json.loads(metadata)["data"]["latestVersion"]["files"]
    catalog = {item["dataFile"]["filename"]: item["dataFile"] for item in files}
    for year in sorted(set(years)):
        download(catalog[f"{year}.csv.bz2"], folder)
