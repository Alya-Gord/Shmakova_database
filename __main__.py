import tkinter as tk
from tkinter import ttk, messagebox
import psycopg2
from psycopg2.extras import RealDictCursor
from prettytable import PrettyTable
import sys


class DatabaseManager:


    def __init__(self, dbname, user, password, host="localhost", port="5432"):
        try:
            self.conn = psycopg2.connect(
                dbname=dbname, user=user, password=password, host=host, port=port,
                client_encoding="utf8"
            )
            self.conn.autocommit = True
            self.cursor = self.conn.cursor(cursor_factory=RealDictCursor)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка подключения к БД:\n{e}")
            sys.exit(1)

    def close(self):
        if hasattr(self, 'cursor') and self.cursor:
            self.cursor.close()
        if hasattr(self, 'conn') and self.conn:
            self.conn.close()

    def get_publishers(self):
        self.cursor.execute("SELECT id, name, address, phone_number FROM publisher ORDER BY id;")
        return self.cursor.fetchall()

    def add_publisher(self, name, address, phone):
        query = "INSERT INTO publisher (name, address, phone_number) VALUES (%s, %s, %s);"
        self.cursor.execute(query, (name, address, phone))
        return self.cursor.rowcount

    def update_publisher_phone(self, pub_id, new_phone):
        query = "UPDATE publisher SET phone_number = %s WHERE id = %s;"
        self.cursor.execute(query, (new_phone, pub_id))
        return self.cursor.rowcount

    def delete_publisher(self, pub_id):
        query = "DELETE FROM publisher WHERE id = %s;"
        self.cursor.execute(query, (pub_id,))
        return self.cursor.rowcount


    def get_books(self):
        query = """
                SELECT b.id, b.title, b.genre, b.price, p.name AS publisher_name
                FROM book b
                         LEFT JOIN publisher p ON b.publisher_id = p.id
                ORDER BY b.id ASC; 
                """
        self.cursor.execute(query)
        return self.cursor.fetchall()

    def add_book(self, title, release_year, genre, price, publisher_id):
        query = """
                INSERT INTO book (title, release_year, genre, price, publisher_id)
                VALUES (%s, %s, %s, %s, %s); \
                """
        self.cursor.execute(query, (title, release_year, genre, price, publisher_id))
        return self.cursor.rowcount

    def delete_book(self, book_id):
        query = "DELETE FROM book WHERE id = %s;"
        self.cursor.execute(query, (book_id,))
        return self.cursor.rowcount

    def analytics_orders_by_date(self, start_date, end_date):
        query = """
                SELECT o.id, o.status, o.amount, o.date, u.full_name
                FROM "Order" o
                         JOIN "User" u ON o.user_id = u.id
                WHERE o.date BETWEEN %s AND %s
                ORDER BY o.date ASC; 
                """
        self.cursor.execute(query, (start_date, end_date))
        return self.cursor.fetchall()

    def analytics_sales_by_genre(self, genre):
        query = """
                SELECT b.title,
                       b.price,
                       COALESCE(SUM(bio.count_books), 0)              AS copies_sold,
                       COALESCE(SUM(bio.amount * bio.count_books), 0) AS total_revenue
                FROM book b
                         LEFT JOIN books_in_orders bio ON b.id = bio.book_id
                         LEFT JOIN "Order" o ON bio.order_id = o.id AND o.status != 'Отменен'
                WHERE b.genre ILIKE %s
                GROUP BY b.title, b.price
                ORDER BY total_revenue DESC; \
                """

        clean_genre = genre.strip()
        search_pattern = f'%{clean_genre}%'

        self.cursor.execute(query, (search_pattern,))
        results = self.cursor.fetchall()

        return results


