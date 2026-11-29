import json
import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.models import db_models
from app.models.database import Base, get_db
from app.routers import ai_chat
from app.services.public_chat_service import detect_intent, find_products, respond


class PublicChatTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        Base.metadata.create_all(self.engine)
        self.sessions = sessionmaker(bind=self.engine)
        with self.sessions() as db:
            db.add_all([
                db_models.RestaurantDB(id=1, name="Uno", business_type="Comida", is_active=True),
                db_models.RestaurantDB(id=2, name="Dos", business_type="Comida", is_active=True),
                db_models.RestaurantDB(id=3, name="Cerrado", business_type="Comida", is_active=False),
                db_models.ProductDB(id=1, name="Hamburguesa clásica", description="Carne", price=12.5, available=True, restaurant_id=1),
                db_models.ProductDB(id=2, name="Bebida", description="", price=4.0, available=True, restaurant_id=1),
                db_models.ProductDB(id=3, name="Pizza", description="", price=15.0, available=False, restaurant_id=1),
                db_models.ProductDB(id=4, name="Producto privado", description="", price=77.0, available=True, restaurant_id=2),
                db_models.OrderDB(
                    id=1, customer_phone="test", delivery_address="test", restaurant_id=1,
                    tracking_token="a" * 40, status="en_preparacion", total=12.5, payment_status="approved",
                ),
                db_models.OrderDB(
                    id=2, customer_phone="test", delivery_address="test", restaurant_id=2,
                    tracking_token="b" * 40, status="cancelado", total=77, payment_status="pending",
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
        self.addCleanup(self.engine.dispose)

    def post(self, message, **kwargs):
        return self.client.post("/public/chat", json={"restaurant_id": 1, "message": message, **kwargs})

    def test_intents(self):
        cases = {
            "Hola": "greeting",
            "Hasta luego": "goodbye",
            "Ayuda": "help",
            "Ver menú": "menu",
            "¿Cuánto cuesta?": "price",
            "¿Tienen pizza?": "availability",
            "Recomiéndame algo": "recommend",
            "Agregar dos bebidas": "add_cart",
            "Ver carrito": "cart",
            "Eliminar bebida": "remove_cart",
            "Cambiar cantidad de bebida a 2": "set_cart",
            "Estado de mi pedido": "order",
            "¿Cuál es el horario?": "faq",
        }
        for message, expected in cases.items():
            with self.subTest(message=message):
                self.assertEqual(detect_intent(message), expected)

    def test_typo_matching_and_ambiguity(self):
        products = [
            {"id": 1, "name": "Hamburguesa clásica"},
            {"id": 2, "name": "Hamburguesa doble"},
        ]
        self.assertEqual([p["id"] for p in find_products("hamburgesa clasica", products)], [1])
        self.assertEqual(len(find_products("hamburguesa", products)), 2)
        self.assertEqual(find_products("producto desconocido", products), [])
        descriptive = [{"id": 3, "name": "Arepa especial", "description": "Rellena de pollo desmechado", "category": "Arepas"}]
        self.assertEqual([p["id"] for p in find_products("pollo", descriptive)], [3])

    def test_menu_recommendations_and_price_are_real(self):
        menu = self.post("muéstrame el menú").json()
        self.assertEqual([p["name"] for p in menu["products"]], ["Bebida", "Hamburguesa clásica"])
        recommendation = self.post("recomiéndame algo hasta 5").json()
        self.assertEqual([p["name"] for p in recommendation["products"]], ["Bebida"])
        self.assertNotIn("popular", recommendation["reply"].lower())
        price = self.post("¿cuánto cuesta la hamburgesa?").json()
        self.assertIn("$12.50", price["reply"])
        self.assertEqual(price["products"][0]["id"], 1)
        availability = self.post("¿tienen pizza?").json()
        self.assertIn("no está disponible", availability["reply"])
        self.assertFalse(availability["products"][0]["available"])
        cheapest = self.post("recomiéndame algo barato").json()
        self.assertEqual(cheapest["products"][0]["name"], "Bebida")
        recommendation = self.post("recomiéndame bebidas").json()
        self.assertEqual(recommendation["products"][0]["name"], "Bebida")
        popular = self.post("recomiéndame productos populares").json()
        self.assertIn("No tengo datos de popularidad", popular["reply"])
        with self.sessions() as db:
            db.add_all([
                db_models.OrderItemDB(order_id=1, product_id=1, quantity=2, restaurant_id=1),
                db_models.OrderItemDB(order_id=1, product_id=2, quantity=7, restaurant_id=1),
                db_models.OrderItemDB(order_id=2, product_id=4, quantity=99, restaurant_id=2),
                db_models.OrderDB(
                    id=3, customer_phone="test", delivery_address="test", restaurant_id=1,
                    tracking_token="c" * 40, status="cancelado", total=12.5, payment_status="approved",
                ),
                db_models.OrderDB(
                    id=4, customer_phone="test", delivery_address="test", restaurant_id=2,
                    tracking_token="d" * 40, status="entregado", total=77, payment_status="approved",
                ),
            ])
            db.flush()
            db.add_all([
                db_models.OrderItemDB(order_id=3, product_id=1, quantity=100, restaurant_id=1),
                db_models.OrderItemDB(order_id=4, product_id=1, quantity=100, restaurant_id=2),
            ])
            db.commit()
        popular = self.post("productos más vendidos").json()
        self.assertIn("pedidos pagados", popular["reply"])
        self.assertEqual([p["name"] for p in popular["products"]], ["Bebida", "Hamburguesa clásica"])
        no_alternative = self.post("recomiéndame algo similar a unicornio").json()
        self.assertEqual(no_alternative["response_type"], "unknown")

    def test_cart_actions_use_verified_products(self):
        added = self.post("agregar dos bebidas").json()
        add = added["cart_action"]
        self.assertEqual((add["type"], add["quantity"], add["product"]["price"]), ("add", 2, 4.0))
        with self.sessions() as db:
            conversation = db.query(db_models.ConversationStateDB).filter_by(
                session_id=added["session_id"]
            ).one()
            self.assertEqual(json.loads(conversation.cart_json), [])
        existing = [{"product_id": 2, "quantity": 3}]
        change = self.post("modificar cantidad de bebida a 2", cart=existing).json()["cart_action"]
        self.assertEqual((change["type"], change["quantity"]), ("set", 2))
        remove = self.post("eliminar bebida", cart=existing).json()["cart_action"]
        self.assertEqual(remove["type"], "remove")
        subtract = self.post("quitar dos bebidas", cart=existing).json()["cart_action"]
        self.assertEqual((subtract["type"], subtract["quantity"]), ("set", 1))
        cart = self.post("ver carrito", cart=existing).json()
        self.assertIn("3 × Bebida ($4.00", cart["reply"])
        self.assertIsNone(self.post("agregar 0 bebidas").json()["cart_action"])
        self.assertIsNone(self.post("agregar pizza").json()["cart_action"])
        self.assertIsNone(self.post("agregar producto privado", product_id=4).json()["cart_action"])
        self.assertIsNone(self.post("quitar 0 bebidas", cart=existing).json()["cart_action"])
        with self.sessions() as db:
            db.add(db_models.ProductDB(
                id=5, name="Hamburguesa doble", description="", price=20, available=True, restaurant_id=1
            ))
            db.commit()
        ambiguous = self.post("agregar hamburguesa").json()
        self.assertEqual(ambiguous["response_type"], "clarify")
        self.assertIsNone(ambiguous["cart_action"])
        selected = self.post("agregar hamburguesa doble", product_id=5).json()
        self.assertEqual(selected["cart_action"]["product"]["id"], 5)

    def test_tracking_token_is_required_and_restaurant_scoped(self):
        missing = self.post("estado de mi pedido").json()
        invalid = self.post("estado de mi pedido", tracking_token="invalid").json()
        other = self.post("estado de mi pedido", tracking_token="b" * 40).json()
        for response in (missing, invalid, other):
            self.assertNotIn("cancelado", response["reply"])
            self.assertIn("token seguro", response["reply"])
        authorized = self.post("estado de mi pedido", tracking_token="a" * 40).json()
        self.assertIn("en preparación", authorized["reply"])
        self.assertIn("$12.50", authorized["reply"])
        with self.sessions() as db:
            conversation = db.query(db_models.ConversationStateDB).filter_by(
                session_id=authorized["session_id"]
            ).one()
            self.assertNotIn("a" * 40, conversation.messages_json)

    def test_sessions_are_separate_and_tenant_scoped(self):
        first = self.post("precio de bebida").json()
        next_turn = self.post("y cuánto cuesta", session_id=first["session_id"]).json()
        self.assertIn("$4.00", next_turn["reply"])
        separate = self.post("y cuánto cuesta").json()
        self.assertEqual(separate["response_type"], "unknown")
        cross = self.client.post("/public/chat", json={
            "restaurant_id": 2, "message": "precio", "session_id": first["session_id"],
        })
        self.assertEqual(cross.status_code, 404)
        self.assertEqual(self.post("hola", session_id="untrusted").status_code, 404)
        with self.sessions() as db:
            db.add(db_models.ConversationStateDB(
                phone="web:weak", session_id="weak", restaurant_id=1,
                state="idle", cart_json="[]", messages_json="[]",
            ))
            db.commit()
        self.assertEqual(self.post("hola", session_id="weak").status_code, 404)
        self.assertEqual(self.post("hola", restaurant_id=3).status_code, 404)

    def test_human_request_pauses_bot_until_staff_closes_conversation(self):
        handoff = self.post("necesito hablar con una persona real").json()
        self.assertTrue(handoff["needs_human"])
        waiting = self.post("¿alguien me puede ayudar?", session_id=handoff["session_id"]).json()
        self.assertTrue(waiting["needs_human"])
        self.assertEqual(waiting["response_type"], "human_wait")
        self.assertIn("equipo del restaurante", waiting["reply"])
        with self.sessions() as db:
            conversation = db.query(db_models.ConversationStateDB).filter_by(
                session_id=handoff["session_id"]
            ).one()
            message = db.query(db_models.ConversationMessageDB).filter_by(
                conversation_phone=conversation.phone
            ).one()
            self.assertEqual(message.content, "¿alguien me puede ayudar?")
            self.assertTrue(conversation.needs_human)

    def test_human_transcript_is_added_back_to_bot_context_after_close(self):
        handoff = self.post("quiero hablar con un agente").json()
        with self.sessions() as db:
            conversation = db.query(db_models.ConversationStateDB).filter_by(
                session_id=handoff["session_id"]
            ).one()
            db.add(db_models.ConversationMessageDB(
                conversation_phone=conversation.phone,
                sender_type="staff",
                sender_name="Ana",
                content="Te puedo ayudar con el menú.",
            ))
            conversation.needs_human = False
            db.commit()
        self.post("Muchas gracias", session_id=handoff["session_id"])
        with self.sessions() as db:
            conversation = db.query(db_models.ConversationStateDB).filter_by(
                session_id=handoff["session_id"]
            ).one()
            history = json.loads(conversation.messages_json)
            self.assertTrue(any(item.get("content") == "Te puedo ayudar con el menú." for item in history))
            self.assertEqual(db.query(db_models.ConversationMessageDB).filter_by(
                conversation_phone=conversation.phone
            ).count(), 0)

    def test_unknown_faq_and_handoff(self):
        self.assertEqual(self.post("bailas ballet").json()["response_type"], "unknown")
        faq = self.post("¿qué horario tienen?").json()
        self.assertIn("No tengo", faq["reply"])
        info = self.post("descripción del restaurante").json()
        self.assertIn("No hay una descripción registrada", info["reply"])
        human = self.post("quiero hablar con una persona").json()
        self.assertTrue(human["needs_human"])
        with self.sessions() as db:
            conversation = db.query(db_models.ConversationStateDB).filter_by(session_id=human["session_id"]).one()
            self.assertTrue(conversation.needs_human)

    def test_stream_and_legacy_response_contract(self):
        legacy = self.post("agregar bebida").json()
        self.assertTrue({"reply", "session_id", "needs_human", "products", "cart_action"} <= legacy.keys())
        response = self.client.post("/public/chat/stream", json={
            "restaurant_id": 1, "message": "agregar bebida",
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.headers["content-type"].startswith("text/event-stream"))
        events = [part for part in response.text.split("\n\n") if part]
        self.assertEqual(len(events), 2)
        chunk = json.loads(events[0].split("\ndata: ", 1)[1])
        done = json.loads(events[1].split("\ndata: ", 1)[1])
        self.assertEqual(chunk["text"], done["reply"])
        self.assertEqual(done["cart_action"]["product"]["id"], legacy["cart_action"]["product"]["id"])

    def test_legacy_config_variables_are_ignored(self):
        from app.core.config import Settings

        settings = Settings(_env_file=None, GEMINI_API_KEY="old", LLM_API_KEY="old")
        self.assertFalse(hasattr(settings, "GEMINI_API_KEY"))
        self.assertFalse(hasattr(settings, "LLM_API_KEY"))


if __name__ == "__main__":
    unittest.main()
