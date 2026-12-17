from datetime import date, datetime
from decimal import Decimal
from functools import lru_cache

from sqlalchemy import create_engine, text

from .config import settings


@lru_cache
def engine():
    return create_engine(settings.readonly_url, pool_pre_ping=True, pool_size=5)

def schema_text() -> tuple[str, set[str]]:
    """Describe tables from information_schema so the prompt always matches the real database."""
    sql = text("SELECT table_name, column_name, column_type FROM information_schema.columns "
               "WHERE table_schema = DATABASE() ORDER BY table_name, ordinal_position")
    tables: dict[str, list[str]] = {}
    with engine().connect() as con:
        for table, column, ctype in con.execute(sql):
            tables.setdefault(table, []).append(f"{column} {ctype}")
    return "\n".join(f"{t}({', '.join(c)})" for t, c in tables.items()), {t.lower() for t in tables}

def _plain(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, date | datetime):
        return value.isoformat()
    return value

def run(sql: str) -> tuple[list[str], list[list]]:
    with engine().connect() as con:
        con.execute(text("SET SESSION TRANSACTION READ ONLY"))
        con.execute(text(f"SET SESSION MAX_EXECUTION_TIME={int(settings.query_timeout_ms)}"))
        result = con.execute(text(sql))
        return list(result.keys()), [[_plain(v) for v in row] for row in result.fetchall()]
