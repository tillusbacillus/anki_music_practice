"""Build the desktop add-on from an explicit list of distribution files."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
FILES = ("__init__.py", "capture.py", "controls.html", "manifest.json", "README.txt", "tempo.py")


def build():
    output = ROOT / "dist" / "Valve-Trumpet-Practice.ankiaddon"
    output.parent.mkdir(exist_ok=True)
    with ZipFile(output, "w") as archive:
        for name in FILES:
            data = (ROOT / "src" / name).read_bytes()
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
    with ZipFile(output) as archive:
        if archive.testzip() or tuple(archive.namelist()) != FILES:
            raise RuntimeError("Package verification failed")
    print(output)


if __name__ == "__main__":
    build()
