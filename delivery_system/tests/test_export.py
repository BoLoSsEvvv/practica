import os

from data_export import export_orders, import_orders
from models import Order, OrderItem


def make_orders():
    o1 = Order(1, "2025-01-01", "новый", items=[OrderItem("Пицца", 2, 500)], id=1)
    o2 = Order(2, "2025-02-02", "выполнен", items=[OrderItem("Суши", 1, 1000)], id=2)
    return [o1, o2]


def test_export_import_json(tmp_path):
    filename = os.path.join(str(tmp_path), "orders.json")
    orders = make_orders()
    export_orders(orders, filename)
    assert os.path.exists(filename)

    loaded = import_orders(filename)
    assert len(loaded) == 2
    assert loaded[0].status == "новый"
    assert loaded[0].items[0].product_name == "Пицца"
    assert loaded[0].total == 1000


def test_export_import_xml(tmp_path):
    filename = os.path.join(str(tmp_path), "orders.xml")
    orders = make_orders()
    export_orders(orders, filename)
    assert os.path.exists(filename)

    loaded = import_orders(filename)
    assert len(loaded) == 2
    assert loaded[1].status == "выполнен"
    assert loaded[1].items[0].product_name == "Суши"


def test_wrong_format(tmp_path):
    filename = os.path.join(str(tmp_path), "orders.txt")
    try:
        export_orders(make_orders(), filename)
        assert False, "Должна была быть ошибка"
    except Exception:
        assert True
