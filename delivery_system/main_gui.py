import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime

from database import Database
from data_export import export_orders, import_orders
from models import Order, OrderItem, Customer, STATUSES
from logger_config import get_logger

log = get_logger()


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Быстрая доставка - учет заказов")
        self.root.geometry("800x500")

        self.db = Database()

        if not self.db.get_customers():
            self.db.add_customer(Customer("Иван Иванов", "+70000000000", "ул. Пушкина 1"))

        self.build_ui()
        self.refresh_orders()

    def build_ui(self):
        top_frame = tk.Frame(self.root)
        top_frame.pack(fill="x", padx=5, pady=5)

        tk.Label(top_frame, text="Фильтр по статусу:").pack(side="left")
        self.filter_var = tk.StringVar()
        self.filter_combo = ttk.Combobox(
            top_frame, textvariable=self.filter_var,
            values=["все"] + STATUSES, state="readonly", width=15,
        )
        self.filter_combo.set("все")
        self.filter_combo.pack(side="left", padx=5)
        self.filter_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_orders())

        tk.Label(top_frame, text="Формат экспорта:").pack(side="left", padx=(20, 0))
        self.format_var = tk.StringVar(value="json")
        ttk.Combobox(
            top_frame, textvariable=self.format_var,
            values=["json", "xml"], state="readonly", width=6,
        ).pack(side="left", padx=5)

        columns = ("id", "date", "customer", "status", "total")
        self.tree = ttk.Treeview(self.root, columns=columns, show="headings")
        self.tree.heading("id", text="ID")
        self.tree.heading("date", text="Дата")
        self.tree.heading("customer", text="Клиент")
        self.tree.heading("status", text="Статус")
        self.tree.heading("total", text="Сумма")
        self.tree.column("id", width=40)
        self.tree.column("total", width=80)
        self.tree.pack(fill="both", expand=True, padx=5, pady=5)

        btn_frame = tk.Frame(self.root)
        btn_frame.pack(fill="x", padx=5, pady=5)

        tk.Button(btn_frame, text="Добавить", command=self.add_order).pack(side="left", padx=2)
        tk.Button(btn_frame, text="Редактировать", command=self.edit_order).pack(side="left", padx=2)
        tk.Button(btn_frame, text="Удалить", command=self.delete_order).pack(side="left", padx=2)
        tk.Button(btn_frame, text="Показать отчёт", command=self.show_report).pack(side="left", padx=2)
        tk.Button(btn_frame, text="Экспорт", command=self.export).pack(side="left", padx=2)
        tk.Button(btn_frame, text="Импорт", command=self.do_import).pack(side="left", padx=2)

    def refresh_orders(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        status = self.filter_var.get()
        if status == "все":
            status = None

        orders = self.db.get_orders(status=status)
        for o in orders:
            customer = self.db.get_customer(o.customer_id)
            cust_name = customer.name if customer else "?"
            self.tree.insert(
                "", "end",
                values=(o.id, o.order_date, cust_name, o.status, o.total),
            )

    def get_selected_id(self):
        sel = self.tree.selection()
        if not sel:
            return None
        values = self.tree.item(sel[0])["values"]
        return values[0]

    def add_order(self):
        OrderForm(self.root, self.db, on_save=self.refresh_orders)

    def edit_order(self):
        order_id = self.get_selected_id()
        if order_id is None:
            messagebox.showwarning("Внимание", "Выберите заказ для редактирования")
            return
        order = self.db.get_order(order_id)
        OrderForm(self.root, self.db, order=order, on_save=self.refresh_orders)

    def delete_order(self):
        order_id = self.get_selected_id()
        if order_id is None:
            messagebox.showwarning("Внимание", "Выберите заказ для удаления")
            return
        if messagebox.askyesno("Удаление", "Удалить заказ #{}?".format(order_id)):
            self.db.delete_order(order_id)
            self.refresh_orders()

    def show_report(self):
        win = tk.Toplevel(self.root)
        win.title("Отчёт")
        win.geometry("400x350")

        text = tk.Text(win, wrap="word")
        text.pack(fill="both", expand=True, padx=5, pady=5)

        text.insert("end", "===== ОТЧЁТ =====\n\n")

        text.insert("end", "Заказы по статусам:\n")
        for status, c in self.db.count_by_status().items():
            text.insert("end", "  {} - {}\n".format(status, c))

        text.insert("end", "\nТоп-3 клиента:\n")
        top = self.db.top_customers(3)
        if not top:
            text.insert("end", "  (нет данных)\n")
        else:
            i = 1
            for name, summa in top:
                text.insert("end", "  {}. {} - {} руб.\n".format(i, name, summa))
                i += 1

        text.insert("end", "\nОбщая выручка: {} руб.\n".format(self.db.revenue()))
        text.config(state="disabled")

    def export(self):
        fmt = self.format_var.get()
        filename = filedialog.asksaveasfilename(
            defaultextension="." + fmt,
            filetypes=[(fmt.upper(), "*." + fmt)],
        )
        if not filename:
            return
        orders = self.db.get_orders()
        export_orders(orders, filename)
        messagebox.showinfo("Экспорт", "Сохранено {} заказов".format(len(orders)))

    def do_import(self):
        filename = filedialog.askopenfilename(
            filetypes=[("JSON/XML", "*.json *.xml")],
        )
        if not filename:
            return
        try:
            orders = import_orders(filename)
        except Exception as e:
            messagebox.showerror("Ошибка", "Не удалось импортировать: {}".format(e))
            return
        count = 0
        for o in orders:
            if self.db.get_customer(o.customer_id) is None:
                continue
            o.id = None
            self.db.add_order(o)
            count += 1
        self.refresh_orders()
        messagebox.showinfo("Импорт", "Импортировано {} заказов".format(count))


class OrderForm:
    def __init__(self, parent, db, order=None, on_save=None):
        self.db = db
        self.order = order
        self.on_save = on_save

        self.win = tk.Toplevel(parent)
        self.win.title("Заказ")
        self.win.geometry("400x400")

        tk.Label(self.win, text="Клиент:").pack(anchor="w", padx=5)
        self.customers = self.db.get_customers()
        cust_names = ["{} - {}".format(c.id, c.name) for c in self.customers]
        self.customer_var = tk.StringVar()
        self.customer_combo = ttk.Combobox(
            self.win, textvariable=self.customer_var,
            values=cust_names, state="readonly",
        )
        self.customer_combo.pack(fill="x", padx=5)

        tk.Label(self.win, text="Дата (ГГГГ-ММ-ДД):").pack(anchor="w", padx=5)
        self.date_entry = tk.Entry(self.win)
        self.date_entry.pack(fill="x", padx=5)

        tk.Label(self.win, text="Статус:").pack(anchor="w", padx=5)
        self.status_var = tk.StringVar()
        ttk.Combobox(
            self.win, textvariable=self.status_var,
            values=STATUSES, state="readonly",
        ).pack(fill="x", padx=5)

        tk.Label(self.win, text="Товары (название;кол-во;цена, по строке):").pack(anchor="w", padx=5)
        self.items_text = tk.Text(self.win, height=8)
        self.items_text.pack(fill="both", expand=True, padx=5)

        tk.Button(self.win, text="Сохранить", command=self.save).pack(pady=5)

        if order:
            self.fill_form()
        else:
            if cust_names:
                self.customer_combo.set(cust_names[0])
            self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
            self.status_var.set("новый")

    def fill_form(self):
        for i, c in enumerate(self.customers):
            if c.id == self.order.customer_id:
                self.customer_combo.current(i)
        self.date_entry.insert(0, self.order.order_date)
        self.status_var.set(self.order.status)
        lines = []
        for it in self.order.items:
            lines.append("{};{};{}".format(it.product_name, it.quantity, it.price))
        self.items_text.insert("1.0", "\n".join(lines))

    def parse_items(self):
        items = []
        text = self.items_text.get("1.0", "end").strip()
        for line in text.split("\n"):
            line = line.strip()
            if not line:
                continue
            parts = line.split(";")
            if len(parts) != 3:
                raise Exception("Неправильная строка товара: " + line)
            name = parts[0].strip()
            qty = int(parts[1].strip())
            price = float(parts[2].strip())
            items.append(OrderItem(name, qty, price))
        return items

    def save(self):
        try:
            if not self.customer_var.get():
                raise Exception("Выберите клиента")
            customer_id = int(self.customer_var.get().split(" - ")[0])
            date = self.date_entry.get().strip()
            status = self.status_var.get()
            items = self.parse_items()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
            return

        if self.order:
            self.order.customer_id = customer_id
            self.order.order_date = date
            self.order.status = status
            self.order.items = items
            self.db.update_order(self.order)
        else:
            o = Order(customer_id, date, status, items=items)
            self.db.add_order(o)

        if self.on_save:
            self.on_save()
        self.win.destroy()


root = tk.Tk()
App(root)
root.mainloop()
