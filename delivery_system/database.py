import sqlite3
import os

from models import Customer, Order, OrderItem, STATUSES
from logger_config import get_logger

log = get_logger()


class Database:
    def __init__(self, db_path=None):
        if db_path is None:
            data_dir = os.path.join(os.path.dirname(__file__), "data")
            if not os.path.exists(data_dir):
                os.makedirs(data_dir)
            db_path = os.path.join(data_dir, "delivery.db")

        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.create_tables()

    def create_tables(self):
        cur = self.conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT,
                address TEXT
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER REFERENCES customers(id) ON DELETE RESTRICT,
                order_date TEXT NOT NULL,
                status TEXT CHECK(status IN ('новый','в доставке','выполнен','отменён')),
                total REAL NOT NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER REFERENCES orders(id),
                product_name TEXT,
                quantity INTEGER,
                price REAL
            )
        """)
        self.conn.commit()

    def add_customer(self, customer):
        cur = self.conn.cursor()
        cur.execute(
            "INSERT INTO customers (name, phone, address) VALUES (?, ?, ?)",
            (customer.name, customer.phone, customer.address),
        )
        self.conn.commit()
        customer.id = cur.lastrowid
        log.info("Добавлен клиент: %s", customer.name)
        return customer.id

    def get_customers(self):
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM customers ORDER BY id")
        rows = cur.fetchall()
        result = []
        for r in rows:
            result.append(Customer(r["name"], r["phone"], r["address"], r["id"]))
        return result

    def get_customer(self, customer_id):
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM customers WHERE id = ?", (customer_id,))
        r = cur.fetchone()
        if r is None:
            return None
        return Customer(r["name"], r["phone"], r["address"], r["id"])

    def update_customer(self, customer):
        cur = self.conn.cursor()
        cur.execute(
            "UPDATE customers SET name=?, phone=?, address=? WHERE id=?",
            (customer.name, customer.phone, customer.address, customer.id),
        )
        self.conn.commit()
        log.info("Обновлен клиент #%s", customer.id)

    def delete_customer(self, customer_id):
        cur = self.conn.cursor()
        cur.execute("SELECT COUNT(*) FROM orders WHERE customer_id=?", (customer_id,))
        count = cur.fetchone()[0]
        if count > 0:
            log.warning("Нельзя удалить клиента #%s - есть заказы", customer_id)
            raise Exception("Нельзя удалить клиента, у него есть заказы!")
        cur.execute("DELETE FROM customers WHERE id=?", (customer_id,))
        self.conn.commit()
        log.info("Удален клиент #%s", customer_id)

    def add_order(self, order):
        cur = self.conn.cursor()
        order.total = order.calc_total()
        cur.execute(
            "INSERT INTO orders (customer_id, order_date, status, total) VALUES (?, ?, ?, ?)",
            (order.customer_id, order.order_date, order.status, order.total),
        )
        order.id = cur.lastrowid
        for it in order.items:
            cur.execute(
                "INSERT INTO order_items (order_id, product_name, quantity, price) VALUES (?, ?, ?, ?)",
                (order.id, it.product_name, it.quantity, it.price),
            )
        self.conn.commit()
        log.info("Добавлен заказ #%s", order.id)
        return order.id

    def _load_items(self, order_id):
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM order_items WHERE order_id=?", (order_id,))
        items = []
        for r in cur.fetchall():
            items.append(OrderItem(r["product_name"], r["quantity"], r["price"]))
        return items

    def get_orders(self, status=None, date_from=None, date_to=None):
        query = "SELECT * FROM orders WHERE 1=1"
        params = []
        if status:
            query += " AND status=?"
            params.append(status)
        if date_from:
            query += " AND order_date >= ?"
            params.append(date_from)
        if date_to:
            query += " AND order_date <= ?"
            params.append(date_to)
        query += " ORDER BY order_date"

        cur = self.conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        orders = []
        for r in rows:
            items = self._load_items(r["id"])
            o = Order(
                r["customer_id"], r["order_date"], r["status"],
                items=items, total=r["total"], id=r["id"],
            )
            orders.append(o)
        return orders

    def get_order(self, order_id):
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM orders WHERE id=?", (order_id,))
        r = cur.fetchone()
        if r is None:
            return None
        items = self._load_items(order_id)
        return Order(
            r["customer_id"], r["order_date"], r["status"],
            items=items, total=r["total"], id=r["id"],
        )

    def update_order(self, order):
        cur = self.conn.cursor()
        order.total = order.calc_total()
        cur.execute(
            "UPDATE orders SET customer_id=?, order_date=?, status=?, total=? WHERE id=?",
            (order.customer_id, order.order_date, order.status, order.total, order.id),
        )
        cur.execute("DELETE FROM order_items WHERE order_id=?", (order.id,))
        for it in order.items:
            cur.execute(
                "INSERT INTO order_items (order_id, product_name, quantity, price) VALUES (?, ?, ?, ?)",
                (order.id, it.product_name, it.quantity, it.price),
            )
        self.conn.commit()
        log.info("Обновлен заказ #%s", order.id)

    def delete_order(self, order_id):
        cur = self.conn.cursor()
        cur.execute("DELETE FROM order_items WHERE order_id=?", (order_id,))
        cur.execute("DELETE FROM orders WHERE id=?", (order_id,))
        self.conn.commit()
        log.info("Удален заказ #%s", order_id)

    def count_by_status(self):
        cur = self.conn.cursor()
        result = {}
        for st in STATUSES:
            cur.execute("SELECT COUNT(*) FROM orders WHERE status=?", (st,))
            result[st] = cur.fetchone()[0]
        return result

    def top_customers(self, limit=3):
        cur = self.conn.cursor()
        cur.execute("""
            SELECT c.name, SUM(o.total) as summa
            FROM orders o
            JOIN customers c ON c.id = o.customer_id
            GROUP BY o.customer_id
            ORDER BY summa DESC
            LIMIT ?
        """, (limit,))
        result = []
        for r in cur.fetchall():
            result.append((r["name"], r["summa"]))
        return result

    def revenue(self, date_from=None, date_to=None):
        query = "SELECT SUM(total) FROM orders WHERE 1=1"
        params = []
        if date_from:
            query += " AND order_date >= ?"
            params.append(date_from)
        if date_to:
            query += " AND order_date <= ?"
            params.append(date_to)
        cur = self.conn.cursor()
        cur.execute(query, params)
        res = cur.fetchone()[0]
        if res is None:
            return 0
        return res

    def close(self):
        self.conn.close()
