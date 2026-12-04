"""Check that the plugin snapshot is the catalog index served now, before the site is published.

Run from anywhere: python tools/check_plugins_snapshot.py
It reads content/plugins/snapshot.json, fetches the index it was taken from (its `source`), and exits non-zero when the
live index's bytes or sequence differ: a signing run or a revocation since the snapshot means a new snapshot first
(`astera plugins registry-snapshot`). With no snapshot there is nothing to check.
"""

import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "content" / "plugins" / "snapshot.json"


def fetch(source):
    """The index bytes at an https address, or in a file (a snapshot of a local catalog)."""
    if source.startswith("https://"):
        with urllib.request.urlopen(source, timeout=30) as answer:
            return answer.read()
    return Path(source).read_bytes()


def compare(snapshot, index_bytes):
    """What differs between the snapshot and the live index: its bytes, its sequence."""
    problems = []
    live = hashlib.sha256(index_bytes).hexdigest()
    if live != snapshot["indexSha256"]:
        problems.append(f"the live index is not the one the snapshot was taken from (sha256 {live} vs {snapshot['indexSha256']})")
    try:
        sequence = json.loads(index_bytes.decode("utf-8")).get("sequence")
    except (UnicodeDecodeError, json.JSONDecodeError, AttributeError):
        sequence = None
    if sequence != snapshot["sequence"]:
        problems.append(f"the live index is number {sequence}, the snapshot number {snapshot['sequence']}")
    return problems


def main(argv=None, fetch=fetch):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--snapshot", default=str(SNAPSHOT), help="the snapshot to check (default content/plugins/snapshot.json)")
    args = parser.parse_args(argv)
    path = Path(args.snapshot)
    if not path.is_file():
        print(f"no plugin snapshot at {path}: nothing to check")
        return 0
    snapshot = json.loads(path.read_text(encoding="utf-8"))
    # Only a snapshot of the official catalog is published; another catalog's would compare with itself (final review I3)
    if snapshot.get("official") is not True:
        print("the snapshot is not of the official catalog: take it with astera plugins registry-snapshot and no --index")
        return 1
    try:
        live = fetch(snapshot["source"])
    except OSError as error:
        print(f"the live index could not be read at {snapshot['source']}: {error}")
        return 1
    problems = compare(snapshot, live)
    if problems:
        print("\n".join(problems))
        print("Take a new snapshot (astera plugins registry-snapshot) and build again before publishing.")
        return 1
    print(f"The snapshot is the live index {snapshot['sequence']} ({snapshot['indexSha256'][:12]}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
