"""Download the public dataset specified by the assignment (about 202 MB zipped)."""

import argparse
import shutil
import zipfile
from pathlib import Path
from urllib.request import urlopen

URL = "https://www.kaggle.com/api/v1/datasets/download/kartik2112/fraud-detection"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=Path("datasets"))
    args = parser.parse_args()
    directory = args.directory
    directory.mkdir(parents=True, exist_ok=True)
    archive = directory / "sparkov.zip"
    if not archive.exists():
        temporary = directory / "sparkov.zip.part"
        with urlopen(URL, timeout=120) as response, temporary.open("wb") as output:
            shutil.copyfileobj(response, output)
        temporary.replace(archive)
    with zipfile.ZipFile(archive) as source:
        for name in ["fraudTrain.csv", "fraudTest.csv"]:
            # Extract only the two known filenames, never arbitrary archive paths.
            source.extract(name, directory)
            print(f"Ready: {directory / name}")


if __name__ == "__main__":
    main()