class AppGUI:

    def __init__(self, root, db_manager):
        self.root = root
        self.db = db_manager
        self.root.title("Книжный интернет-магазин - Панель управления")
        self.root.geometry("1000x750")


        self.top_place = tk.Frame(self.root)
        self.top_place.pack(side=tk.TOP, fill=tk.X, padx=10, pady=10)

        # Поле для вывода таблиц
        self.bottom_place = tk.Frame(self.root)
        self.bottom_place.pack(side=tk.BOTTOM, fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.text_output = tk.Text(self.bottom_place, font=("Consolas", 10), bg="#2b2b2b", fg="#00ff00", wrap=tk.NONE)
        self.text_output.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        v_scroll = ttk.Scrollbar(self.bottom_place, orient=tk.VERTICAL, command=self.text_output.yview)
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.text_output.configure(yscrollcommand=v_scroll.set)

        # Панель кнопок

        self.create_buttons()
        self.out_msg("Система книжного магазина готова к работе.")

    def create_buttons(self):
        ttk.Button(self.top_place, text="Издательства (Read)", command=self.read_publishers).grid(row=0, column=0,
                                                                                                  padx=5, pady=5,
                                                                                                  sticky="ew")
        ttk.Button(self.top_place, text="Новое издательство (Create)", command=self.create_publisher).grid(row=0,
                                                                                                           column=1,
                                                                                                           padx=5,
                                                                                                           pady=5,
                                                                                                           sticky="ew")
        ttk.Button(self.top_place, text="Изменить телефон (Update)", command=self.update_publisher).grid(row=0,
                                                                                                         column=2,
                                                                                                         padx=5,
                                                                                                         pady=5,
                                                                                                         sticky="ew")
        ttk.Button(self.top_place, text="Удалить изд-во (Delete)", command=self.delete_publisher).grid(row=0,
                                                                                                       column=3,
                                                                                                       padx=5,
                                                                                                       pady=5,
                                                                                                       sticky="ew")

        ttk.Button(self.top_place, text="Книги (Read)", command=self.read_books).grid(row=1, column=0, padx=5,
                                                                                      pady=5, sticky="ew")
        ttk.Button(self.top_place, text="Добавить книгу (Create)", command=self.create_book).grid(row=1, column=1,
                                                                                                  padx=5, pady=5,
                                                                                                  sticky="ew")
        ttk.Button(self.top_place, text="Удалить книгу (Delete)", command=self.delete_book).grid(row=1, column=3,
                                                                                                 padx=5, pady=5,
                                                                                                 sticky="ew")

        ttk.Button(self.top_place, text="Аналитика: Заказы за период", command=self.analytics_orders).grid(row=2,
                                                                                                           column=0,
                                                                                                           columnspan=2,
                                                                                                           padx=5,
                                                                                                           pady=5,
                                                                                                           sticky="ew")
        ttk.Button(self.top_place, text="Аналитика: Топ книг по жанру", command=self.analytics_genre).grid(row=2,
                                                                                                           column=2,
                                                                                                           columnspan=2,
                                                                                                           padx=5,
                                                                                                           pady=5,
                                                                                                           sticky="ew")

        ttk.Button(self.top_place, text="Очистить экран", command=self.clear_output).grid(row=3, column=0,
                                                                                          columnspan=4, padx=5,
                                                                                          pady=10, sticky="ew")

        for i in range(4):
            self.top_place.columnconfigure(i, weight=1)

    def clear_output(self):
        self.text_output.delete(1.0, tk.END)

    def out_msg(self, msg):
        self.text_output.insert(tk.END, msg + "\n")
        self.text_output.see(tk.END)

    def format_and_print_table(self, data, columns, headers, title=""):
        self.clear_output()
        if not data:
            self.out_msg(f"=== {title} ===\nНет данных.")
            return

        table = PrettyTable(headers)
        table.align = "l"
        for row in data:
            table.add_row([row[col] if row[col] is not None else "-" for col in columns])

        self.out_msg(f"=== {title} ===\n")
        self.out_msg(table.get_string())

    def read_publishers(self):
        data = self.db.get_publishers()
        self.format_and_print_table(data, ['id', 'name', 'address', 'phone_number'],
                                    ['ID', 'Название', 'Адрес', 'Телефон'], "Издательства")

    def create_publisher(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Новое издательство")
        dialog.geometry("350x250")

        ttk.Label(dialog, text="Название:").pack(pady=2)
        e_name = ttk.Entry(dialog, width=40)
        e_name.pack()

        ttk.Label(dialog, text="Адрес:").pack(pady=2)
        e_address = ttk.Entry(dialog, width=40)
        e_address.pack()

        ttk.Label(dialog, text="Телефон:").pack(pady=2)
        e_phone = ttk.Entry(dialog, width=40)
        e_phone.pack()

        def save():
            name, addr, phone = e_name.get(), e_address.get(), e_phone.get()
            if not name:
                messagebox.showerror("Ошибка", "Имя обязательно!")
                return
            self.db.add_publisher(name, addr, phone)
            messagebox.showinfo("Успех", "Издательство добавлено!")
            dialog.destroy()
            self.read_publishers()

        ttk.Button(dialog, text="Сохранить", command=save).pack(pady=15)

    def update_publisher(self):
        pubs = self.db.get_publishers()
        dialog = tk.Toplevel(self.root)
        dialog.title("Обновить телефон")
        dialog.geometry("350x200")

        ttk.Label(dialog, text="Выберите издательство:").pack()
        combo = ttk.Combobox(dialog, values=[f"{p['id']} - {p['name']}" for p in pubs], state="readonly", width=35)
        combo.pack(pady=5)

        ttk.Label(dialog, text="Новый телефон:").pack()
        e_phone = ttk.Entry(dialog, width=38)
        e_phone.pack(pady=5)

        def save():
            if not combo.get(): return
            pub_id = int(combo.get().split(" - ")[0])
            self.db.update_publisher_phone(pub_id, e_phone.get())
            dialog.destroy()
            self.read_publishers()

        ttk.Button(dialog, text="Обновить", command=save).pack(pady=10)

    def delete_publisher(self):
        pubs = self.db.get_publishers()
        dialog = tk.Toplevel(self.root)
        dialog.title("Удалить издательство")
        dialog.geometry("350x150")

        combo = ttk.Combobox(dialog, values=[f"{p['id']} - {p['name']}" for p in pubs], state="readonly", width=35)
        combo.pack(pady=15)

        def delete():
            if not combo.get(): return
            pub_id = int(combo.get().split(" - ")[0])
            try:
                self.db.delete_publisher(pub_id)
                dialog.destroy()
                self.read_publishers()
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось удалить (возможно, привязаны книги):\n{e}")

        ttk.Button(dialog, text="Удалить", command=delete).pack()

    def read_books(self):
        data = self.db.get_books()
        self.format_and_print_table(data, ['id', 'title', 'genre', 'price', 'publisher_name'],
                                    ['ID', 'Название', 'Жанр', 'Цена', 'Издательство'], "Каталог книг")

    def create_book(self):
        pubs = self.db.get_publishers()
        dialog = tk.Toplevel(self.root)
        dialog.title("Добавить книгу")
        dialog.geometry("400x350")

        ttk.Label(dialog, text="Название:").pack()
        e_title = ttk.Entry(dialog, width=40)
        e_title.pack()

        ttk.Label(dialog, text="Год релиза:").pack()
        e_release_year = ttk.Entry(dialog, width=40)
        e_release_year.pack()

        ttk.Label(dialog, text="Жанр:").pack()
        e_genre = ttk.Entry(dialog, width=40)
        e_genre.pack()

        ttk.Label(dialog, text="Цена:").pack()
        e_price = ttk.Entry(dialog, width=40)
        e_price.pack()

        ttk.Label(dialog, text="Издательство:").pack()
        combo_pub = ttk.Combobox(dialog, values=[f"{p['id']} - {p['name']}" for p in pubs], state="readonly", width=38)
        combo_pub.pack(pady=5)

        def save():
            try:
                title, genre = e_title.get(), e_genre.get()
                release_year = int(e_release_year.get())
                price = float(e_price.get())
                pub_id = int(combo_pub.get().split(" - ")[0])
                # Временно задаем кол-во страниц и год заглушками для простоты интерфейса
                self.db.add_book(title, release_year, genre, price, pub_id)
                dialog.destroy()
                self.read_books()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

        ttk.Button(dialog, text="Сохранить", command=save).pack(pady=15)

    def delete_book(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Удалить книгу")
        ttk.Label(dialog, text="ID книги для удаления:").pack(pady=5)
        e_id = ttk.Entry(dialog);
        e_id.pack(pady=5)

        def delete():
            try:
                self.db.delete_book(int(e_id.get()))
                dialog.destroy()
                self.read_books()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

        ttk.Button(dialog, text="Удалить", command=delete).pack(pady=5)

    def analytics_orders(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Заказы за период")
        ttk.Label(dialog, text="С (ГГГГ-ММ-ДД):").pack()
        e_start = ttk.Entry(dialog);
        e_start.insert(0, "2023-01-01");
        e_start.pack()

        ttk.Label(dialog, text="По (ГГГГ-ММ-ДД):").pack()
        e_end = ttk.Entry(dialog);
        e_end.insert(0, "2026-12-31");
        e_end.pack()

        def show():
            data = self.db.analytics_orders_by_date(e_start.get(), e_end.get())
            self.format_and_print_table(data, ['id', 'status', 'amount', 'date', 'full_name'],
                                        ['№ Заказа', 'Статус', 'Сумма', 'Дата', 'Покупатель'], "Заказы за период")
            dialog.destroy()

        ttk.Button(dialog, text="Сформировать", command=show).pack(pady=10)

    def analytics_genre(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Топ книг жанра")
        ttk.Label(dialog, text="Жанр (например: Классика, Фэнтези):").pack()
        e_genre = ttk.Entry(dialog);
        e_genre.insert(0, "Классика");
        e_genre.pack(pady=5)

        def show():
            data = self.db.analytics_sales_by_genre(e_genre.get().lower())
            self.format_and_print_table(data, ['title', 'price', 'copies_sold', 'total_revenue'],
                                        ['Книга', 'Цена (шт)', 'Продано копий', 'Общая выручка'],
                                        f"Статистика: {e_genre.get()}")
            dialog.destroy()

        ttk.Button(dialog, text="Показать", command=show).pack(pady=10)

if __name__ == "__main__":
    db_conn = DatabaseManager(dbname="BookShop", user="shmakova1", password="123456789")
    root_win = tk.Tk()
    AppGUI(root_win, db_conn)
    root_win.protocol("WM_DELETE_WINDOW", lambda: (db_conn.close(), root_win.destroy()))
    root_win.mainloop()