"""Stage the two Drive deliverables without changing the signed-in user's Drive."""

from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "out/drive"
FILES = {
    "VINGT - Proposal.pdf": ROOT / "out/application/vingt/VINGT - Proposal.pdf",
    "VINGT - Digital Twin.html": ROOT / "out/exports/VINGT-Player.html",
}


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    if set(p.name for p in DEST.iterdir()) - FILES.keys():
        raise ValueError(
            "Unexpected files in staging directory. Review before uploading."
        )
    for name, source in FILES.items():
        data = source.read_bytes()
        if source.suffix == ".pdf":
            if not data.startswith(b"%PDF-") or not data.rstrip().endswith(b"%%EOF"):
                raise ValueError("Incomplete PDF")
        elif not all(
            marker in data for marker in (b"window.SCENARIO=", b"slowmo", b"</html>")
        ):
            raise ValueError("Missing embedded replay or player controls")
        target = DEST / name
        with NamedTemporaryFile(dir=DEST, delete=False) as stage:
            stage.write(data)
        Path(stage.name).replace(target)
        if target.read_bytes() != data:
            raise IOError(target)
        print(target, len(data))


if __name__ == "__main__":
    main()
