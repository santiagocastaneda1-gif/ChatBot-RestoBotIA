import json
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from google.genai.errors import APIError

from app.core.config import Settings
from app.models.database import get_db
from app.routers import ai_chat


class GeminiChatTests(unittest.TestCase):
    def setUp(self):
        self.restaurant = SimpleNamespace(
            id=1, name="Test", business_type="Test", description=None
        )
        self.conversation = SimpleNamespace(
            messages_json=json.dumps([
                {"role": "user", "content": "Hola"},
                {"role": "assistant", "content": "Bienvenido"},
            ]),
            needs_human=False,
        )
        self.db = MagicMock()
        restaurant_query = MagicMock()
        restaurant_query.options.return_value.filter_by.return_value.first.return_value = self.restaurant
        conversation_query = MagicMock()
        conversation_query.filter_by.return_value.first.return_value = self.conversation
        product_query = MagicMock()
        product_query.options.return_value.filter_by.return_value.order_by.return_value.all.return_value = [
            SimpleNamespace(name="Plato", description="", price=12, available=True)
        ]
        self.db.query.side_effect = [restaurant_query, conversation_query, product_query]
        app = FastAPI()
        app.include_router(ai_chat.router)
        app.dependency_overrides[get_db] = lambda: self.db
        self.client = TestClient(app)
        self.key = patch.object(ai_chat.settings, "GEMINI_API_KEY", "test-key")
        self.model = patch.object(ai_chat.settings, "GEMINI_MODEL", "gemini-3.8-flash")
        self.key.start()
        self.model.start()
        self.addCleanup(self.key.stop)
        self.addCleanup(self.model.stop)

    def post(self):
        return self.client.post(
            "/public/chat",
            json={"restaurant_id": 1, "message": "Precio?", "session_id": "test"},
        )

    def test_config_default_and_override(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertEqual(Settings(_env_file=None).GEMINI_MODEL, "gemini-3.8-flash")
        with patch.dict("os.environ", {"GEMINI_MODEL": "custom-model"}, clear=True):
            self.assertEqual(Settings(_env_file=None).GEMINI_MODEL, "custom-model")

    def test_blank_key_is_not_configured(self):
        with patch.object(ai_chat.settings, "GEMINI_API_KEY", "   "):
            with patch.object(ai_chat.genai, "Client") as provider:
                response = self.post()
        self.assertEqual(response.status_code, 503)
        self.assertIn("GEMINI_API_KEY", response.json()["detail"])
        provider.assert_not_called()

    def test_request_preserves_menu_history_and_model(self):
        with patch.object(ai_chat.genai, "Client") as provider:
            provider.return_value.models.generate_content.return_value.text = "Cuesta 12."
            response = self.post()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["reply"], "Cuesta 12.")
        call = provider.return_value.models.generate_content.call_args.kwargs
        self.assertEqual(call["model"], "gemini-3.8-flash")
        self.assertIsNone(call["config"].temperature)
        self.assertIn('"price": 12', call["config"].system_instruction)
        self.assertEqual([item.role for item in call["contents"]], ["user", "model", "user"])
        self.assertEqual(json.loads(self.conversation.messages_json)[-1]["content"], "Cuesta 12.")
        self.db.commit.assert_called_once()

    def test_provider_errors_are_distinct_and_do_not_log_secrets(self):
        cases = [
            (400, "API key not valid. test-key", "clave", 1),
            (401, "unauthenticated", "clave", 1),
            (403, "permission denied", "permiso", 1),
            (404, "not found", "modelo", 1),
            (402, "payment required", "créditos", 1),
            (429, "quota exceeded for requests per minute", "límite", 3),
            (429, "quota exceeded for requests per day", "cuota", 1),
        ]
        for status, message, expected, attempts in cases:
            with self.subTest(message=message):
                self.setUp_queries()
                error = APIError(status, {"error": {"message": message}})
                with patch.object(ai_chat.genai, "Client") as provider:
                    provider.return_value.models.generate_content.side_effect = error
                    with patch.object(ai_chat.time, "sleep"):
                        with self.assertLogs("restobot.ai", level="WARNING") as logs:
                            response = self.post()
                self.assertEqual(response.status_code, 502)
                self.assertIn(expected, response.json()["detail"])
                self.assertEqual(provider.return_value.models.generate_content.call_count, attempts)
                self.assertNotIn("test-key", " ".join(logs.output))

    def setUp_queries(self):
        restaurant_query = MagicMock()
        restaurant_query.options.return_value.filter_by.return_value.first.return_value = self.restaurant
        conversation_query = MagicMock()
        conversation_query.filter_by.return_value.first.return_value = self.conversation
        product_query = MagicMock()
        product_query.options.return_value.filter_by.return_value.order_by.return_value.all.return_value = []
        self.db.query.side_effect = [restaurant_query, conversation_query, product_query]

    def test_transport_failure_is_handled(self):
        with patch.object(ai_chat.genai, "Client") as provider:
            provider.return_value.models.generate_content.side_effect = httpx.ConnectError("offline")
            with patch.object(ai_chat.time, "sleep"):
                response = self.post()
        self.assertEqual(response.status_code, 502)
        self.assertIn("contactar", response.json()["detail"])
        self.assertEqual(provider.return_value.models.generate_content.call_count, 3)

    def test_empty_provider_response_is_rejected(self):
        with patch.object(ai_chat.genai, "Client") as provider:
            provider.return_value.models.generate_content.return_value.text = ""
            response = self.post()
        self.assertEqual(response.status_code, 502)
        self.assertIn("inválida", response.json()["detail"])
        self.db.commit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
