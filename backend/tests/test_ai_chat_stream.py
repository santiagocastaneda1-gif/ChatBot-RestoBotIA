import asyncio
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from google.genai.errors import APIError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.models.database import Base, get_db
from app.models import db_models
from app.routers import ai_chat


class StreamingChatTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        Base.metadata.create_all(self.engine)
        self.sessions = sessionmaker(bind=self.engine)
        with self.sessions() as db:
            db.add_all([
                db_models.RestaurantDB(id=1, name="Uno", business_type="Test", is_active=True),
                db_models.RestaurantDB(id=2, name="Dos", business_type="Test", is_active=True),
                db_models.ProductDB(name="Sopa", price=9, available=True, restaurant_id=1),
                db_models.ProductDB(name="Pizza privada", price=77, available=True, restaurant_id=2),
                db_models.OrderDB(
                    customer_phone="test", delivery_address="test", restaurant_id=1,
                    tracking_token="test-token", status="preparando", total=9,
                ),
                db_models.ConversationStateDB(
                    phone="web:test", session_id="test", restaurant_id=1,
                    messages_json=json.dumps([
                        {"role": "user", "content": "Quiero sopa"},
                        {"role": "assistant", "content": "Tenemos sopa"},
                    ]),
                    cart_json='[{"product_id": 1, "quantity": 2}]',
                ),
            ])
            db.commit()
        app = FastAPI()
        app.include_router(ai_chat.router)

        def db_override():
            with self.sessions() as db:
                yield db

        app.dependency_overrides[get_db] = db_override
        self.client = TestClient(app)
        self.factory_patch = patch.object(ai_chat, "SessionLocal", self.sessions)
        self.key_patch = patch.object(ai_chat.settings, "GEMINI_API_KEY", "test-key")
        self.model_patch = patch.object(ai_chat.settings, "GEMINI_MODEL", "gemini-3.8-flash")
        self.factory_patch.start()
        self.key_patch.start()
        self.model_patch.start()
        self.addCleanup(self.factory_patch.stop)
        self.addCleanup(self.key_patch.stop)
        self.addCleanup(self.model_patch.stop)
        self.addCleanup(self.engine.dispose)

    def provider(self, chunks, error=None):
        async def generate():
            for chunk in chunks:
                yield SimpleNamespace(text=chunk)
            if error:
                raise error

        client = MagicMock()
        client.aio.__aenter__ = AsyncMock(return_value=client.aio)
        client.aio.__aexit__ = AsyncMock(return_value=False)
        client.aio.models.generate_content_stream = AsyncMock(return_value=generate())
        return client

    def post(self, **overrides):
        payload = {"restaurant_id": 1, "message": "Recomienda algo", "session_id": "test"}
        payload.update(overrides)
        return self.client.post("/public/chat/stream", json=payload)

    def test_streams_and_persists_scoped_menu_order_and_history(self):
        provider = self.provider(["Prueba ", "la sopa."])
        with patch.object(ai_chat.genai, "Client", return_value=provider):
            response = self.post(tracking_token="test-token")
        self.assertEqual(response.status_code, 200)
        self.assertIn('event: chunk\ndata: {"text": "Prueba "}', response.text)
        self.assertIn('event: done\ndata: {"session_id": "test"', response.text)
        call = provider.aio.models.generate_content_stream.call_args.kwargs
        prompt = call["config"].system_instruction
        self.assertIn('"name": "Sopa"', prompt)
        self.assertIn('"price": 9.0', prompt)
        self.assertNotIn("Pizza privada", prompt)
        self.assertIn("preparando", prompt)
        self.assertEqual([item.role for item in call["contents"]], ["user", "model", "user"])
        self.assertEqual(call["config"].thinking_config.thinking_level.value, "LOW")
        with self.sessions() as db:
            conversation = db.query(db_models.ConversationStateDB).filter_by(session_id="test").one()
            self.assertEqual(json.loads(conversation.messages_json)[-1]["content"], "Prueba la sopa.")
            self.assertEqual(json.loads(conversation.cart_json), [{"product_id": 1, "quantity": 2}])
            self.assertEqual(db.query(db_models.OrderDB).count(), 1)

    def test_partial_error_does_not_save_history_or_retry(self):
        error = APIError(429, {"error": {"message": "rate limit"}})
        provider = self.provider(["Parcial"], error)
        with patch.object(ai_chat.genai, "Client", return_value=provider):
            response = self.post()
        self.assertIn("event: chunk", response.text)
        self.assertIn("event: error", response.text)
        self.assertNotIn("event: done", response.text)
        provider.aio.models.generate_content_stream.assert_awaited_once()
        with self.sessions() as db:
            conversation = db.query(db_models.ConversationStateDB).filter_by(session_id="test").one()
            self.assertEqual(len(json.loads(conversation.messages_json)), 2)

    def test_new_session_bounds_history_and_rejects_other_restaurant_order(self):
        provider = self.provider(["Hola."])
        with patch.object(ai_chat.genai, "Client", return_value=provider):
            response = self.post(restaurant_id=2, session_id="", message="Hola", tracking_token="test-token")
        self.assertIn("event: done", response.text)
        prompt = provider.aio.models.generate_content_stream.call_args.kwargs["config"].system_instruction
        self.assertNotIn("preparando", prompt)
        self.assertNotIn('"name": "Sopa"', prompt)
        with self.sessions() as db:
            conversation = db.query(db_models.ConversationStateDB).filter_by(restaurant_id=2).one()
            self.assertEqual(len(json.loads(conversation.messages_json)), 2)

        with self.sessions() as db:
            conversation = db.query(db_models.ConversationStateDB).filter_by(session_id="test").one()
            conversation.messages_json = json.dumps([
                {"role": "user" if i % 2 == 0 else "assistant", "content": str(i)}
                for i in range(20)
            ])
            db.commit()
        provider = self.provider(["Respuesta."])
        with patch.object(ai_chat.genai, "Client", return_value=provider):
            self.post(message="¿Qué recomiendas?")
        self.assertEqual(len(provider.aio.models.generate_content_stream.call_args.kwargs["contents"]), 13)
        with self.sessions() as db:
            conversation = db.query(db_models.ConversationStateDB).filter_by(session_id="test").one()
            self.assertEqual(len(json.loads(conversation.messages_json)), 12)

    def test_cart_uses_current_tenant_menu_without_changing_cart(self):
        with self.sessions() as db:
            soup_id = db.query(db_models.ProductDB).filter_by(name="Sopa").one().id
            other_id = db.query(db_models.ProductDB).filter_by(name="Pizza privada").one().id
        provider = self.provider(["Tu carrito tiene sopa."])
        with patch.object(ai_chat.genai, "Client", return_value=provider):
            self.post(cart=[
                {"product_id": soup_id, "quantity": 2},
                {"product_id": other_id, "quantity": 1},
            ])
        prompt = provider.aio.models.generate_content_stream.call_args.kwargs["config"].system_instruction
        self.assertIn('"name": "Sopa", "quantity": 2, "price": 9.0', prompt)
        self.assertNotIn("Pizza privada", prompt)
        self.assertIn("Producto ya no disponible en el menú", prompt)
        with self.sessions() as db:
            conversation = db.query(db_models.ConversationStateDB).filter_by(session_id="test").one()
            self.assertEqual(json.loads(conversation.cart_json), [{"product_id": 1, "quantity": 2}])

    def test_cancellation_closes_provider_without_saving(self):
        closed = []

        async def source():
            try:
                yield SimpleNamespace(text="Parcial")
                await asyncio.sleep(10)
            finally:
                closed.append(True)

        provider = self.provider([])
        provider.aio.models.generate_content_stream = AsyncMock(return_value=source())
        with patch.object(ai_chat.genai, "Client", return_value=provider):
            with self.sessions() as db:
                response = ai_chat.stream_chat(
                    ai_chat.ChatRequest(restaurant_id=1, session_id="test", message="Hola"), db
                )

            async def cancel_stream():
                iterator = response.body_iterator
                self.assertIn("event: chunk", await anext(iterator))
                await iterator.aclose()

            asyncio.run(cancel_stream())
        self.assertTrue(closed)
        provider.close.assert_called_once()
        provider.aio.__aexit__.assert_awaited_once()
        with self.sessions() as db:
            conversation = db.query(db_models.ConversationStateDB).filter_by(session_id="test").one()
            self.assertEqual(len(json.loads(conversation.messages_json)), 2)


if __name__ == "__main__":
    unittest.main()
