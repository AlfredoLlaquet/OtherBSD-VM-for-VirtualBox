"""Check an existing download and preserve the original disk when preparing a new release."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run(*arguments):
    subprocess.run(arguments, check=True)


def fetch(settings, folder):
    repo = os.environ["GITHUB_REPOSITORY"]
    base = f"https://github.com/{repo}/releases/download/{settings['original']}"
    files = []
    for name, checksum in settings["parts"].items():
        target = folder / name
        run("curl", "--fail", "--silent", "--show-error", "--location", "--retry", "5",
            "--retry-all-errors", "--proto", "=https", "--proto-redir", "=https",
            "--output", target, f"{base}/{name}")
        if digest(target) != checksum:
            raise SystemExit(f"The original download has changed: {name}")
        files.append(target)
    archive, = [f for f in files if f.name.endswith((".7z.001", ".zip"))]
    run("7z", "e", "-bd", "-y", f"-o{folder}", archive, "-ir!*.vdi")
    disk, = folder.glob("*.vdi")
    if disk.is_symlink() or not disk.is_file():
        raise SystemExit("The archive must contain one regular virtual disk.")
    for part in files:
        part.unlink()
    return disk


def main():
    task, edition = sys.argv[1:]
    settings = json.loads(Path("collection/editions.json").read_text())[edition]
    root = Path(os.environ["RUNNER_TEMP"])
    proof = root / "proof"
    proof.mkdir(exist_ok=True)
    identity = proof / "disk.json"
    with tempfile.TemporaryDirectory(dir=root) as work:
        disk = fetch(settings, Path(work))
        original = {"settings": settings, "sha256": digest(disk), "filename": disk.name}
        print(f"Original SHA-256: {original['sha256']}  {disk.name}", flush=True)
        if task == "check":
            run("bash", "collection/verify.sh", edition, disk, proof)
            if digest(disk) != original["sha256"]:
                raise SystemExit("The disk changed during the test.")
            identity.write_text(json.dumps(original, indent=2) + "\n")
        elif task == "package":
            if json.loads(identity.read_text()) != original:
                raise SystemExit("The tested disk or its VirtualBox settings have changed.")
            os.environ["SOURCE_RELEASE"] = settings["original"]
            run("bash", "collection/package.sh", edition, disk, proof, root / "release")
        else:
            raise SystemExit("Choose check or package.")


if __name__ == "__main__":
    main()
