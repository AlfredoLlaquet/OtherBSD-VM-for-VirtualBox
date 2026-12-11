"""List installed packages and application bundles on the OtherBSD UFS disk."""
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile


def filenames(raw):
    partitions = subprocess.check_output(["mmls", "-t", "gpt", raw], text=True)
    offsets = re.findall(r"^\d+:\s+\d+\s+(\d+)\s+\d+\s+\d+\s+otherbsdroot\s*$", partitions, re.M)
    if len(offsets) != 1:
        raise ValueError("The GPT label otherbsdroot did not identify one UFS partition.")
    offset = str(int(offsets[0]))
    listing = subprocess.check_output(["fls", "-f", "ufs2", "-u", "-r", "-p", "-o", offset, raw],
                                      text=True, errors="replace")
    apps, catalogs = [], {}
    for kind, inode, name in re.findall(r"^(\S+) (\d+):\t(.*)$", listing, re.M):
        if kind == "d/d" and name.endswith(".app"):
            apps.append("/" + name)
        if kind == "r/r" and (name.endswith("var/db/pkg/local.sqlite") or name.endswith("var/db/mport/master.db")):
            catalogs["/" + name] = inode
    return offset, sorted(apps), catalogs


def packages_from_catalog(raw, offset, inode, work):
    database = work / "packages.db"
    with database.open("wb") as target:
        subprocess.run(["icat", "-f", "ufs2", "-o", offset, raw, inode], stdout=target, check=True)
    with sqlite3.connect(database.as_uri() + "?immutable=1", uri=True) as catalog:
        # The two package managers give the name column different names.
        columns = {record[1] for record in catalog.execute("PRAGMA table_info(packages)")}
        name_column = "name" if "name" in columns else "pkg"
        if {name_column, "version"} - columns:
            raise ValueError("Unrecognized package catalog schema.")
        return catalog.execute(f"SELECT {name_column}, version FROM packages ORDER BY {name_column}, version").fetchall()


def main(raw, report, edition):
    # Keep the original software record on disk until the entire inventory is ready.
    try:
        offset, apps, catalogs = filenames(raw)
    except (ValueError, subprocess.CalledProcessError) as error:
        print(f"Could not read the UFS file tree for {edition}: {error}. "
              "Keeping the installation information already in PACKAGES.txt.", file=sys.stderr)
        return
    sections = []
    with tempfile.TemporaryDirectory(dir=raw.parent) as temp:
        for name, inode in sorted(catalogs.items()):
            try:
                rows = packages_from_catalog(raw, offset, inode, Path(temp))
            except (ValueError, sqlite3.DatabaseError, subprocess.CalledProcessError) as error:
                print(f"Could not read {name} on {edition}: {error}", file=sys.stderr)
                continue
            if rows:
                sections.append(f"Installed packages and versions from {name} ({len(rows)})\n\n"
                                + "\n".join(f"{package}\t{version}" for package, version in rows))
    if apps:
        sections.append(f"Installed application bundles on the UFS root filesystem ({len(apps)})\n\n"
                        + "\n".join(apps))
    if not sections:
        print(f"No installed software catalog or application bundles could be read from {edition}. "
              "Keeping the test's description of the installation source.")
        return
    report.write_text("Read from a separate, unmounted copy of the installed disk.\n\n"
                      + "\n\n".join(sections) + "\n")
    print(f"Recorded the installed software on {edition}.", flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]), sys.argv[3])
