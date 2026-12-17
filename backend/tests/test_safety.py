import pytest

from app.safety import UnsafeSQL, validate

TABLES = {"orders", "products", "suppliers", "inventory", "shipments"}

@pytest.mark.parametrize("sql", [
    "DROP TABLE orders",
    "DELETE FROM orders",
    "UPDATE orders SET quantity = 0",
    "SELECT 1; DROP TABLE orders",
    "SELECT * FROM orders INTO OUTFILE '/tmp/x'",
    "SELECT * FROM mysql.user",
    "SELECT * FROM information_schema.tables",
    "SELECT * FROM secrets",
    "SELECT SLEEP(30)",
    "SELECT LOAD_FILE('/etc/passwd')",
    "SELECT * FROM orders FOR UPDATE",
    "SHOW TABLES",
    "SELEC nonsense",
])
def test_rejects_unsafe(sql):
    with pytest.raises(UnsafeSQL):
        validate(sql, TABLES, 200)

def test_adds_and_caps_limit():
    assert validate("SELECT * FROM orders", TABLES, 200).endswith("LIMIT 200")
    assert validate("SELECT * FROM orders LIMIT 5", TABLES, 200).endswith("LIMIT 5")
    assert validate("SELECT * FROM orders LIMIT 99999", TABLES, 200).endswith("LIMIT 200")

def test_allows_joins_ctes_aggregates():
    sql = ("WITH t AS (SELECT product_id, SUM(quantity) q FROM orders GROUP BY product_id) "
           "SELECT p.name, t.q FROM t JOIN products p ON p.id = t.product_id ORDER BY t.q DESC")
    assert "LIMIT 200" in validate(sql, TABLES, 200)
