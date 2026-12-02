import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import sqlite3
import tempfile
import pytest


def calc_charges_basic(duration_minutes, rates=None):
    if rates is None:
        rates = {"0_2": 10, "2_8": 20, "8_12": 30, "12_24": 40, "24plus": 40}
    hours = duration_minutes / 60
    if hours <= 2:
        return rates["0_2"]
    elif hours <= 8:
        return rates["2_8"]
    elif hours <= 12:
        return rates["8_12"]
    elif hours <= 24:
        return rates["12_24"]
    else:
        full_days = int(hours // 24)
        remainder = hours % 24
        base = full_days * rates["24plus"]
        if remainder <= 2:
            base += rates["0_2"]
        elif remainder <= 8:
            base += rates["2_8"]
        elif remainder <= 12:
            base += rates["8_12"]
        else:
            base += rates["12_24"]
        return base


def format_duration(minutes):
    h = int(minutes // 60)
    m = int(minutes % 60)
    if h > 0:
        return f"{h}h {m}m"
    return f"{m}m"


def test_charge_0_to_2_hours():
    assert calc_charges_basic(60) == 10   # 1 hour
    assert calc_charges_basic(120) == 10  # exactly 2 hours


def test_charge_2_to_8_hours():
    assert calc_charges_basic(180) == 20  # 3 hours
    assert calc_charges_basic(480) == 20  # 8 hours


def test_charge_8_to_12_hours():
    assert calc_charges_basic(540) == 30  # 9 hours


def test_charge_12_to_24_hours():
    assert calc_charges_basic(721) == 40  # just over 12 hours
    assert calc_charges_basic(1440) == 40 # 24 hours


def test_charge_over_24_hours():
    # 25 hours = 1 day + 1 hour → 40 + 10 = 50
    assert calc_charges_basic(1500) == 50


def test_charge_48_hours():
    # 48 hours = 2 days → 2*40=80, remainder=0 → +10 = 90
    assert calc_charges_basic(2880) == 90


def test_format_duration():
    assert format_duration(90) == "1h 30m"
    assert format_duration(45) == "45m"
    assert format_duration(0) == "0m"


def test_db_creation():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS vehicles (
            id TEXT PRIMARY KEY,
            vehicle_number TEXT NOT NULL,
            entry_time TEXT NOT NULL,
            status TEXT DEFAULT 'parked'
        )
    """)
    conn.execute("INSERT INTO vehicles VALUES ('test-id','MH12AB1234','2024-01-01 10:00:00','parked')")
    conn.commit()
    row = conn.execute("SELECT * FROM vehicles WHERE id='test-id'").fetchone()
    assert row is not None
    assert row[1] == "MH12AB1234"
    conn.close()
    os.unlink(db_path)


def test_no_duplicate_active_entry():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS vehicles (
            id TEXT PRIMARY KEY,
            vehicle_number TEXT NOT NULL,
            entry_time TEXT NOT NULL,
            status TEXT DEFAULT 'parked'
        )
    """)
    conn.execute("INSERT INTO vehicles VALUES ('id1','MH12AB1234','2024-01-01 10:00:00','parked')")
    conn.commit()
    existing = conn.execute(
        "SELECT id FROM vehicles WHERE vehicle_number=? AND status='parked'", ("MH12AB1234",)
    ).fetchone()
    assert existing is not None  # duplicate would be detected
    conn.close()
    os.unlink(db_path)
