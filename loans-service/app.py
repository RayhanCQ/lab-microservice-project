import json
import math
import os
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone

import paho.mqtt.client as mqtt
import requests
from flask import Flask, jsonify, request


def utc_now():
    return datetime.now(timezone.utc)


def parse_time(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)


class MqttClient:
    def __init__(self):
        self.host = os.getenv("MQTT_HOST", "test.mosquitto.org")
        self.port = int(os.getenv("MQTT_PORT", "1883"))
        self.publisher = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.publisher.connect_async(self.host, self.port, 60)
        self.publisher.loop_start()

    def publish(self, topic, payload):
        self.publisher.publish(topic, json.dumps(payload), qos=1)

    def subscribe(self, callback):
        consumer = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

        def on_connect(client, userdata, flags, reason_code, properties):
            client.subscribe("lab/iot/scans", qos=1)

        def on_message(client, userdata, message):
            try:
                callback(json.loads(message.payload.decode("utf-8")))
            except (ValueError, UnicodeDecodeError):
                pass

        consumer.on_connect = on_connect
        consumer.on_message = on_message
        consumer.connect_async(self.host, self.port, 60)
        consumer.loop_start()


def create_app(database_path=None, publisher=None, http_client=None):
    app = Flask(__name__)
    app.config["DATABASE_PATH"] = database_path or os.getenv("DATABASE_PATH", "loans.db")
    app.config["INVENTORY_URL"] = os.getenv("INVENTORY_URL", "http://localhost:8001").rstrip("/")
    app.config["FINE_PER_DAY"] = int(os.getenv("FINE_PER_DAY", "5000"))
    app.config["DEFAULT_LOAN_HOURS"] = int(os.getenv("DEFAULT_LOAN_HOURS", "24"))
    app.config["PUBLISHER"] = publisher or MqttClient()
    app.config["HTTP"] = http_client or requests

    def connection():
        db = sqlite3.connect(app.config["DATABASE_PATH"])
        db.row_factory = sqlite3.Row
        return db

    with connection() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS loans (
            id TEXT PRIMARY KEY, student_id TEXT NOT NULL, item_id TEXT NOT NULL,
            due_at TEXT NOT NULL, borrowed_at TEXT NOT NULL, returned_at TEXT,
            status TEXT NOT NULL, fine INTEGER NOT NULL DEFAULT 0)""")

    def calculate_fine(due_at):
        seconds_late = (utc_now() - parse_time(due_at)).total_seconds()
        days_late = max(0, math.ceil(seconds_late / 86400))
        return days_late, days_late * app.config["FINE_PER_DAY"]

    def loan_payload(row):
        result = dict(row)
        if result["status"] == "active":
            days, fine = calculate_fine(result["due_at"])
            result["late_days"] = days
            result["current_fine"] = fine
        else:
            result["late_days"] = result["fine"] // app.config["FINE_PER_DAY"] if app.config["FINE_PER_DAY"] else 0
            result["current_fine"] = result["fine"]
        return result

    def inventory_call(method, path, payload):
        try:
            response = app.config["HTTP"].request(method, app.config["INVENTORY_URL"] + path, json=payload, timeout=5)
        except requests.RequestException:
            return None, ({"error": "service inventaris tidak dapat dihubungi"}, 503)
        if not response.ok:
            try:
                detail = response.json()
            except ValueError:
                detail = {"error": "service inventaris menolak permintaan"}
            return None, (detail, response.status_code)
        return response.json(), None

    def emit(event, loan):
        app.config["PUBLISHER"].publish("lab/loans/events", {"event": event, "loan": loan})

    def create_loan(payload):
        student_id, item_id, due_at = payload.get("student_id"), payload.get("item_id"), payload.get("due_at")
        if not all([student_id, item_id, due_at]):
            return None, ({"error": "student_id, item_id, dan due_at wajib diisi"}, 400)
        try:
            due_at = parse_time(due_at)
        except (TypeError, ValueError):
            return None, ({"error": "due_at harus format ISO-8601"}, 400)
        if due_at <= utc_now():
            return None, ({"error": "due_at harus di masa depan"}, 400)
        loan_id = "LOAN-" + uuid.uuid4().hex[:10].upper()
        _, error = inventory_call("POST", f"/items/{item_id}/checkout", {"loan_id": loan_id})
        if error:
            return None, error
        try:
            with connection() as db:
                db.execute("INSERT INTO loans VALUES (?, ?, ?, ?, ?, NULL, 'active', 0)", (loan_id, student_id, item_id, due_at.isoformat(), utc_now().isoformat()))
                row = db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        except sqlite3.Error:
            # Kompensasi mencegah stok hilang bila penyimpanan transaksi lokal gagal.
            inventory_call("POST", f"/items/{item_id}/checkin", {"loan_id": loan_id})
            return None, ({"error": "transaksi pinjam gagal disimpan"}, 500)
        loan = loan_payload(row)
        emit("loan_created", loan)
        return loan, None

    def return_loan(loan_id, condition=None):
        with connection() as db:
            row = db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        if not row:
            return None, ({"error": "peminjaman tidak ditemukan"}, 404)
        if row["status"] != "active":
            return None, ({"error": "alat sudah dikembalikan"}, 409)
        days_late, fine = calculate_fine(row["due_at"])
        _, error = inventory_call("POST", f"/items/{row['item_id']}/checkin", {"loan_id": loan_id, "condition": condition})
        if error:
            return None, error
        with connection() as db:
            db.execute("UPDATE loans SET status = 'returned', returned_at = ?, fine = ? WHERE id = ?", (utc_now().isoformat(), fine, loan_id))
            row = db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        loan = loan_payload(row)
        emit("loan_returned", loan | {"late_days": days_late})
        return loan, None

    @app.after_request
    def cors(response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        return response

    @app.get("/health")
    def health():
        return {"service": "loans", "status": "ok"}

    @app.post("/loans")
    def make_loan():
        loan, error = create_loan(request.get_json(silent=True) or {})
        return (jsonify(loan), 201) if loan else error

    @app.get("/loans/<loan_id>")
    def get_loan(loan_id):
        with connection() as db:
            row = db.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
        return jsonify(loan_payload(row)) if row else ({"error": "peminjaman tidak ditemukan"}, 404)

    @app.post("/loans/<loan_id>/return")
    def return_endpoint(loan_id):
        loan, error = return_loan(loan_id, (request.get_json(silent=True) or {}).get("condition"))
        return jsonify(loan) if loan else error

    @app.post("/iot/scan")
    def scan_endpoint():
        data = request.get_json(silent=True) or {}
        action = data.get("action")
        if action == "checkout":
            data["due_at"] = (utc_now() + timedelta(hours=app.config["DEFAULT_LOAN_HOURS"])).isoformat()
            loan, error = create_loan(data)
            result = {"scan_id": data.get("scan_id"), "action": action, "ok": not bool(error), "loan_id": loan["id"] if loan else None, "error": error[0]["error"] if error else None}
        elif action == "return":
            loan, error = return_loan(data.get("loan_id", ""), data.get("condition"))
            result = {"scan_id": data.get("scan_id"), "action": action, "ok": not bool(error), "loan_id": loan["id"] if loan else data.get("loan_id"), "error": error[0]["error"] if error else None}
        else:
            return {"error": "action harus checkout atau return"}, 400
        device_id = data.get("device_id")
        if device_id:
            app.config["PUBLISHER"].publish(f"lab/iot/scans/result/{device_id}", result)
        return jsonify(result), (200 if result["ok"] else 409)

    app.extensions["handle_scan"] = lambda payload: handle_scan(payload)

    def handle_scan(payload):
        with app.test_request_context("/iot/scan", method="POST", json=payload):
            response = scan_endpoint()
            return response[0] if isinstance(response, tuple) else response

    return app


def start_mqtt_consumer(app):
    def receive(payload):
        with app.app_context():
            app.extensions["handle_scan"](payload)
    app.config["PUBLISHER"].subscribe(receive)


if __name__ == "__main__":
    application = create_app()
    start_mqtt_consumer(application)
    application.run(host="0.0.0.0", port=8002)
