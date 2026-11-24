import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class CorsTests(unittest.TestCase):
    def test_preflight_and_database_failure_keep_cors_headers(self):
        script = """
from fastapi.testclient import TestClient
from sqlalchemy import text
from app.main import app
from app.models import db_models
from app.models.database import Base, engine

Base.metadata.create_all(bind=engine)
with engine.begin() as conn:
    conn.execute(text("INSERT INTO restaurants (id, name, business_type, plan, is_active) VALUES (1, 'Test', 'Test', 'Test', 1)"))
    conn.execute(text("ALTER TABLE products DROP COLUMN category"))

client = TestClient(app, raise_server_exceptions=False)
for origin in ('http://localhost:5173', 'http://127.0.0.1:5173', 'https://chat-bot-resto-bot-ia.vercel.app'):
    headers = {'Origin': origin}
    response = client.get('/public/restaurants/1/menu', headers=headers)
    assert response.status_code == 500, response.text
    assert response.headers.get('access-control-allow-origin') == origin
    response = client.options('/auth/me', headers={
        'Origin': origin,
        'Access-Control-Request-Method': 'GET',
        'Access-Control-Request-Headers': 'authorization',
    })
    assert response.status_code == 200
    assert response.headers.get('access-control-allow-origin') == origin
response = client.options('/auth/me', headers={
    'Origin': 'https://untrusted.example',
    'Access-Control-Request-Method': 'GET',
    'Access-Control-Request-Headers': 'authorization',
})
assert response.status_code == 400
assert 'access-control-allow-origin' not in response.headers
"""
        with tempfile.TemporaryDirectory() as directory:
            env = os.environ.copy()
            env["DATABASE_URL"] = f"sqlite:///{(Path(directory) / 'cors.db').as_posix()}"
            result = subprocess.run(
                [sys.executable, "-c", script], env=env, capture_output=True, text=True,
                cwd=Path(__file__).resolve().parents[1], timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
