import os

import main_cli
from database import Database
from models import Customer, Order, OrderItem


def make_db_with_data():
    db = Database(db_path=":memory:")
    c = Customer("Иван", "+7", "адрес")
    db.add_customer(c)
    db.add_order(Order(c.id, "2025-01-01", "новый", items=[OrderItem("Пицца", 1, 500)]))
    return db, c


def test_get_period_dates():
    assert main_cli.get_period_dates("day") is not None
    assert main_cli.get_period_dates("week") is not None
    assert main_cli.get_period_dates("month") is not None
    assert main_cli.get_period_dates("all") is None


def test_do_report_runs(capsys):
    db, c = make_db_with_data()
    main_cli.do_report(db, "month")
    out = capsys.readouterr().out
    assert "ОТЧЕТ" in out
    assert "Иван" in out
    db.close()


def test_do_export_and_import(tmp_path, capsys):
    db, c = make_db_with_data()
    filename = os.path.join(str(tmp_path), "out.json")
    main_cli.do_export(db, filename)
    assert os.path.exists(filename)

    main_cli.do_import(db, filename)
    out = capsys.readouterr().out
    assert "Импортировано" in out
    db.close()
