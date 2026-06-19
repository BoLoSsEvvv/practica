from models import Customer, Order, OrderItem


def test_customer_to_dict():
    c = Customer("Петя", "+7999", "Москва", id=5)
    d = c.to_dict()
    assert d["name"] == "Петя"
    assert d["id"] == 5
    assert d["phone"] == "+7999"


def test_order_calc_total():
    items = [OrderItem("Пицца", 2, 500), OrderItem("Кола", 3, 100)]
    o = Order(1, "2025-01-01", "новый", items=items)
    assert o.total == 1300


def test_order_empty_total():
    o = Order(1, "2025-01-01", "новый")
    assert o.total == 0


def test_order_to_dict():
    items = [OrderItem("Суши", 1, 1000)]
    o = Order(2, "2025-02-02", "выполнен", items=items, id=10)
    d = o.to_dict()
    assert d["id"] == 10
    assert d["status"] == "выполнен"
    assert len(d["items"]) == 1
    assert d["items"][0]["product_name"] == "Суши"
