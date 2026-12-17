"""Create and fill the sample supply chain database. Run: python -m app.seed"""
import random
from datetime import date, timedelta

from sqlalchemy import create_engine, text

from .config import settings

DDL = [
    "DROP TABLE IF EXISTS shipments, orders, inventory, products, suppliers",
    """CREATE TABLE suppliers(id INT PRIMARY KEY, name VARCHAR(80), country VARCHAR(40), lead_time_days INT)""",
    """CREATE TABLE products(id INT PRIMARY KEY, sku VARCHAR(20), name VARCHAR(80), category VARCHAR(40),
       unit_cost DECIMAL(10,2), supplier_id INT, FOREIGN KEY(supplier_id) REFERENCES suppliers(id))""",
    """CREATE TABLE inventory(product_id INT PRIMARY KEY, warehouse VARCHAR(40), quantity INT, reorder_level INT,
       FOREIGN KEY(product_id) REFERENCES products(id))""",
    """CREATE TABLE orders(id INT PRIMARY KEY, customer VARCHAR(60), product_id INT, quantity INT, order_date DATE,
       status VARCHAR(20), region VARCHAR(20), FOREIGN KEY(product_id) REFERENCES products(id))""",
    """CREATE TABLE shipments(id INT PRIMARY KEY, order_id INT, carrier VARCHAR(40), ship_date DATE,
       delivery_date DATE, status VARCHAR(20), FOREIGN KEY(order_id) REFERENCES orders(id))""",
]

def main() -> None:
    rnd = random.Random(42)  # fixed seed: the same data every run
    countries = ["India", "China", "Germany", "Vietnam", "Mexico", "USA"]
    suppliers = [(i, f"Supplier {i}", rnd.choice(countries), rnd.randint(3, 40)) for i in range(1, 13)]
    cats = ["Electronics", "Packaging", "Apparel", "Machinery", "Food"]
    products = [(i, f"SKU-{i:04d}", f"Product {i}", rnd.choice(cats), round(rnd.uniform(2, 300), 2), rnd.randint(1, 12))
                for i in range(1, 61)]
    inventory = []
    for p in products:
        level = rnd.randint(20, 100)
        inventory.append((p[0], rnd.choice(["Hyderabad", "Mumbai", "Chennai"]), rnd.randint(0, 300), level))
    orders, shipments = [], []
    carriers, regions = ["BlueDart", "Delhivery", "DHL", "FedEx"], ["North", "South", "East", "West"]
    for i in range(1, 1501):
        d = date(2026, 1, 1) + timedelta(days=rnd.randint(0, 340))
        status = rnd.choices(["delivered", "shipped", "pending", "cancelled"], [70, 12, 10, 8])[0]
        orders.append((i, f"Customer {rnd.randint(1, 80)}", rnd.randint(1, 60), rnd.randint(1, 50), d, status, rnd.choice(regions)))
        if status in ("delivered", "shipped"):
            ship = d + timedelta(days=rnd.randint(1, 4))
            deliver = ship + timedelta(days=rnd.randint(1, 9)) if status == "delivered" else None
            shipments.append((len(shipments) + 1, i, rnd.choice(carriers), ship, deliver, "delivered" if deliver else "in transit"))
    engine = create_engine(settings.admin_url)
    with engine.begin() as con:
        for stmt in DDL:
            con.execute(text(stmt))
        for table, rows in [("suppliers", suppliers), ("products", products), ("inventory", inventory),
                            ("orders", orders), ("shipments", shipments)]:
            marks = ",".join(f":c{n}" for n in range(len(rows[0])))
            con.execute(text(f"INSERT INTO {table} VALUES({marks})"),
                        [{f"c{n}": v for n, v in enumerate(r)} for r in rows])
    print(f"seeded {len(suppliers)} suppliers, {len(products)} products, {len(orders)} orders, {len(shipments)} shipments")

if __name__ == "__main__":
    main()
