"""Initialize or upgrade a local SQLite database explicitly."""
from sqlalchemy import inspect, text

from app.models import db_models  # noqa: F401
from app.models.database import Base, engine


def main():
    if engine.dialect.name != "sqlite":
        raise SystemExit("Local initialization is restricted to SQLite. Use migrations for PostgreSQL.")

    Base.metadata.create_all(bind=engine)
    additions = {
        "users": {
            "auth_user_id": "VARCHAR", "full_name": "VARCHAR", "restaurant_id": "INTEGER",
        },
        "restaurants": {
            "is_active": "BOOLEAN DEFAULT FALSE", "description": "VARCHAR", "logo_url": "VARCHAR",
        },
        "products": {
            "restaurant_id": "INTEGER", "image_url": "VARCHAR", "category": "VARCHAR",
            "deleted_at": "TIMESTAMP",
        },
        "orders": {
            "restaurant_id": "INTEGER", "tracking_token": "VARCHAR",
            "payment_status": "VARCHAR DEFAULT 'pending'", "payment_method": "VARCHAR",
            "customer_confirmed": "BOOLEAN DEFAULT FALSE", "next_transition_at": "TIMESTAMP",
            "updated_at": "TIMESTAMP",
        },
        "order_items": {
            "restaurant_id": "INTEGER", "product_name": "VARCHAR", "unit_price": "FLOAT",
        },
        "conversation_states": {
            "restaurant_id": "INTEGER", "session_id": "VARCHAR", "messages_json": "TEXT DEFAULT '[]'",
            "assigned_staff_id": "INTEGER", "needs_human": "BOOLEAN DEFAULT FALSE",
            "handoff_reason": "VARCHAR",
        },
    }
    with engine.begin() as connection:
        inspector = inspect(connection)
        for table, definitions in additions.items():
            columns = {column["name"] for column in inspector.get_columns(table)}
            for name, definition in definitions.items():
                if name not in columns:
                    connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {definition}"))
    print("Local SQLite schema initialized.")


if __name__ == "__main__":
    main()
