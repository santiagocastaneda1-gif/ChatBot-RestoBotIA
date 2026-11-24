"""Report model/database schema differences without changing the database."""
from sqlalchemy import inspect

from app.models import db_models  # noqa: F401
from app.models.database import Base, engine


def report_schema(connection):
    inspector = inspect(connection)
    dialect = connection.dialect
    differences = []
    schema = "public" if dialect.name == "postgresql" else None
    for table in Base.metadata.sorted_tables:
        name = table.name
        if not inspector.has_table(name, schema=schema):
            differences.append(f"{name}: table missing")
            continue

        actual_columns = {column["name"]: column for column in inspector.get_columns(name, schema=schema)}
        for column in table.columns:
            actual = actual_columns.pop(column.name, None)
            if actual is None:
                differences.append(f"{name}.{column.name}: column missing")
                continue
            expected_type = column.type.compile(dialect=dialect).upper()
            actual_type = actual["type"].compile(dialect=dialect).upper()
            if expected_type != actual_type:
                differences.append(f"{name}.{column.name}: model type {expected_type}; database type {actual_type}")
            if column.nullable != actual["nullable"]:
                differences.append(
                    f"{name}.{column.name}: model nullable={column.nullable}; "
                    f"database nullable={actual['nullable']}"
                )
            expected_default = str(column.server_default.arg) if column.server_default is not None else None
            if expected_default != actual.get("default"):
                differences.append(
                    f"{name}.{column.name}: model server default={expected_default}; "
                    f"database server default={actual.get('default')}"
                )
        for extra in sorted(actual_columns):
            differences.append(f"{name}.{extra}: extra database column")

        expected_pk = tuple(column.name for column in table.primary_key.columns)
        actual_pk = tuple(inspector.get_pk_constraint(name, schema=schema)["constrained_columns"] or ())
        if expected_pk != actual_pk:
            differences.append(f"{name}: model primary key={expected_pk}; database primary key={actual_pk}")

        expected_fk = {
            (tuple(element.parent.name for element in constraint.elements),
             constraint.referred_table.schema or schema,
             constraint.referred_table.name,
             tuple(element.column.name for element in constraint.elements),
             (constraint.ondelete or "NO ACTION").upper())
            for constraint in table.foreign_key_constraints
        }
        actual_fk = {
            (tuple(item["constrained_columns"]), item["referred_schema"] or schema,
             item["referred_table"], tuple(item["referred_columns"]),
             (item.get("options", {}).get("ondelete") or "NO ACTION").upper())
            for item in inspector.get_foreign_keys(name, schema=schema)
        }
        for item in sorted(expected_fk - actual_fk):
            differences.append(f"{name}: model foreign key missing in database: {item}")
        for item in sorted(actual_fk - expected_fk):
            differences.append(f"{name}: extra database foreign key: {item}")

        print(f"{name}: model unique constraints={[str(item) for item in table.constraints if item.__class__.__name__ == 'UniqueConstraint']}")
        print(f"{name}: model indexes={[str(item) for item in table.indexes]}")
        print(f"{name}: database unique constraints={inspector.get_unique_constraints(name, schema=schema)}")
        print(f"{name}: database indexes={inspector.get_indexes(name, schema=schema)}")
    return differences


def main():
    with engine.connect() as connection:
        differences = report_schema(connection)
    print("\nDifferences (type and default aliases may require manual review):")
    for difference in differences:
        print(f"- {difference}")
    if not differences:
        print("- None in checked columns, primary keys and foreign keys.")
    print("Review the reported indexes and unique constraints separately; RLS is not checked.")


if __name__ == "__main__":
    main()
