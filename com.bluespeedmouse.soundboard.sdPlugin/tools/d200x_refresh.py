#!/usr/bin/env python3
"""Optional, offline refresh adjustment for the tested D200X driver v1.1.3.

Run with OpenDeck closed. This tool does not start OpenDeck or modify firmware.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile

ORIGINAL_SHA256 = "209262af48d9e82efa17bdaae29dee3f17e9bcae866e19cf73afee942416df15"
CHANGES = (
    (b"FLUSH_DEBOUNCE = 0.35", b"FLUSH_DEBOUNCE = 0.12"),
    (b"MIN_BUNDLE_INTERVAL = 1.5", b"MIN_BUNDLE_INTERVAL = 0.9"),
    (b"    def _schedule_flush(self) -> None:\n        if self._flush_handle is not None:\n            self._flush_handle.cancel()",
     b"    def _schedule_flush(self) -> None:\n        if self._flush_handle is not None:\n            return"),
)

def patch(original):
    if hashlib.sha256(original).hexdigest() != ORIGINAL_SHA256:
        raise ValueError("Unrecognised driver source. No changes made. This tool supports only the checked v1.1.3 build.")
    updated = original
    for old, new in CHANGES:
        if updated.count(old) != 1:
            raise ValueError("Expected driver structure not found. No changes made.")
        updated = updated.replace(old, new)
    compile(updated, "d200x_plugin.py", "exec")
    return updated

def atomic_write(path, data, mode):
    fd, name = tempfile.mkstemp(prefix=".d200x-refresh-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(data)
            os.fchmod(file.fileno(), stat.S_IMODE(mode))
            file.flush()
            os.fsync(file.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)

def run(path, action):
    path = Path(path).expanduser()
    if not path.is_file() or path.is_symlink() or path.name != "d200x_plugin.py":
        raise ValueError("Select the installed regular d200x_plugin.py file with --path.")
    manifest = json.loads(path.with_name("manifest.json").read_text())
    if manifest.get("Version") != "1.1.3":
        raise ValueError("Driver version is not 1.1.3. No changes made.")
    backup = path.with_name(path.name + ".soundboard-refresh-v0.1.1.bak")
    mode = path.stat().st_mode
    current = path.read_bytes()
    if backup.exists():
        if backup.is_symlink() or not backup.is_file():
            raise ValueError("Unexpected backup type. No changes made.")
        original = backup.read_bytes()
        updated = patch(original)
        if current == updated:
            if action == "restore":
                atomic_write(path, original, mode)
                backup.unlink()
                return "Restored original D200X driver. Restart OpenDeck."
            return "Refresh adjustment already applied. Use --restore to undo."
        if current != original:
            raise ValueError("Driver was changed after backup. No changes made; inspect both files.")
        if action == "restore":
            backup.unlink()
            return "Original is already in place; redundant verified backup removed."
        if action == "apply":
            atomic_write(path, updated, mode)
            return "Applied refresh adjustment using existing verified backup. Restart OpenDeck."
        return "Compatible original driver, with verified backup. Ready for --apply."
    if action == "restore":
        raise ValueError("No adjustment backup found. Nothing changed.")
    updated = patch(current)
    if action == "check":
        return "Compatible D200X driver v1.1.3. Ready for --apply (close OpenDeck first)."
    # Exclusive creation: never overwrite an existing backup.
    with backup.open("xb") as file:
        file.write(current)
        os.fchmod(file.fileno(), stat.S_IMODE(mode))
        file.flush()
        os.fsync(file.fileno())
    atomic_write(path, updated, mode)
    return f"Applied refresh adjustment. Original saved to {backup}. Restart OpenDeck."

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", type=Path, help="Installed D200X driver Python file (auto-detected if omitted)")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", dest="action", action="store_const", const="check")
    group.add_argument("--apply", dest="action", action="store_const", const="apply")
    group.add_argument("--restore", dest="action", action="store_const", const="restore")
    parser.set_defaults(action="check")
    args = parser.parse_args()
    try:
        path = args.path
        if path is None:
            root = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home()/".config")
            candidates = [root/name/"plugins"/"com.ulanzi.d200x.sdPlugin"/"d200x_plugin.py"
                          for name in ("opendeck", "OpenDeck")]
            matches = [p for p in candidates if p.is_file()]
            if len(matches) != 1:
                raise ValueError("Could not uniquely locate the driver. Specify --path explicitly.")
            path = matches[0]
        print(run(path, args.action))
    except (OSError, ValueError, SyntaxError) as exc:
        parser.exit(1, f"Stopped: {exc}\n")

if __name__ == "__main__":
    main()
