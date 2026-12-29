const chat = document.getElementById("chat");
const input = document.getElementById("input");
const send = document.getElementById("send");
let sessionId = null;

const LABELS = {
  category: "Category", type_or_os: "Type / OS", processor: "Processor", ram_gb: "RAM (GB)",
  storage_gb: "Storage (GB)", screen_inches: "Screen (in)", battery: "Battery", anc: "ANC",
  best_for: "Best for", key_features: "Features", price_segment: "Segment",
  price_checked_on: "Price checked"
};

// textContent only, so dataset and user text can never run as HTML
function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function show(node) {
  chat.append(node);
  node.scrollIntoView({ block: "nearest" });
}

function card(p) {
  const box = el("article", undefined, "card");
  if (p.image_url) {
    const img = el("img");
    img.src = p.image_url;
    img.alt = `${p.brand} ${p.model}`;
    img.referrerPolicy = "no-referrer";
    img.onerror = () => img.remove();
    box.append(img);
  }
  box.append(el("h2", `${p.brand} ${p.model}`), el("span", "₹" + p.price_inr.toLocaleString("en-IN"), "price"));
  const list = el("dl");
  for (const [key, label] of Object.entries(LABELS)) {
    if (p[key] === null || p[key] === undefined) continue;
    list.append(el("dt", label), el("dd", String(p[key]).replaceAll(";", ", ")));
  }
  box.append(list);
  if (/^https?:\/\//.test(p.source_url || "")) {
    const link = el("a", "Price source");
    link.href = p.source_url;
    link.target = "_blank";
    link.rel = "noopener";
    box.append(link);
  }
  return box;
}

async function ask(message) {
  message = message.trim();
  if (!message || send.disabled) return;
  show(el("div", message, "msg user"));
  input.value = "";
  send.disabled = true;
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, session_id: sessionId })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error);
    sessionId = data.session_id;
    show(el("div", data.reply, "msg"));
    if (data.products.length) {
      const grid = el("div", undefined, "cards");
      grid.append(...data.products.map(card));
      show(grid);
    }
  } catch (err) {
    const text = err instanceof TypeError ? "Can’t reach the server. Check that app.py is running." : err.message;
    show(el("div", text || "Request failed.", "msg error"));
  } finally {
    send.disabled = false;
    input.focus();
  }
}

function welcome() {
  chat.replaceChildren(el("div", "Tell me a product type, budget and what you’ll use it for.", "msg"));
}

document.getElementById("form").addEventListener("submit", e => { e.preventDefault(); ask(input.value); });
document.querySelectorAll("#chips button").forEach(b => b.addEventListener("click", () => ask(b.textContent)));
document.getElementById("reset").addEventListener("click", () => { sessionId = null; welcome(); });
welcome();
