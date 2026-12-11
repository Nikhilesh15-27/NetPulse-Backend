import argparse
import subprocess
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIRECTORIES = {"app", "examples", "frontend", "scripts", "tests"}
ROOT_FILES = {
    ".gitignore", ".env.example", "README.md",
    "SECURITY_ASSESSMENT.md", "requirements.txt",
}
EXCLUDED_DIRECTORIES = {
    ".git", ".venv", "node_modules", "__pycache__", ".pytest_cache",
    ".vite", "dist", "build", "backups",
}


def included(name: str) -> bool:
    path = PurePosixPath(name)
    if any(part in EXCLUDED_DIRECTORIES for part in path.parts):
        return False
    if path.name.startswith(".env") and path.name != ".env.example":
        return False
    if path.suffix.lower() in {".db", ".sqlite", ".sqlite3", ".pyc", ".pyo", ".zip"}:
        return False
    return (
        name in ROOT_FILES
        or path.parts[0] in SOURCE_DIRECTORIES
        or (
            name.startswith("Evidence/Iteration - 7/")
            and path.suffix.lower() == ".png"
        )
    )


def git(*arguments: str) -> bytes:
    return subprocess.check_output(["git", *arguments], cwd=ROOT)


def main() -> None:
    parser = argparse.ArgumentParser(description="Package committed FastAPI/React source without local data.")
    parser.add_argument("--ref", default="HEAD", help="Commit or tag to package (default: HEAD).")
    args = parser.parse_args()
    commit = git("rev-parse", "--verify", f"{args.ref}^{{commit}}").decode().strip()
    paths = git("ls-tree", "-r", "--name-only", "-z", commit).decode().split("\0")
    selected = sorted(name for name in paths if name and included(name))
    if not {"app/main.py", "frontend/package.json", "requirements.txt"}.issubset(selected):
        raise SystemExit("Selected revision does not contain the expected NetPulse source.")
    destination = ROOT / "NetPulse_HandsOn07_Source.zip"
    if destination.exists():
        raise SystemExit("Source ZIP already exists; move it before packaging a new revision.")
    with ZipFile(destination, "x", compression=ZIP_DEFLATED) as archive:
        archive.writestr(
            "NetPulse_HandsOn07_Source/ARCHIVE_INFO.txt",
            f"NetPulse FastAPI + React\nSource commit: {commit}\n"
            "Local credentials, databases, backups, environments and installed dependencies are excluded.\n"
            "See README.md for setup, seeding and local-development limitations.\n",
        )
        for name in selected:
            archive.writestr(
                f"NetPulse_HandsOn07_Source/{name}",
                git("show", f"{commit}:{name}"),
            )
    with ZipFile(destination) as archive:
        if archive.testzip() is not None:
            raise SystemExit("ZIP integrity verification failed.")
    print(f"Packaged {len(selected)} committed files from {commit}; ZIP integrity=ok.")
    print(destination.name)


if __name__ == "__main__":
    main()
