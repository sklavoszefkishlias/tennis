import os
from datetime import datetime

from database import DB_FILE, Database
from booking_system import TennisCourtSystem


def print_menu():
    print("\n--- Tennis Court Booking System ---")
    print("1. Register customer")
    print("2. View schedule for a specific day")
    print("3. Add reservation")
    print("4. Cancel reservation")
    print("5. Search reservation (by ID or customer)")
    print("0. Exit")


def format_reservation(res, cust):
    return f"#{res.id} [{res.status}] | {res.day} {res.hour:02d}:00-{res.hour + 1:02d}:00 | Customer #{cust.id}: {cust.name} ({cust.phone})"



def run_cli(system):
    print("Welcome! Court hours: 10:00 - 22:00 (1-hour slots)")

    while True:
        print_menu()
        try:
            choice = input("Choose an option: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting...")
            break

        if choice == "0":
            print("Goodbye!")
            break

        elif choice == "1":
            name = input("Full name: ")
            phone = input("Phone: ")
            email = input("Email: ")
            try:
                cust = system.register_customer(name, phone, email)
                print(f"Customer registered: {cust}")
            except ValueError as e:
                print(f"Error: {e}")

        elif choice == "2":
            day_in = input("Enter date (YYYY-MM-DD): ").strip()
            try:
                day_in = datetime.strptime(day_in, "%Y-%m-%d").strftime("%Y-%m-%d")
                sched = system.get_day_schedule(day_in)
            except ValueError:
                print("Error: Invalid date format. Use YYYY-MM-DD (e.g. 2026-12-20).")
                continue

            print(f"\n--- Schedule for {day_in} ---")
            if not sched:
                print("No reservations for this day.")
            else:
                for res, cust in sched:
                    print(format_reservation(res, cust))

        elif choice == "3":
            cid_in = input("Customer ID: ").strip()
            try:
                cid = int(cid_in)
            except ValueError:
                print("Error: Customer ID must be a number.")
                continue

            day_in = input("Date (YYYY-MM-DD): ").strip()
            hr_in = input("Start hour (10-21, e.g. 14 or 14:00): ").strip()
            try:
                if ":" in hr_in:
                    hh, mm = hr_in.split(":", 1)
                    if mm != "00":
                        raise ValueError
                    hour = int(hh)
                else:
                    hour = int(hr_in)
            except ValueError:
                print("Error: Invalid hour. Enter an hour from 10 to 21 (e.g. 14 or 14:00).")
                continue

            try:
                res = system.add_reservation(cid, day_in, hour)
                print(f"Reservation #{res.id} created for {res.day} {res.hour:02d}:00-{res.hour + 1:02d}:00.")
            except ValueError as e:
                print(f"Error: {e}")

        elif choice == "4":
            rid_in = input("Reservation ID to cancel: ").strip()
            try:
                rid = int(rid_in)
            except ValueError:
                print("Error: Reservation ID must be a number.")
                continue

            try:
                res = system.cancel_reservation(rid)
                print(f"Reservation #{res.id} has been cancelled.")
            except ValueError as e:
                print(f"Error: {e}")

        elif choice == "5":
            print("Search by: 1) Reservation ID  2) Customer (ID, name, email, phone)")
            sub = input("Choice (1 or 2): ").strip()

            if sub == "1":
                rid_in = input("Reservation ID: ").strip()
                try:
                    rid = int(rid_in)
                    res, cust = system.search_by_id(rid)
                    print(format_reservation(res, cust))
                except ValueError as e:
                    print(f"Error: {e}")

            elif sub == "2":
                q = input("Customer ID, name, email, or phone: ")
                try:
                    matches = system.search_by_customer(q)
                except ValueError as e:
                    print(f"Error: {e}")
                    continue

                if not matches:
                    print("No reservations found for that customer.")
                else:
                    for res, cust in matches:
                        print(format_reservation(res, cust))
            else:
                print("Error: Please choose 1 or 2.")

        else:
            print("Error: Invalid option. Choose from 0 to 5.")


def main():
    db_path = os.environ.get("TENNIS_DB_PATH", DB_FILE)
    db = Database(db_path)
    system = TennisCourtSystem(db)
    try:
        run_cli(system)
    finally:
        db.close()


if __name__ == "__main__":
    main()
