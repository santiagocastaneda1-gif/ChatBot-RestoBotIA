import contextlib
import io
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from sqlalchemy import create_engine, text

from app.models import db_models  # noqa: F401
from app.models.database import Base
from check_schema import report_schema
from init_local_db import main as init_local_db


class SchemaReportTests(unittest.TestCase):
    def test_local_initializer_rejects_postgresql_before_ddl(self):
        fake_engine = SimpleNamespace(dialect=SimpleNamespace(name="postgresql"))
        with patch("init_local_db.engine", fake_engine), patch.object(Base.metadata, "create_all") as create_all:
            with self.assertRaises(SystemExit):
                init_local_db()
            create_all.assert_not_called()

    def test_detects_missing_column_without_modifying_database(self):
        engine = create_engine("sqlite:///:memory:")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE products DROP COLUMN deleted_at"))
        with engine.connect() as connection, contextlib.redirect_stdout(io.StringIO()):
            differences = report_schema(connection)
        self.assertIn("products.deleted_at: column missing", differences)
        with engine.connect() as connection:
            columns = connection.execute(text("PRAGMA table_info(products)")).all()
        self.assertNotIn("deleted_at", [column[1] for column in columns])


if __name__ == "__main__":
    unittest.main()
