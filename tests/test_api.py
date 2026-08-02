"""
Test suite for the Monopoly Bank Manager API.
Run with:  pytest tests/ -v
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from app import app, players, transactions


@pytest.fixture(autouse=True)
def reset_state():
    """Ensure each test starts with a clean bank."""
    players.clear()
    transactions.clear()
    yield
    players.clear()
    transactions.clear()


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def add_player(client, name, balance=1500):
    return client.post("/api/players", json={"name": name, "starting_balance": balance})


# ---------- Player management ----------

def test_add_player_success(client):
    res = add_player(client, "Alice")
    assert res.status_code == 201
    data = res.get_json()
    assert data["name"] == "Alice"
    assert data["balance"] == 1500


def test_add_player_missing_name(client):
    res = client.post("/api/players", json={"starting_balance": 1500})
    assert res.status_code == 400
    assert "error" in res.get_json()


def test_add_duplicate_player_name_rejected(client):
    add_player(client, "Alice")
    res = add_player(client, "alice")  # case-insensitive duplicate
    assert res.status_code == 400


def test_add_player_negative_starting_balance_rejected(client):
    res = add_player(client, "Bob", balance=-100)
    assert res.status_code == 400


def test_remove_player(client):
    res = add_player(client, "Alice")
    pid = res.get_json()["id"]
    res = client.delete(f"/api/players/{pid}")
    assert res.status_code == 200
    res = client.get("/api/players")
    assert res.get_json() == []


def test_remove_nonexistent_player_returns_404(client):
    res = client.delete("/api/players/doesnotexist")
    assert res.status_code == 404


# ---------- Transactions: bank <-> player ----------

def test_bank_pays_player(client):
    p = add_player(client, "Alice", balance=1500).get_json()
    res = client.post("/api/transactions", json={
        "from": "BANK", "to": p["id"], "amount": 200, "note": "Passed GO"
    })
    assert res.status_code == 201
    players_now = client.get("/api/players").get_json()
    assert players_now[0]["balance"] == 1700


def test_player_pays_bank(client):
    p = add_player(client, "Alice", balance=1500).get_json()
    res = client.post("/api/transactions", json={
        "from": p["id"], "to": "BANK", "amount": 500, "note": "Income tax"
    })
    assert res.status_code == 201
    players_now = client.get("/api/players").get_json()
    assert players_now[0]["balance"] == 1000


# ---------- Transactions: player <-> player ----------

def test_player_to_player_transfer(client):
    a = add_player(client, "Alice", balance=1500).get_json()
    b = add_player(client, "Bob", balance=1500).get_json()
    res = client.post("/api/transactions", json={
        "from": a["id"], "to": b["id"], "amount": 300, "note": "Rent"
    })
    assert res.status_code == 201
    players_now = {p["name"]: p["balance"] for p in client.get("/api/players").get_json()}
    assert players_now["Alice"] == 1200
    assert players_now["Bob"] == 1800


def test_insufficient_funds_rejected(client):
    a = add_player(client, "Alice", balance=100).get_json()
    b = add_player(client, "Bob", balance=1500).get_json()
    res = client.post("/api/transactions", json={
        "from": a["id"], "to": b["id"], "amount": 500, "note": "Rent"
    })
    assert res.status_code == 400
    # balances must be untouched after a rejected transaction
    players_now = {p["name"]: p["balance"] for p in client.get("/api/players").get_json()}
    assert players_now["Alice"] == 100
    assert players_now["Bob"] == 1500


# ---------- Edge cases (this is the "white-box" part) ----------

def test_negative_amount_rejected(client):
    a = add_player(client, "Alice").get_json()
    res = client.post("/api/transactions", json={
        "from": "BANK", "to": a["id"], "amount": -50, "note": "bad"
    })
    assert res.status_code == 400


def test_zero_amount_rejected(client):
    a = add_player(client, "Alice").get_json()
    res = client.post("/api/transactions", json={
        "from": "BANK", "to": a["id"], "amount": 0, "note": "bad"
    })
    assert res.status_code == 400


def test_non_numeric_amount_rejected(client):
    a = add_player(client, "Alice").get_json()
    res = client.post("/api/transactions", json={
        "from": "BANK", "to": a["id"], "amount": "abc", "note": "bad"
    })
    assert res.status_code == 400


def test_from_equals_to_rejected(client):
    a = add_player(client, "Alice").get_json()
    res = client.post("/api/transactions", json={
        "from": a["id"], "to": a["id"], "amount": 100
    })
    assert res.status_code == 400


def test_unknown_player_id_rejected(client):
    res = client.post("/api/transactions", json={
        "from": "BANK", "to": "ghost-id", "amount": 100
    })
    assert res.status_code == 400


def test_transaction_history_records_correctly(client):
    a = add_player(client, "Alice").get_json()
    client.post("/api/transactions", json={"from": "BANK", "to": a["id"], "amount": 200})
    res = client.get("/api/transactions")
    txns = res.get_json()
    assert len(txns) == 1
    assert txns[0]["amount"] == 200
    assert txns[0]["from"] == "BANK"


def test_reset_clears_everything(client):
    add_player(client, "Alice")
    res = client.post("/api/reset")
    assert res.status_code == 200
    assert client.get("/api/players").get_json() == []
    assert client.get("/api/transactions").get_json() == []
