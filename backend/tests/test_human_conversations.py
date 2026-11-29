import json
import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import get_current_user
from app.models import db_models
from app.models.database import Base, get_db
from app.routers import conversations


class HumanConversationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        Base.metadata.create_all(self.engine)
        self.sessions = sessionmaker(bind=self.engine, expire_on_commit=False)
        with self.sessions() as db:
            restaurant = db_models.RestaurantDB(id=1, name="Restaurante", is_active=True)
            staff = db_models.UserDB(
                id=7, username="staff@example.test", full_name="Ana", role="staff", restaurant_id=1
            )
            db.add_all([restaurant, staff])
            db.flush()
            db.add(db_models.ConversationStateDB(
                phone="web:" + "a" * 32,
                session_id="a" * 32,
                restaurant_id=1,
                state="idle",
                cart_json="[]",
                messages_json=json.dumps([
                    {"role": "user", "content": "Quiero hablar con una persona"},
                    {"role": "assistant", "content": "Te conectamos con el equipo"},
                ]),
                needs_human=True,
                handoff_reason="Cliente solicitó atención humana",
            ))
            db.commit()
        app = FastAPI()
        app.include_router(conversations.router)

        def db_override():
            with self.sessions() as db:
                yield db

        app.dependency_overrides[get_db] = db_override
        app.dependency_overrides[get_current_user] = lambda: self.staff
        self.staff = self.sessions().query(db_models.UserDB).filter_by(id=7).one()
        self.client = TestClient(app)
        self.addCleanup(self.engine.dispose)

    def test_customer_and_staff_exchange_messages_and_close(self):
        inbox = self.client.get("/conversations/inbox")
        self.assertEqual(inbox.status_code, 200)
        self.assertEqual(inbox.json()[0]["session_id"], "a" * 32)

        claimed = self.client.post(f"/conversations/{'a' * 32}/claim")
        self.assertEqual(claimed.status_code, 200)

        reply = self.client.post(
            f"/conversations/{'a' * 32}/messages", json={"content": "Hola, soy Ana. ¿En qué te ayudo?"}
        )
        self.assertEqual(reply.status_code, 200)

        customer = self.client.get(f"/conversations/public/{'a' * 32}")
        self.assertEqual(customer.status_code, 200)
        self.assertEqual(customer.json()["messages"][-1]["role"], "staff")

        customer_reply = self.client.post(
            f"/conversations/public/{'a' * 32}/messages", json={"content": "Tengo una pregunta sobre el menú"}
        )
        self.assertEqual(customer_reply.status_code, 200)

        staff_view = self.client.get(f"/conversations/{'a' * 32}/messages")
        self.assertEqual(staff_view.json()["messages"][-1]["content"], "Tengo una pregunta sobre el menú")

        closed = self.client.post(f"/conversations/{'a' * 32}/close")
        self.assertEqual(closed.status_code, 200)
        self.assertFalse(self.client.get(f"/conversations/public/{'a' * 32}").json()["needs_human"])
        rejected = self.client.post(
            f"/conversations/public/{'a' * 32}/messages", json={"content": "Hola"}
        )
        self.assertEqual(rejected.status_code, 409)

    def test_unknown_or_cross_tenant_session_is_not_exposed(self):
        self.assertEqual(self.client.get("/conversations/public/short").status_code, 404)
        self.assertEqual(self.client.get(f"/conversations/{'b' * 32}/messages").status_code, 404)


if __name__ == "__main__":
    unittest.main()
