import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.security import get_current_user
from app.models import db_models
from app.models.database import Base, get_db
from app.routers import ai_chat, auth, menu, orders, public_api
from app.services.order_service import advance_order, token_hash
from app.services.conversation_service import handle_incoming_message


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

    def test_public_order_is_listed_only_for_its_restaurant(self):
        created = self.create()
        listed = self.client.get("/orders")
        self.assertEqual(listed.status_code, 200, listed.text)
        self.assertEqual([order["id"] for order in listed.json()], [created["id"]])
        self.assertEqual(listed.json()[0]["restaurant_id"], 1)
        self.assertEqual(listed.json()[0]["items"][0]["product_name"], "Plato")

        self.owner.restaurant_id = 2
        other_restaurant_orders = self.client.get("/orders")
        self.assertEqual(other_restaurant_orders.status_code, 200, other_restaurant_orders.text)
        self.assertEqual(other_restaurant_orders.json(), [])

        self.owner.restaurant_id = None
        unlinked_account = self.client.get("/orders")
        self.assertEqual(unlinked_account.status_code, 403)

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

    def test_archive_only_selected_completed_orders_preserves_history_and_stats(self):
        created = self.create()
        with self.sessions() as db:
            order = db.query(db_models.OrderDB).filter_by(id=created["id"]).one()
            order.status = "entregado"
            order.payment_status = "approved"
            db.add_all([
                db_models.OrderDB(id=2, restaurant_id=1, customer_phone="test", delivery_address="test",
                                  status="cancelado", total=5),
                db_models.OrderDB(id=3, restaurant_id=1, customer_phone="test", delivery_address="test",
                                  status="en_preparacion", total=7),
                db_models.OrderDB(id=4, restaurant_id=2, customer_phone="test", delivery_address="test",
                                  status="entregado", total=9),
            ])
            db.commit()
        stats_before = self.client.get("/orders/stats/summary").json()
        headers = {"Authorization": "Bearer test-token"}

        def fake_rls_write(db, user, ids):
            self.assertEqual(user.restaurant_id, 1)
            for order_id in ids:
                db.add(db_models.OrderHistoryArchiveDB(order_id=order_id, restaurant_id=user.restaurant_id))
            db.commit()

        with patch("app.routers.orders.archive_as_authenticated_user", side_effect=fake_rls_write) as write:
            for invalid in ([3], [4], [created["id"], 4], [created["id"], created["id"]]):
                response = self.client.post("/orders/history/archive", headers=headers, json={"order_ids": invalid})
                self.assertIn(response.status_code, (400, 409))
            write.assert_not_called()
            response = self.client.post("/orders/history/archive", headers=headers, json={"order_ids": [created["id"]]})
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(response.json(), {"archived": 1})
            self.assertEqual(self.client.post("/orders/history/archive", headers=headers, json={
                "order_ids": [created["id"]],
            }).status_code, 409)

        visible_ids = {order["id"] for order in self.client.get("/orders").json()}
        self.assertEqual(visible_ids, {2, 3})
        self.owner.role = "staff"
        self.assertEqual({order["id"] for order in self.client.get("/orders").json()}, {2, 3})
        self.owner.role = "admin"
        self.assertEqual(self.client.get("/orders/stats/summary").json(), stats_before)
        self.assertEqual(self.client.get(f"/orders/{created['id']}").status_code, 200)
        self.assertEqual(self.client.post("/public/orders/lookup", headers={
            "X-Order-Token": self.token,
        }).status_code, 200)
        with self.sessions() as db:
            self.assertEqual(db.query(db_models.OrderDB).count(), 4)
            self.assertEqual(db.query(db_models.OrderItemDB).count(), 1)
            self.assertEqual(db.query(db_models.OrderNotificationDB).count(), 1)
            self.assertEqual(db.query(db_models.ProductDB).count(), 2)

    def test_archive_requires_owner_role(self):
        self.create()
        self.owner.role = "staff"
        with patch("app.routers.orders.archive_as_authenticated_user") as write:
            response = self.client.post("/orders/history/archive", json={"order_ids": [1]})
            self.assertEqual(response.status_code, 403)
            write.assert_not_called()

    def test_archive_fails_closed_if_rls_or_role_is_unavailable(self):
        user = SimpleNamespace(auth_user_id="owner-id", restaurant_id=1)
        db = MagicMock()
        db.execute.return_value.scalar_one.return_value = False
        with self.assertRaises(HTTPException) as error:
            orders.archive_as_authenticated_user(db, user, {1})
        self.assertEqual(error.exception.status_code, 503)
        self.assertEqual(db.execute.call_count, 2)
        db.rollback.assert_called_once()
        db.commit.assert_not_called()

        db = MagicMock()
        db.execute.side_effect = OperationalError("SET ROLE", {}, Exception("permission denied"))
        with self.assertRaises(HTTPException) as error:
            orders.archive_as_authenticated_user(db, user, {1})
        self.assertEqual(error.exception.status_code, 503)
        db.rollback.assert_called_once()
        db.commit.assert_not_called()

    def test_products_validation_and_tenant_isolation(self):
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
        self.assertEqual(self.client.delete(f"/menu/{product_id}").status_code, 200)
        invalid = {**self.payload, "items": [{"product_id": 2, "quantity": 1}], "tracking_token": "b" * 64}
        self.assertEqual(self.client.post("/orders", json=invalid).status_code, 400)

    def test_delete_product_keeps_orders_and_removes_it_from_catalog(self):
        created = self.create()
        stats_before = self.client.get("/orders/stats/summary").json()
        self.owner.restaurant_id = 2
        self.assertEqual(self.client.delete("/menu/1").status_code, 404)
        self.owner.restaurant_id = 1
        self.owner.role = "staff"
        self.assertEqual(self.client.delete("/menu/1").status_code, 403)
        self.owner.role = "admin"

        self.assertEqual(self.client.delete("/menu/1").json(), {"deleted": True, "id": 1})
        self.assertEqual(self.client.delete("/menu/1").status_code, 404)
        self.assertEqual(self.client.get("/menu").json(), [])
        self.assertEqual(self.client.get("/public/restaurants/1/menu").json(), [])
        self.assertEqual(self.client.patch("/menu/1", json={
            "name": "Plato", "price": 10, "available": True,
        }).status_code, 404)
        chat = self.client.post("/public/chat", json={"restaurant_id": 1, "message": "ver menú"}).json()
        self.assertEqual(chat["products"], [])
        retry = {**self.payload, "tracking_token": "b" * 64}
        self.assertEqual(self.client.post("/orders", json=retry).status_code, 400)
        self.assertEqual(self.client.get("/orders/stats/summary").json(), stats_before)
        owner_order = self.client.get(f"/orders/{created['id']}").json()
        public_order = self.client.post("/public/orders/lookup", headers={"X-Order-Token": self.token}).json()
        for order in (owner_order, public_order):
            self.assertEqual(order["items"][0]["product_name"], "Plato")
            self.assertEqual(order["items"][0]["unit_price"], 10)
        with self.sessions() as db:
            product = db.query(db_models.ProductDB).filter_by(id=1).one()
            self.assertIsNotNone(product.deleted_at)
            self.assertFalse(product.available)
            self.assertEqual(db.query(db_models.OrderItemDB).filter_by(product_id=1).count(), 1)

    def test_deleted_product_in_legacy_chat_cart_cannot_be_ordered(self):
        with self.sessions() as db:
            db.add(db_models.ConversationStateDB(
                phone="test-phone", state="confirming", delivery_address="test",
                cart_json=json.dumps([{"product_id": 1, "quantity": 1}]),
            ))
            db.commit()
        self.assertEqual(self.client.delete("/menu/1").status_code, 200)
        with self.sessions() as db:
            reply = handle_incoming_message(db, "test-phone", "confirmar")
            self.assertIn("retirados de tu carrito", reply.text)
            conversation = db.query(db_models.ConversationStateDB).filter_by(phone="test-phone").one()
            self.assertEqual(conversation.state, "ordering")
            self.assertEqual(json.loads(conversation.cart_json), [])
            self.assertEqual(db.query(db_models.OrderDB).count(), 0)

    def test_missing_columns_break_menu_until_schema_is_upgraded(self):
        order = self.create()
        with self.engine.begin() as conn:
            conn.execute(text("ALTER TABLE products DROP COLUMN category"))
            conn.execute(text("ALTER TABLE order_items DROP COLUMN product_name"))
            conn.execute(text("ALTER TABLE order_items DROP COLUMN unit_price"))

        with self.assertRaisesRegex(OperationalError, "products.category"):
            self.client.get("/public/restaurants/1/menu")
        with self.assertRaisesRegex(OperationalError, "order_items.product_name"):
            self.client.get(f"/orders/{order['id']}")

        with self.engine.begin() as conn:
            conn.execute(text("ALTER TABLE products ADD COLUMN category TEXT"))
            conn.execute(text("ALTER TABLE order_items ADD COLUMN product_name TEXT"))
            conn.execute(text("ALTER TABLE order_items ADD COLUMN unit_price DOUBLE PRECISION"))

        self.assertEqual(self.client.get("/public/restaurants/1/menu").status_code, 200)
        owner_order = self.client.get(f"/orders/{order['id']}")
        self.assertEqual(owner_order.status_code, 200)
        self.assertEqual(owner_order.json()["items"][0]["product_name"], "Plato")
        self.assertIsNone(owner_order.json()["items"][0]["unit_price"])
        self.assertEqual(self.client.post("/public/chat", json={
            "restaurant_id": 1, "message": "ver menú",
        }).status_code, 200)

    def test_owner_session_profile_and_rejected_token(self):
        auth_id = "4f4a1f24-3dcb-4092-a8db-d61c64ca1198"
        with self.sessions() as db:
            db.add(db_models.UserDB(
                username="owner-test", auth_user_id=auth_id, role="admin", restaurant_id=1,
            ))
            db.commit()
        app = FastAPI()
        app.include_router(auth.router)
        app.include_router(menu.router)

        def db_override():
            with self.sessions() as db:
                yield db

        app.dependency_overrides[get_db] = db_override
        client = TestClient(app)
        with patch("app.core.security.requests.get") as supabase:
            supabase.return_value.status_code = 200
            supabase.return_value.json.return_value = {"id": auth_id}
            response = client.get("/auth/me", headers={"Authorization": "Bearer test-token"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["restaurant_id"], 1)
            self.assertEqual(client.get("/menu", headers={"Authorization": "Bearer test-token"}).status_code, 200)
            supabase.return_value.status_code = 401
            self.assertEqual(client.get("/auth/me", headers={"Authorization": "Bearer expired"}).status_code, 401)


if __name__ == "__main__":
    unittest.main()
