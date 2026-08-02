const API = "/api";

const playersBody = document.getElementById("playersBody");
const historyBody = document.getElementById("historyBody");
const fromSelect = document.getElementById("fromSelect");
const toSelect = document.getElementById("toSelect");
const errorBox = document.getElementById("errorBox");

let playersCache = [];

function showError(msg) {
  errorBox.textContent = msg;
  errorBox.classList.remove("hidden");
  setTimeout(() => errorBox.classList.add("hidden"), 4000);
}

function fmtMoney(n) {
  return "$" + Number(n).toLocaleString(undefined, { maximumFractionDigits: 0 });
}

function fmtTime(ts) {
  return new Date(ts * 1000).toLocaleTimeString();
}

// ---------- Fetch + render ----------

async function loadPlayers() {
  const res = await fetch(`${API}/players`);
  playersCache = await res.json();
  renderPlayers();
  renderSelects();
}

async function loadTransactions() {
  const res = await fetch(`${API}/transactions`);
  const txns = await res.json();
  renderHistory(txns);
}

function renderPlayers() {
  playersBody.innerHTML = "";
  if (playersCache.length === 0) {
    playersBody.innerHTML = `<tr><td colspan="3">No players yet. Add one above.</td></tr>`;
    return;
  }
  for (const p of playersCache) {
    const tr = document.createElement("tr");
    const balanceClass = p.balance < 0 ? "balance-negative" : "balance-positive";
    tr.innerHTML = `
      <td>${escapeHtml(p.name)}</td>
      <td class="${balanceClass}">${fmtMoney(p.balance)}</td>
      <td><button class="remove-btn" data-id="${p.id}">Remove</button></td>
    `;
    playersBody.appendChild(tr);
  }
  document.querySelectorAll(".remove-btn").forEach(btn => {
    btn.addEventListener("click", () => removePlayer(btn.dataset.id));
  });
}

function renderSelects() {
  const options = [`<option value="BANK">🏦 Bank</option>`]
    .concat(playersCache.map(p => `<option value="${p.id}">${escapeHtml(p.name)}</option>`));
  fromSelect.innerHTML = options.join("");
  toSelect.innerHTML = options.join("");
  // sensible defaults: pay FROM bank TO first player, if any
  if (playersCache.length > 0) {
    toSelect.value = playersCache[0].id;
  }
}

function renderHistory(txns) {
  historyBody.innerHTML = "";
  if (txns.length === 0) {
    historyBody.innerHTML = `<tr><td colspan="5">No transactions yet.</td></tr>`;
    return;
  }
  for (const t of txns) {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${fmtTime(t.timestamp)}</td>
      <td>${t.from === "BANK" ? "🏦 Bank" : escapeHtml(t.from_name)}</td>
      <td>${t.to === "BANK" ? "🏦 Bank" : escapeHtml(t.to_name)}</td>
      <td>${fmtMoney(t.amount)}</td>
      <td>${escapeHtml(t.note || "")}</td>
    `;
    historyBody.appendChild(tr);
  }
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

// ---------- Actions ----------

async function addPlayer(name, startingBalance) {
  const res = await fetch(`${API}/players`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, starting_balance: startingBalance }),
  });
  const data = await res.json();
  if (!res.ok) {
    showError(data.error || "Could not add player");
    return;
  }
  await loadPlayers();
}

async function removePlayer(id) {
  if (!confirm("Remove this player? This does not undo their past transactions.")) return;
  const res = await fetch(`${API}/players/${id}`, { method: "DELETE" });
  const data = await res.json();
  if (!res.ok) {
    showError(data.error || "Could not remove player");
    return;
  }
  await loadPlayers();
}

async function sendTransaction(from, to, amount, note) {
  const res = await fetch(`${API}/transactions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ from, to, amount, note }),
  });
  const data = await res.json();
  if (!res.ok) {
    showError(data.error || "Transaction failed");
    return;
  }
  await loadPlayers();
  await loadTransactions();
}

async function resetGame() {
  if (!confirm("Reset the entire game? This clears all players and history.")) return;
  await fetch(`${API}/reset`, { method: "POST" });
  await loadPlayers();
  await loadTransactions();
}

// ---------- Event wiring ----------

document.getElementById("addPlayerForm").addEventListener("submit", (e) => {
  e.preventDefault();
  const name = document.getElementById("playerName").value.trim();
  const balance = document.getElementById("startingBalance").value;
  if (!name) return;
  addPlayer(name, balance);
  e.target.reset();
  document.getElementById("startingBalance").value = 1500;
});

document.getElementById("transactionForm").addEventListener("submit", (e) => {
  e.preventDefault();
  const from = fromSelect.value;
  const to = toSelect.value;
  const amount = document.getElementById("amountInput").value;
  const note = document.getElementById("noteInput").value.trim();
  sendTransaction(from, to, amount, note);
  document.getElementById("amountInput").value = "";
  document.getElementById("noteInput").value = "";
});

document.getElementById("resetBtn").addEventListener("click", resetGame);

// ---------- Init ----------

loadPlayers();
loadTransactions();
