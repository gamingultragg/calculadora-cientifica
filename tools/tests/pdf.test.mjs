// Prueba del escritor de PDF de assets/js/pdf-export.js: estructura válida (xref con offsets correctos, N páginas, título con acentos).
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

globalThis.window = globalThis;
globalThis.document = {};
globalThis.location = { pathname: "/calculadoras/finanzas/calculadora-de-iva/" };
(0, eval)(fs.readFileSync(new URL("../../assets/js/pdf-export.js", import.meta.url), "utf8"));

const fakeJpeg = new Uint8Array([0xff, 0xd8, 0xff, 0xe0, 1, 2, 3, 4, 5, 0xff, 0xd9]);
const fakePage = () => ({ toBlob: (cb) => cb(new Blob([fakeJpeg])) });

test("el PDF tiene una página por lienzo y una tabla xref con offsets exactos", async () => {
  const blob = await window.CCPdf._toPdf([fakePage(), fakePage(), fakePage()], "Cálculo de IVA — prueba");
  const bytes = Buffer.from(await blob.arrayBuffer());
  const text = bytes.toString("latin1");
  assert.ok(text.startsWith("%PDF-1.4"));
  assert.ok(text.trimEnd().endsWith("%%EOF"));
  assert.match(text, /\/Count 3 /);
  const startxref = Number(/startxref\n(\d+)\n%%EOF/.exec(text)[1]);
  assert.ok(text.slice(startxref).startsWith("xref\n0 "));
  const size = Number(/xref\n0 (\d+)\n/.exec(text.slice(startxref))[1]);
  assert.equal(size, 3 + 3 * 3 + 1);
  const entries = [...text.slice(startxref).matchAll(/(\d{10}) (\d{5}) ([nf]) \n/g)];
  assert.equal(entries.length, size);
  entries.forEach((m, i) => {
    if (m[3] === "f") return;
    assert.ok(text.slice(Number(m[1])).startsWith(i + " 0 obj\n"), "offset incorrecto para el objeto " + i);
  });
});

test("el título viaja en UTF-16 (conserva acentos y la raya)", async () => {
  const blob = await window.CCPdf._toPdf([fakePage()], "Ñandú — ½");
  const text = Buffer.from(await blob.arrayBuffer()).toString("latin1");
  const hex = /\/Title <FEFF([0-9a-f]+)>/.exec(text)[1];
  const chars = hex.match(/.{4}/g).map((h) => String.fromCharCode(parseInt(h, 16))).join("");
  assert.equal(chars, "Ñandú — ½");
});

test("textOf pasa sup/sub a Unicode", () => {
  const mk = (tag, txt) => ({ nodeType: 1, tagName: tag, hidden: false, getAttribute: () => null, childNodes: [{ nodeType: 3, nodeValue: txt }] });
  globalThis.getComputedStyle = () => ({ display: "inline", visibility: "visible" });
  const root = { nodeType: 1, tagName: "P", hidden: false, getAttribute: () => null, childNodes: [{ nodeType: 3, nodeValue: "x" }, mk("SUP", "2"), { nodeType: 3, nodeValue: " + H" }, mk("SUB", "2"), { nodeType: 3, nodeValue: "O y 2" }, mk("SUP", "n+1")] };
  assert.equal(window.CCPdf._textOf(root), "x² + H₂O y 2ⁿ⁺¹");
});
