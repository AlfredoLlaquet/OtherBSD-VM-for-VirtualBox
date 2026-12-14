"""Publish the approved ZIP files with their guides, checksums and test evidence."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

import audit


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def github(*args):
    return subprocess.check_output(["gh", *args], text=True)


def api(path, *args):
    return json.loads(github("api", "repos/" + REPOSITORY + "/" + path, *args))


def reserve_tags():
    """Give each edition its own tag at the revision that started this run."""
    existing = {item["ref"]: item["object"]["sha"] for item in api("git/matching-refs/tags/")}
    for entry in RECORDS.values():
        ref = "refs/tags/" + entry["tag"]
        if ref not in existing:
            saved = api("git/refs", "--method", "POST", "-f", "ref=" + ref, "-f", "sha=" + REVISION)
            existing[ref] = saved["object"]["sha"]
        require(existing[ref] == REVISION, f"Another revision already uses {ref}.")
        print(ref, REVISION, flush=True)


def fingerprint(release):
    files = release["assets"]
    require(all(a["state"] == "uploaded" and a["digest"].startswith("sha256:") for a in files),
            "GitHub has not finished processing every upload.")
    return {a["name"]: [a["size"], a["digest"].split(":")[1]] for a in files}


def verify_file(path, expected):
    with path.open("rb") as stream:
        actual = [path.stat().st_size, hashlib.file_digest(stream, "sha256").hexdigest()]
    require(actual == expected, f"The size or SHA-256 checksum changed for {path.name}.")


def check_disk(archive, filename, checksum):
    """Read the extracted disk as a stream. Never start, write or recompress it."""
    with subprocess.Popen(["7z", "x", "-so", archive, filename], stdout=subprocess.PIPE) as extraction:
        actual = hashlib.file_digest(extraction.stdout, "sha256").hexdigest()
        require(extraction.wait() == 0 and actual == checksum, f"The disk in {archive.name} has changed.")
    print(f"Verified the disk in {archive.name}: {actual}", flush=True)


def copy_source(record, disk, folder):
    source = api(f"releases/{record['id']}")
    require(source["tag_name"] == record["source"] and source["prerelease"] and not source["draft"],
            "The original release does not match the reviewed prerelease.")
    require(fingerprint(source) == record["assets"], "The set of original downloads has changed.")
    for name, expected in record["assets"].items():
        require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", name) and not name.lower().endswith(".vdi"),
                f"Unexpected download name: {name}")
        print(f"Checking {name}", flush=True)
        audit.download(f"{HOME}/releases/download/{record['source']}/{name}", folder / name)
        verify_file(folder / name, expected)
    stem = disk["name"]
    parts = sorted(n for n in record["assets"] if re.fullmatch(re.escape(stem) + r"\.z(ip|[0-9]{2})", n))
    require(parts == [f"{stem}.z{i:02d}" for i in range(1, len(parts))] + [stem + ".zip"],
            "One or more parts of the ZIP are missing.")
    sums = "".join(f"{record['assets'][name][1]}  {name}\n" for name in parts)
    require((folder / "SHA256SUMS-downloads.txt").read_text() == sums, "The ZIP checksums differ.")
    info = (folder / "IMAGE-INFO.txt").read_text().splitlines()
    require(f"Disk filename: {stem}.vdi" in info and
            "SHA-256 of the disk before its first start: " + disk["sha256"] in info,
            "The disk information disagrees with the original test record.")
    check_disk(folder / parts[-1], stem + ".vdi", disk["sha256"])
    return parts


def notes_for(record, parts):
    files = ", ".join(f"[`{name}`]({HOME}/releases/download/{record['tag']}/{name})" for name in parts)
    if len(parts) == 1:
        instructions = f"Download {files} and extract the contents into a permanent folder."
    else:
        instructions = (f"Save all {len(parts)} files in the same folder. Download {files}.\n\n"
                        f"Open **{parts[-1]}** in an archive manager that supports split ZIP files. "
                        "Choose **Extract** once.")
    return (instructions + "\n\nOpen **START-HERE.txt** in the extracted folder for the VirtualBox settings "
            "and sign-in instructions. The operating system is already installed on the accompanying disk. "
            f"For the current instructions and screenshots, use the [public setup guide]({HOME}#readme).\n\n"
            f"[Original ZIP and disk checks]({HOME}/actions/runs/{record['source'].split('-')[-2]}"
            f"/job/{record['job']}) · [Release checks]({HOME}/actions/runs/{os.environ['GITHUB_RUN_ID']})\n")


def find_release(tag):
    """Include unpublished drafts when looking for a release to resume."""
    page = 1
    while True:
        releases = api(f"releases?per_page=100&page={page}")
        for release in releases:
            if release["tag_name"] == tag:
                return release
        if len(releases) < 100:
            return None
        page += 1


def wait_for_draft(tag):
    # A successful creation can precede the draft's appearance in the release list.
    for _ in range(30):
        release = find_release(tag)
        if release:
            return release
        time.sleep(2)
    raise RuntimeError(f"GitHub has not listed the draft for {tag} yet. Check the draft before retrying.")


def publish(edition):
    record = RECORDS[edition]
    disk = json.loads((ROOT / "original-disks.json").read_text())[edition]
    title = json.loads((ROOT / "editions.json").read_text())[edition]["name"] + " for VirtualBox"
    tag = record["tag"]
    require(api(f"git/ref/tags/{tag}")["object"]["sha"] == REVISION, "The release tag has moved.")
    with tempfile.TemporaryDirectory(dir=os.environ["RUNNER_TEMP"]) as work:
        folder = Path(work)
        parts = copy_source(record, disk, folder)
        notes = notes_for(record, parts)
        existing = find_release(tag)
        if not existing:
            github("release", "create", tag, "--repo", REPOSITORY, "--draft", "--verify-tag",
                   "--target", REVISION, "--title", title, "--notes", notes, "--latest=false")
            existing = wait_for_draft(tag)
        release = existing
        endpoint = f"releases/{release['id']}"
        require(release["target_commitish"] == REVISION and not release["prerelease"] and
                release["name"] == title and release["body"].strip() == notes.strip(),
                "The release does not match the intended revision, title or instructions.")
        if release["draft"]:
            uploaded = fingerprint(release)
            require(all(record["assets"].get(n) == value for n, value in uploaded.items()),
                    "The draft contains a different file. Leave it intact for inspection.")
            missing = [str(folder / n) for n in record["assets"] if n not in uploaded]
            if missing:
                github("release", "upload", tag, *missing, "--repo", REPOSITORY)
            for _ in range(30):
                uploaded = api(endpoint)["assets"]
                if len(uploaded) == len(record["assets"]) and all(a.get("digest") for a in uploaded):
                    break
                time.sleep(2)
            require(fingerprint({"assets": uploaded}) == record["assets"],
                    "GitHub has not confirmed the original size and checksum of every draft file.")
            require(api(f"git/ref/tags/{tag}")["object"]["sha"] == REVISION, "The tag has moved.")
            latest = "true" if edition == next(iter(RECORDS)) else "false"
            github("release", "edit", tag, "--repo", REPOSITORY, "--draft=false", "--latest=" + latest)
        for _ in range(15):
            final = api(endpoint)
            if final.get("immutable") and not final["draft"]:
                break
            time.sleep(2)
        require(final.get("immutable") and not final["draft"] and not final["prerelease"] and
                fingerprint(final) == record["assets"], "GitHub has not confirmed the exact immutable release.")
        print(final["html_url"], flush=True)
        audit.main(REPOSITORY, tag, folder / "IMAGE-INFO.txt")


if __name__ == "__main__":
    ROOT = Path(__file__).resolve().parent
    REPOSITORY = os.environ["GITHUB_REPOSITORY"]
    REVISION = os.environ["GITHUB_SHA"]
    HOME = "https://github.com/" + REPOSITORY
    manifest = json.loads((ROOT / "verified-releases.json").read_text())
    require(REPOSITORY == manifest["repository"], "This release list belongs to a different repository.")
    RECORDS = manifest["editions"]
    if sys.argv[1] == "reserve":
        reserve_tags()
    else:
        publish(sys.argv[1])
