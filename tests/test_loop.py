"""python -m unittest  (offline, no keys)"""
import json, os, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
from agents import audit, fix, measure, rescore


class Loop(unittest.TestCase):
    def test_measure_matches_published_numbers(self):
        m = measure.run()
        self.assertEqual((m["memory"]["dubai_pick_enbd"], m["search"]["dubai_pick_enbd"]), (50, 80))

    def test_audit_matches_step1_table(self):
        t = audit.table(audit.run(json.load(open("data/answers_cache.json", encoding="utf-8"))))
        self.assertEqual(t[("qwen3.8-27b", "memory")]["wrong"], 9)
        self.assertEqual(t[("qwen3.8-27b", "page_kfs")]["wrong"], 0)
        self.assertEqual(t[("gemma4-26b", "page_kfs")]["correct"], 8)

    def test_grader(self):
        self.assertEqual(audit.grade("f08", "The rate is 3.25% per month.")["verdict"], "wrong")
        self.assertEqual(audit.grade("f08", "Up to 3.49% a month (41.88% a year).")["verdict"], "correct")
        self.assertEqual(audit.grade("f01", "Annual fee AED 250.")["verdict"], "wrong")

    def test_ungrounded_fix_is_blocked(self):
        ok, bad = fix.grounded("Annual fee AED 299.", ["Joining AED 735"])
        self.assertFalse(ok); self.assertEqual(bad, ["299"])
        f = fix.approve([{"id": "x", "grounded": False, "ungrounded_numbers": ["299"]}], auto=True)
        self.assertTrue(f[0]["decision"].startswith("blocked"))

    def test_all_cached_drafts_are_grounded(self):
        pages = json.load(open("data/pages.json", encoding="utf-8"))
        ev = json.load(open("data/evidence_enbd.json", encoding="utf-8"))
        src = [p["text"] for p in pages.values()] + [json.dumps(ev)]
        for qid, (_, text) in fix.DRAFTS.items():
            self.assertTrue(fix.grounded(text, src)[0], qid)

    def test_gate_holds_both_rewrites(self):
        self.assertFalse(any(p for p, _ in rescore.gate().values()))

    def test_rejected_fix_keeps_page_answer(self):
        rows = audit.run(json.load(open("data/answers_cache.json", encoding="utf-8")))
        after = audit.table(rescore.offline([r for r in rows if r["id"] == "f08"], [{"id": "f08", "decision": "rejected"}]))
        self.assertEqual(after[("qwen3.8-27b", "page_fixed")]["correct"], 0)

    def test_end_to_end_offline(self):
        with tempfile.TemporaryDirectory() as d:
            out = subprocess.run([sys.executable, "run.py", "--yes", "--out", d], capture_output=True, text=True, check=True).stdout
            self.assertIn("approved 5/5", out)
            self.assertTrue(os.path.exists(f"{d}/report.html"))


if __name__ == "__main__":
    unittest.main()
