"""Every state return matches its frozen figures, every state in the registry has at least one, and a changed figure is caught."""
import json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "harness"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "skills", "taxman", "engine"))
import states
from agentman_taxman import cli


class StateSnapshot(unittest.TestCase):
    def test_all(self):
        got = states.compute(cli.from_w2s, cli.state_common())
        self.assertEqual(states.changed(got), [])
        covered = {k.rsplit(" ", 1)[1] for k in got}
        reg = json.load(open(os.path.join(HERE, "..", "..", "..", "skills", "state-returns", "states.json")))["states"]
        self.assertEqual({s["state"] for s in reg} - covered, set())
        k = next(iter(got))
        self.assertEqual(states.changed({**got, k: "0" * 16}), [k])
        self.assertIn("nj-1040/trenton_carryover NJ", got)


if __name__ == "__main__":
    unittest.main()
