class Customer:
    def __init__(self, id, name, phone, email):
        self.id = id
        self.name = name
        self.phone = phone
        self.email = email

    def __str__(self):
        return f"#{self.id} | {self.name} | {self.phone} | {self.email}"



class Reservation:
    def __init__(self, id, customer_id, day, hour, status="ACTIVE"):
        self.id = id
        self.customer_id = customer_id
        self.day = day
        self.hour = hour
        self.status = status

    def is_active(self):
        return self.status == "ACTIVE"

    def __str__(self):
        end_hr = self.hour + 1
        return f"Reservation #{self.id} [{self.status}] | {self.day} {self.hour:02d}:00-{end_hr:02d}:00 | Customer #{self.customer_id}"
