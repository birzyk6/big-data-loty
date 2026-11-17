"""Pobierz roczniki Data Expo 2009 i sprawdź ich sumy kontrolne."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile


API = "https://dataverse.harvard.edu/api"
DOI = "doi:10.7910/DVN/HG7NV7"


def md5(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "md5").hexdigest()


def download(info, folder):
    target = folder / info["filename"]
    expected = info["md5"]
    if target.exists() and md5(target) == expected:
        print(f"Sprawdzono {target}")
        return
    with NamedTemporaryFile(dir=folder, delete=False) as temp:
        temporary = Path(temp.name)
    try:
        subprocess.run(["curl", "-fLsS", "--retry", "3", "-o", str(temporary),
                        f"{API}/access/datafile/{info['id']}"], check=True)
        if md5(temporary) != expected:
            raise ValueError(f"Błędna suma kontrolna dla {target.name}")
        temporary.replace(target)
        print(f"Pobrano {target}")
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("years", type=int, nargs="+", choices=range(1987, 2009))
    parser.add_argument("--folder", type=Path, default=Path("dane"))
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    metadata = subprocess.check_output(["curl", "-fLsS", "--retry", "3",
                                        f"{API}/datasets/:persistentId/?persistentId={DOI}"])
    files = json.loads(metadata)["data"]["latestVersion"]["files"]
    catalog = {item["dataFile"]["filename"]: item["dataFile"] for item in files}
    for year in sorted(set(args.years)):
        download(catalog[f"{year}.csv.bz2"], args.folder)
