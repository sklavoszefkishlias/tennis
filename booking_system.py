from datetime import datetime


OPEN_HOUR = 10
CLOSE_HOUR = 22


class TennisCourtSystem:
    def __init__(self, db):
        self.db = db
        self.open_hour = OPEN_HOUR
        self.close_hour = CLOSE_HOUR
        self.duration_hours = 1


    def register_customer(self, name, phone, email):
        name = name.strip()
        phone = phone.strip()
        email = email.strip().lower()

        if len(name) < 2:
            raise ValueError("Customer name must be at least 2 characters.")

        digits = 0
        for ch in phone:
            if ch.isdigit():
                digits += 1
            elif ch not in "+- ()":
                raise ValueError("Phone number contains invalid characters.")
        if digits != 10:
            raise ValueError("Phone number must be 10 digits long.")

        at_idx = email.find("@")
        if at_idx <= 0 or "." not in email[at_idx + 1:] or " " in email:
            raise ValueError("Invalid email address.")

        if self.db.get_customer_by_email(email) is not None:
            raise ValueError(f"Email '{email}' is already registered.")

        return self.db.add_customer(name, phone, email)


    def add_reservation(self, customer_id, day_str, hour):
        cust = self.db.get_customer_by_id(customer_id)
        if not cust:
            raise ValueError(f"Customer #{customer_id} not found.")

        try:
            day = datetime.strptime(day_str.strip(), "%Y-%m-%d").strftime("%Y-%m-%d")
        except ValueError:
            raise ValueError("Invalid date format. Use YYYY-MM-DD (e.g. 2027-01-05).")

        if type(hour) != int or hour < self.open_hour or hour >= self.close_hour:
            raise ValueError("Court is open daily 10:00-22:00 (choose a start hour from 10 to 21).")

        booking_dt = datetime.strptime(f"{day} {hour:02d}:00", "%Y-%m-%d %H:%M")
        if booking_dt <= datetime.now():
            raise ValueError("Reservation time must be in the future.")

        day_bookings = self.db.get_reservations_by_date(day, include_cancelled=False)
        for b in day_bookings:
            if b.hour == hour:
                raise ValueError(
                    f"Time slot {hour:02d}:00-{hour + 1:02d}:00 on {day} is already taken (Reservation #{b.id})."
                )

        return self.db.add_reservation(customer_id, day, hour)


    def get_day_schedule(self, day_str):
        clean_day = datetime.strptime(day_str.strip(), "%Y-%m-%d").strftime("%Y-%m-%d")
        bookings = self.db.get_reservations_by_date(clean_day, include_cancelled=False)
        sched = []
        for b in bookings:
            cust = self.db.get_customer_by_id(b.customer_id)
            sched.append((b, cust))
        return sched

    def cancel_reservation(self, reservation_id):
        res = self.db.get_reservation_by_id(reservation_id)
        if not res:
            raise ValueError(f"Reservation #{reservation_id} not found.")
        if not res.is_active():
            raise ValueError(f"Reservation #{reservation_id} is already cancelled.")

        self.db.cancel_reservation(reservation_id)
        res.status = "CANCELLED"
        return res

    def search_by_id(self, reservation_id):
        res = self.db.get_reservation_by_id(reservation_id)
        if not res:
            raise ValueError(f"Reservation #{reservation_id} not found.")
        cust = self.db.get_customer_by_id(res.customer_id)
        return res, cust

    def search_by_customer(self, query):
        q = str(query).strip()
        if not q:
            raise ValueError("Search query cannot be empty.")

        cust_map = {}
        if q.isdigit():
            c = self.db.get_customer_by_id(int(q))
            if c:
                cust_map[c.id] = c

        for c in self.db.search_customers(q):
            cust_map[c.id] = c

        matches = []
        for cust in cust_map.values():
            cust_bookings = self.db.get_reservations_by_customer(cust.id)
            for b in cust_bookings:
                matches.append((b, cust))

        matches.sort(key=lambda x: (x[0].day, x[0].hour))
        return matches
