"""Bundle only reproducibility materials. Excludes weights, environments and build caches."""

from hashlib import sha256
from pathlib import Path
import zipfile


def package():
    root = Path(__file__).resolve().parents[1]
    members = [root / "README.md", root / "requirements.txt"]
    for folder in ("data", "moe", "tests", "scripts", "results", "report"):
        members.extend(
            f
            for f in (root / folder).rglob("*")
            if f.is_file()
            and not f.is_symlink()
            and "__pycache__" not in f.parts
            and not any(part.startswith(".") for part in f.relative_to(root).parts)
        )
    assert (root / "report/ACN_MoE_Report_KO.pdf") in members
    assert (root / "results/windows.npz") in members
    stem = "ACN_MoE_Project"
    dest = root / "submission"
    dest.mkdir(exist_ok=True)
    path = dest / (stem + ".zip")
    hashes = []
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=7) as z:
        for f in sorted(members):
            item = f.relative_to(root).as_posix()
            blob = f.read_bytes()
            hashes.append(f"{sha256(blob).hexdigest()}  {item}\n")
            z.writestr(f"{stem}/{item}", blob)
        z.writestr(f"{stem}/SHA256SUMS", "".join(hashes))
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
    print(f"{path}, {len(members)} files and manifest, {path.stat().st_size} bytes")


if __name__ == "__main__":
    package()
