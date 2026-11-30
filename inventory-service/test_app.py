import os
import tempfile
import unittest

os.environ["MQTT_HOST"] = "localhost"
from app import create_app


class FakePublisher:
    def __init__(self):
        self.messages = []

    def publish(self, topic, payload):
        self.messages.append((topic, payload))


class InventoryTest(unittest.TestCase):
    def test_checkout_reduces_stock_and_notifies_mqtt(self):
        with tempfile.TemporaryDirectory() as directory:
            publisher = FakePublisher()
            app = create_app(f"{directory}/inventory.db", publisher)
            client = app.test_client()
            response = client.post("/items/ALAT-001/checkout", json={"loan_id": "LOAN-TEST"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json["available"], 1)
            self.assertEqual(publisher.messages[0][0], "lab/inventory/items/ALAT-001/status")


if __name__ == "__main__":
    unittest.main()
