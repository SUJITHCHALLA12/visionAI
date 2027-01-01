"use strict";
/* Vision web client — thin face over the brain API (docs/app-contract.md).
   Brain API:     GET /health, GET /v1/models, POST /v1/chat/completions
   Dashboard API: GET /api/status, GET /api/digest, GET /api/log
   No provider keys here. All brain/user text is rendered with
   textContent, never innerHTML. */

const DEFAULTS = { brain: "http://127.0.0.1:8000", dash: "http://127.0.0.1:8100" };
const $ = (id) => document.getElementById(id);

function cleanBase(url, fallback) {
  const value = String(url || "").trim().replace(/\/+$/, "");
  try {
    const parsed = new URL(value);
    if (parsed.protocol === "http:" || parsed.protocol === "https:") return value;
  } catch { /* fall through */ }
  return fallback;
}

const settings = {
  brain: cleanBase(localStorage.getItem("visionBase"), DEFAULTS.brain),
  dash: cleanBase(localStorage.getItem("visionDashBase"), DEFAULTS.dash),
  // Dashboard token lives only for this tab session, never localStorage.
  token: sessionStorage.getItem("visionDashToken") || "",
};

let health = null;          // last /health payload, null when offline
let sending = false;
const history = [];         // {role, content} sent with each chat request

/* ---------- small DOM helpers (textContent only) ---------- */
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}
function stateBox(title, bodyText) {
  const box = el("div", "state-box");
  box.append(el("strong", null, title), el("span", null, bodyText));
  return box;
}

/* ---------- HTTP with timeout + honest errors ---------- */
async function fetchJson(url, options = {}, timeoutMs = 8000) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const resp = await fetch(url, { ...options, signal: controller.signal });
    const text = await resp.text();
    let data = null;
    try { data = text ? JSON.parse(text) : null; } catch { /* keep null */ }
    if (!resp.ok) {
      const msg = data?.error?.message || data?.error || `HTTP ${resp.status}`;
      const err = new Error(typeof msg === "string" ? msg : `HTTP ${resp.status}`);
      err.status = resp.status;
      throw err;
    }
    return { data, text };
  } catch (err) {
    if (err.name === "AbortError") throw new Error("request timed out");
    throw err;
  } finally {
    clearTimeout(timer);
  }
}
function dashHeaders() {
  return settings.token ? { Authorization: `Bearer ${settings.token}` } : {};
}

/* ---------- connection state / banner ---------- */
function setConn(kind, text) {
  $("conn").className = `pill pill-${kind}`;
  $("conn-text").textContent = text;
}
function showBanner(text, isError = false) {
  const banner = $("banner");
  banner.textContent = text;
  banner.className = isError ? "banner error" : "banner";
  banner.hidden = !text;
}
function modelConfigured(h) {
  return Boolean(h && (h.fake_model || h.cloud_available || h.local_available));
}

async function checkHealth() {
  try {
    const { data } = await fetchJson(`${settings.brain}/health`, {}, 5000);
    health = data;
    if (data.killed) {
      setConn("warn", "Brain online · kill switch ON");
      showBanner("Kill switch is on — gated actions are blocked until the brain is resumed.");
    } else if (data.fake_model) {
      setConn("warn", "Brain online · demo (fake) model");
      showBanner("Demo mode: the brain is running its built-in fake model. " +
        "Add a provider key or start a local model (e.g. Ollama) for real answers.");
    } else if (!modelConfigured(data)) {
      setConn("warn", "Brain online · no model configured");
      showBanner("No model is reachable: add a provider key to the brain " +
        "(.env / vault) or start a local model such as Ollama. " +
        "Layer-0 commands (help, time, date, remember/recall) still work.");
    } else {
      setConn("online", "Brain online");
      showBanner("");
    }
  } catch {
    health = null;
    setConn("offline", "Brain offline");
    showBanner(`Can't reach the brain at ${settings.brain}. ` +
      "Start it with: python -m vision --serve", true);
  }
  renderStatus();
}

/* ---------- chat ---------- */
function addMessage(role, text, kind = role) {
  $("empty")?.remove();
  const wrap = el("div", `msg msg-${kind}`);
  wrap.append(el("div", "who", role === "user" ? "You" : "Vision"));
  wrap.append(el("div", "body", text));
  $("messages").append(wrap);
  $("messages").scrollTop = $("messages").scrollHeight;
  return wrap;
}

