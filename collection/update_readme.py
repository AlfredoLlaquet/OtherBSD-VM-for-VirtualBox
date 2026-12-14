"""Update the download table from ZIP files that passed the public download check."""
import argparse
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "collection"


def api(repository, path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "BSD-desktop-download-index"}
    if token := os.environ.get("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + token
    req = Request(f"https://api.github.com/repos/{repository}/{path}", headers=headers)
    with urlopen(req, timeout=90) as response:
        return json.load(response)


def update(repository):
    profiles = json.loads((CONFIG / "editions.json").read_text())
    identities = json.loads((CONFIG / "original-disks.json").read_text())
    if profiles.keys() != identities.keys():
        raise ValueError("The original disk list must contain exactly the configured editions.")
    published = json.loads((CONFIG / "verified-releases.json").read_text())
    if repository != published["repository"]:
        raise ValueError("The approved downloads belong to another repository.")
    releases = []
    for page in range(1, 21):
        page_data = api(repository, f"releases?per_page=100&page={page}")
        releases.extend(page_data)
        if len(page_data) < 100:
            break
    prefix = f"https://github.com/{repository}/releases"
    source = (ROOT / "README.md").read_text()
    top, separator, body = source.partition("\n## Download and extract your virtual disk")
    if not separator:
        raise ValueError("The README must have its download and extraction section.")
    rows = top.splitlines()
    table = [i for i,line in enumerate(rows) if line.startswith("| ")][2:]
    if len(table) != len(profiles):
        raise ValueError("Check the number of editions in the download table.")
    jobs = {}
    finished = []
    for row, (edition, profile) in zip(table, profiles.items()):
        ident = identities[edition]
        pattern = rf"^development-zip-{re.escape(edition)}-([0-9]+)-([0-9]+)$"
        candidates = sorted((r for r in releases if re.fullmatch(pattern, r["tag_name"])
                             and r["prerelease"] and not r["draft"]), key=lambda r:r["id"], reverse=True)
        for release in candidates:
            tag = release["tag_name"]
            run, attempt = re.fullmatch(pattern, tag).groups()
            if (run,attempt) not in jobs:
                jobs[run,attempt] = api(repository, f"actions/runs/{run}/attempts/{attempt}/jobs?per_page=100")["jobs"]
            if not any(j["name"] == f"Make the {edition} download" and j["conclusion"] == "success"
                       and any(s["name"] == "Download the public ZIP without signing in and compare the extracted disk"
                               and s["conclusion"] == "success" for s in j["steps"])
                       for j in jobs[run,attempt]):
                continue
            approved = published["editions"].get(edition)
            if approved and release["id"] == approved["id"]:
                tag = approved["tag"]
                release = next((r for r in releases if r["tag_name"] == tag), None)
                if not release or release["draft"] or release["prerelease"] or not release.get("immutable"):
                    raise ValueError(f"GitHub has not confirmed the public release for {edition}.")
                actual = {a["name"]: [a["size"], a["digest"]] for a in release["assets"]}
                expected = {name: [size, "sha256:" + digest]
                            for name, (size, digest) in approved["assets"].items()}
                if actual != expected:
                    raise ValueError(f"The public files for {edition} differ from the approved downloads.")
            assets = {a["name"]: a for a in release["assets"]}
            if any(k.lower().endswith(".vdi") for k in assets):
                raise ValueError(f"{tag} offers a standalone VDI.")
            for required in ("SHA256SUMS-downloads.txt","START-HERE.txt","IMAGE-INFO.txt",
                             "desktop.png","verification.txt","PACKAGES.txt"):
                if required not in assets:
                    raise ValueError(f"{tag} is missing {required}.")
            with urlopen(assets["IMAGE-INFO.txt"]["browser_download_url"], timeout=90) as response:
                info = response.read().decode()
            if f"SHA-256 of the disk before its first start: {ident['sha256']}\n" not in info:
                raise ValueError(f"Original disk checksum mismatch in {tag}.")
            parts = sorted(n for n in assets if re.fullmatch(re.escape(ident["name"]) + r"\.(zip|z[0-9]{2})", n))
            if parts != [f"{ident['name']}.z{k:02d}" for k in range(1,len(parts))] + [ident["name"] + ".zip"]:
                raise ValueError(f"The ZIP parts do not form a complete set in {tag}.")
            size = sum(assets[n]["size"] for n in parts) / 1e9
            links = " · ".join(f"[{'ZIP' if n.endswith('.zip') else Path(n).suffix}]({assets[n]['browser_download_url']})"
                               for n in parts)
            fields = [cell.strip() for cell in rows[row].strip("|").split("|")]
            if len(fields) != 6 or fields[2:4] != list(map(str,[profile["memory"],profile["processors"]])):
                raise ValueError(f"Hardware settings do not match for {edition}.")
            fields[4:] = [f"{size:.2f} GB",links]
            rows[row] = "| " + " | ".join(fields) + " |"
            previous = [profile["original"]] + [item["tag_name"] for item in candidates]
            if approved:
                previous.append(approved["tag"])
            for old in previous:
                body = body.replace(f"{prefix}/download/{old}/",f"{prefix}/download/{tag}/")
                body = body.replace(f"{prefix}/tag/{old})",f"{prefix}/tag/{tag})")
            body = body.replace(f"](docs/screenshots/{edition}.png)", f"]({prefix}/download/{tag}/desktop.png)")
            finished.append(edition)
            print(f"{edition}: {len(parts)} ZIP file(s), {size:.2f} GB, {ident['sha256']}")
            break
    if len(finished) == len(profiles):
        rows = [r for r in rows if not r.startswith("> This is the development branch.")]
    result = "\n".join(rows).rstrip() + "\n" + separator + body
    if source != result:
        (ROOT / "README.md").write_text(result)
    pending = ", ".join(sorted(set(profiles)-set(finished)))
    if pending:
        print("Still awaiting a publicly verified ZIP: " + pending)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", help="The repository in AlfredoLlaquet/name form")
    args = parser.parse_args()
    if args.repository not in {"AlfredoLlaquet/FreeBSD15-VM-for-VirtualBox",
                               "AlfredoLlaquet/OpenBSD8-VM-for-VirtualBox",
                               "AlfredoLlaquet/OtherBSD-VM-for-VirtualBox"}:
        parser.error("Choose one of the three BSD desktop repositories.")
    update(args.repository)
