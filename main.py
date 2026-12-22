"""Sandbox entrypoint: copy the bind receipt to /output, byte for byte."""
import shutil
from pathlib import Path

def main() -> None:
    src = Path("/bot/PREDICTED.json")
    if not src.exists():
        src = Path(__file__).resolve().parent / "PREDICTED.json"
    dst = Path("/output/PREDICTED.json")
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        dst = Path(__file__).resolve().parent / "output" / "PREDICTED.json"
        dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)

if __name__ == "__main__":
    main()
