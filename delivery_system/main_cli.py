import argparse
from datetime import datetime, timedelta

from database import Database
from data_export import export_orders, import_orders
from logger_config import get_logger

log = get_logger()


def get_period_dates(period):
    today = datetime.now()
    if period == "day":
        date_from = today - timedelta(days=1)
    elif period == "week":
        date_from = today - timedelta(days=7)
    elif period == "month":
        date_from = today - timedelta(days=30)
    else:
        date_from = None
    if date_from is None:
        return None
    return date_from.strftime("%Y-%m-%d")


def do_report(db, period):
    print("===== ОТЧЕТ =====")

    print("\nЗаказы по статусам:")
    counts = db.count_by_status()
    for status, c in counts.items():
        print("  {} - {}".format(status, c))

    print("\nТоп-3 клиента по сумме заказов:")
    top = db.top_customers(3)
    if not top:
        print("  (пока нет данных)")
    else:
        i = 1
        for name, summa in top:
            print("  {}. {} - {} руб.".format(i, name, summa))
            i += 1

    date_from = get_period_dates(period)
    rev = db.revenue(date_from=date_from)
    print("\nВыручка за период ({}): {} руб.".format(period, rev))


def do_export(db, filename):
    orders = db.get_orders()
    export_orders(orders, filename)
    print("Экспортировано {} заказов в файл {}".format(len(orders), filename))


def do_import(db, filename):
    orders = import_orders(filename)
    count = 0
    for o in orders:
        if db.get_customer(o.customer_id) is None:
            print("Пропускаю заказ - нет клиента с id {}".format(o.customer_id))
            continue
        o.id = None
        db.add_order(o)
        count += 1
    print("Импортировано {} заказов из файла {}".format(count, filename))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Система учета заказов 'Быстрая доставка'")
    subparsers = parser.add_subparsers(dest="command")

    report_parser = subparsers.add_parser("report", help="Показать отчет")
    report_parser.add_argument(
        "--period", default="month",
        choices=["day", "week", "month"],
        help="Период для выручки",
    )

    export_parser = subparsers.add_parser("export", help="Экспорт заказов")
    export_parser.add_argument("--file", required=True, help="Имя файла (.json или .xml)")

    import_parser = subparsers.add_parser("import", help="Импорт заказов")
    import_parser.add_argument("--file", required=True, help="Имя файла (.json или .xml)")

    args = parser.parse_args()

    db = Database()

    if args.command == "report":
        do_report(db, args.period)
    elif args.command == "export":
        do_export(db, args.file)
    elif args.command == "import":
        do_import(db, args.file)
    else:
        parser.print_help()

    db.close()
