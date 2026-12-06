"""Every household's full output must equal its frozen <fixture>.expected.json.

A failure lists each changed line. If the change is intended, rerun
`python snapshot.py --update` and say why in the change notes.
"""
import io, os, sys, unittest, contextlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import snapshot


class SnapshotTests(unittest.TestCase):
    def test_every_household_matches_its_snapshot(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = snapshot.main([])   # rebuilds any missing snapshot and checks it against expected-2025-sha256.txt
        self.assertEqual(rc, 0, out.getvalue())
        frozen = snapshot.frozen_hashes()
        for p in snapshot.fixtures():
            self.assertIn(os.path.relpath(snapshot.expected_path(p), snapshot.FIX), frozen, f"{p} has no frozen hash")


if __name__ == "__main__":
    unittest.main()
