import pytest

from models import Customer, Reservation
from database import Database
from booking_system import TennisCourtSystem
from main import main, run_cli


@pytest.fixture
def system():
    db = Database(":memory:")
    yield TennisCourtSystem(db)
    db.close()


def test_models():
    c = Customer(1, "Eleni", "6912345678", "eleni@test.gr")
    assert "Eleni" in str(c)

    b = Reservation(1, 1, "2027-12-20", 14)
    assert b.is_active()
    assert "2027-12-20 14:00-15:00" in str(b)
    assert "ACTIVE" in str(b)


def test_register_customer_and_validation(system):
    c = system.register_customer("  Nikos Pappas ", "6912345678", "NIKOS@Test.gr ")
    assert c.id == 1
    assert c.name == "Nikos Pappas"
    assert c.email == "nikos@test.gr"
    assert system.db.get_customer_by_id(c.id) is not None

    with pytest.raises(ValueError):
        system.register_customer("Other", "6987654321", "nikos@test.gr")

    with pytest.raises(ValueError):
        system.register_customer("A", "6912345678", "a@test.gr")
    with pytest.raises(ValueError):
        system.register_customer("Valid Name", "691234567", "a@test.gr")
    with pytest.raises(ValueError):
        system.register_customer("Valid Name", "69123456789", "a@test.gr")
    with pytest.raises(ValueError):
        system.register_customer("Valid Name", "abc6912345", "a@test.gr")
    with pytest.raises(ValueError):
        system.register_customer("Valid Name", "6912345678", "invalid-email")


def test_add_reservation_valid_and_boundaries(system):
    c = system.register_customer("Maria", "6911111111", "maria@test.gr")

    b1 = system.add_reservation(c.id, "2027-12-12", 10)
    assert b1.day == "2027-12-12"
    assert b1.hour == 10

    b2 = system.add_reservation(c.id, "2027-12-12", 11)
    assert b2.hour == 11

    b3 = system.add_reservation(c.id, "2027-12-12", 21)
    assert b3.hour == 21


def test_add_reservation_errors(system):
    c = system.register_customer("Maria", "6911111111", "maria@test.gr")

    with pytest.raises(ValueError):
        system.add_reservation(999, "2027-12-12", 14)

    with pytest.raises(ValueError):
        system.add_reservation(c.id, "12-12-2027", 14)

    with pytest.raises(ValueError):
        system.add_reservation(c.id, "2020-01-01", 14)

    with pytest.raises(ValueError):
        system.add_reservation(c.id, "2027-12-12", 9)
    with pytest.raises(ValueError):
        system.add_reservation(c.id, "2027-12-12", 22)
    with pytest.raises(ValueError):
        system.add_reservation(c.id, "2027-12-12", 25)

    system.add_reservation(c.id, "2027-12-12", 15)
    with pytest.raises(ValueError):
        system.add_reservation(c.id, "2027-12-12", 15)


def test_cancel_and_rebook_slot(system):
    u1 = system.register_customer("User One", "6911111111", "one@test.gr")
    u2 = system.register_customer("User Two", "6922222222", "two@test.gr")

    b = system.add_reservation(u1.id, "2027-12-13", 18)
    cancelled = system.cancel_reservation(b.id)
    assert cancelled.status == "CANCELLED"

    with pytest.raises(ValueError):
        system.cancel_reservation(b.id)
    with pytest.raises(ValueError):
        system.cancel_reservation(999)

    rebooked = system.add_reservation(u2.id, "2027-12-13", 18)
    assert rebooked.customer_id == u2.id



def test_schedule_and_search(system):
    u1 = system.register_customer("Alex Dimitriou", "6911111111", "alex@test.gr")
    u2 = system.register_customer("Sofia Nikolaou", "6922222222", "sofia@test.gr")

    b1 = system.add_reservation(u1.id, "2027-12-14", 17)
    b2 = system.add_reservation(u2.id, "2027-12-14", 12)
    system.add_reservation(u1.id, "2027-12-15", 10)

    system.cancel_reservation(b2.id)
    sched = system.get_day_schedule("2027-12-14")
    assert len(sched) == 1
    assert sched[0][0].id == b1.id

    res, cust = system.search_by_id(b2.id)
    assert res.status == "CANCELLED"
    assert cust.name == "Sofia Nikolaou"

    with pytest.raises(ValueError):
        system.search_by_id(999)

    assert len(system.search_by_customer(str(u1.id))) == 2
    assert len(system.search_by_customer("dimitriou")) == 2
    assert len(system.search_by_customer("sofia@test.gr")) == 1
    assert len(system.search_by_customer("nobody")) == 0

    with pytest.raises(ValueError):
        system.search_by_customer("   ")

    all_day = system.db.get_reservations_by_date("2027-12-14", include_cancelled=True)
    assert len(all_day) == 2


def test_single_digit_month_and_day_schedule_lookup(system):
    c = system.register_customer("Yannis", "6912345678", "yannis@test.gr")
    system.add_reservation(c.id, "2027-1-5", 14)

    for day_in in ("2027-1-5", "2027-01-5", "2027-1-05", "2027-01-05"):
        sched = system.get_day_schedule(day_in)
        assert len(sched) == 1
        assert sched[0][0].day == "2027-01-05"
        assert sched[0][0].hour == 14
        assert len(system.db.get_reservations_by_date(day_in)) == 1


def test_cli_full_flow(system, monkeypatch, capsys):
    inputs = iter([
        "2", "2027-01-10",
        "1", "Kostas", "6912345678", "kostas@test.gr",
        "3", "1", "2027-1-5", "14:00",
        "3", "1", "2027-1-5", "15",
        "2", "2027-1-5",
        "5", "1", "1",
        "5", "2", "Kostas",
        "4", "1",
        "0",
    ])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    run_cli(system)

    out = capsys.readouterr().out
    assert "No reservations for this day." in out
    assert "Customer registered:" in out
    assert "Reservation #1 created" in out
    assert "Reservation #2 created" in out
    assert "Schedule for 2027-01-05" in out
    assert "2027-01-05 14:00-15:00" in out
    assert "2027-01-05 15:00-16:00" in out
    assert "Reservation #1 has been cancelled." in out
    assert "Goodbye!" in out


def test_cli_error_paths_and_eof(system, monkeypatch, capsys):
    inputs = iter([
        "99",
        "1", "K", "123", "bad",
        "2", "bad-date",
        "3", "abc",
        "3", "1", "2027-01-10", "14:30",
        "3", "1", "2027-01-10", "abc",
        "3", "99", "2027-01-10", "14",
        "4", "abc",
        "4", "99",
        "5", "9",
        "5", "1", "99",
        "5", "2", "   ",
        "5", "2", "nobody",
        "0",
    ])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    run_cli(system)

    out = capsys.readouterr().out
    assert "Invalid option" in out
    assert "Invalid date format" in out
    assert "Customer ID must be a number" in out
    assert "Invalid hour" in out
    assert "Reservation ID must be a number" in out
    assert "No reservations found for that customer" in out

    def raise_eof(_):
        raise EOFError

    monkeypatch.setattr("builtins.input", raise_eof)
    run_cli(system)
    assert "Exiting..." in capsys.readouterr().out


def test_main_entrypoint(monkeypatch, tmp_path):
    db_file = tmp_path / "test_main.db"
    monkeypatch.setenv("TENNIS_DB_PATH", str(db_file))
    monkeypatch.setattr("builtins.input", lambda _: "0")
    main()
    assert db_file.exists()
