STATUSES = ["новый", "в доставке", "выполнен", "отменён"]


class Customer:
    def __init__(self, name, phone, address, id=None):
        self.id = id
        self.name = name
        self.phone = phone
        self.address = address

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "phone": self.phone,
            "address": self.address,
        }

    def __str__(self):
        return "Клиент #{}: {} ({})".format(self.id, self.name, self.phone)


class OrderItem:
    def __init__(self, product_name, quantity, price):
        self.product_name = product_name
        self.quantity = quantity
        self.price = price

    def to_dict(self):
        return {
            "product_name": self.product_name,
            "quantity": self.quantity,
            "price": self.price,
        }


class Order:
    def __init__(self, customer_id, order_date, status, items=None, total=None, id=None):
        self.id = id
        self.customer_id = customer_id
        self.order_date = order_date
        self.status = status
        self.items = items if items else []
        if total is None:
            self.total = self.calc_total()
        else:
            self.total = total

    def calc_total(self):
        s = 0
        for it in self.items:
            s = s + it.quantity * it.price
        return s

    def to_dict(self):
        return {
            "id": self.id,
            "customer_id": self.customer_id,
            "order_date": self.order_date,
            "status": self.status,
            "total": self.total,
            "items": [it.to_dict() for it in self.items],
        }

    def __str__(self):
        return "Заказ #{} от {} ({}) - {} руб.".format(
            self.id, self.order_date, self.status, self.total
        )
