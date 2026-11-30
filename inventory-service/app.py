import json
import os
import sqlite3
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
from flask import Flask, jsonify, request


def now_iso():
    return datetime.now(timezone.utc).isoformat()


class MqttPublisher:
    def __init__(self):
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.connect_async(os.getenv("MQTT_HOST", "test.mosquitto.org"), int(os.getenv("MQTT_PORT", "1883")), 60)
        self.client.loop_start()

    def publish(self, topic, payload):
        self.client.publish(topic, json.dumps(payload), qos=1, retain=True)


def create_app(database_path=None, publisher=None):
    app = Flask(__name__)
    app.config["DATABASE_PATH"] = database_path or os.getenv("DATABASE_PATH", "inventory.db")
    app.config["PUBLISHER"] = publisher or MqttPublisher()

    def connection():
        db = sqlite3.connect(app.config["DATABASE_PATH"])
        db.row_factory = sqlite3.Row
        return db

    with connection() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS items (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, total INTEGER NOT NULL CHECK(total >= 0),
            available INTEGER NOT NULL CHECK(available >= 0 AND available <= total),
            condition TEXT NOT NULL, location TEXT NOT NULL, updated_at TEXT NOT NULL)""")
        if not db.execute("SELECT 1 FROM items LIMIT 1").fetchone():
            db.executemany("INSERT INTO items VALUES (?, ?, ?, ?, ?, ?, ?)", [
                ("ALAT-001", "Osiloskop Digital", 2, 2, "baik", "Lab Elektronika", now_iso()),
                ("ALAT-002", "Multimeter", 5, 5, "baik", "Lab Elektronika", now_iso()),
                ("ALAT-003", "Sensor Suhu", 1, 1, "rusak", "Lab IoT", now_iso()),
            ])

    def item_payload(row):
        data = dict(row)
        data["status"] = "tersedia" if data["available"] > 0 else "habis"
        return data

    def publish_status(row, event, loan_id):
        payload = item_payload(row) | {"event": event, "loan_id": loan_id}
        app.config["PUBLISHER"].publish(f"lab/inventory/items/{row['id']}/status", payload)

    @app.after_request
    def cors(response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        return response

    @app.get("/health")
    def health():
        return {"service": "inventory", "status": "ok"}

    @app.get("/items")
    def list_items():
        with connection() as db:
            rows = db.execute("SELECT * FROM items ORDER BY id").fetchall()
        return jsonify([item_payload(row) for row in rows])

    @app.get("/items/<item_id>")
    def get_item(item_id):
        with connection() as db:
            row = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        return jsonify(item_payload(row)) if row else ({"error": "alat tidak ditemukan"}, 404)

    @app.post("/items/<item_id>/checkout")
    def checkout(item_id):
        body = request.get_json(silent=True) or {}
        loan_id = body.get("loan_id")
        if not loan_id:
            return {"error": "loan_id wajib diisi"}, 400
        with connection() as db:
            row = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
            if not row:
                return {"error": "alat tidak ditemukan"}, 404
            if row["condition"] != "baik":
                return {"error": "alat tidak dapat dipinjam karena kondisinya bukan baik"}, 409
            # Predikat available menjamin stok tidak pernah menjadi negatif saat request bersamaan.
            changed = db.execute("UPDATE items SET available = available - 1, updated_at = ? WHERE id = ? AND available > 0", (now_iso(), item_id)).rowcount
            if not changed:
                return {"error": "stok alat habis"}, 409
            row = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        publish_status(row, "checked_out", loan_id)
        return jsonify(item_payload(row))

    @app.post("/items/<item_id>/checkin")
    def checkin(item_id):
        body = request.get_json(silent=True) or {}
        loan_id = body.get("loan_id")
        if not loan_id:
            return {"error": "loan_id wajib diisi"}, 400
        condition = body.get("condition")
        if condition and condition not in {"baik", "rusak", "perbaikan"}:
            return {"error": "condition tidak valid"}, 400
        with connection() as db:
            row = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
            if not row:
                return {"error": "alat tidak ditemukan"}, 404
            db.execute("UPDATE items SET available = MIN(total, available + 1), condition = COALESCE(?, condition), updated_at = ? WHERE id = ?", (condition, now_iso(), item_id))
            row = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        publish_status(row, "checked_in", loan_id)
        return jsonify(item_payload(row))

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=8001)
