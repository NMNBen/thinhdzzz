"""SuyLuận Flask API and SQLite persistence."""
import hmac
import json
import os
import re
import secrets
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from flask import Flask, g, jsonify, request, send_from_directory, session
from werkzeug.exceptions import HTTPException

from .database import (close_db, db, document, documents, encode, ensure_workspace,
                       initialize, now, put_document)
from .inference import backward, forward, literal

ROOT = Path(__file__).resolve().parent.parent
BOTH = ("laptop", "desktop")


class ValidationError(ValueError):
    pass


def text(value, label, maximum=120, required=False):
    if not isinstance(value, str) or len(value) > maximum:
        raise ValidationError(f"{label} phải là chuỗi, tối đa {maximum} ký tự.")
    value = value.strip()
    if required and not value:
        raise ValidationError(f"Vui lòng nhập {label.lower()}.")
    return value


def create_app(test_config=None):
    app = Flask(__name__, static_folder=None, instance_path=str(ROOT / "instance"))
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    app.config.from_mapping(DATABASE=str(Path(app.instance_path) / "suyluan.sqlite3"),
                            MAX_CONTENT_LENGTH=8 * 1024 * 1024,
                            SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                            SESSION_COOKIE_NAME="suyluan_session",
                            SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE") == "1")
    if test_config:
        app.config.update(test_config)
    if not app.config.get("SECRET_KEY"):
        key_file = Path(app.instance_path) / "secret.key"
        if not key_file.exists():
            try:
                with key_file.open("x", encoding="ascii") as stream:
                    stream.write(secrets.token_hex(32))
            except FileExistsError:
                pass
        app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or key_file.read_text(encoding="ascii").strip()
    with (ROOT / "knowledge" / "catalog.json").open(encoding="utf-8") as stream:
        catalog = json.load(stream)
    atoms = {p["id"]: p for p in catalog["propositions"] + catalog["conclusions"]}
    observed = {p["id"]: p for p in catalog["propositions"]}
    outputs = {p["id"]: p for p in catalog["conclusions"]}
    groups = {p["id"]: p for p in catalog["groups"]}
    exclusions = catalog.get("exclusions", [])
    app.teardown_appcontext(close_db)

    def fits(atom, device_type):
        return device_type in atom.get("devices", BOTH)

    def leaves(goal, rules):
        """Dữ kiện quan sát trên cây luật đang bật của mục tiêu (giống danh sách câu hỏi của giao diện)."""
        found, seen, stack = set(), set(), [goal]
        while stack:
            item = stack.pop().removeprefix("¬")
            if item in seen:
                continue
            seen.add(item)
            if item in observed:
                found.add(item)
            stack.extend(c for r in rules if r.get("active", True) and r["conclusion"] == item for c in r["conditions"])
        return found
    with app.app_context():
        initialize(catalog)

    def payload():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValidationError("Nội dung yêu cầu phải là đối tượng JSON.")
        return data

    def key(value):
        if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", value):
            raise ValidationError("Mã định danh không hợp lệ.")
        return value

    def fresh():
        return {"step": 1, "type": "laptop", "name": "", "os": "Windows 11", "group": "display",
                "facts": {}, "notes": "", "deviceId": "", "mode": "forward", "goal": "D"}

    def facts_value(value, device_type=None):
        if not isinstance(value, dict) or len(value) > len(observed):
            raise ValidationError("Danh sách dữ kiện không hợp lệ.")
        for atom, answer in value.items():
            if atom not in observed:
                raise ValidationError(f"Dữ kiện không được hỗ trợ: {atom}.")
            if answer is not None and type(answer) is not bool:
                raise ValidationError("Câu trả lời chỉ nhận true, false hoặc null.")
            devices = observed[atom].get("devices", ["laptop", "desktop"])
            if device_type and device_type not in devices:
                raise ValidationError(f"Dữ kiện {atom} không phù hợp loại thiết bị.")
        return dict(value)

    def draft_value(data):
        result = fresh()
        result.update({k: v for k, v in data.items() if k in result})
        if type(result["step"]) is not int or result["step"] not in (1, 2, 3, 4):
            raise ValidationError("Bước kiểm tra không hợp lệ.")
        if result["type"] not in ("laptop", "desktop") or not isinstance(result["group"], str) or result["group"] not in groups:
            raise ValidationError("Loại thiết bị hoặc nhóm kiểm tra không hợp lệ.")
        if result["type"] not in groups[result["group"]].get("devices", ["laptop", "desktop"]):
            raise ValidationError("Nhóm kiểm tra không phù hợp loại thiết bị.")
        for field, maximum in (("name", 80), ("os", 80), ("notes", 1200), ("deviceId", 100)):
            result[field] = text(result[field], field, maximum)
        result["facts"] = facts_value(result["facts"], result["type"])
        if result["mode"] not in ("forward", "backward"):
            raise ValidationError("Phương pháp suy diễn không hợp lệ.")
        if not isinstance(result["goal"], str) or result["goal"] not in outputs:
            raise ValidationError("Mục tiêu suy diễn không hợp lệ.")
        return result

    def device_value(data):
        result = {"id": key(data.get("id") or str(uuid4())),
                  "name": text(data.get("name", ""), "Tên thiết bị", 80, True),
                  "type": data.get("type"), "os": text(data.get("os", ""), "Hệ điều hành", 80, True)}
        if result["type"] not in ("laptop", "desktop"):
            raise ValidationError("Loại thiết bị không hợp lệ.")
        return result

    def rule_value(data, rule_id=None):
        conditions = data.get("conditions")
        if not isinstance(conditions, list) or not 1 <= len(conditions) <= 12:
            raise ValidationError("Mỗi luật cần từ 1 đến 12 điều kiện.")
        if any(not isinstance(c, str) for c in conditions):
            raise ValidationError("Điều kiện phải là mã mệnh đề.")
        try:
            conditions = [literal(c) for c in conditions]
        except ValueError as error:
            raise ValidationError(str(error)) from None
        for item in conditions:
            if item.removeprefix("¬") not in atoms:
                raise ValidationError(f"Mệnh đề không tồn tại: {item}.")
            if (item[1:] if item.startswith("¬") else "¬" + item) in conditions:
                raise ValidationError("Một luật không được đồng thời yêu cầu P và ¬P.")
        if len(set(conditions)) != len(conditions):
            raise ValidationError("Luật có điều kiện trùng lặp.")
        conclusion = data.get("conclusion")
        if not isinstance(conclusion, str) or conclusion not in outputs or conclusion in conditions:
            raise ValidationError("Kết luận không hợp lệ hoặc trùng điều kiện.")
        group_id = data.get("group")
        if not isinstance(group_id, str) or group_id not in groups or type(data.get("active", True)) is not bool:
            raise ValidationError("Nhóm hoặc trạng thái luật không hợp lệ.")
        return {"id": key(rule_id or data.get("id") or "R1"), "name": text(data.get("name", ""), "Tên luật", 120, True),
                "conditions": conditions, "conclusion": conclusion, "group": group_id,
                "active": data.get("active", True)}

    def check_rule_duplicate(rule):
        for other in documents("rules", g.workspace):
            if other["id"] != rule["id"] and set(other["conditions"]) == set(rule["conditions"]) and other["conclusion"] == rule["conclusion"]:
                raise ValidationError(f"Nội dung luật đã tồn tại ở {other['id']}.")

    def analyze(data):
        if not isinstance(data.get("group", "display"), str) or data.get("group", "display") not in groups:
            raise ValidationError("Nhóm kiểm tra không hợp lệ.")
        device_type = data.get("type", "laptop")
        if device_type not in ("laptop", "desktop"):
            raise ValidationError("Loại thiết bị không hợp lệ.")
        facts = facts_value(data.get("facts", {}), device_type)
        mode = data.get("mode", "forward")
        if mode not in ("forward", "backward"):
            raise ValidationError("Phương pháp suy diễn không hợp lệ.")
        selected_group = data.get("group", "display")
        workspace_rules = documents("rules", g.workspace)
        rules = [r for r in workspace_rules
                 if device_type in groups[r["group"]].get("devices", BOTH)
                 and fits(outputs.get(r["conclusion"].removeprefix("¬"), {}), device_type)]
        goal = data.get("goal", "D")
        if mode == "backward":
            if not isinstance(goal, str) or goal not in outputs:
                raise ValidationError("Chọn một mệnh đề kết luận làm mục tiêu.")
            if outputs[goal].get("group") != selected_group or not fits(outputs[goal], device_type):
                raise ValidationError("Mục tiêu không thuộc nhóm hoặc loại thiết bị đang kiểm tra.")
        # Chỉ nhận dữ kiện mà giao diện thực sự hỏi: câu hỏi của nhóm, hoặc lá trên cây luật của mục tiêu.
        allowed = set(groups[selected_group]["questions"]) if mode == "forward" else leaves(goal, workspace_rules)
        outside = sorted(item for item in facts if item not in allowed)
        if outside:
            raise ValidationError(f"Dữ kiện không thuộc lần kiểm tra này: {', '.join(outside)}.")
        if not any(type(value) is bool for value in facts.values()):
            raise ValidationError("Hãy trả lời ít nhất một câu hỏi (Có hoặc Không) trước khi phân tích.")
        result = backward(facts, rules, goal) if mode == "backward" else forward(facts, rules)
        if mode == "forward":
            result["proofs"] = {item: backward(facts, rules, item)["proof"] for item in result["derived"] if item in outputs}
            missing = set()
            for item, output in outputs.items():
                if output.get("group") == selected_group and fits(output, device_type) and item not in result["derived"]:
                    check = backward(facts, rules, item)
                    if check["status"] == "unknown":
                        missing.update(check["missing"])
            result["missing"] = sorted(missing)
        result["conclusions"] = [dict(outputs[item]) for item in result["derived"] if item in outputs]
        result["questions"] = [dict(observed[item.removeprefix("¬")], expected=not item.startswith("¬"))
                               for item in result.get("missing", []) if item.removeprefix("¬") in observed]
        result["warnings"] = [{"facts": [x, y], "message": message} for x, y, message in exclusions
                              if facts.get(x) is True and facts.get(y) is True]
        # Snapshots make historical explanations stable after a rule is edited.
        result["atomLabels"] = {item: p["title"] for item, p in atoms.items()}
        result["rulesSnapshot"] = [r for r in rules if any(step["ruleId"] == r["id"] for step in result["trace"])]
        result["createdAt"] = now()
        return result

    def snapshot():
        workspace = db().execute("SELECT * FROM workspaces WHERE id=?", (g.workspace,)).fetchone()
        atom_rows = [(row["kind"], json.loads(row["body"])) for row in db().execute("SELECT kind,body FROM atoms ORDER BY rowid")]
        return {"profile": json.loads(workspace["profile"]), "draft": json.loads(workspace["draft"]) if workspace["draft"] else fresh(),
                "devices": documents("devices", g.workspace), "sessions": documents("diagnoses", g.workspace),
                "rules": documents("rules", g.workspace), "propositions": [a for kind, a in atom_rows if kind == "propositions"],
                "conclusions": [a for kind, a in atom_rows if kind == "conclusions"],
                "groups": catalog["groups"], "articles": catalog["articles"], "faqs": catalog["faqs"],
                "csrfToken": session["csrf"], "storage": "sqlite", "imported": bool(workspace["imported"])}

    @app.before_request
    def prepare():
        if request.path == "/api/health":
            return
        if not request.path.startswith("/api/"):
            return
        if "workspace" not in session:
            session["workspace"] = str(uuid4())
            session["csrf"] = secrets.token_urlsafe(32)
            session.permanent = True
        g.workspace = session["workspace"]
        ensure_workspace(g.workspace, catalog["rules"])
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            origin = request.headers.get("Origin")
            if origin and urlsplit(origin).netloc != request.host:
                return jsonify(error="Nguồn yêu cầu không hợp lệ."), 403
            if not hmac.compare_digest(request.headers.get("X-CSRF-Token", ""), session.get("csrf", "")):
                return jsonify(error="Phiên làm việc đã thay đổi. Tải lại trang rồi thử lại."), 403

    @app.after_request
    def headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        else:
            response.headers["Cache-Control"] = "no-cache"
        return response

    @app.errorhandler(ValidationError)
    def invalid(error):
        return jsonify(error=str(error)), 400

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error={404: "Không tìm thấy dữ liệu.", 413: "Dữ liệu tải lên quá lớn."}.get(error.code, error.description)), error.code

    @app.get("/api/health")
    def health():
        return jsonify(status="ok", engine="python", database="sqlite", version="1.0.0")

    @app.get("/api/bootstrap")
    def bootstrap():
        return jsonify(snapshot())

    @app.put("/api/profile")
    def profile_update():
        data = payload()
        value = {"name": text(data.get("name", ""), "Tên hiển thị", 60),
                 "role": text(data.get("role", ""), "Công việc", 80)}
        with db():
            db().execute("UPDATE workspaces SET profile=? WHERE id=?", (encode(value), g.workspace))
        return jsonify(value)

    @app.put("/api/draft")
    def draft_update():
        value = draft_value(payload())
        with db():
            db().execute("UPDATE workspaces SET draft=? WHERE id=?", (encode(value), g.workspace))
        return jsonify(value)

    @app.post("/api/analyze")
    def analyze_now():
        return jsonify(analyze(payload()))

    @app.post("/api/devices")
    def device_create():
        value = device_value(payload())
        with db():
            if document("devices", g.workspace, value["id"]):
                return jsonify(error="Thiết bị đã tồn tại."), 409
            put_document("devices", g.workspace, value)
        return jsonify(value), 201

    @app.route("/api/devices/<device_id>", methods=["PUT", "DELETE"])
    def device_change(device_id):
        key(device_id)
        with db():
            if not document("devices", g.workspace, device_id):
                return jsonify(error="Không tìm thấy thiết bị."), 404
            if request.method == "DELETE":
                db().execute("DELETE FROM devices WHERE workspace_id=? AND id=?", (g.workspace, device_id))
                return jsonify(success=True)
            value = device_value(dict(payload(), id=device_id))
            put_document("devices", g.workspace, value)
        return jsonify(value)

    @app.post("/api/sessions")
    def session_create():
        data = payload()
        value = draft_value(data)
        if value["deviceId"] and not document("devices", g.workspace, value["deviceId"]):
            raise ValidationError("Thiết bị đã bị xóa. Hãy chọn lại thiết bị.")
        session_id = key(data.get("id") or str(uuid4()))
        if document("diagnoses", g.workspace, session_id):
            return jsonify(error="Mã hồ sơ đã tồn tại."), 409
        value = {"id": session_id, "date": now(), "deviceName": value["name"] or ("Laptop của tôi" if value["type"] == "laptop" else "Máy tính để bàn"),
                 "deviceId": value["deviceId"], "type": value["type"], "os": value["os"], "group": value["group"],
                 "facts": value["facts"], "notes": value["notes"], "mode": value["mode"], "goal": value["goal"],
                 "status": "analyzed", "archived": False, "analysis": analyze(value)}
        with db():
            put_document("diagnoses", g.workspace, value)
            db().execute("UPDATE workspaces SET draft=? WHERE id=?", (encode(fresh()), g.workspace))
        return jsonify(value), 201

    @app.post("/api/samples")
    def samples_load():
        # Nạp samples/ho-so-mau.json và phân tích ngay bằng tập luật hiện tại của không gian.
        with (ROOT / "samples" / "ho-so-mau.json").open(encoding="utf-8") as stream:
            sample = json.load(stream)
        added = 0
        with db():
            for device in sample["devices"]:
                device = device_value(device)
                if not document("devices", g.workspace, device["id"]):
                    put_document("devices", g.workspace, device)
            for item in sample["sessions"]:
                existing = document("diagnoses", g.workspace, item["id"])
                if existing and existing.get("analysis"):
                    continue
                value = draft_value({k: item[k] for k in ("type", "os", "group", "facts", "notes", "mode", "goal", "deviceId")} | {"name": item["deviceName"]})
                put_document("diagnoses", g.workspace, {
                    "id": item["id"], "date": item["date"], "deviceName": item["deviceName"], "deviceId": item["deviceId"],
                    "type": value["type"], "os": value["os"], "group": value["group"], "facts": value["facts"],
                    "notes": value["notes"], "mode": value["mode"], "goal": value["goal"],
                    "status": "analyzed", "archived": False, "analysis": analyze(value)})
                added += 1
        return jsonify(dict(snapshot(), samplesAdded=added))

    @app.patch("/api/sessions/<session_id>")
    def session_archive(session_id):
        data = payload()
        if type(data.get("archived")) is not bool:
            raise ValidationError("Trạng thái lưu trữ không hợp lệ.")
        with db():
            value = document("diagnoses", g.workspace, key(session_id))
            if not value:
                return jsonify(error="Không tìm thấy hồ sơ."), 404
            value["archived"] = data["archived"]
            put_document("diagnoses", g.workspace, value)
        return jsonify(value)

    @app.post("/api/rules")
    def rule_create():
        with db():
            current = documents("rules", g.workspace)
            if len(current) >= 300:
                raise ValidationError("Mỗi không gian hỗ trợ tối đa 300 luật.")
            index = max([int(r["id"][1:]) for r in current if re.fullmatch(r"R\d+", r["id"])] or [0]) + 1
            value = rule_value(payload(), f"R{index}")
            check_rule_duplicate(value)
            put_document("rules", g.workspace, value)
        return jsonify(value), 201

    @app.post("/api/rules/reset")
    def rule_reset():
        # Không gian tạo từ phiên bản cũ giữ tập luật cũ; cho phép người dùng chủ động lấy lại luật mặc định.
        with db():
            db().execute("DELETE FROM rules WHERE workspace_id=?", (g.workspace,))
            for rule in catalog["rules"]:
                put_document("rules", g.workspace, rule)
        return jsonify(rules=documents("rules", g.workspace))

    @app.route("/api/rules/<rule_id>", methods=["PUT", "PATCH", "DELETE"])
    def rule_change(rule_id):
        with db():
            previous = document("rules", g.workspace, key(rule_id))
            if not previous:
                return jsonify(error="Không tìm thấy luật."), 404
            if request.method == "DELETE":
                db().execute("DELETE FROM rules WHERE workspace_id=? AND id=?", (g.workspace, rule_id))
                return jsonify(success=True)
            data = payload()
            value = rule_value(dict(previous, **data), rule_id) if request.method == "PATCH" else rule_value(data, rule_id)
            check_rule_duplicate(value)
            put_document("rules", g.workspace, value)
        return jsonify(value)

    @app.get("/api/export")
    def export():
        data = snapshot()
        return jsonify(version=1, exportedAt=now(), profile=data["profile"], devices=data["devices"],
                       sessions=data["sessions"], rules=data["rules"], draft=data["draft"])

    @app.post("/api/import")
    def import_data():
        data = payload()
        if "replaceRules" in data and type(data["replaceRules"]) is not bool:
            raise ValidationError("Lựa chọn thay tập luật phải là true hoặc false.")
        items = {}
        for field, maximum in (("devices", 200), ("sessions", 1000), ("rules", 300)):
            values = data.get(field, [])
            if not isinstance(values, list) or len(values) > maximum or any(not isinstance(v, dict) for v in values):
                raise ValidationError(f"Danh sách {field} không hợp lệ.")
            items[field] = values
        devices = [device_value(d) for d in items["devices"]]
        rules = [rule_value(r, key(r.get("id", ""))) for r in items["rules"]]
        sessions_to_import = []
        for old in items["sessions"]:
            if "archived" in old and type(old["archived"]) is not bool:
                raise ValidationError("Trạng thái hồ sơ nhập không hợp lệ.")
            if not isinstance(old.get("group"), str) or old.get("group") not in groups or old.get("type") not in ("laptop", "desktop"):
                raise ValidationError("Hồ sơ nhập có nhóm hoặc loại thiết bị không hợp lệ.")
            mode, goal = old.get("mode", "forward"), old.get("goal", "D")
            if mode not in ("forward", "backward") or not isinstance(goal, str) or goal not in outputs:
                raise ValidationError("Phương pháp hoặc mục tiêu trong hồ sơ nhập không hợp lệ.")
            date = text(old.get("date", ""), "Ngày kiểm tra", 60, True)
            try:
                datetime.fromisoformat(date.replace("Z", "+00:00"))
            except ValueError:
                raise ValidationError("Ngày kiểm tra trong dữ liệu nhập không hợp lệ.") from None
            # Never trust imported claims or proof trees: recompute with current rules when requested.
            sessions_to_import.append({"id": key(old.get("id", "")), "date": date,
                "deviceName": text(old.get("deviceName", "Thiết bị đã nhập"), "Tên thiết bị", 80, True),
                "deviceId": text(old.get("deviceId", ""), "Thiết bị", 100), "type": old["type"],
                "os": text(old.get("os", "Chưa rõ"), "Hệ điều hành", 80), "group": old["group"],
                "facts": facts_value(old.get("facts", {}), old["type"]), "notes": text(old.get("notes", ""), "Ghi chú", 1200),
                "mode": mode, "goal": goal,
                "archived": bool(old.get("archived", False)), "status": "imported", "analysis": None})
        profile = data.get("profile", {})
        if not isinstance(profile, dict):
            raise ValidationError("Hồ sơ cá nhân không hợp lệ.")
        profile = {"name": text(profile.get("name", ""), "Tên", 60), "role": text(profile.get("role", ""), "Công việc", 80)}
        if "draft" in data and not isinstance(data["draft"], dict):
            raise ValidationError("Bản kiểm tra đang nhập không hợp lệ.")
        draft = draft_value(data["draft"]) if "draft" in data else None
        for values in (devices, rules, sessions_to_import):
            if len({v["id"] for v in values}) != len(values):
                raise ValidationError("Dữ liệu nhập có mã trùng lặp.")
        with db():
            for device in devices:
                if not document("devices", g.workspace, device["id"]):
                    put_document("devices", g.workspace, device)
            for item in sessions_to_import:
                if not document("diagnoses", g.workspace, item["id"]):
                    put_document("diagnoses", g.workspace, item)
            # Imported rules replace current rules only when explicitly selected by the user.
            if "rules" in data and data.get("replaceRules") is True:
                db().execute("DELETE FROM rules WHERE workspace_id=?", (g.workspace,))
                for rule in rules:
                    put_document("rules", g.workspace, rule)
            db().execute("UPDATE workspaces SET imported=1 WHERE id=?", (g.workspace,))
            if "profile" in data:
                db().execute("UPDATE workspaces SET profile=? WHERE id=?", (encode(profile), g.workspace))
            if draft:
                db().execute("UPDATE workspaces SET draft=? WHERE id=?", (encode(draft), g.workspace))
        return jsonify(snapshot())

    @app.get("/")
    def index():
        return send_from_directory(ROOT / "dist", "index.html")

    @app.get("/<path:name>")
    def assets(name):
        # Serve only the authored frontend, never instance/, source, or the database.
        return send_from_directory(ROOT / "dist", name)

    return app
