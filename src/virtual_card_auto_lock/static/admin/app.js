const API = "";

let selectedProgramId = null;
let selectedCardId = null;

const $ = (sel) => document.querySelector(sel);

function formatError(detail) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((d) => d.msg || JSON.stringify(d)).join("; ");
  }
  return "Request failed";
}

async function api(path, options = {}) {
  const res = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json", ...options.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(formatError(err.detail) || res.statusText);
  }
  if (res.status === 204) return null;
  return res.json();
}

function toast(msg, type = "success") {
  const el = $("#toast");
  el.textContent = msg;
  el.className = `toast ${type}`;
  el.hidden = false;
  setTimeout(() => { el.hidden = true; }, 3500);
}

function statusBadge(status) {
  return `<span class="badge ${status}">${status}</span>`;
}

async function checkHealth() {
  const badge = $("#healthBadge");
  try {
    const data = await api("/health");
    badge.textContent = `API ok · ${data.storage}`;
    badge.className = "status-pill ok";
  } catch {
    badge.textContent = "API offline";
    badge.className = "status-pill err";
  }
}

async function loadPrograms() {
  const programs = await api("/programs");
  const ul = $("#programList");
  ul.innerHTML = programs
    .map(
      (p) => `
    <li class="list-item ${p.program_id === selectedProgramId ? "selected" : ""}"
        data-id="${p.program_id}">
      <span>${p.program_name}</span>
      <span class="muted">${p.program_id.slice(0, 8)}…</span>
    </li>`
    )
    .join("");

  ul.querySelectorAll(".list-item").forEach((li) => {
    li.addEventListener("click", () => selectProgram(li.dataset.id));
  });
}

async function selectProgram(programId) {
  selectedProgramId = programId;
  selectedCardId = null;
  const program = await api(`/programs/${programId}`);
  $("#selectedProgramLabel").textContent = `— ${program.program_name}`;
  $("#cardForm").hidden = false;
  $("#cardHint").hidden = true;
  await loadPrograms();
  await loadCards();
  renderCardDetail(null);
}

async function loadCards() {
  if (!selectedProgramId) return;
  const cards = await api(`/cards?program_id=${selectedProgramId}`);
  const ul = $("#cardList");
  ul.innerHTML = cards
    .map(
      (c) => `
    <li class="list-item ${c.id === selectedCardId ? "selected" : ""}" data-id="${c.id}">
      <span>•••• ${c.last_four} — ${c.holder_name}</span>
      ${statusBadge(c.status)}
    </li>`
    )
    .join("");

  ul.querySelectorAll(".list-item").forEach((li) => {
    li.addEventListener("click", () => selectCard(li.dataset.id));
  });
}

async function selectCard(cardId) {
  selectedCardId = cardId;
  await loadCards();
  const card = await api(`/cards/${cardId}`);
  const events = await api(`/cards/${cardId}/lock-events`);
  renderCardDetail(card, events);
}

function renderCardDetail(card, events = []) {
  const el = $("#cardDetail");
  const eventsEl = $("#lockEvents");

  if (!card) {
    el.className = "detail empty";
    el.innerHTML = "Select a card to view details and actions.";
    eventsEl.innerHTML = "";
    return;
  }

  el.className = "detail";
  el.innerHTML = `
    <dl class="detail-grid">
      <div><dt>Holder</dt><dd>${card.holder_name}</dd></div>
      <div><dt>Status</dt><dd>${statusBadge(card.status)} ${card.lock_reason || ""}</dd></div>
      <div><dt>Balance</dt><dd>$${card.available_balance} / $${card.credit_limit}</dd></div>
      <div><dt>Expires</dt><dd>${card.expiration_date}</dd></div>
      <div><dt>Lost / Stolen</dt><dd>${card.reported_lost} / ${card.reported_stolen}</dd></div>
    </dl>
    <div class="actions">
      <button class="btn secondary sm" data-action="report-lost">Report lost</button>
      <button class="btn secondary sm" data-action="report-stolen">Report stolen</button>
      <button class="btn secondary sm" data-action="charge">Charge $50</button>
      <button class="btn secondary sm" data-action="unlock">Unlock</button>
      <button class="btn danger sm" data-action="batch">Run expiration job</button>
    </div>
  `;

  el.querySelectorAll("[data-action]").forEach((btn) => {
    btn.addEventListener("click", () => handleAction(btn.dataset.action, card.id));
  });

  eventsEl.innerHTML =
    events.length === 0
      ? '<li class="hint">No lock events yet.</li>'
      : events
          .map(
            (e) => `
      <li class="list-item" style="cursor:default">
        <span><strong>${e.reason}</strong> — ${e.detail}</span>
        <span class="muted">${new Date(e.locked_at).toLocaleString()}</span>
      </li>`
          )
          .join("");
}

