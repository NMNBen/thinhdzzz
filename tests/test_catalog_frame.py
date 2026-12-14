"""Bộ khung kiểm thử cố định: cùng một kịch bản chạy cho cả 12 nhóm sự cố.

K1  Mệnh đề và luật có cấu trúc đồng nhất.
K2  Mỗi nhóm có đúng 4 hướng kiểm tra Q_*.
K3  Mỗi câu hỏi của nhóm được ít nhất một luật của nhóm sử dụng.
K4  Điều kiện của luật nằm trong câu hỏi hoặc kết luận của chính nhóm đó.
K5  Mọi kết luận của nhóm đạt được chỉ từ câu hỏi của nhóm, xét riêng laptop và desktop.
K7  Cặp dấu hiệu trái nghĩa hợp lệ và không luật nào đòi cả hai cùng đúng.
S1  Trả lời "Có" toàn bộ  -> suy diễn tiến ra mọi kết luận của nhóm.
S2  Trả lời "Không" toàn bộ -> không suy ra kết luận nào.
S3  "Chưa rõ" toàn bộ -> suy diễn lùi báo thiếu dữ kiện, chỉ hỏi câu thuộc nhóm.
S4  Mỗi luật kích hoạt được với dữ kiện tối thiểu; tiến và lùi cho cùng kết quả.
"""
import json
import unittest
from pathlib import Path

from suyluan.inference import backward, forward

CATALOG = json.loads((Path(__file__).resolve().parent.parent / "knowledge" / "catalog.json").read_text(encoding="utf-8"))
FRAME = {"check_directions": 4, "min_questions": 7, "max_questions": 10}
OBSERVED = {p["id"]: p for p in CATALOG["propositions"]}
OUTPUTS = {c["id"]: c for c in CATALOG["conclusions"]}
RULES = CATALOG["rules"]


def group_parts(group):
    rules = [r for r in RULES if r["group"] == group["id"]]
    outputs = [c["id"] for c in CATALOG["conclusions"] if c["group"] == group["id"]]
    return rules, outputs


def minimal_facts(rule, rules):
    """Dữ kiện quan sát tối thiểu để luật kích hoạt (mở rộng kết luận trung gian)."""
    facts, stack = {}, list(rule["conditions"])
    while stack:
        item = stack.pop()
        if item in OBSERVED:
            facts[item] = True
        else:
            stack.extend(next(r for r in rules if r["conclusion"] == item)["conditions"])
    return facts


class CatalogFrameTests(unittest.TestCase):
    def test_k1_uniform_shape(self):
        for p in CATALOG["propositions"]:
            self.assertTrue(p["title"].strip() and p["description"].strip(), p["id"])
            self.assertTrue(p["devices"] and set(p["devices"]) <= {"laptop", "desktop"}, p["id"])
        for c in CATALOG["conclusions"]:
            self.assertTrue(c["title"].strip() and c["group"], c["id"])
            self.assertTrue(c["devices"] and set(c["devices"]) <= {"laptop", "desktop"}, c["id"])
        for r in RULES:
            self.assertIn(r["kind"], ("core", "check-direction"), r["id"])
            self.assertTrue(r["active"] and r["name"].strip() and r["seedKey"], r["id"])

    def test_structure_per_group(self):
        for group in CATALOG["groups"]:
            with self.subTest(group=group["id"]):
                rules, outputs = group_parts(group)
                asked = set(group["questions"])
                self.assertEqual(len([c for c in outputs if c.startswith("Q_")]), FRAME["check_directions"])  # K2
                self.assertTrue(FRAME["min_questions"] <= len(asked) <= FRAME["max_questions"])
                used = {c for r in rules for c in r["conditions"]}
                self.assertEqual(asked - used, set(), "K3: câu hỏi không được luật nào dùng")
                for r in rules:  # K4
                    self.assertTrue(set(r["conditions"]) <= asked | set(outputs), r["id"])
                closure = forward({q: True for q in asked}, rules)["derived"]
                self.assertEqual(set(outputs) - set(closure), set(), "K5")

    def test_k5_each_device_reaches_its_conclusions(self):
        for group in CATALOG["groups"]:
            for device in group.get("devices", ["laptop", "desktop"]):
                with self.subTest(group=group["id"], device=device):
                    fits = lambda item: device in (OBSERVED.get(item) or OUTPUTS[item])["devices"]
                    rules = [r for r in RULES if fits(r["conclusion"])]
                    facts = {q: True for q in group["questions"] if fits(q)}
                    derived = set(forward(facts, rules)["derived"])
                    wanted = {c["id"] for c in CATALOG["conclusions"] if c["group"] == group["id"] and fits(c["id"])}
                    self.assertEqual(wanted - derived, set())

    def test_k7_exclusions(self):
        for x, y, message in CATALOG["exclusions"]:
            self.assertTrue(x in OBSERVED and y in OBSERVED and message.strip())
            self.assertTrue(any(x in g["questions"] and y in g["questions"] for g in CATALOG["groups"]))
            self.assertFalse(any(x in r["conditions"] and y in r["conditions"] for r in RULES))

    def test_s1_all_yes_derives_every_conclusion(self):
        for group in CATALOG["groups"]:
            with self.subTest(group=group["id"]):
                _, outputs = group_parts(group)
                result = forward({q: True for q in group["questions"]}, RULES)
                self.assertEqual(set(outputs) - set(result["derived"]), set())
                self.assertEqual(result["conflicts"], [])

    def test_s2_all_no_derives_nothing(self):
        for group in CATALOG["groups"]:
            with self.subTest(group=group["id"]):
                self.assertEqual(forward({q: False for q in group["questions"]}, RULES)["derived"], [])

    def test_s3_unknown_asks_only_group_questions(self):
        for group in CATALOG["groups"]:
            _, outputs = group_parts(group)
            for goal in outputs:
                with self.subTest(group=group["id"], goal=goal):
                    result = backward({}, RULES, goal)
                    self.assertEqual(result["status"], "unknown")
                    self.assertTrue(result["missing"])
                    # Có ít nhất một nhánh chỉ cần câu hỏi của nhóm (wizard hỏi được).
                    branch_ok = any(set(minimal_facts(r, RULES)) <= set(group["questions"])
                                    for r in RULES if r["conclusion"] == goal and r["group"] == group["id"])
                    self.assertTrue(branch_ok)

    def test_s4_each_rule_fires_minimally_and_algorithms_agree(self):
        for r in RULES:
            with self.subTest(rule=r["id"]):
                facts = minimal_facts(r, RULES)
                result = forward(facts, RULES)
                self.assertIn(r["id"], [s["ruleId"] for s in result["trace"]])
                self.assertEqual(backward(facts, RULES, r["conclusion"])["status"], "proven")
                for goal in OUTPUTS:
                    proven = backward(facts, RULES, goal)["status"] == "proven"
                    self.assertEqual(proven, goal in result["derived"], goal)


if __name__ == "__main__":
    unittest.main()
