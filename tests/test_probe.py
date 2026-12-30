"""公開サンプルと、誤って根拠を増やす・失うケースの回帰検査。"""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1] / "skills" / "intent-probe"
CLI = ROOT / "scripts" / "check_probe.py"
OLD = ROOT / "examples" / "before.json"
NEW = ROOT / "examples" / "after.json"
spec = importlib.util.spec_from_file_location("check_probe", CLI)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class ProbeTest(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads(OLD.read_text(encoding="utf-8"))
        self.items = self.doc["items"]
        self.sources = self.doc["sources"]

    def invalid(self):
        with self.assertRaises(probe.Invalid):
            probe.validate(self.doc)

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", CLI, *args],
                              capture_output=True, text=True, encoding="utf-8", timeout=10)

    def test_commands_leave_inputs_intact(self):
        before = [p.read_bytes() for p in (OLD, NEW)]
        for args in (("check", OLD), ("without", OLD, "meeting-04"), ("diff", OLD, NEW),
                     ("trace", NEW, "D1")):
            with self.subTest(command=args[0]):
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["meaning"], "not_evaluated")
        self.assertEqual(before, [p.read_bytes() for p in (OLD, NEW)])

    def test_bad_quote_does_not_echo_material(self):
        self.items["O1"]["quote"] = "PRIVATE-TEXT"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "記録.json"
            path.write_text(json.dumps(self.doc), encoding="utf-8")
            result = self.run_cli("check", path)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("PRIVATE-TEXT", result.stderr)
        self.assertIn("O1", json.loads(result.stderr)["error"])

    def test_ambiguous_quote_including_overlap(self):
        self.sources["M1"]["text"] = "あああ"
        self.items["O1"]["quote"] = "ああ"
        self.invalid()

    def test_quote_does_not_guarantee_meaning(self):
        self.sources["M1"]["text"] = "承認は不要ではない。"
        self.items["O1"]["quote"] = "承認は不要"
        self.assertEqual(probe.report(probe.validate(self.doc))["meaning"], "not_evaluated")

    def test_missing_source(self):
        del self.sources["A1"]
        self.invalid()

    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "duplicate.json"
            file.write_text('{"case":"other",' + json.dumps(self.doc)[1:], encoding="utf-8")
            with self.assertRaises(probe.Invalid):
                probe.load(file)

    def test_non_string_ref(self):
        self.items["H1"]["uses"] = [{"key": "O1"}]
        self.invalid()

    def test_missing_dependency(self):
        del self.items["O1"]
        self.invalid()

    def test_duplicate_reference(self):
        self.items["H1"]["uses"] += ["O1"]
        self.invalid()

    def test_cycle_with_valid_parent(self):
        self.items["H1"]["uses"].append("P1")
        self.invalid()

    def test_source_item_collision(self):
        self.items["M1"] = deepcopy(self.items["O1"])
        self.invalid()

    def test_rule_is_not_a_user_observation(self):
        self.items["H1"]["uses"] = ["S1"]
        self.invalid()

    def test_hypothesis_needs_refutation(self):
        self.items["H1"]["against"] = " "
        self.invalid()

    def test_no_answer_cannot_resolve(self):
        self.items["D1"]["uses"] = ["H1", "S1"]
        self.invalid()
        self.items["D1"]["status"] = "open"
        probe.validate(self.doc)

    def test_repeated_origin(self):
        result = probe.report(probe.validate(self.doc))
        self.assertEqual(result["origins"]["H1"], ["meeting-04"])
        self.assertIn({"id": "H1", "shared_origin": ["meeting-04"]}, result["warnings"])

    def test_rule_does_not_create_an_independent_answer(self):
        self.items["D1"]["uses"] = ["H1", "O2", "S1"]
        self.assertIn({"id": "D1", "no_new_origin": True},
                      probe.report(probe.validate(self.doc))["warnings"])

    def test_withdraw_whole_origin(self):
        parsed = probe.validate(self.doc)
        result = probe.without(parsed, "meeting-04")
        self.assertEqual(result["excluded_sources"], ["M1", "T1"])
        self.assertEqual(result["remaining_origins"]["H1"], [])
        self.assertEqual(result["remaining_origins"]["D1"], ["reply-05"])
        self.assertEqual(result["paths"]["P1"], ["H1", "H2"])
        self.assertNotIn("K2", result["paths"])
        with self.assertRaises(probe.Invalid):
            probe.without(parsed, "missing")

    def test_change_and_reroute(self):
        result = probe.compare(probe.load(OLD), probe.load(NEW))
        self.assertEqual(result["review"], ["D1", "F1", "K1", "Q2"])
        self.assertEqual(result["before"]["K1"], ["D1"])
        self.assertEqual(result["after"]["K1"], ["F1"])
        self.assertEqual(result["after"]["Q2"], ["D1", "K1"])
        self.assertIn("K2", result["outside"])
        self.assertIn("O3", result["outside"])

    def test_rev_only_change_propagates(self):
        self.sources["A1"]["rev"] = "1b"
        result = probe.compare(probe.load(OLD), probe.validate(self.doc))
        self.assertEqual(result["changed"], ["A1"])
        self.assertEqual(result["review"], ["D1", "F1", "K1"])

    def test_deleted_evidence_keeps_old_route(self):
        del self.sources["A1"], self.items["F1"], self.items["D1"]
        self.items["K1"]["uses"] = ["S1"]
        result = probe.compare(probe.load(OLD), probe.validate(self.doc))
        self.assertEqual(result["removed"], ["A1", "D1", "F1"])
        self.assertEqual(result["before"]["K1"], ["D1"])
        self.assertEqual(result["review"], ["K1"])

    def test_unchanged(self):
        result = probe.compare(probe.load(OLD), probe.validate(self.doc))
        self.assertEqual(result["review"], [])

    def test_other_case_is_not_comparable(self):
        self.doc["case"] = "other"
        with self.assertRaises(probe.Invalid):
            probe.compare(probe.load(OLD), probe.validate(self.doc))

    def test_reusing_an_id_for_another_kind(self):
        self.items["O1"]["kind"] = "answer"
        with self.assertRaises(probe.Invalid):
            probe.compare(probe.load(OLD), probe.validate(self.doc))

    def test_trace_limits_review_to_one_branch(self):
        prior = probe.trace(probe.load(OLD), "K1")
        now = probe.trace(probe.load(NEW), "K1")
        self.assertEqual(prior["links"]["K1"], ["D1", "S1"])
        self.assertEqual(now["links"], {"K1": ["F1", "S1"], "F1": ["A1"], "S1": ["R1"]})
        self.assertNotIn("L1", str(prior))
        self.assertEqual(now["warnings"], [])

    def test_trace_shared_origin_and_reconvergence(self):
        result = probe.trace(probe.validate(self.doc), "P1")
        self.assertEqual(result["shared_branches"], {"meeting-04": ["H1", "H2"]})
        self.assertEqual(result["sources_by_origin"]["meeting-04"], ["M1", "T1"])
        self.assertIn("O1", result["links"]["H1"])
        self.assertIn("O1", result["links"]["H2"])
        self.assertEqual(result["links"]["O1"], ["M1"])

    def test_trace_same_source_twice_is_one_origin(self):
        self.items["O2"] = deepcopy(self.items["O1"])
        result = probe.trace(probe.validate(self.doc), "H1")
        self.assertEqual(result["sources_by_origin"], {"meeting-04": ["M1"]})
        self.assertEqual(result["shared_branches"], {"meeting-04": ["O1", "O2"]})

    def test_trace_keeps_unresolved_judgements_local(self):
        self.items["D1"]["status"] = "conflict"
        self.assertEqual(probe.trace(probe.validate(self.doc), "K1")["unresolved"], {"D1": "conflict"})
        self.assertEqual(probe.trace(probe.load(NEW), "D1")["unresolved"], {"D1": "open"})
        self.assertEqual(probe.trace(probe.load(NEW), "K1")["unresolved"], {})

    def test_trace_fact_and_no_raw_content(self):
        result = self.run_cli("trace", OLD, "O1")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["links"], {"O1": ["M1"]})
        self.assertEqual(data["shared_branches"], {})
        self.assertNotIn(self.sources["M1"]["by"], str(data))
        self.assertNotIn(self.items["O1"]["quote"], str(data))

    def test_trace_requires_item_not_source_or_arbitrary_text(self):
        for target in ("M1", "missing", "PRIVATE-TEXT"):
            result = self.run_cli("trace", OLD, target)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn(target, result.stderr)

    def test_long_chain_does_not_need_recursion(self):
        parent = "K1"
        for i in range(1200):
            key = f"q{i}"
            self.items[key] = {"kind": "check", "text": "再確認", "uses": [parent]}
            parent = key
        result = probe.without(probe.validate(self.doc), "reply-05")
        self.assertIn("q1199", result["paths"])
        self.assertEqual(probe.trace(probe.validate(self.doc), parent)["links"]["O1"], ["M1"])


if __name__ == "__main__":
    unittest.main()
