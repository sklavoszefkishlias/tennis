from datetime import datetime
import sqlite3

from models import Customer, Reservation


DB_FILE = "tennis.db"


class Database:
    def __init__(self, db_path=DB_FILE):
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.create_tables()

    def create_tables(self):
        cur = self.conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS reservations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                day TEXT NOT NULL,
                hour INTEGER NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY (customer_id) REFERENCES customers(id)
            )
            """
        )
        self.conn.commit()


    def add_customer(self, name, phone, email):
        cur = self.conn.cursor()
        cur.execute(
            "INSERT INTO customers (name, phone, email) VALUES (?, ?, ?)",
            (name, phone, email),
        )
        self.conn.commit()
        return Customer(cur.lastrowid, name, phone, email)

    def get_customer_by_id(self, customer_id):
        row = self.conn.execute(
            "SELECT * FROM customers WHERE id = ?",
            (customer_id,),
        ).fetchone()
        if not row:
            return None
        return Customer(row["id"], row["name"], row["phone"], row["email"])

    def get_customer_by_email(self, email):
        row = self.conn.execute(
            "SELECT * FROM customers WHERE LOWER(email) = LOWER(?)",
            (email,),
        ).fetchone()
        if not row:
            return None
        return Customer(row["id"], row["name"], row["phone"], row["email"])

    def search_customers(self, query):
        q_like = f"%{query}%"
        rows = self.conn.execute(
            """
            SELECT * FROM customers
            WHERE LOWER(name) LIKE LOWER(?)
               OR LOWER(email) LIKE LOWER(?)
               OR phone LIKE ?
            ORDER BY id ASC
            """,
            (q_like, q_like, q_like),
        ).fetchall()

        custs = []
        for r in rows:
            custs.append(Customer(r["id"], r["name"], r["phone"], r["email"]))
        return custs


    def add_reservation(self, customer_id, day, hour):
        cur = self.conn.cursor()
        cur.execute(
            "INSERT INTO reservations (customer_id, day, hour, status) VALUES (?, ?, ?, ?)",
            (customer_id, day, hour, "ACTIVE"),
        )
        self.conn.commit()
        return Reservation(cur.lastrowid, customer_id, day, hour, "ACTIVE")

    def get_reservation_by_id(self, reservation_id):
        row = self.conn.execute(
            "SELECT * FROM reservations WHERE id = ?",
            (reservation_id,),
        ).fetchone()
        if not row:
            return None
        return Reservation(row["id"], row["customer_id"], row["day"], row["hour"], row["status"])

    def cancel_reservation(self, reservation_id):
        self.conn.execute(
            "UPDATE reservations SET status = 'CANCELLED' WHERE id = ?",
            (reservation_id,),
        )
        self.conn.commit()

    def get_reservations_by_date(self, day_str, include_cancelled=False):
        clean_day = datetime.strptime(day_str.strip(), "%Y-%m-%d").strftime("%Y-%m-%d")
        if include_cancelled:
            rows = self.conn.execute(
                "SELECT * FROM reservations WHERE day = ? ORDER BY hour ASC",
                (clean_day,),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM reservations WHERE day = ? AND status = 'ACTIVE' ORDER BY hour ASC",
                (clean_day,),
            ).fetchall()

        bookings = []
        for r in rows:
            bookings.append(Reservation(r["id"], r["customer_id"], r["day"], r["hour"], r["status"]))
        return bookings

    def get_reservations_by_customer(self, customer_id):
        rows = self.conn.execute(
            "SELECT * FROM reservations WHERE customer_id = ? ORDER BY day ASC, hour ASC",
            (customer_id,),
        ).fetchall()
        bookings = []
        for r in rows:
            bookings.append(Reservation(r["id"], r["customer_id"], r["day"], r["hour"], r["status"]))
        return bookings

    def close(self):
        self.conn.close()
