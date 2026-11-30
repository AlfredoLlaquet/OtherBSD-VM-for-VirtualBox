"""Assemble native MidnightBSD desktop packages on an auxiliary installation DVD."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import sqlite3
import subprocess

INDEX_URL = "https://index.mport.midnightbsd.org/amd64/4.0/index.db.zst"
MIRRORS = ("https://discovery.midnightbsd.org/ftp/mports/packages/amd64/4.0/",
           "https://www.midnightbsd.org/ftp/MidnightBSD/mports/packages/amd64/4.0/")


def fetch(urls, dest, expected):
    for url in urls:
        result = subprocess.run(["curl", "-fsSL", "--retry", "2", "--connect-timeout", "12",
                                 "--max-time", "240", "--proto", "=https", "--proto-redir", "=https",
                                 url, "-o", str(dest)])
        if result.returncode == 0:
            with dest.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() == expected:
                    return
    raise RuntimeError("Could not fetch the verified package " + dest.name)


def prepare(work):
    directory = work / "mport"
    directory.mkdir()
    packed = work / "index.db.zst"
    digest = subprocess.check_output(["curl", "-fsSL", "--retry", "3", "--max-time", "30",
                                      INDEX_URL + ".sha256"], text=True).split()
    expected = next(value.lower() for value in digest if len(value) == 64 and
                    all(c in "0123456789abcdefABCDEF" for c in value))
    fetch([INDEX_URL], packed, expected)
    index = directory / "index.db"
    with index.open("wb") as output:
        subprocess.run(["zstd", "-dc", packed], check=True, stdout=output)
    print("Native mport index SHA256:", expected, flush=True)
    # Walk the selected packages' dependency edges in the upstream catalog.
    with sqlite3.connect(index) as db:
        rows = db.execute("""
            WITH RECURSIVE wanted(name) AS (
                VALUES ('midnightbsd-desktop'), ('mlogind'), ('xterm')
                UNION SELECT d.d_pkg FROM depends d JOIN wanted w ON d.pkg = w.name
            )
            SELECT DISTINCT p.bundlefile, p.hash FROM wanted w JOIN packages p ON p.pkg = w.name
            ORDER BY p.bundlefile
        """).fetchall()
    if not rows:
        raise RuntimeError("The mport index did not contain the desktop packages")

    def one(row):
        name, sha = row
        if Path(name).name != name or not name.endswith(".mport"):
            raise ValueError("Invalid package name in index")
        fetch([base + name for base in MIRRORS], directory / name, sha)

    print("Downloading", len(rows), "native desktop package bundles", flush=True)
    with ThreadPoolExecutor(max_workers=5) as pool:
        for count, _ in enumerate(pool.map(one, rows), 1):
            if count % 25 == 0:
                print("Checked", count, "of", len(rows), flush=True)
    dvd = work / "packages.iso"
    subprocess.run(["genisoimage", "-quiet", "-iso-level", "3", "-V", "MPORT", "-J", "-r",
                    "-o", str(dvd), str(directory)], check=True)
    return dvd
