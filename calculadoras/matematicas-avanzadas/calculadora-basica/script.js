/**
 * Calculadora Básica — evaluación secuencial (como una calculadora de
 * bolsillo real): cada operador resuelve inmediatamente la cuenta
 * pendiente, sin respetar la prioridad de operaciones (2+3×4 = 20, no 14).
 */
(function () {
  const resultEl = document.getElementById("bc-result");
  const exprEl = document.getElementById("bc-expr");

  const OP_SYMBOLS = { "+": "+", "-": "−", "*": "×", "/": "÷" };

  const state = {
    display: "0",
    previousValue: null,
    pendingOperator: null,
    shouldResetDisplay: false,
    error: false,
    chain: [], // la cuenta tal como se va tipeando ("2 + 3 ×"), para el historial
  };

  const fmt = (n) => {
    if (!Number.isFinite(n)) return "Error";
    const rounded = Math.round(n * 1e10) / 1e10;
    return new Intl.NumberFormat("es-AR", { maximumFractionDigits: 10 }).format(rounded);
  };

  function compute(a, b, op) {
    switch (op) {
      case "+":
        return a + b;
      case "-":
        return a - b;
      case "*":
        return a * b;
      case "/":
        if (b === 0) return null;
        return a / b;
      default:
        return b;
    }
  }

  function currentValue() {
    return parseFloat(state.display.replace(",", "."));
  }

  function render() {
    resultEl.textContent = state.error ? "Error" : displayFormatted();
    exprEl.textContent =
      state.previousValue !== null && state.pendingOperator
        ? `${fmt(state.previousValue)} ${OP_SYMBOLS[state.pendingOperator]}`
        : " ";
  }

  function displayFormatted() {
    // Mostrar el string tal cual se está tipeando (con coma decimal es-AR),
    // sin reformatear mientras el usuario todavía está escribiendo.
    return state.display.replace(".", ",");
  }

  function resetAll() {
    state.display = "0";
    state.previousValue = null;
    state.pendingOperator = null;
    state.shouldResetDisplay = false;
    state.error = false;
    state.chain = [];
  }

  function pressDigit(d) {
    if (state.error) resetAll();
    if (state.shouldResetDisplay || state.display === "0") {
      state.display = d;
      state.shouldResetDisplay = false;
    } else {
      if (state.display.replace("-", "").length >= 15) return; // límite razonable de dígitos
      state.display += d;
    }
  }

  function pressDecimal() {
    if (state.error) resetAll();
    if (state.shouldResetDisplay) {
      state.display = "0.";
      state.shouldResetDisplay = false;
      return;
    }
    if (!state.display.includes(".")) state.display += ".";
  }

  function pressOperator(op) {
    if (state.error) return;
    const current = currentValue();
    if (state.pendingOperator && !state.shouldResetDisplay) {
      const result = compute(state.previousValue, current, state.pendingOperator);
      if (result === null) {
        state.error = true;
        return;
      }
      state.chain.push(fmt(current), OP_SYMBOLS[op]);
      state.previousValue = result;
      state.display = String(result);
    } else if (state.pendingOperator && state.chain.length) {
      state.chain[state.chain.length - 1] = OP_SYMBOLS[op]; // cambió de operador sin tipear otro número
    } else {
      state.chain = [fmt(current), OP_SYMBOLS[op]];
      state.previousValue = current;
    }
    state.pendingOperator = op;
    state.shouldResetDisplay = true;
  }

  function pressEquals() {
    if (state.error || state.pendingOperator === null) return;
    const current = currentValue();
    const result = compute(state.previousValue, current, state.pendingOperator);
    if (result === null) {
      state.error = true;
      return;
    }
    saveToHistory([...state.chain, fmt(current)].join(" "), result);
    state.chain = [];
    state.display = String(result);
    state.previousValue = null;
    state.pendingOperator = null;
    state.shouldResetDisplay = true;
  }

  function pressPercent() {
    if (state.error) return;
    const value = currentValue() / 100;
    state.display = String(value);
    state.shouldResetDisplay = false;
  }

  function pressSign() {
    if (state.error) return;
    if (state.display === "0") return;
    state.display = state.display.startsWith("-") ? state.display.slice(1) : "-" + state.display;
  }

  function pressBackspace() {
    if (state.error) {
      resetAll();
      return;
    }
    if (state.shouldResetDisplay) return;
    state.display = state.display.length > 1 ? state.display.slice(0, -1) : "0";
  }

  function handleAction(action, value) {
    switch (action) {
      case "digit":
        pressDigit(value);
        break;
      case "decimal":
        pressDecimal();
        break;
      case "operator":
        pressOperator(value);
        break;
      case "equals":
        pressEquals();
        break;
      case "percent":
        pressPercent();
        break;
      case "sign":
        pressSign();
        break;
      case "backspace":
        pressBackspace();
        break;
      case "clear":
        resetAll();
        break;
    }
    render();
  }

  document.querySelectorAll("[data-action]").forEach((btn) => {
    btn.addEventListener("click", () => handleAction(btn.dataset.action, btn.dataset.value));
  });

  window.addEventListener("keydown", (e) => {
    // No pisamos atajos del navegador (Ctrl+C…) ni lo que se escribe en otros campos.
    if (e.ctrlKey || e.metaKey || e.altKey || e.isComposing) return;
    const t = e.target;
    if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
    const key = e.key;
    if (/^[0-9]$/.test(key)) {
      handleAction("digit", key);
      return;
    }
    if (key === "." || key === ",") {
      handleAction("decimal");
      return;
    }
    if (["+", "-"].includes(key)) {
      handleAction("operator", key);
      return;
    }
    if (key === "*") {
      handleAction("operator", "*");
      return;
    }
    if (key === "/") {
      e.preventDefault();
      handleAction("operator", "/");
      return;
    }
    if (key === "Enter" || key === "=") {
      e.preventDefault();
      handleAction("equals");
      return;
    }
    if (key === "Backspace") {
      handleAction("backspace");
      return;
    }
    if (key === "Escape") {
      handleAction("clear");
      return;
    }
    if (key === "%") {
      handleAction("percent");
      return;
    }
  });

  // ------------------------------------------------------- historial --
  // Se guarda en este navegador (localStorage) y, si la persona tiene cuenta, se sincroniza (account.js).
  // Mismo formato que el historial de las demás calculadoras: [{ f: {...}, r: "resultado", t: fecha }].
  const HIST_KEY = "cc-hist:" + location.pathname;
  const HIST_MAX = 8;
  const histBox = document.createElement("details");
  histBox.className = "cc-hist-box";
  histBox.hidden = true;
  histBox.open = true;
  const histSummary = document.createElement("summary");
  const histList = document.createElement("ul");
  histList.className = "cc-hist-list";
  const histClear = document.createElement("button");
  histClear.type = "button";
  histClear.className = "cc-copy";
  histClear.textContent = "Borrar historial";
  const histPdf = document.createElement("button");
  histPdf.type = "button";
  histPdf.className = "cc-copy";
  histPdf.textContent = "Descargar PDF";
  histPdf.dataset.copyLabel = "Descargar PDF";
  histPdf.setAttribute("aria-label", "Descargar el historial de cuentas como archivo PDF");
  // Descargar el historial como PDF (el generador se carga recién al tocar el botón; ver copy-result.js).
  histPdf.addEventListener("click", () => {
    if (!window.ccPdf) return;
    window.ccPdf.run(histPdf, (lib) =>
      lib.fromHistory({ title: "Calculadora básica: mis cuentas", rows: loadHistory().map((e) => ({ label: e.f.e || "", result: e.r })), note: "Cuentas guardadas en este navegador, de la más reciente a la más antigua." })
    );
  });
  histBox.append(histSummary, histList, histPdf, histClear);
  const pad = document.querySelector("[data-action='equals']");
  const padSection = pad && pad.closest("section");
  if (padSection) padSection.append(histBox);

  function loadHistory() {
    try {
      const list = JSON.parse(localStorage.getItem(HIST_KEY) || "[]");
      return Array.isArray(list) ? list.filter((e) => e && e.f && typeof e.r === "string").slice(0, HIST_MAX) : [];
    } catch {
      return [];
    }
  }
  function storeHistory(list) {
    try {
      localStorage.setItem(HIST_KEY, JSON.stringify(list));
    } catch {
      /* sin almacenamiento: el historial dura solo mientras la página está abierta */
    }
  }
  function renderHistory() {
    const items = loadHistory();
    histBox.hidden = items.length === 0;
    histSummary.textContent = `Historial de esta calculadora (${items.length})`;
    histList.textContent = "";
    items.forEach((e) => {
      const li = document.createElement("li");
      li.className = "cc-history-item";
      const expr = document.createElement("span");
      expr.className = "cc-history-expr";
      expr.textContent = e.f.e || "";
      const res = document.createElement("button");
      res.type = "button";
      res.className = "cc-history-res";
      res.textContent = "= " + e.r;
      res.title = "Usar este resultado";
      res.addEventListener("click", () => {
        resetAll();
        state.display = String(e.v != null ? e.v : e.r.replace(/\./g, "").replace(",", "."));
        state.shouldResetDisplay = true;
        render();
      });
      li.append(expr, res);
      histList.append(li);
    });
  }
  function saveToHistory(expr, result) {
    if (!Number.isFinite(result)) return;
    const entry = { f: { e: expr }, r: fmt(result), v: String(result), t: Date.now() };
    const items = loadHistory().filter((x) => x.f.e !== expr);
    items.unshift(entry);
    storeHistory(items.slice(0, HIST_MAX));
    renderHistory();
  }
  histClear.addEventListener("click", () => {
    storeHistory([]);
    renderHistory();
  });
  renderHistory();

  render();
})();
