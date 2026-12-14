import json
import tempfile
import unittest
from pathlib import Path
from suyluan import create_app


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.config = dict(TESTING=True, DATABASE=str(Path(self.directory.name) / "test.sqlite3"), SECRET_KEY="test-only")
        self.app = create_app(self.config)
        self.client = self.app.test_client()
        self.initial = self.client.get("/api/bootstrap").json
        self.headers = {"X-CSRF-Token": self.initial["csrfToken"]}

    def tearDown(self):
        self.directory.cleanup()

    def write(self, path, data=None, method="post", **kwargs):
        return getattr(self.client, method)("/api/" + path, json=data, headers=self.headers, **kwargs)

    def draft(self, **changes):
        return dict(self.initial["draft"], **changes)

    def test_catalog_and_private_static_paths(self):
        self.assertEqual(len(self.initial["propositions"]), 95)
        self.assertEqual(len(self.initial["rules"]), 68)
        for asset in ("/", "/product.js"):
            with self.client.get(asset) as response:
                self.assertEqual(response.status_code, 200)
        for path in ("/instance/secret.key", "/instance/suyluan.sqlite3", "/../app.py", "/requirements.txt"):
            self.assertEqual(self.client.get(path).status_code, 404)

    def test_restart_refreshes_stale_catalog_atoms(self):
        import sqlite3
        connection = sqlite3.connect(self.config["DATABASE"])
        with connection:
            connection.execute("UPDATE atoms SET body=? WHERE id='G'", (json.dumps({"id": "G", "title": "cũ", "group": "power"}),))
        connection.close()
        fresh = create_app(self.config).test_client().get("/api/bootstrap").json
        atom = next(p for p in fresh["propositions"] if p["id"] == "G")
        self.assertEqual((atom["group"], atom["devices"]), ("performance", ["laptop", "desktop"]))

    def test_sample_profiles_import_and_reanalyze(self):
        sample = json.loads((Path(__file__).resolve().parent.parent / "samples" / "ho-so-mau.json").read_text(encoding="utf-8"))
        self.assertEqual(len(sample["sessions"]), 5)
        state = self.write("import", sample).json
        self.assertEqual({s["id"] for s in state["sessions"]}, {s["id"] for s in sample["sessions"]})
        self.assertTrue(all(s["status"] == "imported" and s["analysis"] is None for s in state["sessions"]))
        for item in sample["sessions"]:
            with self.subTest(session=item["id"]):
                result = self.write("analyze", {k: item[k] for k in ("type", "group", "mode", "goal", "facts")}).json
                self.assertEqual([c["id"] for c in result["conclusions"]], item["expected"])

    def test_csrf_and_cross_origin(self):
        self.assertEqual(self.client.post("/api/profile", json={}).status_code, 403)
        response = self.client.put("/api/profile", json={}, headers=dict(self.headers, Origin="https://example.com"))
        self.assertEqual(response.status_code, 403)

    def test_real_forward_result_and_snapshot(self):
        response = self.write("sessions", self.draft(facts={"A": True, "B": True, "C": True, "E": True}))
        self.assertEqual(response.status_code, 201, response.json)
        record = response.json
        self.assertIn("F", record["analysis"]["derived"])
        self.assertEqual([s["ruleId"] for s in record["analysis"]["trace"]], ["R1", "R2"])
        self.write("rules/R2", {"active": False}, method="patch")
        next_result = self.write("analyze", {"facts": record["facts"]}).json
        self.assertNotIn("F", next_result["derived"])
        stored = self.client.get("/api/bootstrap").json["sessions"][0]
        self.assertIn("F", stored["analysis"]["derived"])
        self.assertEqual(stored["analysis"]["rulesSnapshot"][1]["id"], "R2")

    def test_backward_collects_missing_and_proves(self):
        data = self.draft(mode="backward", goal="F", facts={"A": True, "B": True, "C": True})
        result = self.write("analyze", data).json
        self.assertEqual(result["status"], "unknown")
        self.assertEqual([q["id"] for q in result["questions"]], ["E"])
        data["facts"]["E"] = True
        result = self.write("analyze", data).json
        self.assertEqual(result["status"], "proven")
        self.assertEqual(result["proof"]["ruleId"], "R2")

    def test_backward_false_does_not_prove_negation(self):
        result = self.write("analyze", self.draft(mode="backward", goal="F", facts={"E": False})).json
        self.assertEqual(result["status"], "not_proven")
        self.assertNotIn("¬F", result["derived"])

    def test_no_hardcoded_diagnosis(self):
        result = self.write("analyze", self.draft(facts={"J": True, "K": True}, group="network")).json
        self.assertIn("M", result["derived"])
        self.assertNotIn("D", result["derived"])
        self.assertNotIn("F", result["derived"])
        empty = self.write("analyze", {"facts": {}})
        self.assertEqual(empty.status_code, 400)
        self.assertIn("ít nhất một câu", empty.json["error"])

    def test_device_crud_and_archive(self):
        device = self.write("devices", {"name": "Laptop cá nhân", "type": "laptop", "os": "Windows 11"}).json
        self.assertIn("id", device)
        edited = self.write("devices/" + device["id"], dict(device, name="Laptop làm việc"), method="put")
        self.assertEqual(edited.json["name"], "Laptop làm việc")
        saved = self.write("sessions", self.draft(deviceId=device["id"], name=edited.json["name"], facts={"A": True})).json
        self.assertEqual(self.write("sessions/" + saved["id"], {"archived": True}, method="patch").status_code, 200)
        self.assertTrue(self.client.get("/api/bootstrap").json["sessions"][0]["archived"])
        self.write("sessions/" + saved["id"], {"archived": False}, method="patch")
        self.assertEqual(self.write("devices/" + device["id"], method="delete").status_code, 200)
        self.assertEqual(len(self.client.get("/api/bootstrap").json["sessions"]), 1)

    def test_rules_crud_signed_literals_and_unknown(self):
        new = dict(name="Kiểm tra âm lượng khi đã loại trừ tắt tiếng", conditions=["AU1", "¬AU2"], conclusion="Q_AU1", group="audio")
        created = self.write("rules", new)
        self.assertEqual(created.status_code, 201, created.json)
        rule_id = created.json["id"]
        self.assertEqual(self.write("rules", new).status_code, 400)
        result = self.write("analyze", {"group": "audio", "facts": {"AU1": True, "AU2": False}}).json
        self.assertIn("Q_AU1", result["derived"])
        result = self.write("analyze", {"group": "audio", "facts": {"AU1": True, "AU2": None}}).json
        self.assertNotIn("Q_AU1", result["derived"])
        self.assertEqual(self.write("rules/" + rule_id, method="delete").status_code, 200)
        self.assertNotIn(rule_id, [r["id"] for r in self.client.get("/api/bootstrap").json["rules"]])

    def test_persistence_after_app_restart(self):
        self.write("profile", {"name": "Lan", "role": "Sinh viên"}, method="put")
        self.write("draft", self.draft(step=3, facts={"A": False}), method="put")
        self.write("rules/R1", method="delete")
        cookie = self.client.get_cookie("suyluan_session")
        other = create_app(self.config).test_client()
        other.set_cookie("suyluan_session", cookie.value)
        state = other.get("/api/bootstrap").json
        self.assertEqual(state["profile"]["name"], "Lan")
        self.assertIs(state["draft"]["facts"]["A"], False)
        self.assertNotIn("R1", [r["id"] for r in state["rules"]])

    def test_workspaces_are_isolated(self):
        device = self.write("devices", {"name": "Riêng tư", "type": "laptop", "os": "Linux"}).json
        second = self.app.test_client()
        state = second.get("/api/bootstrap").json
        self.assertEqual(state["devices"], [])
        response = second.delete("/api/devices/" + device["id"], headers={"X-CSRF-Token": state["csrfToken"]})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(len(self.client.get("/api/bootstrap").json["devices"]), 1)

    def test_strict_input_validation(self):
        bad = [{"facts": {"A": 1}}, {"facts": {"A": "true"}}, {"facts": {"D": True}},
               {"facts": {"UNKNOWN": True}}, {"mode": "other"}, {"mode": "backward", "goal": []}]
        for data in bad:
            with self.subTest(data=data):
                self.assertEqual(self.write("analyze", data).status_code, 400)
        for changes in ({"group": []}, {"goal": []}, {"step": True}, {"step": 8}):
            self.assertEqual(self.write("draft", self.draft(**changes), method="put").status_code, 400)
        self.assertEqual(self.write("analyze", {"type": "desktop", "facts": {"BA1": True}}).status_code, 400)
        bad_rule = dict(name="Không hợp lệ", conditions=["¬¬A"], conclusion="D", group="display")
        self.assertEqual(self.write("rules", bad_rule).status_code, 400)

    def test_import_is_atomic_and_never_trusts_analysis(self):
        exported = self.client.get("/api/export").json
        exported["devices"] = [{"id": "safe-device", "name": "Nhập thử", "os": "Linux", "type": "laptop"}]
        exported["sessions"] = [{"id": "old-session", "date": "2026-12-08T00:00:00Z", "group": "display", "type": "laptop", "facts": {"BAD": True}}]
        self.assertEqual(self.write("import", exported).status_code, 400)
        self.assertEqual(self.client.get("/api/bootstrap").json["devices"], [])
        exported["sessions"][0].update(facts={"A": True}, analysis={"derived": ["F"]})
        response = self.write("import", exported)
        self.assertEqual(response.status_code, 200, response.json)
        self.assertIsNone(response.json["sessions"][0]["analysis"])
        self.assertEqual(len(response.json["devices"]), 1)
        self.assertEqual(len(self.write("import", exported).json["sessions"]), 1)
        self.assertEqual(self.write("import", {"draft": []}).status_code, 400)
        cleared = self.write("import", {"rules": [], "replaceRules": True})
        self.assertEqual(cleared.json["rules"], [])

    def test_disabled_rules_and_cycle_do_not_hang_api(self):
        for conditions, conclusion in ((["F"], "D"), (["D"], "F")):
            self.assertEqual(self.write("rules", dict(name="Luật vòng lặp", conditions=conditions, conclusion=conclusion, group="display")).status_code, 201)
        result = self.write("analyze", self.draft(mode="backward", goal="F", facts={"A": True})).json
        self.assertEqual(result["status"], "unknown")


    def test_desktop_goals_follow_device(self):
        # Q_PW3 (pin) và Q_KB3 (touchpad) chỉ có nghĩa trên laptop.
        for group, goal in (("power", "Q_PW3"), ("keyboard", "Q_KB3"), ("display", "D")):
            response = self.write("analyze", self.draft(type="desktop", group=group, mode="backward", goal=goal, facts={"A": True} if group != "keyboard" else {"KB1": True}))
            self.assertEqual(response.status_code, 400, goal)
        laptop = self.write("analyze", self.draft(type="laptop", group="power", mode="backward", goal="Q_PW3", facts={"I": True, "PW6": True})).json
        self.assertEqual(laptop["status"], "proven")

    def test_facts_and_goal_must_belong_to_selected_group(self):
        wrong_group = self.write("analyze", self.draft(group="display", facts={"J": True, "K": True}))
        self.assertEqual(wrong_group.status_code, 400)
        self.assertIn("J, K", wrong_group.json["error"])
        wrong_goal = self.write("analyze", self.draft(group="display", mode="backward", goal="Q_PR1", facts={"PR1": True}))
        self.assertEqual(wrong_goal.status_code, 400)
        off_tree = self.write("analyze", self.draft(group="power", mode="backward", goal="Q_PW3", facts={"PW1": True}))
        self.assertEqual(off_tree.status_code, 400)

    def test_contradictory_answers_are_warned_not_blocked(self):
        result = self.write("analyze", self.draft(group="power", facts={"A": True, "PW4": True, "PW1": True, "PW2": True})).json
        self.assertEqual(result["warnings"][0]["facts"], ["A", "PW4"])
        self.assertIn("Q_PW1", result["derived"])
        self.assertEqual(self.write("analyze", self.draft(facts={"A": True, "B": True})).json["warnings"], [])

    def test_load_samples_analyzes_once(self):
        sample = json.loads((Path(__file__).resolve().parent.parent / "samples" / "ho-so-mau.json").read_text(encoding="utf-8"))
        self.write("import", {"sessions": sample["sessions"][:1]})  # một hồ sơ đã nhập nhưng chưa phân tích
        first = self.write("samples", {}).json
        self.assertEqual(first["samplesAdded"], 5)
        self.assertEqual(len(first["devices"]), 3)
        by_id = {s["id"]: s for s in first["sessions"]}
        for item in sample["sessions"]:
            self.assertEqual([c["id"] for c in by_id[item["id"]]["analysis"]["conclusions"]], item["expected"], item["id"])
        again = self.write("samples", {}).json
        self.assertEqual((again["samplesAdded"], len(again["sessions"])), (0, 5))

    def test_reset_rules_restores_catalog(self):
        self.write("rules/R1", method="delete")
        self.write("rules/R2", {"active": False}, method="patch")
        reset = self.write("rules/reset", {})
        self.assertEqual(reset.status_code, 200)
        rules = self.client.get("/api/bootstrap").json["rules"]
        self.assertEqual(len(rules), 68)
        self.assertEqual(rules[0]["id"], "R1")
        self.assertTrue(all(r["active"] for r in rules))
        self.assertEqual(self.client.post("/api/rules/reset", json={}).status_code, 403)


if __name__ == "__main__":
    unittest.main()
