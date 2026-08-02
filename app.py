"""
Monopoly Bank Manager
A simple Flask backend that acts as the 'bank' for a Monopoly game.
Tracks players, balances, and every player-player / bank-player transaction.

In-memory storage only (by design) — a Monopoly game is a single session,
so there's no need for persistence beyond the app's lifetime.
"""

import time
import uuid

from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__, static_folder="static", static_url_path="")

BANK = "BANK"
STARTING_BALANCE = 1500

# In-memory state
players = {}       # pid -> {"name": str, "balance": float}
transactions = []  # list of transaction dicts, oldest first


def player_or_bank_name(pid):
    return "Bank" if pid == BANK else players[pid]["name"]


# ---------- Static frontend ----------

@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


# ---------- Players ----------

@app.route("/api/players", methods=["GET"])
def get_players():
    return jsonify([{"id": pid, **p} for pid, p in players.items()])


@app.route("/api/players", methods=["POST"])
def add_player():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()

    if not name:
        return jsonify({"error": "Player name is required"}), 400

    if any(p["name"].lower() == name.lower() for p in players.values()):
        return jsonify({"error": f"A player named '{name}' already exists"}), 400

    starting_balance = data.get("starting_balance", STARTING_BALANCE)
    try:
        starting_balance = float(starting_balance)
    except (TypeError, ValueError):
        return jsonify({"error": "Starting balance must be a number"}), 400
    if starting_balance < 0:
        return jsonify({"error": "Starting balance cannot be negative"}), 400

    pid = str(uuid.uuid4())[:8]
    players[pid] = {"name": name, "balance": starting_balance}
    return jsonify({"id": pid, **players[pid]}), 201


@app.route("/api/players/<pid>", methods=["DELETE"])
def remove_player(pid):
    if pid not in players:
        return jsonify({"error": "Player not found"}), 404
    del players[pid]
    return jsonify({"success": True})


# ---------- Transactions ----------

@app.route("/api/transactions", methods=["GET"])
def get_transactions():
    # newest first
    return jsonify(list(reversed(transactions)))


@app.route("/api/transactions", methods=["POST"])
def create_transaction():
    data = request.get_json(silent=True) or {}
    frm = data.get("from")
    to = data.get("to")
    amount = data.get("amount")
    note = (data.get("note") or "").strip()

    if not frm or not to:
        return jsonify({"error": "'from' and 'to' are required"}), 400
    if frm == to:
        return jsonify({"error": "'from' and 'to' cannot be the same"}), 400
    if frm != BANK and frm not in players:
        return jsonify({"error": "Unknown sender"}), 400
    if to != BANK and to not in players:
        return jsonify({"error": "Unknown receiver"}), 400

    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return jsonify({"error": "Amount must be a number"}), 400
    if amount <= 0:
        return jsonify({"error": "Amount must be a positive number"}), 400

    if frm != BANK and players[frm]["balance"] < amount:
        return jsonify({
            "error": f"{players[frm]['name']} has insufficient funds "
                     f"(balance: {players[frm]['balance']}, needed: {amount})"
        }), 400

    from_name = player_or_bank_name(frm)
    to_name = player_or_bank_name(to)

    if frm != BANK:
        players[frm]["balance"] -= amount
    if to != BANK:
        players[to]["balance"] += amount

    txn = {
        "id": str(uuid.uuid4())[:8],
        "from": frm,
        "from_name": from_name,
        "to": to,
        "to_name": to_name,
        "amount": amount,
        "note": note,
        "timestamp": time.time(),
    }
    transactions.append(txn)
    return jsonify(txn), 201


# ---------- Game control ----------

@app.route("/api/reset", methods=["POST"])
def reset_game():
    players.clear()
    transactions.clear()
    return jsonify({"success": True})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