async function handleAction(action, cardId) {
  try {
    if (action === "report-lost") {
      await api(`/cards/${cardId}/report-lost`, {
        method: "POST",
        body: JSON.stringify({ stolen: false }),
      });
      toast("Card reported lost and locked");
    } else if (action === "report-stolen") {
      await api(`/cards/${cardId}/report-lost`, {
        method: "POST",
        body: JSON.stringify({ stolen: true }),
      });
      toast("Card reported stolen and locked");
    } else if (action === "charge") {
      await api(`/cards/${cardId}/transactions`, {
        method: "POST",
        body: JSON.stringify({ amount: "50" }),
      });
      toast("Transaction posted");
    } else if (action === "unlock") {
      await api(`/cards/${cardId}/unlock`, { method: "POST" });
      toast("Card unlocked");
    } else if (action === "batch") {
      const asOf = prompt("Evaluate as of (YYYY-MM-DD):", "2025-01-01");
      if (!asOf) return;
      const result = await api(
        `/jobs/evaluate-policies?as_of=${asOf}${selectedProgramId ? `&program_id=${selectedProgramId}` : ""}`,
        { method: "POST" }
      );
      toast(`Batch locked ${result.locked_count} card(s)`);
    }
    await selectCard(cardId);
  } catch (e) {
    toast(e.message, "error");
  }
}

$("#programForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!e.target.reportValidity()) {
    toast("Enter a program name", "error");
    return;
  }
  const fd = new FormData(e.target);
  const btn = e.target.querySelector('button[type="submit"]');
  btn.disabled = true;
  try {
    const program = await api("/programs", {
      method: "POST",
      body: JSON.stringify({
        program_name: fd.get("program_name"),
        lock_on_expiration: fd.get("lock_on_expiration") === "on",
        lock_on_lost_or_stolen: fd.get("lock_on_lost_or_stolen") === "on",
        lock_on_overdraft: fd.get("lock_on_overdraft") === "on",
        overdraft_grace_amount: String(fd.get("overdraft_grace_amount") || "0"),
        expiration_grace_days: Number(fd.get("expiration_grace_days") || 0),
      }),
    });
    toast(`Program "${program.program_name}" created — now issue cards`);
    e.target.reset();
    await selectProgram(program.program_id);
  } catch (err) {
    toast(err.message, "error");
  } finally {
    btn.disabled = false;
  }
});

$("#cardForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!selectedProgramId) {
    toast("Create a program above, or click one in the list", "error");
    return;
  }
  if (!e.target.reportValidity()) {
    toast("Fill all fields — last four must be exactly 4 digits", "error");
    return;
  }
  const fd = new FormData(e.target);
  const body = {
    program_id: selectedProgramId,
    holder_name: String(fd.get("holder_name")).trim(),
    last_four: String(fd.get("last_four")).trim(),
    expiration_date: fd.get("expiration_date"),
    credit_limit: String(fd.get("credit_limit")),
  };
  const bal = fd.get("available_balance");
  if (bal !== null && bal !== "") body.available_balance = String(bal);

  const btn = e.target.querySelector('button[type="submit"]');
  btn.disabled = true;
  btn.textContent = "Issuing…";
  try {
    const card = await api("/cards", { method: "POST", body: JSON.stringify(body) });
    toast(`Card •••• ${card.last_four} issued for ${card.holder_name}`);
    e.target.reset();
    await loadCards();
    await selectCard(card.id);
  } catch (err) {
    toast(err.message, "error");
  } finally {
    btn.disabled = false;
    btn.textContent = "Issue card";
  }
});

async function init() {
  await checkHealth();
  await loadPrograms();
}

init();
