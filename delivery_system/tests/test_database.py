import pytest

from database import Database
from models import Customer, Order, OrderItem


@pytest.fixture
def db():
    database = Database(db_path=":memory:")
    yield database
    database.close()


def test_add_and_get_customer(db):
    c = Customer("Маша", "+7111", "Питер")
    cid = db.add_customer(c)
    assert cid is not None
    loaded = db.get_customer(cid)
    assert loaded.name == "Маша"


def test_update_customer(db):
    c = Customer("Старое имя", "+7", "адрес")
    db.add_customer(c)
    c.name = "Новое имя"
    db.update_customer(c)
    loaded = db.get_customer(c.id)
    assert loaded.name == "Новое имя"


def test_delete_customer(db):
    c = Customer("Удалить меня", "+7", "адрес")
    db.add_customer(c)
    db.delete_customer(c.id)
    assert db.get_customer(c.id) is None


def test_cant_delete_customer_with_orders(db):
    c = Customer("Клиент", "+7", "адрес")
    db.add_customer(c)
    o = Order(c.id, "2025-01-01", "новый", items=[OrderItem("Товар", 1, 100)])
    db.add_order(o)
    with pytest.raises(Exception):
        db.delete_customer(c.id)


def test_add_order(db):
    c = Customer("Клиент", "+7", "адрес")
    db.add_customer(c)
    items = [OrderItem("Пицца", 2, 500)]
    o = Order(c.id, "2025-03-03", "новый", items=items)
    oid = db.add_order(o)
    loaded = db.get_order(oid)
    assert loaded.total == 1000
    assert len(loaded.items) == 1


def test_filter_orders_by_status(db):
    c = Customer("Клиент", "+7", "адрес")
    db.add_customer(c)
    db.add_order(Order(c.id, "2025-01-01", "новый", items=[OrderItem("a", 1, 10)]))
    db.add_order(Order(c.id, "2025-01-02", "выполнен", items=[OrderItem("b", 1, 20)]))
    new_orders = db.get_orders(status="новый")
    assert len(new_orders) == 1
    assert new_orders[0].status == "новый"


def test_count_by_status(db):
    c = Customer("Клиент", "+7", "адрес")
    db.add_customer(c)
    db.add_order(Order(c.id, "2025-01-01", "новый", items=[OrderItem("a", 1, 10)]))
    db.add_order(Order(c.id, "2025-01-02", "новый", items=[OrderItem("b", 1, 20)]))
    counts = db.count_by_status()
    assert counts["новый"] == 2
    assert counts["отменён"] == 0


def test_revenue(db):
    c = Customer("Клиент", "+7", "адрес")
    db.add_customer(c)
    db.add_order(Order(c.id, "2025-01-01", "новый", items=[OrderItem("a", 1, 100)]))
    db.add_order(Order(c.id, "2025-01-02", "новый", items=[OrderItem("b", 2, 50)]))
    assert db.revenue() == 200


def test_top_customers(db):
    c1 = Customer("Богатый", "+7", "адрес")
    c2 = Customer("Бедный", "+7", "адрес")
    db.add_customer(c1)
    db.add_customer(c2)
    db.add_order(Order(c1.id, "2025-01-01", "новый", items=[OrderItem("a", 1, 1000)]))
    db.add_order(Order(c2.id, "2025-01-01", "новый", items=[OrderItem("b", 1, 10)]))
    top = db.top_customers(3)
    assert top[0][0] == "Богатый"