async function sendChat(text) {
  if (sending || !text.trim()) return;
  sending = true;
  $("send-btn").disabled = true;
  addMessage("user", text);
  history.push({ role: "user", content: text });
  const typing = addMessage("vision", "Thinking…");
  typing.querySelector(".body").classList.add("typing");
  try {
    const { data } = await fetchJson(`${settings.brain}/v1/chat/completions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ model: "vision", messages: history.slice(-12) }),
    }, 120000);
    const reply = data?.choices?.[0]?.message?.content;
    typing.remove();
    if (!reply) throw new Error("brain returned no reply");
    addMessage("vision", reply);
    history.push({ role: "assistant", content: reply });
    if (!health) checkHealth();
  } catch (err) {
    typing.remove();
    history.pop(); // let retry resend the same turn cleanly
    const box = addMessage("vision",
      `Couldn't get a reply: ${err.message}. ` +
      "Check the brain is running (python -m vision --serve), then retry.", "error");
    const retry = el("button", "ghost retry", "Retry");
    retry.type = "button";
    retry.addEventListener("click", () => { box.remove(); sendChat(text); });
    box.append(retry);
    checkHealth();
  } finally {
    sending = false;
    $("send-btn").disabled = false;
    $("chat-input").focus();
  }
}

/* ---------- status view ---------- */
function card(label, value, detail) {
  const node = el("div", "card");
  node.append(el("p", "label", label), el("p", "value", value));
  if (detail) node.append(el("p", "detail", detail));
  return node;
}
const yesNo = (v) => (v ? "Ready" : "Off");

async function renderStatus() {
  const body = $("status-body");
  if (!health) {
    body.replaceChildren(stateBox("Brain offline",
      `No answer from ${settings.brain}/health. Start the brain with ` +
      "python -m vision --serve, then Refresh."));
    return;
  }
  const h = health;
  const cards = el("div", "cards");
  cards.append(
    card("Brain", h.killed ? "Kill switch ON" : "Online",
      h.version ? `version ${h.version}` : ""),
    card("Cloud model", h.fake_model ? "Demo (fake)" : yesNo(h.cloud_available),
      h.cloud_model || ""),
    card("Local model", yesNo(h.local_available), h.local_model || ""),
    card("GitHub connector", h.github_token_configured ? "Token configured" : "No token"),
  );
  const spend = card("Month spend",
    `₹${Number(h.month_cost_inr || 0).toFixed(2)}`,
    h.monthly_cap_inr ? `of ₹${h.monthly_cap_inr} cap` : "no cap set");
  if (h.monthly_cap_inr > 0) {
    const pct = Math.min(100, (Number(h.month_cost_inr || 0) / h.monthly_cap_inr) * 100);
    const meter = el("div", "meter");
    const fill = el("div", pct >= 80 ? "hot" : "");
    fill.style.width = `${pct}%`;
    meter.append(fill);
    spend.append(meter);
  }
  cards.append(spend);
  if (h.recommended_local_model) {
    cards.append(card("Recommended local model", h.recommended_local_model));
  }
  body.replaceChildren(cards);

  const extras = [];
  if (Array.isArray(h.engines) && h.engines.length) {
    extras.push(["Engines", h.engines.map((e) =>
      `${e.name}: ${e.healthy ? "ready" : "off"}${e.detail ? ` (${e.detail})` : ""}`)]);
  }
  if (Array.isArray(h.connectors) && h.connectors.length) {
    extras.push(["Connectors", h.connectors.map((c) =>
      typeof c === "string" ? c : (c.name || JSON.stringify(c)))]);
  }
  for (const [title, items] of extras) {
    const section = el("div", "card");
    section.style.marginTop = "12px";
    section.append(el("p", "label", title));
    const list = el("ul", "list");
    items.forEach((item) => list.append(el("li", null, item)));
    section.append(list);
    body.append(section);
  }

  // Model catalog from the contract endpoint; failure is non-fatal.
  try {
    const { data } = await fetchJson(`${settings.brain}/v1/models`, {}, 5000);
    const ids = (data?.data || []).map((m) => m.id).filter(Boolean);
    if (ids.length) {
      const section = el("div", "card");
      section.style.marginTop = "12px";
      section.append(el("p", "label", "Models (/v1/models)"));
      const list = el("ul", "list");
      ids.forEach((id) => list.append(el("li", null, id)));
      section.append(list);
      body.append(section);
    }
  } catch { /* status above already tells the story */ }
}

/* ---------- digest + log views (dashboard API) ---------- */
function dashError(err, what) {
  if (err.status === 401) {
    return stateBox("Dashboard token needed",
      `The dashboard API rejected the request. Enter the token from ` +
      `VISION_DASHBOARD_TOKEN in Settings, then Refresh.`);
  }
  return stateBox(`${what} unavailable`,
    `No answer from ${settings.dash}. Start the dashboard interface with ` +
    "python -m vision.interfaces dashboard, then Refresh. " +
    `(${err.message})`);
}

async function loadDigest() {
  const body = $("digest-body");
  body.replaceChildren(el("p", "muted", "Loading digest…"));
  try {
    const { text } = await fetchJson(`${settings.dash}/api/digest`,
      { headers: dashHeaders() });
    body.replaceChildren(el("pre", "digest", text || "(empty digest)"));
  } catch (err) {
    body.replaceChildren(dashError(err, "Digest"));
  }
}

