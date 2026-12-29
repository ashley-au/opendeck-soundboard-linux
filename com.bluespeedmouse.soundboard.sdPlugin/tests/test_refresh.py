"""Test the optional adjustment's safeguards with a synthetic source fixture."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools import d200x_refresh as refresh

ORIGINAL = (b"FLUSH_DEBOUNCE = 0.35\nMIN_BUNDLE_INTERVAL = 1.5\n"
            b"class Driver:\n    def _schedule_flush(self) -> None:\n"
            b"        if self._flush_handle is not None:\n"
            b"            self._flush_handle.cancel()\n")

class RefreshTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/"d200x_plugin.py"
        self.path.write_bytes(ORIGINAL)
        self.path.with_name("manifest.json").write_text(json.dumps({"Version":"1.1.3"}))
        self.backup = self.path.with_name(self.path.name+".soundboard-refresh-v0.1.1.bak")
        hashpatch = patch.object(refresh,"ORIGINAL_SHA256",hashlib.sha256(ORIGINAL).hexdigest())
        hashpatch.start()
        self.addCleanup(hashpatch.stop)

    def test_check_apply_restore(self):
        refresh.run(self.path,"check")
        self.assertFalse(self.backup.exists())
        refresh.run(self.path,"apply")
        self.assertEqual(self.backup.read_bytes(),ORIGINAL)
        self.assertEqual(self.path.read_bytes(),refresh.patch(ORIGINAL))
        refresh.run(self.path,"apply")
        refresh.run(self.path,"restore")
        self.assertEqual(self.path.read_bytes(),ORIGINAL)
        self.assertFalse(self.backup.exists())

    def test_unknown_source_and_conflicting_edit_refused(self):
        self.path.write_bytes(ORIGINAL+b"# extra\n")
        with self.assertRaises(ValueError): refresh.run(self.path,"apply")
        self.assertFalse(self.backup.exists())
        self.path.write_bytes(ORIGINAL)
        refresh.run(self.path,"apply")
        changed=self.path.read_bytes()+b"# extra\n"
        self.path.write_bytes(changed)
        with self.assertRaises(ValueError): refresh.run(self.path,"restore")
        self.assertEqual(self.path.read_bytes(),changed)
        self.assertEqual(self.backup.read_bytes(),ORIGINAL)
