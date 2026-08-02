# Monopoly Bank Manager

A simple web app that acts as the "bank" for a Monopoly game — tracks any number of
players and every player-to-player or bank-to-player transaction, so no one needs
paper money.

## Stack
- **Backend:** Python (Flask), in-memory storage, REST API
- **Frontend:** plain HTML / CSS / JS (no framework, no build step)
- **Tests:** pytest, covering functional flows + edge cases

## Run it

```bash
pip install -r requirements.txt
python app.py
```

Then open **http://localhost:5000** in your browser.

## Run the tests

```bash
pytest tests/ -v
```

15 tests covering:
- Player creation (valid, missing name, duplicate name, negative balance)
- Player removal (valid, not found)
- Bank → player and player → bank transactions
- Player → player transfers
- Insufficient funds rejection (and that balances stay untouched on rejection)
- Invalid input edge cases: negative amount, zero amount, non-numeric amount,
  `from == to`, unknown player id
- Transaction history correctness
- Game reset

## API Overview

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/players` | List all players |
| POST | `/api/players` | Add a player `{name, starting_balance}` |
| DELETE | `/api/players/<id>` | Remove a player |
| GET | `/api/transactions` | List transaction history (newest first) |
| POST | `/api/transactions` | Create a transaction `{from, to, amount, note}` — `from`/`to` can be a player id or `"BANK"` |
| POST | `/api/reset` | Clear all players and history to start a new game |

## Design notes
- **In-memory only, on purpose.** A Monopoly game is a single sitting; there's no
  need for a database, and it keeps the app dependency-free.
- **Server-side validation on every transaction**: amount must be positive and
  numeric, `from`/`to` must be valid and different, and a player transaction is
  rejected (not partially applied) if the sender can't afford it.
- **Bank has infinite funds**, matching real Monopoly rules — only players are
  balance-checked.
