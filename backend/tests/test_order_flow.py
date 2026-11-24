import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.security import get_current_user
from app.models import db_models
from app.models.database import Base, get_db
from app.routers import ai_chat, menu, orders, public_api
from app.services.order_service import advance_order, token_hash


class OrderFlowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.engine = create_engine(
            f"sqlite:///{Path(self.tmp.name) / 'test.db'}",
            connect_args={"check_same_thread": False, "timeout": 10},
        )
        Base.metadata.create_all(self.engine)
        self.sessions = sessionmaker(bind=self.engine)
        with self.sessions() as db:
            db.add_all([
                db_models.RestaurantDB(id=1, name="Uno", business_type="Comida", is_active=True),
                db_models.RestaurantDB(id=2, name="Dos", business_type="Comida", is_active=True),
                db_models.ProductDB(id=1, restaurant_id=1, name="Plato", price=10, available=True),
                db_models.ProductDB(id=2, restaurant_id=2, name="Ajeno", price=20, available=True),
            ])
            db.commit()
        app = FastAPI()
        for router in (orders.router, public_api.router, ai_chat.router, menu.router):
            app.include_router(router)

        def db_override():
            with self.sessions() as db:
                yield db

        self.owner = db_models.UserDB(id=1, username="owner", role="admin", restaurant_id=1)
        app.dependency_overrides[get_db] = db_override
        app.dependency_overrides[get_current_user] = lambda: self.owner
        self.client = TestClient(app)
        self.token = "a" * 64
        self.payload = {
            "restaurant_id": 1, "customer_phone": "300", "delivery_address": "Calle 1",
            "items": [{"product_id": 1, "quantity": 2}], "tracking_token": self.token,
        }
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.engine.dispose)

    def create(self):
        response = self.client.post("/orders", json=self.payload)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_creation_retry_hash_prices_and_isolation(self):
        order = self.create()
        self.assertEqual(order["total"], 20)
        self.assertEqual(self.create()["id"], order["id"])
        with self.sessions() as db:
            stored = db.query(db_models.OrderDB).one()
            self.assertEqual(stored.tracking_token, token_hash(self.token))
            self.assertEqual(stored.items[0].unit_price, 10)
            self.assertNotEqual(stored.tracking_token, self.token)
            db.query(db_models.ProductDB).filter_by(id=1).update({"price": 99, "name": "Editado"})
            db.commit()
        lookup = self.client.post(f"/public/orders/{self.token}/lookup").json()
        self.assertEqual(lookup["items"][0]["unit_price"], 10)
        self.assertEqual(lookup["items"][0]["product_name"], "Plato")
        self.assertEqual(self.client.post(f"/public/orders/{'b' * 64}/lookup").status_code, 404)
        self.assertEqual(self.client.post("/public/orders/lookup", headers={
            "X-Order-Token": token_hash(self.token),
        }).status_code, 404)
        secure = self.client.post("/public/orders/lookup", headers={"X-Order-Token": self.token})
        self.assertEqual(secure.status_code, 200)
        self.assertEqual(secure.json()["id"], order["id"])
        self.assertEqual(self.client.post("/public/orders/lookup").status_code, 422)
        self.owner.restaurant_id = 2
        self.assertEqual(self.client.get(f"/orders/{order['id']}").status_code, 404)
        self.assertNotIn("Plato", self.client.post("/public/chat", json={
            "restaurant_id": 2, "message": "estado de mi pedido", "tracking_token": self.token,
        }).json()["reply"])

    def test_automatic_catchup_and_history(self):
        order = self.create()
        self.assertEqual(self.client.post("/orders/payment", headers={"X-Order-Token": self.token}, json={
            "method": "Demostración", "approve": True,
        }).status_code, 200)
        with self.sessions() as db:
            stored = db.query(db_models.OrderDB).one()
            stored.next_transition_at = datetime.utcnow() - timedelta(seconds=settings.ORDER_AUTOMATION_SECONDS * 4)
            db.commit()
        response = self.client.post(f"/public/orders/{self.token}/lookup")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["status"], "entregado")
        self.assertEqual(self.client.post(f"/public/orders/{self.token}/lookup").json()["status"], "entregado")
        delivery = {"tracking_token": self.token}
        headers = {"X-Order-Token": self.token}
        self.assertFalse(self.client.post("/orders/confirm-delivery", headers=headers, json=delivery).json()["already_confirmed"])
        self.assertTrue(self.client.post("/orders/confirm-delivery", headers=headers, json=delivery).json()["already_confirmed"])
        events = self.client.get(f"/public/orders/{self.token}/notifications").json()
        self.assertEqual(self.client.post("/public/orders/notifications", headers={
            "X-Order-Token": self.token,
        }).status_code, 200)
        self.assertEqual(len([e for e in events if e["event_type"] == "entregado"]), 1)
        admin = self.client.get("/orders").json()[0]
        self.assertEqual(admin["status"], "entregado")
        self.assertEqual(admin["items"][0]["product_name"], "Plato")
        self.assertNotIn(self.token, str(admin))
        self.assertEqual(self.client.patch(f"/orders/{order['id']}/status", json={"status": "pendiente"}).status_code, 409)

    def test_concurrent_advances_are_not_duplicated(self):
        self.create()
        self.client.post(f"/orders/{self.token}/payment", json={"method": "Demo", "approve": True})
        with self.sessions() as db:
            order = db.query(db_models.OrderDB).one()
            order.next_transition_at = datetime.utcnow() - timedelta(seconds=settings.ORDER_AUTOMATION_SECONDS * 4)
            db.commit()

        def advance():
            with self.sessions() as db:
                advance_order(db, db.query(db_models.OrderDB).one())

        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lambda _: advance(), range(2)))
        with self.sessions() as db:
            self.assertEqual(db.query(db_models.OrderDB).one().status, "entregado")
            events = db.query(db_models.OrderNotificationDB.event_type).all()
            self.assertEqual(len(events), len(set(events)))

    def test_products_validation_tenant_and_delete_guard(self):
        payload = {"name": "Bebida", "price": 3, "category": "Bebidas", "available": True}
        created = self.client.post("/menu", json=payload)
        self.assertEqual(created.status_code, 200, created.text)
        product_id = created.json()["id"]
        public_menu = self.client.get("/public/restaurants/1/menu")
        self.assertEqual(public_menu.status_code, 200)
        self.assertEqual(
            next(item for item in public_menu.json() if item["id"] == product_id)["category"],
            "Bebidas",
        )
        payload.update(name="Jugo", price=5, category="Naturales", available=False)
        self.assertEqual(self.client.patch(f"/menu/{product_id}", json=payload).json()["category"], "Naturales")
        self.assertEqual(self.client.post("/menu", json={**payload, "price": -1}).status_code, 422)
        self.owner.restaurant_id = 2
        self.assertEqual(self.client.patch(f"/menu/{product_id}", json=payload).status_code, 404)
        self.owner.restaurant_id = 1
        self.create()
        self.assertEqual(self.client.delete("/menu/1").status_code, 409)
        self.assertEqual(self.client.delete(f"/menu/{product_id}").status_code, 200)
        invalid = {**self.payload, "items": [{"product_id": 2, "quantity": 1}], "tracking_token": "b" * 64}
        self.assertEqual(self.client.post("/orders", json=invalid).status_code, 400)


if __name__ == "__main__":
    unittest.main()
