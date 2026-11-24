import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class StartupTests(unittest.TestCase):
    def test_import_and_health_check_do_not_connect_or_create_tables(self):
        script = """
from unittest.mock import patch
from fastapi.testclient import TestClient

with patch('sqlalchemy.engine.base.Engine.connect', side_effect=AssertionError('unexpected database connection')):
    from app.main import app
    with TestClient(app) as client:
        response = client.get('/')
        assert response.status_code == 200
        assert response.json()['status'] == 'ok'
"""
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "not-created.db"
            env = os.environ.copy()
            env["DATABASE_URL"] = f"sqlite:///{database.as_posix()}"
            result = subprocess.run(
                [sys.executable, "-c", script], env=env, capture_output=True, text=True,
                cwd=Path(__file__).resolve().parents[1], timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(database.exists())

    def test_existing_archive_is_not_modified_on_import(self):
        script = """
from sqlalchemy import create_engine, text
from app.core.config import settings
engine = create_engine(settings.DATABASE_URL)
with engine.begin() as connection:
    connection.execute(text('CREATE TABLE order_history_archives (order_id INTEGER PRIMARY KEY, restaurant_id INTEGER NOT NULL, archived_at TEXT NOT NULL)'))
    connection.execute(text("INSERT INTO order_history_archives VALUES (42, 7, '2026-01-01')"))
from app.main import app
from fastapi.testclient import TestClient
assert TestClient(app).get('/').status_code == 200
with engine.connect() as connection:
    assert connection.execute(text('SELECT * FROM order_history_archives')).all() == [(42, 7, '2026-01-01')]
"""
        with tempfile.TemporaryDirectory() as directory:
            env = os.environ.copy()
            env["DATABASE_URL"] = f"sqlite:///{(Path(directory) / 'archive.db').as_posix()}"
            result = subprocess.run(
                [sys.executable, "-c", script], env=env, capture_output=True, text=True,
                cwd=Path(__file__).resolve().parents[1], timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_initialized_app_serves_public_and_simulated_owner_routes(self):
        script = """
from datetime import datetime
from types import SimpleNamespace
from fastapi.testclient import TestClient
from init_local_db import main as init_local_db
from app.core.security import get_current_user
from app.models.database import SessionLocal
from app.models import db_models as models

init_local_db()
with SessionLocal() as db:
    db.add(models.RestaurantDB(id=7, name='Test', business_type='Test', is_active=True))
    db.add_all([
        models.ProductDB(id=1, restaurant_id=7, name='Available', price=1, available=True),
        models.ProductDB(id=2, restaurant_id=7, name='Unavailable', price=2, available=False),
        models.ProductDB(id=3, restaurant_id=7, name='Deleted', price=3, available=True, deleted_at=datetime.utcnow()),
    ])
    db.add(models.OrderDB(id=42, restaurant_id=7, customer_phone='1', delivery_address='test', status='entregado'))
    db.commit()
    db.add(models.OrderHistoryArchiveDB(order_id=42, restaurant_id=7))
    db.commit()

from app.main import app
restaurant = SimpleNamespace(name='Test', is_active=True, description=None, logo_url=None)
owner = SimpleNamespace(username='owner', role='admin', restaurant_id=7, restaurant=restaurant)
app.app.dependency_overrides[get_current_user] = lambda: owner
client = TestClient(app)
assert client.get('/').status_code == 200
assert client.get('/public/restaurants').status_code == 200
response = client.get('/public/restaurants/7/menu')
assert response.status_code == 200, response.text
assert [item['name'] for item in response.json()] == ['Available']
assert client.get('/auth/me').status_code == 200
assert client.get('/menu').status_code == 200
response = client.get('/orders/stats/summary')
assert response.status_code == 200, response.text
assert response.json()['orders_total'] == 1
with SessionLocal() as db:
    assert db.query(models.OrderHistoryArchiveDB).filter_by(order_id=42, restaurant_id=7).count() == 1
    assert db.query(models.OrderDB).filter_by(id=42).count() == 1
"""
        with tempfile.TemporaryDirectory() as directory:
            env = os.environ.copy()
            env["DATABASE_URL"] = f"sqlite:///{(Path(directory) / 'app.db').as_posix()}"
            result = subprocess.run(
                [sys.executable, "-c", script], env=env, capture_output=True, text=True,
                cwd=Path(__file__).resolve().parents[1], timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_local_initializer_upgrades_existing_products_without_losing_data(self):
        script = """
from sqlalchemy import inspect, text
from app.models.database import engine

with engine.begin() as connection:
    connection.execute(text('CREATE TABLE products (id INTEGER PRIMARY KEY, name VARCHAR NOT NULL, description VARCHAR, price FLOAT NOT NULL, available BOOLEAN)'))
    connection.execute(text("INSERT INTO products (id, name, price, available) VALUES (1, 'Existing', 12, 1)"))

from init_local_db import main
main()
main()
with engine.connect() as connection:
    columns = {column['name'] for column in inspect(connection).get_columns('products')}
    assert {'restaurant_id', 'image_url', 'category', 'deleted_at'} <= columns
    assert connection.execute(text('SELECT name, price, available, deleted_at FROM products WHERE id = 1')).one() == ('Existing', 12, 1, None)
"""
        with tempfile.TemporaryDirectory() as directory:
            env = os.environ.copy()
            env["DATABASE_URL"] = f"sqlite:///{(Path(directory) / 'legacy.db').as_posix()}"
            result = subprocess.run(
                [sys.executable, "-c", script], env=env, capture_output=True, text=True,
                cwd=Path(__file__).resolve().parents[1], timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
