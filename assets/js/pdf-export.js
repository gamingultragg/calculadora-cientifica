/**
 * pdf-export.js — "Descargar PDF" del cálculo que hizo la persona. Se carga solo cuando se toca el botón
 * (lo pide copy-result.js con window.ccPdf.load()). Todo pasa en el navegador: no se envía ningún dato a ningún servidor.
 *
 * Cómo funciona: arma el informe (datos ingresados, resultado, fórmulas y enlace para repetir el cálculo), lo dibuja
 * en páginas A4 con <canvas> y arma un PDF mínimo a mano con esas páginas como imágenes JPEG. Por eso el texto del PDF
 * no se puede seleccionar; a cambio funciona igual en cualquier navegador y respeta los símbolos matemáticos (², √, π…).
 *
 * API (window.CCPdf):
 *   fromPanel(panel, { shareUrl })        → descarga el informe de una calculadora con panel de resultado
 *   fromHistory({ title, rows, note })    → descarga una lista de cuentas [{ label, result }] (calculadoras básica y científica)
 *   fromImage({ title, canvas, lines })   → descarga un gráfico (graficador de funciones)
 *   collectPanel(panel)                   → bloques del informe (para pruebas)
 */
(function () {
  "use strict";

  // ---------------------------------------------------------------- medidas (A4 a 150 ppp) --
  const PW = 1240;
  const PH = 1754;
  const MARGIN = 96;
  const CW = PW - MARGIN * 2;
  const FOOT = 70; // espacio reservado para el pie
  const BASE = 23; // tamaño del texto normal en px del lienzo (≈ 11 pt)
  const FONT = '"Segoe UI", system-ui, -apple-system, Roboto, "Helvetica Neue", Arial, sans-serif';
  const INK = "#111827";
  const MUTED = "#4b5563";
  const BLUE = "#1d4ed8";
  const LINE = "#d1d5db";
  const SITE = "calculadoracientifica.com.ar";

  // ------------------------------------------------------------ texto con exponentes / subíndices --
  const SUP = { "0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴", "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹", "+": "⁺", "-": "⁻", "−": "⁻", "(": "⁽", ")": "⁾", n: "ⁿ", i: "ⁱ", "=": "⁼" };
  const SUB = { "0": "₀", "1": "₁", "2": "₂", "3": "₃", "4": "₄", "5": "₅", "6": "₆", "7": "₇", "8": "₈", "9": "₉", "+": "₊", "-": "₋", "−": "₋", "(": "₍", ")": "₎", a: "ₐ", e: "ₑ", o: "ₒ", x: "ₓ", h: "ₕ", k: "ₖ", l: "ₗ", m: "ₘ", n: "ₙ", p: "ₚ", s: "ₛ", t: "ₜ", i: "ᵢ", j: "ⱼ", r: "ᵣ", u: "ᵤ", v: "ᵥ" };

  function script(text, map, mark) {
    const t = text.trim();
    if (!t) return "";
    let out = "";
    for (const ch of t) {
      if (!(ch in map)) return t.length === 1 ? mark + t : mark + "(" + t + ")";
      out += map[ch];
    }
    return out;
  }

  function isHidden(el) {
    if (el.hidden || el.getAttribute("aria-hidden") === "true") return true;
    const cs = getComputedStyle(el);
    return cs.display === "none" || cs.visibility === "hidden";
  }

  /** Texto visible de un nodo: <sup>/<sub> pasan a Unicode, <br> a salto de línea, lo oculto se descarta. */
  function textOf(node) {
    if (node.nodeType === 3) return node.nodeValue;
    if (node.nodeType !== 1) return "";
    const tag = node.tagName;
    if (/^(SCRIPT|STYLE|BUTTON|INPUT|SELECT|TEXTAREA|SVG|NOSCRIPT)$/i.test(tag)) return "";
    if (isHidden(node)) return "";
    if (tag === "BR") return "\n";
    if (tag === "SUP") return script(innerText(node), SUP, "^");
    if (tag === "SUB") return script(innerText(node), SUB, "_");
    return innerText(node);
  }
  function innerText(el) {
    let s = "";
    el.childNodes.forEach((n) => (s += textOf(n)));
    return s;
  }
  function tidy(s) {
    return s
      .replace(/ /g, " ")
      .replace(/[ \t\r\f]+/g, " ")
      .replace(/ *\n */g, "\n")
      .replace(/\n{3,}/g, "\n\n")
      .trim();
  }

  // ------------------------------------------------------------------- bloques del informe --
  const BLOCK_TAGS = /^(DIV|P|UL|OL|LI|DL|DT|DD|TABLE|H[1-6]|SECTION|PRE|CANVAS|DETAILS|ARTICLE|FIGURE|ASIDE|FORM)$/;
  const SKIP_TAGS = /^(SCRIPT|STYLE|BUTTON|INPUT|SELECT|TEXTAREA|SVG|NOSCRIPT|SUMMARY|NAV|LABEL)$/i;

  function hasBlockChild(el) {
    return [...el.children].some((c) => BLOCK_TAGS.test(c.tagName));
  }

  function styleOf(el) {
    const cs = getComputedStyle(el);
    const px = parseFloat(cs.fontSize) || 14;
    const cls = (el.className && el.className.baseVal === undefined ? String(el.className) : "") + " " + (el.parentElement ? String(el.parentElement.className || "") : "");
    return {
      size: Math.max(19, Math.min(46, Math.round((px / 14) * BASE))),
      bold: (parseInt(cs.fontWeight, 10) || 400) >= 600,
      color: /primary/.test(cls) ? BLUE : /text-muted/.test(String(el.className || "")) ? MUTED : INK,
      mono: false,
    };
  }

  function tableBlock(table) {
    const rows = [];
    let head = false;
    table.querySelectorAll("tr").forEach((tr) => {
      if (isHidden(tr)) return;
      const cells = [...tr.children].filter((c) => /^(TD|TH)$/.test(c.tagName) && !isHidden(c)).map((c) => tidy(innerText(c)).replace(/\n/g, " "));
      if (!cells.length) return;
      if (!rows.length && tr.querySelector("th")) head = true;
      rows.push(cells);
    });
    return rows.length ? { t: "table", rows, head } : null;
  }

  /** Recorre un nodo y agrega bloques: { t:"h" | "p" | "row" | "table" | "img" }. */
  function walk(el, out) {
    if (el.nodeType !== 1) return;
    const tag = el.tagName;
    if (SKIP_TAGS.test(tag) || isHidden(el)) return;

    if (tag === "CANVAS") {
      if (el.width > 4 && el.height > 4) out.push({ t: "img", canvas: el });
      return;
    }
    if (tag === "TABLE") {
      const b = tableBlock(el);
      if (b) out.push(b);
      return;
    }
    if (/^H[1-6]$/.test(tag)) {
      const text = tidy(innerText(el));
      if (text) out.push({ t: "h", text, level: Number(tag[1]) });
      return;
    }
    if (tag === "DL") {
      let dt = null;
      [...el.children].forEach((c) => {
        if (c.tagName === "DIV") {
          const t = c.querySelector("dt");
          const d = c.querySelector("dd");
          if (t && d && !isHidden(c)) out.push({ t: "row", cells: [cellOf(t), cellOf(d)] });
        } else if (c.tagName === "DT") dt = c;
        else if (c.tagName === "DD" && dt) {
          out.push({ t: "row", cells: [cellOf(dt), cellOf(c)] });
          dt = null;
        }
      });
      return;
    }
    if (tag === "UL" || tag === "OL") {
      let n = 0;
      [...el.children].forEach((li) => {
        if (li.tagName !== "LI" || isHidden(li)) return;
        n++;
        const text = tidy(innerText(li));
        if (text) out.push({ t: "p", text: (tag === "OL" ? n + ". " : "• ") + text, ...styleOf(li), indent: 18 });
      });
      return;
    }

    const cs = getComputedStyle(el);
    const kids = [...el.children].filter((c) => !isHidden(c));
    // Fila de varias celdas (flex/grid en horizontal): etiqueta a la izquierda, valor a la derecha.
    if ((cs.display === "flex" || cs.display === "grid") && cs.flexDirection !== "column" && kids.length >= 2 && kids.length <= 4 && kids.every((k) => !hasBlockChild(k) && !SKIP_TAGS.test(k.tagName))) {
      const cells = kids.map(cellOf).filter((c) => c.text);
      if (cells.length >= 2) {
        out.push({ t: "row", cells });
        return;
      }
    }
    if (!hasBlockChild(el)) {
      const text = tidy(innerText(el));
      if (text) out.push({ t: "p", text, ...styleOf(el) });
      return;
    }
    // Mezcla de texto suelto y bloques: el texto suelto va como párrafo y los bloques se recorren.
    let loose = "";
    const flush = () => {
      const t = tidy(loose);
      if (t) out.push({ t: "p", text: t, ...styleOf(el) });
      loose = "";
    };
    el.childNodes.forEach((n) => {
      if (n.nodeType === 1 && (BLOCK_TAGS.test(n.tagName) || SKIP_TAGS.test(n.tagName))) {
        flush();
        walk(n, out);
      } else loose += textOf(n);
    });
    flush();
  }
  function cellOf(el) {
    return { text: tidy(innerText(el)), ...styleOf(el) };
  }

  function labelFor(el) {
    const id = el.id;
    let lab = id ? document.querySelector('label[for="' + (window.CSS && CSS.escape ? CSS.escape(id) : id) + '"]') : null;
    if (!lab) lab = el.closest("label");
    let t = lab ? tidy(innerText(lab)) : "";
    if (!t) t = el.getAttribute("aria-label") || "";
    return t.replace(/\s*[:：]\s*$/, "");
  }

  /** Datos que la persona cargó: campos visibles de la calculadora (no los del panel de resultado ni los de la ayuda). */
  function collectInputs(panel) {
    const rows = [];
    const loose = new Map();
    document.querySelectorAll("main input, main select, main textarea").forEach((el) => {
      if (panel.contains(el) || el.closest(".help-accordion, .cc-hist-box, header, footer, nav")) return;
      if (/^(file|password|button|submit|reset|hidden|range)$/.test(el.type)) return;
      if (el.getClientRects().length === 0) return;
      let value;
      if (el.type === "checkbox") {
        if (!el.checked) return;
        value = "Sí";
      } else if (el.type === "radio") {
        if (!el.checked) return;
        value = "Sí";
      } else if (el.tagName === "SELECT") {
        value = el.selectedOptions[0] ? tidy(el.selectedOptions[0].textContent) : "";
      } else {
        value = tidy(String(el.value || ""));
      }
      if (!value) return;
      const label = labelFor(el);
      if (label) rows.push({ t: "row", cells: [{ text: label, size: BASE, color: MUTED }, { text: value, size: BASE, bold: true, color: INK }] });
      else {
        const k = el.closest("tr, li, [role=row], div") || el.parentElement;
        if (!loose.has(k)) loose.set(k, []);
        loose.get(k).push(value);
      }
    });
    let n = 0;
    loose.forEach((vals) => {
      if (n++ >= 60) return;
      rows.push({ t: "row", cells: [{ text: "Dato " + n, size: BASE, color: MUTED }, { text: vals.join("  ·  "), size: BASE, bold: true, color: INK }] });
    });
    return rows;
  }

  /** Fórmulas del bloque "Ayuda y Fórmulas Teóricas": solo los títulos y las líneas de fórmula. */
  function collectFormulas() {
    const help = document.querySelector(".help-accordion");
    if (!help) return [];
    const out = [];
    help.querySelectorAll("h3, .font-numeric").forEach((el) => {
      if (isHidden(el)) return;
      const text = tidy(innerText(el));
      if (!text) return;
      if (el.tagName === "H3") out.push({ t: "h", text, level: 3 });
      else if (text.length <= 220) out.push({ t: "p", text, size: BASE, color: INK, bold: false, mono: true, indent: 18 });
    });
    // Se descartan títulos sin ninguna fórmula debajo.
    return out.filter((b, i) => b.t !== "h" || (out[i + 1] && out[i + 1].t === "p")).slice(0, 24);
  }

  function collectPanel(panel) {
    const out = [];
    [...panel.children].forEach((c) => walk(c, out));
    // Se quita el "Resultado" suelto del panel: el informe ya trae su propio encabezado.
    if (out[0] && out[0].t === "h" && /^resultado$/i.test(out[0].text)) out.shift();
    return out;
  }

  // ---------------------------------------------------------------------------- dibujo --
  function newDoc() {
    const pages = [];
    const doc = { pages, ctx: null, y: 0 };
    doc.add = () => {
      const c = document.createElement("canvas");
      c.width = PW;
      c.height = PH;
      const g = c.getContext("2d");
      g.fillStyle = "#fff";
      g.fillRect(0, 0, PW, PH);
      g.textBaseline = "alphabetic";
      pages.push(c);
      doc.ctx = g;
      doc.y = MARGIN;
    };
    doc.room = (h) => {
      if (doc.y + h > PH - MARGIN - FOOT) doc.add();
    };
    doc.add();
    return doc;
  }

  function setFont(g, size, bold, mono) {
    g.font = (bold ? "700 " : "400 ") + size + "px " + (mono ? '"Cascadia Mono", Consolas, "SFMono-Regular", Menlo, "DejaVu Sans Mono", monospace' : FONT);
  }

  /** Parte un texto en líneas que entran en `width` (corta palabras largas, p. ej. enlaces). */
  function wrap(g, text, width) {
    const lines = [];
    text.split("\n").forEach((par) => {
      if (!par.trim()) {
        lines.push("");
        return;
      }
      let line = "";
      par.split(/(\s+)/).forEach((tok) => {
        if (!tok) return;
        const test = line + tok;
        if (g.measureText(test).width <= width || !line.trim()) {
          line = test;
          if (g.measureText(line).width > width) {
            // palabra más larga que el renglón
            let piece = "";
            for (const ch of line) {
              if (g.measureText(piece + ch).width > width) {
                lines.push(piece);
                piece = "";
              }
              piece += ch;
            }
            line = piece;
          }
        } else {
          lines.push(line.trimEnd());
          line = /^\s+$/.test(tok) ? "" : tok;
        }
      });
      if (line.trim() || !lines.length) lines.push(line.trimEnd());
    });
    return lines;
  }

  function drawText(doc, text, o = {}) {
    const size = o.size || BASE;
    const lh = Math.round(size * 1.38);
    const indent = o.indent || 0;
    const g0 = doc.ctx;
    setFont(g0, size, o.bold, o.mono);
    const lines = wrap(g0, text, CW - indent);
    lines.forEach((ln) => {
      doc.room(lh);
      const g = doc.ctx;
      setFont(g, size, o.bold, o.mono);
      g.fillStyle = o.color || INK;
      g.textAlign = "left";
      g.fillText(ln, MARGIN + indent, doc.y + size);
      doc.y += lh;
    });
    doc.y += o.after || 0;
  }

  function drawSection(doc, title) {
    doc.room(90);
    doc.y += 18;
    const g = doc.ctx;
    setFont(g, 24, true);
    g.fillStyle = BLUE;
    g.textAlign = "left";
    g.fillText(title.toUpperCase(), MARGIN, doc.y + 24);
    doc.y += 38;
    g.fillStyle = LINE;
    g.fillRect(MARGIN, doc.y, CW, 2);
    doc.y += 14;
  }

  function drawRow(doc, cells) {
    const g = doc.ctx;
    if (cells.length === 2) {
      const [a, b] = cells;
      setFont(g, a.size, a.bold);
      const wa = g.measureText(a.text).width;
      setFont(g, b.size, b.bold);
      const wb = g.measureText(b.text).width;
      if (wa + wb + 40 > CW || /\n/.test(a.text + b.text)) {
        // no entra en una línea: etiqueta arriba, valor debajo
        drawText(doc, a.text, { size: a.size, bold: a.bold, color: a.color });
        drawText(doc, b.text, { size: b.size, bold: b.bold, color: b.color, indent: 18, after: 8 });
        return;
      }
      const h = Math.round(Math.max(a.size, b.size) * 1.5);
      doc.room(h);
      const g2 = doc.ctx;
      const base = doc.y + Math.max(a.size, b.size);
      setFont(g2, a.size, a.bold);
      g2.fillStyle = a.color;
      g2.textAlign = "left";
      g2.fillText(a.text, MARGIN, base);
      setFont(g2, b.size, b.bold);
      g2.fillStyle = b.color;
      g2.textAlign = "right";
      g2.fillText(b.text, MARGIN + CW, base);
      g2.textAlign = "left";
      doc.y += h;
      g2.fillStyle = "#eef0f3";
      g2.fillRect(MARGIN, doc.y - 4, CW, 1);
      return;
    }
    // 3 o 4 celdas: columnas parejas
    const colW = CW / cells.length;
    const size = Math.min(...cells.map((c) => c.size));
    const h = Math.round(size * 1.5);
    doc.room(h);
    const g2 = doc.ctx;
    cells.forEach((c, i) => {
      setFont(g2, size, c.bold);
      g2.fillStyle = c.color;
      g2.textAlign = i === 0 ? "left" : "right";
      let t = c.text;
      while (t.length > 1 && g2.measureText(t).width > colW - 10) t = t.slice(0, -2) + "…";
      g2.fillText(t, i === 0 ? MARGIN : MARGIN + colW * (i + 1) - 6, doc.y + size);
    });
    g2.textAlign = "left";
    doc.y += h;
  }

  function drawTable(doc, b) {
    const MAX_ROWS = 600;
    const size = 20;
    const rh = 34;
    const cols = Math.max(...b.rows.map((r) => r.length));
    const g = doc.ctx;
    const widths = new Array(cols).fill(60);
    b.rows.slice(0, 80).forEach((r, ri) => {
      setFont(g, size, b.head && ri === 0);
      r.forEach((c, i) => (widths[i] = Math.max(widths[i], Math.min(g.measureText(c).width + 24, 420))));
    });
    const sum = widths.reduce((a, c) => a + c, 0);
    const scale = sum > CW ? CW / sum : 1;
    const w = widths.map((x) => x * scale);
    const total = w.reduce((a, c) => a + c, 0);
    const draw = (row, isHead, zebra) => {
      doc.room(rh);
      const g2 = doc.ctx;
      if (isHead) {
        g2.fillStyle = "#e5e7eb";
        g2.fillRect(MARGIN, doc.y, total, rh);
      } else if (zebra) {
        g2.fillStyle = "#f6f7f9";
        g2.fillRect(MARGIN, doc.y, total, rh);
      }
      let x = MARGIN;
      row.forEach((cell, i) => {
        setFont(g2, size, isHead);
        g2.fillStyle = INK;
        let t = cell;
        const maxW = w[i] - 16;
        while (t.length > 1 && g2.measureText(t).width > maxW) t = t.slice(0, -2) + "…";
        const numeric = /^[\d.,\s%$€−+\-–]+$/.test(cell) && cell.length > 0;
        g2.textAlign = numeric && !isHead ? "right" : "left";
        g2.fillText(t, numeric && !isHead ? x + w[i] - 8 : x + 8, doc.y + 24);
        x += w[i];
      });
      g2.textAlign = "left";
      g2.fillStyle = LINE;
      g2.fillRect(MARGIN, doc.y + rh - 1, total, 1);
      doc.y += rh;
    };
    const head = b.head ? b.rows[0] : null;
    const body = b.head ? b.rows.slice(1) : b.rows;
    if (head) draw(head, true, false);
    body.slice(0, MAX_ROWS).forEach((r, i) => {
      if (doc.y + rh > PH - MARGIN - FOOT) {
        doc.add();
        if (head) draw(head, true, false);
      }
      draw(r, false, i % 2 === 1);
    });
    if (body.length > MAX_ROWS) drawText(doc, `… y ${body.length - MAX_ROWS} filas más (se ven completas en la calculadora).`, { size: 20, color: MUTED });
    doc.y += 10;
  }

  function drawImage(doc, canvas) {
    const tmp = document.createElement("canvas");
    tmp.width = canvas.width;
    tmp.height = canvas.height;
    const t = tmp.getContext("2d");
    t.fillStyle = "#fff";
    t.fillRect(0, 0, tmp.width, tmp.height);
    t.drawImage(canvas, 0, 0);
    const maxH = PH - MARGIN * 2 - FOOT - 200;
    let w = CW;
    let h = Math.round((canvas.height * w) / canvas.width);
    if (h > maxH) {
      h = maxH;
      w = Math.round((canvas.width * h) / canvas.height);
    }
    doc.room(h + 16);
    const g = doc.ctx;
    g.drawImage(tmp, MARGIN + Math.round((CW - w) / 2), doc.y, w, h);
    g.strokeStyle = LINE;
    g.lineWidth = 1;
    g.strokeRect(MARGIN + Math.round((CW - w) / 2), doc.y, w, h);
    doc.y += h + 16;
  }

  function drawBlocks(doc, blocks) {
    blocks.forEach((b) => {
      if (b.t === "h") drawText(doc, b.text, { size: b.level <= 2 ? 26 : 23, bold: true, color: INK, after: 2 });
      else if (b.t === "p") drawText(doc, b.text, { size: b.size, bold: b.bold, color: b.color, mono: b.mono, indent: b.indent, after: b.size >= 30 ? 8 : 4 });
      else if (b.t === "row") drawRow(doc, b.cells);
      else if (b.t === "table") drawTable(doc, b);
      else if (b.t === "img") drawImage(doc, b.canvas);
    });
  }

  function drawHeader(doc, title) {
    const g = doc.ctx;
    setFont(g, 22, true);
    g.fillStyle = BLUE;
    g.textAlign = "left";
    g.fillText("CALCULADORA CIENTÍFICA", MARGIN, doc.y + 22);
    setFont(g, 21, false);
    g.fillStyle = MUTED;
    g.textAlign = "right";
    g.fillText(new Date().toLocaleString("es-AR", { dateStyle: "long", timeStyle: "short" }), MARGIN + CW, doc.y + 22);
    g.textAlign = "left";
    doc.y += 46;
    g.fillStyle = BLUE;
    g.fillRect(MARGIN, doc.y, CW, 4);
    doc.y += 30;
    drawText(doc, title, { size: 40, bold: true, color: INK, after: 6 });
  }

  function drawFooters(doc, note) {
    const n = doc.pages.length;
    doc.pages.forEach((c, i) => {
      const g = c.getContext("2d");
      g.fillStyle = LINE;
      g.fillRect(MARGIN, PH - MARGIN - FOOT + 18, CW, 1);
      setFont(g, 18, false);
      g.fillStyle = MUTED;
      g.textAlign = "left";
      g.fillText(note || SITE + " · Resultados de referencia", MARGIN, PH - MARGIN - FOOT + 48);
      g.textAlign = "right";
      g.fillText("Página " + (i + 1) + " de " + n, MARGIN + CW, PH - MARGIN - FOOT + 48);
    });
  }

  // ---------------------------------------------------------------------------- PDF --
  const enc = new TextEncoder();
  function pdfString(s) {
    // Texto en UTF-16BE (con BOM) para que el título conserve acentos.
    let hex = "FEFF";
    for (let i = 0; i < s.length; i++) hex += s.charCodeAt(i).toString(16).padStart(4, "0");
    return "<" + hex + ">";
  }

  async function toPdf(pages, title) {
    const jpegs = [];
    for (const c of pages) {
      const blob = await new Promise((res) => c.toBlob(res, "image/jpeg", 0.92));
      if (!blob) throw new Error("No se pudo generar la imagen de la página");
      jpegs.push(new Uint8Array(await blob.arrayBuffer()));
    }
    const chunks = [];
    const offsets = [];
    let size = 0;
    const push = (u8) => {
      chunks.push(u8);
      size += u8.length;
    };
    const str = (s) => push(enc.encode(s));
    const obj = (n, body) => {
      offsets[n] = size;
      str(n + " 0 obj\n");
      body();
      str("\nendobj\n");
    };
    const W = 595.28;
    const H = 841.89;
    // objetos: 1 catálogo, 2 páginas, 3 info, luego por página i: imagen 4+3i, contenido 5+3i, página 6+3i
    const n = pages.length;
    str("%PDF-1.4\n%\xE2\xE3\xCF\xD3\n");
    obj(1, () => str("<< /Type /Catalog /Pages 2 0 R >>"));
    const kids = [];
    for (let i = 0; i < n; i++) kids.push(6 + i * 3 + " 0 R");
    obj(2, () => str("<< /Type /Pages /Count " + n + " /Kids [" + kids.join(" ") + "] >>"));
    const d = new Date();
    const stamp = "D:" + d.getFullYear() + String(d.getMonth() + 1).padStart(2, "0") + String(d.getDate()).padStart(2, "0") + String(d.getHours()).padStart(2, "0") + String(d.getMinutes()).padStart(2, "0") + String(d.getSeconds()).padStart(2, "0");
    obj(3, () => str("<< /Title " + pdfString(title) + " /Producer " + pdfString("Calculadora Científica (" + SITE + ")") + " /CreationDate (" + stamp + ") >>"));
    for (let i = 0; i < n; i++) {
      const img = 4 + i * 3;
      const content = img + 1;
      const page = img + 2;
      obj(img, () => {
        str("<< /Type /XObject /Subtype /Image /Width " + PW + " /Height " + PH + " /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length " + jpegs[i].length + " >>\nstream\n");
        push(jpegs[i]);
        str("\nendstream");
      });
      const cs = "q " + W + " 0 0 " + H + " 0 0 cm /Im0 Do Q";
      obj(content, () => str("<< /Length " + cs.length + " >>\nstream\n" + cs + "\nendstream"));
      obj(page, () => str("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 " + W + " " + H + "] /Resources << /XObject << /Im0 " + img + " 0 R >> >> /Contents " + content + " 0 R >>"));
    }
    const total = 3 + n * 3 + 1;
    const xref = size;
    str("xref\n0 " + total + "\n0000000000 65535 f \n");
    for (let i = 1; i < total; i++) {
      str(String(offsets[i]).padStart(10, "0") + " 00000 n \n");
    }
    str("trailer\n<< /Size " + total + " /Root 1 0 R /Info 3 0 R >>\nstartxref\n" + xref + "\n%%EOF\n");
    return new Blob(chunks, { type: "application/pdf" });
  }

  function slug() {
    const parts = location.pathname.split("/").filter(Boolean);
    return (parts[parts.length - 1] || "calculo").replace(/[^a-z0-9-]/gi, "") || "calculo";
  }
  function save(blob, name) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = name;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }
  function fileName() {
    const d = new Date();
    return slug() + "-" + d.getFullYear() + String(d.getMonth() + 1).padStart(2, "0") + String(d.getDate()).padStart(2, "0") + ".pdf";
  }

  const DISCLAIMER = "Resultados de referencia, calculados en tu navegador: ningún dato se envió a nuestros servidores. No reemplazan el consejo de un profesional.";

  // ----------------------------------------------------------------------------- API --
  async function buildPanel(panel, opts = {}) {
    const h1 = document.querySelector("main h1");
    const title = h1 ? tidy(innerText(h1)) : document.title.split("|")[0].trim();
    const doc = newDoc();
    drawHeader(doc, title);
    const inputs = collectInputs(panel);
    const ad = window.ccHistory && typeof window.ccHistory.get === "function" ? window.ccHistory : null;
    if (ad && typeof ad.label === "function") {
      try {
        const lab = String(ad.label(ad.get()) || "");
        if (lab) inputs.unshift({ t: "p", text: lab, size: BASE, bold: true, color: INK });
      } catch {
        /* sin etiqueta */
      }
    }
    if (inputs.length) {
      drawSection(doc, "Datos ingresados");
      drawBlocks(doc, inputs);
    }
    drawSection(doc, "Resultado");
    drawBlocks(doc, collectPanel(panel));
    const formulas = collectFormulas();
    if (formulas.length) {
      drawSection(doc, "Fórmulas utilizadas");
      drawBlocks(doc, formulas);
    }
    const url = opts.shareUrl || location.origin + location.pathname;
    drawSection(doc, "Repetir este cálculo");
    drawText(doc, "Abrí este enlace y la calculadora vuelve a cargar los mismos datos:", { size: 21, color: MUTED });
    drawText(doc, url, { size: 20, color: BLUE, after: 14 });
    drawText(doc, DISCLAIMER, { size: 19, color: MUTED });
    drawFooters(doc, SITE + " · " + title);
    return { blob: await toPdf(doc.pages, title + " — Calculadora Científica"), pages: doc.pages.length, canvases: doc.pages };
  }

  async function fromPanel(panel, opts) {
    const r = await buildPanel(panel, opts);
    save(r.blob, fileName());
    return r;
  }

  async function fromHistory({ title, rows, note }) {
    const doc = newDoc();
    drawHeader(doc, title);
    if (note) drawText(doc, note, { size: 21, color: MUTED, after: 6 });
    drawSection(doc, "Cuentas");
    const list = rows.filter((r) => r && r.label && r.result);
    list.forEach((r, i) => {
      drawText(doc, i + 1 + ". " + r.label, { size: BASE, color: MUTED });
      drawText(doc, "= " + r.result, { size: 30, bold: true, color: BLUE, indent: 34, after: 10 });
    });
    drawText(doc, DISCLAIMER, { size: 19, color: MUTED });
    drawFooters(doc, SITE + " · " + title);
    const blob = await toPdf(doc.pages, title + " — Calculadora Científica");
    save(blob, fileName());
    return { blob, pages: doc.pages.length, canvases: doc.pages };
  }

  async function fromImage({ title, canvas, lines }) {
    const doc = newDoc();
    drawHeader(doc, title);
    if (lines && lines.length) {
      drawSection(doc, "Funciones");
      lines.forEach((l) => drawText(doc, l, { size: BASE, color: INK, mono: true }));
    }
    drawSection(doc, "Gráfico");
    drawImage(doc, canvas);
    drawText(doc, DISCLAIMER, { size: 19, color: MUTED });
    drawFooters(doc, SITE + " · " + title);
    const blob = await toPdf(doc.pages, title + " — Calculadora Científica");
    save(blob, fileName());
    return { blob, pages: doc.pages.length, canvases: doc.pages };
  }

  window.CCPdf = { fromPanel, fromHistory, fromImage, collectPanel, collectInputs, buildPanel, _textOf: textOf, _toPdf: toPdf };
})();
