import hashlib
import shutil
import subprocess
import tempfile
import zlib
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
R5 = ROOT / "datasets/cold_start_dataset/cold_start/R5"
REQUESTS = RAW / "R5-requests"
AFAAS = RAW / "20250420.csv"
COLD_ARCHIVE = RAW / "R5.zip"
REQUEST_ARCHIVE = RAW / "R5-requests.zip"
DRIVE = "https://drive.usercontent.google.com/download?export=download&confirm=t&id="
SOURCES = {
    COLD_ARCHIVE: (
        DRIVE + "1ah7nj5fyedMpOeaFgNVA7oMx3815D8BZ",
        "dadea4f0e5df629f016bb30144baf97d996f93ac487a161f713fb7f5f05e8bf0",
    ),
    REQUEST_ARCHIVE: (
        DRIVE + "102AFIHkEQHuvG8-hZeWHVFqXeeI-a8xS",
        "5825f74443cf6e4f5df264f8c94d439fc9eae576399f9786a50ca4cb3316e60d",
    ),
    AFAAS: (
        "https://mdn.alipayobjects.com/rms_9e20d4/uri/file/as/20250420.csv",
        "eefd04b3115469ec342fc9a8f184b51d4e527beb3f20fe39f1cc16b3afec5c0f",
    ),
}


def verify(path, expected):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != expected:
        raise ValueError(f"{path}: SHA256 {digest.hexdigest()}, ожидался {expected}")


def prepare_source(path, url, expected):
    if path.exists():
        verify(path, expected)
    else:
        with tempfile.TemporaryDirectory(dir=RAW) as tmp:
            download = Path(tmp) / path.name
            print(f"Скачивание {path.name}: {url}", flush=True)
            subprocess.run(
                [
                    "curl",
                    "--fail",
                    "--location",
                    "--retry",
                    "2",
                    "--silent",
                    "--show-error",
                    "--output",
                    str(download),
                    url,
                ],
                check=True,
            )
            verify(download, expected)
            download.replace(path)
    print(f"{path.name}: {path.stat().st_size} байт, SHA256 {expected}", flush=True)


def matches_member(path, member):
    if not path.is_file() or path.stat().st_size != member.file_size:
        return False
    crc = 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            crc = zlib.crc32(block, crc)
    return crc == member.CRC


def unpack(archive, destination):
    destination.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive) as source:
        members = {Path(item.filename).name: item for item in source.infolist() if item.filename.endswith(".csv")}
        extra = {path.name for path in destination.glob("*.csv")} - members.keys()
        if extra:
            raise ValueError(f"В {destination} есть посторонние CSV: {sorted(extra)}")
        with tempfile.TemporaryDirectory(dir=destination) as tmp:
            for name, member in members.items():
                target = destination / name
                if matches_member(target, member):
                    continue
                staged = Path(tmp) / name
                with source.open(member) as reader, staged.open("wb") as writer:
                    shutil.copyfileobj(reader, writer)
                staged.replace(target)
    print(f"{destination.relative_to(ROOT)}: {len(members)} CSV")


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    for path, (url, expected) in SOURCES.items():
        prepare_source(path, url, expected)
    unpack(COLD_ARCHIVE, R5)
    unpack(REQUEST_ARCHIVE, REQUESTS)