async function loadLog() {
  const body = $("log-body");
  body.replaceChildren(el("p", "muted", "Loading events…"));
  try {
    const { data } = await fetchJson(`${settings.dash}/api/log`,
      { headers: dashHeaders() });
    const events = Array.isArray(data) ? data : [];
    if (!events.length) {
      body.replaceChildren(stateBox("No events yet",
        "The brain event log is empty. Chat with Vision, then Refresh."));
      return;
    }
    const wrap = el("div", "log-table-wrap");
    const table = el("table");
    const head = el("tr");
    ["Time", "Kind", "Detail"].forEach((t) => head.append(el("th", null, t)));
    table.append(head);
    [...events].reverse().forEach((event) => {
      const row = el("tr");
      const { ts, kind, ...rest } = event || {};
      row.append(
        el("td", null, String(ts || "—")),
        el("td", null, String(kind || "—")),
        el("td", null, Object.keys(rest).length ? JSON.stringify(rest) : ""),
      );
      table.append(row);
    });
    wrap.append(table);
    body.replaceChildren(wrap);
  } catch (err) {
    body.replaceChildren(dashError(err, "Event log"));
  }
}

/* ---------- tabs (keyboard accessible) ---------- */
const tabs = [...document.querySelectorAll('[role="tab"]')];
const loaders = { status: () => checkHealth(), digest: loadDigest, log: loadLog };
function selectTab(tab, focus = false) {
  tabs.forEach((t) => {
    const selected = t === tab;
    t.setAttribute("aria-selected", String(selected));
    t.tabIndex = selected ? 0 : -1;
    $(t.getAttribute("aria-controls")).hidden = !selected;
  });
  if (focus) tab.focus();
  const name = tab.id.replace("tab-", "");
  if (loaders[name]) loaders[name]();
}
tabs.forEach((tab, i) => {
  tab.addEventListener("click", () => selectTab(tab));
  tab.addEventListener("keydown", (event) => {
    let next = null;
    if (event.key === "ArrowRight") next = tabs[(i + 1) % tabs.length];
    if (event.key === "ArrowLeft") next = tabs[(i - 1 + tabs.length) % tabs.length];
    if (next) { event.preventDefault(); selectTab(next, true); }
  });
});
document.querySelectorAll("[data-refresh]").forEach((btn) =>
  btn.addEventListener("click", () => loaders[btn.dataset.refresh]?.()));

/* ---------- wiring ---------- */
$("chat-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const text = $("chat-input").value;
  $("chat-input").value = "";
  sendChat(text);
});
$("chat-input").addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    $("chat-form").requestSubmit();
  }
});
document.querySelectorAll(".chip").forEach((chip) =>
  chip.addEventListener("click", () => sendChat(chip.dataset.prompt)));
$("clear-btn").addEventListener("click", () => {
  history.length = 0;
  $("messages").replaceChildren();
  const empty = el("div", "empty");
  empty.id = "empty";
  empty.append(el("h2", null, "Ask Vision"),
    el("p", null, "Conversation cleared. The brain's own memory is untouched."));
  $("messages").append(empty);
  $("chat-input").focus();
});

function syncSettingsUi() {
  $("brain-url").value = settings.brain;
  $("dash-url").value = settings.dash;
  $("dash-token").value = settings.token;
  $("foot-brain").textContent = settings.brain;
  $("foot-dash").textContent = settings.dash;
}
$("settings-btn").addEventListener("click", () => {
  const panel = $("settings");
  panel.hidden = !panel.hidden;
  $("settings-btn").setAttribute("aria-expanded", String(!panel.hidden));
  if (!panel.hidden) $("brain-url").focus();
});
$("settings-form").addEventListener("submit", (event) => {
  event.preventDefault();
  settings.brain = cleanBase($("brain-url").value, DEFAULTS.brain);
  settings.dash = cleanBase($("dash-url").value, DEFAULTS.dash);
  settings.token = $("dash-token").value.trim();
  localStorage.setItem("visionBase", settings.brain);
  localStorage.setItem("visionDashBase", settings.dash);
  if (settings.token) sessionStorage.setItem("visionDashToken", settings.token);
  else sessionStorage.removeItem("visionDashToken");
  syncSettingsUi();
  checkHealth();
});
$("settings-reset").addEventListener("click", () => {
  settings.brain = DEFAULTS.brain;
  settings.dash = DEFAULTS.dash;
  settings.token = "";
  localStorage.removeItem("visionBase");
  localStorage.removeItem("visionDashBase");
  sessionStorage.removeItem("visionDashToken");
  syncSettingsUi();
  checkHealth();
});

syncSettingsUi();
checkHealth();
setInterval(() => { if (!document.hidden && !sending) checkHealth(); }, 30000);
window.addEventListener("online", checkHealth);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) checkHealth();
});
