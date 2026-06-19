import json
import xml.etree.ElementTree as ET

from models import Order, OrderItem
from logger_config import get_logger

log = get_logger()


def export_orders(orders, filename):
    if filename.lower().endswith(".json"):
        export_json(orders, filename)
    elif filename.lower().endswith(".xml"):
        export_xml(orders, filename)
    else:
        raise Exception("Неизвестный формат файла (нужен .json или .xml)")
    log.info("Экспортировано %s заказов в %s", len(orders), filename)


def import_orders(filename):
    if filename.lower().endswith(".json"):
        orders = import_json(filename)
    elif filename.lower().endswith(".xml"):
        orders = import_xml(filename)
    else:
        raise Exception("Неизвестный формат файла (нужен .json или .xml)")
    log.info("Импортировано %s заказов из %s", len(orders), filename)
    return orders


def export_json(orders, filename):
    data = [o.to_dict() for o in orders]
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def import_json(filename):
    with open(filename, "r", encoding="utf-8") as f:
        data = json.load(f)

    orders = []
    for d in data:
        if "customer_id" not in d or "status" not in d:
            raise Exception("В файле неправильный формат заказа")
        items = []
        for it in d.get("items", []):
            items.append(OrderItem(it["product_name"], int(it["quantity"]), float(it["price"])))
        o = Order(
            d["customer_id"], d["order_date"], d["status"],
            items=items, total=d.get("total"), id=d.get("id"),
        )
        orders.append(o)
    return orders


def export_xml(orders, filename):
    root = ET.Element("orders")
    for o in orders:
        order_el = ET.SubElement(root, "order")
        order_el.set("id", str(o.id))
        ET.SubElement(order_el, "customer_id").text = str(o.customer_id)
        ET.SubElement(order_el, "order_date").text = str(o.order_date)
        ET.SubElement(order_el, "status").text = o.status
        ET.SubElement(order_el, "total").text = str(o.total)
        items_el = ET.SubElement(order_el, "items")
        for it in o.items:
            item_el = ET.SubElement(items_el, "item")
            ET.SubElement(item_el, "product_name").text = it.product_name
            ET.SubElement(item_el, "quantity").text = str(it.quantity)
            ET.SubElement(item_el, "price").text = str(it.price)

    tree = ET.ElementTree(root)
    tree.write(filename, encoding="utf-8", xml_declaration=True)


def import_xml(filename):
    tree = ET.parse(filename)
    root = tree.getroot()

    orders = []
    for order_el in root.findall("order"):
        customer_id = order_el.find("customer_id")
        status = order_el.find("status")
        if customer_id is None or status is None:
            raise Exception("В XML неправильный формат заказа")

        items = []
        items_el = order_el.find("items")
        if items_el is not None:
            for item_el in items_el.findall("item"):
                items.append(OrderItem(
                    item_el.find("product_name").text,
                    int(item_el.find("quantity").text),
                    float(item_el.find("price").text),
                ))

        order_date = order_el.find("order_date").text
        total_el = order_el.find("total")
        total = float(total_el.text) if total_el is not None else None
        order_id = order_el.get("id")

        o = Order(
            int(customer_id.text), order_date, status.text,
            items=items, total=total,
            id=int(order_id) if order_id else None,
        )
        orders.append(o)
    return orders
