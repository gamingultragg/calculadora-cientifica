"""
build-formularios.py — Genera los formularios imprimibles (/formularios/ y 5 materias) a partir del molde de /sobre-nosotros/
(mismo head, header, footer y scripts). Cada tarjeta enlaza a la calculadora y la guía del tema. Estilos de impresión inline (A4, 2 columnas).
Generación de una sola vez: después, el HTML es la fuente de verdad. Registrar las URLs en sitemap.xml (scripts/register-formularios.py).
"""
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://www.calculadoracientifica.com.ar"
TEMPLATE = (ROOT / "sobre-nosotros" / "index.html").read_text(encoding="utf-8")
C = "/calculadoras/"
G = "/guias/"
E = html.escape

STYLE = """<style>
.fx-grid { columns: 1; column-gap: 1rem; }
@media (min-width: 768px) { .fx-grid { columns: 2; } }
.fx-card { break-inside: avoid; margin-bottom: 1rem; padding: 1rem 1.1rem; }
.fx-card h2 { font-size: 1rem; font-weight: 700; margin-bottom: .45rem; color: var(--color-text); }
.fx-row { display: flex; flex-wrap: wrap; justify-content: space-between; gap: .1rem .75rem; padding: .22rem 0; border-top: 1px dashed var(--color-border); font-size: .85rem; }
.fx-row:first-of-type { border-top: 0; }
.fx-l { color: var(--color-text-muted); }
.fx-f { font-family: "Roboto Mono", ui-monospace, monospace; color: var(--color-text); text-align: right; margin-left: auto; }
.fx-links { margin-top: .5rem; font-size: .78rem; display: flex; flex-wrap: wrap; gap: .2rem .9rem; }
.fx-links a { color: var(--color-primary-link); text-decoration: underline; }
.fx-note { margin-top: .4rem; font-size: .78rem; color: var(--color-text-muted); }
@media print {
  @page { size: A4; margin: 9mm; }
  header, footer, #back-to-home, #back-to-top, .no-print, nav[aria-label="Breadcrumb"], .cc-acc-btn, .cc-acc-wrap, .cc-ad { display: none !important; }
  html, body { background: #fff !important; color: #000 !important; }
  main { max-width: none !important; padding: 0 !important; }
  h1 { font-size: 14pt !important; margin: 0 0 2mm !important; color: #000 !important; }
  .fx-intro { display: none; }
  .fx-grid { columns: 2; column-gap: 6mm; margin-top: 0 !important; }
  .fx-card { background: #fff !important; border: 1px solid #888 !important; box-shadow: none !important; padding: 1.6mm 2.6mm; margin-bottom: 2.4mm; border-radius: 3px !important; }
  .fx-card h2 { font-size: 9pt; margin-bottom: .8mm; color: #000 !important; }
  .fx-row { font-size: 7.3pt; padding: .35mm 0; border-color: #bbb; }
  .fx-l, .fx-f { color: #000 !important; }
  .fx-links, .fx-note { display: none; }
  .fx-print-foot { display: block !important; font-size: 7pt; color: #444; margin-top: 2mm; }
}
.fx-print-foot { display: none; }
</style>"""

SUBJECTS = []


def subject(slug, title, h1, desc, intro, sections):
    SUBJECTS.append(dict(slug=slug, title=title, h1=h1, desc=desc, intro=intro, sections=sections))


# ============================================================== MATEMÁTICA
subject("matematica", "Formulario de Matemática para Imprimir (PDF): Álgebra, Geometría y Trigonometría", "Formulario de Matemática",
        "Formulario de matemática para imprimir en A4: potencias, logaritmos, ecuación cuadrática, recta, áreas y volúmenes, trigonometría, progresiones y combinatoria. Gratis.",
        "Las fórmulas de matemática que más se usan en el secundario y el ciclo básico universitario, en una sola hoja. Cada tarjeta enlaza a la calculadora y a la guía con ejemplos resueltos.",
        [
            ("Potencias", [("Producto de igual base", "aᵐ · aⁿ = aᵐ⁺ⁿ"), ("Cociente de igual base", "aᵐ / aⁿ = aᵐ⁻ⁿ"), ("Potencia de potencia", "(aᵐ)ⁿ = aᵐ·ⁿ"), ("Potencia de un producto", "(a·b)ⁿ = aⁿ · bⁿ"), ("Exponente negativo", "a⁻ⁿ = 1 / aⁿ"), ("Exponente cero", "a⁰ = 1  (a ≠ 0)"), ("Exponente fraccionario", "a^(p/q) = ᵠ√(aᵖ)")],
             [(C + "matematicas-avanzadas/calculadora-de-potencias-y-raices/", "Calculadora"), (G + "potencias-y-raices-propiedades-y-ejemplos/", "Guía")], ""),
            ("Raíces y radicales", [("Definición", "ⁿ√x = y  ⇔  yⁿ = x"), ("Como potencia", "ⁿ√x = x^(1/n)"), ("Raíz de un producto", "ⁿ√(a·b) = ⁿ√a · ⁿ√b"), ("Raíz de un cociente", "ⁿ√(a/b) = ⁿ√a / ⁿ√b"), ("Simplificar", "√72 = √(6²·2) = 6·√2")],
             [(C + "matematicas-avanzadas/calculadora-de-potencias-y-raices/", "Calculadora"), (G + "potencias-y-raices-propiedades-y-ejemplos/", "Guía")], "La raíz de índice par no existe para números negativos."),
            ("Logaritmos", [("Definición", "log_b(x) = y  ⇔  bʸ = x"), ("Producto", "log(a·b) = log a + log b"), ("Cociente", "log(a/b) = log a − log b"), ("Potencia", "log(aⁿ) = n · log a"), ("Cambio de base", "log_b(x) = ln x / ln b"), ("Casos", "log_b(1) = 0 · log_b(b) = 1")],
             [(C + "matematicas-avanzadas/calculadora-de-logaritmos/", "Calculadora"), (G + "logaritmos-que-son-y-como-calcularlos/", "Guía")], ""),
            ("Notación científica", [("Forma", "N = a × 10ⁿ  (1 ≤ |a| < 10)"), ("Producto", "(a×10ᵐ)(b×10ⁿ) = ab × 10ᵐ⁺ⁿ"), ("Cociente", "(a×10ᵐ)/(b×10ⁿ) = a/b × 10ᵐ⁻ⁿ")],
             [(C + "matematicas-avanzadas/calculadora-de-notacion-cientifica/", "Calculadora"), (G + "notacion-cientifica-que-es-y-como-usarla/", "Guía")], ""),
            ("Productos notables", [("Cuadrado de un binomio", "(a ± b)² = a² ± 2ab + b²"), ("Diferencia de cuadrados", "(a + b)(a − b) = a² − b²"), ("Cubo de un binomio", "(a ± b)³ = a³ ± 3a²b + 3ab² ± b³")], [], ""),
            ("Ecuación de segundo grado", [("Forma", "ax² + bx + c = 0"), ("Fórmula", "x = (−b ± √(b² − 4ac)) / 2a"), ("Discriminante", "Δ = b² − 4ac"), ("Suma de raíces", "x₁ + x₂ = −b / a"), ("Producto de raíces", "x₁ · x₂ = c / a"), ("Vértice", "x_v = −b / 2a")],
             [(C + "matematicas-avanzadas/ecuaciones-segundo-grado/", "Calculadora"), (G + "como-resolver-ecuaciones-de-segundo-grado/", "Guía")], "Δ > 0: dos raíces reales · Δ = 0: una raíz doble · Δ < 0: sin raíces reales."),
            ("Recta y distancia", [("Pendiente", "m = (y₂ − y₁) / (x₂ − x₁)"), ("Ecuación explícita", "y = m·x + b"), ("Distancia", "d = √((x₂−x₁)² + (y₂−y₁)²)"), ("Punto medio", "M = ((x₁+x₂)/2 ; (y₁+y₂)/2)"), ("Perpendiculares", "m₁ · m₂ = −1")],
             [(C + "matematicas-avanzadas/recta-y-distancia-entre-puntos/", "Calculadora"), (G + "como-calcular-la-pendiente-y-la-distancia-entre-dos-puntos/", "Guía")], ""),
            ("Regla de tres y MCD/MCM", [("Directa", "x = b · c / a"), ("Inversa", "x = a · b / c"), ("Relación MCD y MCM", "MCD(a,b) · MCM(a,b) = a · b")],
             [(C + "matematicas-avanzadas/regla-de-tres/", "Regla de tres"), (C + "matematicas-avanzadas/mcd-y-mcm/", "MCD y MCM")], ""),
            ("Áreas y perímetros", [("Triángulo", "A = b · h / 2"), ("Rectángulo", "A = b · h"), ("Trapecio", "A = (B + b) · h / 2"), ("Rombo", "A = D · d / 2"), ("Círculo", "A = π · r²"), ("Circunferencia", "P = 2 · π · r"), ("Pitágoras", "a² + b² = c²")],
             [(C + "matematicas-avanzadas/calculadora-de-areas-y-volumenes/", "Calculadora"), (G + "como-calcular-areas-y-volumenes/", "Guía"), (G + "teorema-de-pitagoras-explicado/", "Pitágoras")], ""),
            ("Volúmenes", [("Cubo", "V = a³"), ("Prisma", "V = A_base · h"), ("Cilindro", "V = π · r² · h"), ("Cono", "V = π · r² · h / 3"), ("Esfera", "V = 4 · π · r³ / 3"), ("Superficie de la esfera", "S = 4 · π · r²")],
             [(C + "matematicas-avanzadas/calculadora-de-areas-y-volumenes/", "Calculadora"), (G + "como-calcular-areas-y-volumenes/", "Guía")], ""),
            ("Trigonometría", [("Seno", "sen θ = cat. opuesto / hipotenusa"), ("Coseno", "cos θ = cat. adyacente / hipotenusa"), ("Tangente", "tan θ = sen θ / cos θ"), ("Identidad", "sen²θ + cos²θ = 1"), ("Teorema del seno", "a/sen A = b/sen B = c/sen C"), ("Teorema del coseno", "c² = a² + b² − 2ab·cos C"), ("Radianes", "π rad = 180°")],
             [(C + "matematicas-avanzadas/resolucion-de-triangulos/", "Calculadora"), (G + "teorema-del-seno-y-del-coseno/", "Guía"), (G + "grados-y-radianes/", "Radianes")], "Valores: sen 30° = ½ · sen 45° = √2/2 · sen 60° = √3/2 (el coseno, al revés)."),
            ("Progresiones", [("Aritmética: término", "aₙ = a₁ + (n − 1)·d"), ("Aritmética: suma", "Sₙ = n · (a₁ + aₙ) / 2"), ("Geométrica: término", "aₙ = a₁ · rⁿ⁻¹"), ("Geométrica: suma", "Sₙ = a₁ · (rⁿ − 1) / (r − 1)"), ("Suma infinita", "S = a₁ / (1 − r)  (|r| < 1)")],
             [(C + "matematicas-avanzadas/progresiones-aritmeticas-y-geometricas/", "Calculadora"), (G + "progresiones-aritmeticas-y-geometricas/", "Guía")], ""),
            ("Combinatoria", [("Factorial", "n! = n · (n−1) · … · 2 · 1"), ("Permutaciones", "P(n,r) = n! / (n − r)!"), ("Combinaciones", "C(n,r) = n! / (r! · (n − r)!)")],
             [(C + "estadistica/permutaciones-y-combinaciones/", "Calculadora"), (G + "permutaciones-vs-combinaciones/", "Guía")], "Si importa el orden: permutaciones. Si no importa: combinaciones."),
        ])

# ============================================================== FÍSICA
subject("fisica", "Formulario de Física para Imprimir (PDF): Cinemática, Dinámica, Energía y Electricidad", "Formulario de Física",
        "Formulario de física para imprimir en A4: MRU y MRUA, caída libre, tiro oblicuo, leyes de Newton, energía, movimiento circular, gravitación, presión, calor, electricidad y óptica.",
        "Las fórmulas de física general ordenadas por tema, con las constantes más usadas. Cada tarjeta enlaza a la calculadora y a la guía con ejemplos resueltos.",
        [
            ("Cinemática: MRU y MRUA", [("MRU", "d = v · t"), ("Velocidad final", "v = v₀ + a · t"), ("Distancia", "d = v₀·t + a·t² / 2"), ("Sin el tiempo", "v² = v₀² + 2 · a · d"), ("Distancia media", "d = (v₀ + v) · t / 2")],
             [(C + "fisica/cinematica-mru-mrua/", "Calculadora"), (G + "formulas-de-mru-y-mrua/", "Guía")], "Para pasar de km/h a m/s, dividir por 3,6."),
            ("Caída libre", [("Velocidad", "v = g · t"), ("Altura", "h = g · t² / 2"), ("Velocidad de impacto", "v = √(2 · g · h)"), ("Gravedad terrestre", "g = 9,81 m/s²")],
             [(C + "fisica/caida-libre-y-tiro-oblicuo/", "Calculadora"), (G + "caida-libre-y-tiro-oblicuo-explicados/", "Guía")], ""),
            ("Tiro oblicuo", [("Componentes", "vₓ = v₀·cos θ · v_y = v₀·sen θ"), ("Alcance (desde el suelo)", "R = v₀² · sen 2θ / g"), ("Altura máxima", "h = v₀² · sen²θ / (2g)"), ("Tiempo de vuelo", "t = 2 · v₀ · sen θ / g")],
             [(C + "fisica/caida-libre-y-tiro-oblicuo/", "Calculadora"), (G + "caida-libre-y-tiro-oblicuo-explicados/", "Guía")], "Sin rozamiento del aire."),
            ("Dinámica", [("Segunda ley de Newton", "F = m · a"), ("Peso", "P = m · g"), ("Rozamiento", "F_r = μ · N"), ("Ley de Hooke", "F = k · x")],
             [(C + "fisica/segunda-ley-de-newton/", "Calculadora"), (G + "segunda-ley-de-newton-explicada/", "Guía"), (C + "ingenieria/ley-de-hooke/", "Hooke")], "Unidades: F en newton (N), m en kg, a en m/s²."),
            ("Trabajo, energía y potencia", [("Trabajo", "W = F · d · cos θ"), ("Energía cinética", "E_c = m · v² / 2"), ("Energía potencial", "E_p = m · g · h"), ("Energía elástica", "E = k · x² / 2"), ("Potencia", "P = W / t"), ("Conservación", "E_m = E_c + E_p = constante")],
             [(C + "fisica/trabajo-y-potencia/", "Trabajo y potencia"), (C + "fisica/energia-cinetica-y-potencial/", "Energía"), (G + "energia-cinetica-y-potencial-explicada/", "Guía")], "1 CV = 735,5 W · 1 HP = 745,7 W."),
            ("Movimiento circular uniforme", [("Período y frecuencia", "T = 1 / f"), ("Velocidad angular", "ω = 2π / T = 2π · f"), ("Velocidad lineal", "v = ω · r"), ("Aceleración centrípeta", "a = v² / r = ω² · r")],
             [(C + "fisica/calculadora-de-movimiento-circular/", "Calculadora"), (G + "movimiento-circular-uniforme-explicado/", "Guía")], "1 rpm = 1/60 Hz."),
            ("Péndulo simple", [("Período", "T = 2π · √(L / g)"), ("Longitud", "L = g · T² / (4π²)"), ("Gravedad", "g = 4π² · L / T²")],
             [(C + "fisica/calculadora-de-pendulo-simple/", "Calculadora"), (G + "periodo-del-pendulo-simple/", "Guía")], "Válido para ángulos chicos."),
            ("Gravitación universal", [("Fuerza", "F = G · m₁ · m₂ / r²"), ("Gravedad de un astro", "g = G · M / r²"), ("Velocidad orbital", "v = √(G · M / r)"), ("Velocidad de escape", "v = √(2 · G · M / r)")],
             [(C + "fisica/calculadora-de-gravitacion-universal/", "Calculadora"), (G + "ley-de-gravitacion-universal-explicada/", "Guía")], "G = 6,6743 × 10⁻¹¹ N·m²/kg²."),
            ("Fluidos y presión", [("Densidad", "ρ = m / V"), ("Presión", "P = F / A"), ("Presión hidrostática", "P = ρ · g · h"), ("Equivalencia", "1 atm = 101.325 Pa = 760 mmHg")],
             [(C + "fisica/calculadora-de-densidad/", "Densidad"), (C + "fisica/calculadora-de-presion/", "Presión"), (G + "presion-y-presion-hidrostatica/", "Guía")], "Agua: ρ = 1.000 kg/m³ = 1 g/cm³."),
            ("Calor", [("Calorimetría", "Q = m · c · ΔT"), ("Equilibrio térmico", "Q_cedido = Q_absorbido"), ("Equivalencia", "1 cal = 4,184 J"), ("c del agua", "4,186 J / (g·°C)")],
             [(C + "fisica/calculadora-de-calor-especifico/", "Calculadora"), (G + "calor-especifico-y-calorimetria/", "Guía")], ""),
            ("Electricidad", [("Ley de Ohm", "V = I · R"), ("Potencia", "P = V · I = I² · R"), ("Resistencias en serie", "R = R₁ + R₂ + …"), ("En paralelo", "1/R = 1/R₁ + 1/R₂ + …"), ("Ley de Coulomb", "F = k · q₁ · q₂ / r²")],
             [(C + "fisica/ley-de-ohm/", "Ohm"), (C + "ingenieria/resistencias-serie-paralelo/", "Serie y paralelo"), (C + "fisica/calculadora-de-ley-de-coulomb/", "Coulomb"), (G + "ley-de-ohm-explicada/", "Guía")], "k = 8,99 × 10⁹ N·m²/C²."),
            ("Óptica y ondas", [("Ley de Snell", "n₁ · sen θ₁ = n₂ · sen θ₂"), ("Índice de refracción", "n = c / v"), ("Ángulo crítico", "θc = arcsen(n₂ / n₁)"), ("Ondas", "v = λ · f")],
             [(C + "fisica/calculadora-de-ley-de-snell/", "Calculadora"), (G + "ley-de-snell-y-refraccion-de-la-luz/", "Guía")], "c = 299.792.458 m/s."),
            ("Constantes útiles", [("Gravedad terrestre", "g = 9,81 m/s²"), ("Velocidad de la luz", "c = 3,00 × 10⁸ m/s"), ("Constante gravitatoria", "G = 6,67 × 10⁻¹¹ N·m²/kg²"), ("Carga del electrón", "e = 1,602 × 10⁻¹⁹ C"), ("Masa del electrón", "mₑ = 9,109 × 10⁻³¹ kg"), ("Masa del protón", "mₚ = 1,673 × 10⁻²⁷ kg")], [], ""),
        ])

# ============================================================== QUÍMICA
subject("quimica", "Formulario de Química para Imprimir (PDF): Mol, Soluciones, pH y Gases", "Formulario de Química",
        "Formulario de química para imprimir en A4: mol y masa molar, molaridad, diluciones, pH, gases ideales, estequiometría, ppm, propiedades coligativas y constantes.",
        "Las fórmulas y constantes de química general en una hoja. Cada tarjeta enlaza a la calculadora y a la guía con ejemplos resueltos.",
        [
            ("Mol y masa molar", [("Moles", "n = m / M"), ("Masa", "m = n · M"), ("Partículas", "N = n · Nₐ"), ("Número de Avogadro", "Nₐ = 6,022 × 10²³ mol⁻¹")],
             [(C + "quimica/calculadora-de-moles/", "Moles"), (C + "quimica/calculadora-de-masa-molar/", "Masa molar"), (G + "como-calcular-moles/", "Guía")], "M (masa molar) se expresa en g/mol."),
            ("Concentración de soluciones", [("Molaridad", "M = n_soluto / V_solución (L)"), ("Molalidad", "m = n_soluto / kg de solvente"), ("% masa/masa", "% m/m = m_soluto / m_solución × 100"), ("% masa/volumen", "% m/v = g de soluto / 100 mL"), ("Fracción molar", "χ = nᵢ / n_total"), ("ppm (agua diluida)", "1 ppm = 1 mg/L")],
             [(C + "quimica/calculadora-de-molaridad/", "Molaridad"), (C + "quimica/calculadora-de-concentracion-ppm/", "ppm"), (G + "como-calcular-molaridad/", "Guía")], ""),
            ("Diluciones", [("Dilución", "C₁ · V₁ = C₂ · V₂"), ("Factor de dilución", "FD = V_final / V_alícuota")],
             [(C + "quimica/calculadora-de-diluciones/", "Calculadora"), (G + "como-hacer-una-dilucion/", "Guía")], "Los moles de soluto no cambian al diluir."),
            ("pH y pOH", [("pH", "pH = −log[H⁺]"), ("pOH", "pOH = −log[OH⁻]"), ("Relación (25 °C)", "pH + pOH = 14"), ("Producto iónico", "Kw = [H⁺]·[OH⁻] = 1 × 10⁻¹⁴")],
             [(C + "quimica/calculadora-de-ph/", "Calculadora"), (G + "como-calcular-ph-y-poh/", "Guía")], "pH < 7: ácida · pH = 7: neutra · pH > 7: básica."),
            ("Gases", [("Gas ideal", "P · V = n · R · T"), ("Boyle (T cte.)", "P₁V₁ = P₂V₂"), ("Charles (P cte.)", "V₁/T₁ = V₂/T₂"), ("Gay-Lussac (V cte.)", "P₁/T₁ = P₂/T₂"), ("Ley combinada", "P₁V₁/T₁ = P₂V₂/T₂"), ("Dalton", "P_total = P₁ + P₂ + …"), ("Volumen molar (CNPT)", "22,414 L/mol")],
             [(C + "quimica/calculadora-de-gases-ideales/", "Gases ideales"), (C + "quimica/leyes-de-los-gases/", "Leyes de los gases"), (G + "ley-de-los-gases-ideales/", "Guía")], "R = 0,08206 L·atm/(mol·K) = 8,314 J/(mol·K). La temperatura, siempre en kelvin: K = °C + 273,15."),
            ("Estequiometría", [("Rendimiento", "% = rend. real / rend. teórico × 100"), ("Reactivo limitante", "el de menor n / coeficiente")],
             [(C + "quimica/estequiometria-y-reactivo-limitante/", "Calculadora"), (C + "quimica/balanceo-de-ecuaciones-quimicas/", "Balanceo"), (G + "estequiometria-y-reactivo-limitante-paso-a-paso/", "Guía")], "Se parte siempre de la ecuación balanceada."),
            ("Propiedades coligativas", [("Descenso crioscópico", "ΔT_f = i · K_f · m"), ("Ascenso ebulloscópico", "ΔT_b = i · K_b · m"), ("Agua", "K_f = 1,86 · K_b = 0,512 °C·kg/mol")],
             [(C + "quimica/calculadora-de-propiedades-coligativas/", "Calculadora"), (G + "propiedades-coligativas-crioscopia-y-ebulloscopia/", "Guía")], "i: factor de van't Hoff (1 azúcar, 2 NaCl, 3 CaCl₂)."),
            ("Calor", [("Calorimetría", "Q = m · c · ΔT"), ("Equivalencia", "1 cal = 4,184 J")],
             [(C + "fisica/calculadora-de-calor-especifico/", "Calculadora"), (G + "calor-especifico-y-calorimetria/", "Guía")], ""),
            ("Constantes útiles", [("Número de Avogadro", "Nₐ = 6,022 × 10²³ mol⁻¹"), ("Constante de los gases", "R = 0,08206 L·atm/(mol·K)"), ("Constante de Faraday", "F = 96.485 C/mol"), ("Densidad del agua", "1,00 g/cm³"), ("CNPT", "0 °C y 1 atm")], [], ""),
        ])

# ============================================================== ESTADÍSTICA
subject("estadistica", "Formulario de Estadística y Probabilidad para Imprimir (PDF)", "Formulario de Estadística y Probabilidad",
        "Formulario de estadística y probabilidad para imprimir en A4: media, desvío estándar, puntaje Z, probabilidad, binomial, intervalo de confianza, tamaño de muestra y regresión.",
        "Las fórmulas de estadística descriptiva, probabilidad e inferencia básica en una hoja. Cada tarjeta enlaza a la calculadora y a la guía con ejemplos resueltos.",
        [
            ("Medidas de centralización", [("Media", "x̄ = Σx / n"), ("Media ponderada", "x̄ = Σ(w·x) / Σw"), ("Mediana", "valor central de los datos ordenados"), ("Moda", "valor que más se repite"), ("Media geométrica", "GM = ⁿ√(x₁·x₂·…·xₙ)"), ("Media armónica", "HM = n / Σ(1/x)")],
             [(C + "estadistica/calculadora-estadistica-descriptiva/", "Descriptiva"), (C + "estadistica/calculadora-de-medias/", "Medias"), (G + "media-aritmetica-geometrica-y-armonica/", "Guía")], "Para positivos: HM ≤ GM ≤ AM."),
            ("Dispersión", [("Rango", "máximo − mínimo"), ("Varianza poblacional", "σ² = Σ(x − μ)² / N"), ("Varianza muestral", "s² = Σ(x − x̄)² / (n − 1)"), ("Desvío estándar", "s = √s²"), ("Coef. de variación", "CV = s / x̄ × 100")],
             [(C + "estadistica/calculadora-estadistica-descriptiva/", "Calculadora"), (G + "como-calcular-desviacion-estandar/", "Guía")], ""),
            ("Puntaje Z y distribución normal", [("Puntaje Z", "z = (x − μ) / σ"), ("Dentro de ±1σ", "≈ 68 %"), ("Dentro de ±2σ", "≈ 95 %"), ("Dentro de ±3σ", "≈ 99,7 %")],
             [(C + "estadistica/distribucion-normal/", "Calculadora"), (G + "puntaje-z-y-curva-normal/", "Guía")], ""),
            ("Probabilidad", [("Evento", "P(A) = casos favorables / posibles"), ("Complemento", "P(no A) = 1 − P(A)"), ("Unión", "P(A∪B) = P(A) + P(B) − P(A∩B)"), ("Independientes", "P(A∩B) = P(A) · P(B)"), ("Condicional", "P(A|B) = P(A∩B) / P(B)"), ("Al menos uno", "1 − (1 − p)ⁿ")],
             [(C + "estadistica/calculadora-de-probabilidad/", "Calculadora"), (G + "como-calcular-probabilidades/", "Guía")], ""),
            ("Combinatoria", [("Factorial", "n! = n · (n−1) · … · 1"), ("Permutaciones", "P(n,r) = n! / (n − r)!"), ("Combinaciones", "C(n,r) = n! / (r!·(n − r)!)"), ("Con repetición", "n! / (n₁! · n₂! · …)")],
             [(C + "estadistica/permutaciones-y-combinaciones/", "Calculadora"), (G + "permutaciones-vs-combinaciones/", "Guía")], ""),
            ("Distribución binomial", [("Probabilidad", "P(X=k) = C(n,k) · pᵏ · (1−p)ⁿ⁻ᵏ"), ("Media", "μ = n · p"), ("Varianza", "σ² = n · p · (1 − p)")],
             [(C + "estadistica/distribucion-binomial/", "Calculadora"), (G + "distribucion-binomial-explicada/", "Guía")], "n intentos independientes, con probabilidad p de éxito en cada uno."),
            ("Intervalo de confianza (media)", [("Con σ conocido", "x̄ ± z · σ / √n"), ("Con σ estimado", "x̄ ± t · s / √n"), ("z al 90 %", "1,645"), ("z al 95 %", "1,960"), ("z al 99 %", "2,576")],
             [(C + "estadistica/intervalo-de-confianza/", "Calculadora"), (G + "intervalo-de-confianza-explicado/", "Guía")], ""),
            ("Tamaño de muestra", [("Para una proporción", "n = z² · p(1−p) / e²"), ("Para una media", "n = (z · σ / e)²")],
             [(C + "estadistica/tamano-de-muestra/", "Calculadora"), (G + "como-calcular-el-tamano-de-una-muestra/", "Guía")], "Sin dato previo de p, usar p = 0,5 (el peor caso)."),
            ("Regresión lineal", [("Recta", "y = a + b·x"), ("Pendiente", "b = (nΣxy − ΣxΣy) / (nΣx² − (Σx)²)"), ("Ordenada", "a = ȳ − b · x̄"), ("Correlación", "r = (nΣxy − ΣxΣy) / √((nΣx²−(Σx)²)(nΣy²−(Σy)²))"), ("Determinación", "R² = r²")],
             [(C + "estadistica/regresion-lineal/", "Calculadora"), (G + "regresion-lineal-y-correlacion/", "Guía")], "r va de −1 a 1."),
            ("Errores de medición", [("Error absoluto", "E = |medido − real|"), ("Error relativo", "e = E / |real|"), ("Error porcentual", "e % = e × 100"), ("Error estándar de la media", "s / √n")],
             [(C + "estadistica/calculadora-de-error-absoluto-y-relativo/", "Calculadora"), (G + "error-absoluto-relativo-y-porcentual/", "Guía")], ""),
            ("Promedio de notas", [("Promedio simple", "(n₁ + n₂ + … + nₖ) / k"), ("Ponderado", "Σ(nota · peso) / Σ pesos"), ("Nota que necesito", "(objetivo·(Σp + p_f) − Σ(nota·peso)) / p_f")],
             [(C + "estadistica/calculadora-de-promedio-de-notas/", "Calculadora"), (G + "como-calcular-promedio-de-notas/", "Guía")], ""),
        ])

# ============================================================== FINANZAS Y VIDA COTIDIANA
subject("finanzas", "Formulario de Finanzas y Vida Cotidiana para Imprimir (PDF): Porcentajes, Interés e IVA", "Formulario de Finanzas y Vida Cotidiana",
        "Formulario de finanzas y vida cotidiana para imprimir en A4: porcentajes, IVA, interés simple y compuesto, cuotas, TNA y TEA, inflación, margen, ahorro, IMC y combustible.",
        "Las fórmulas de cuentas cotidianas y matemática financiera básica en una hoja. Cada tarjeta enlaza a la calculadora y a la guía con ejemplos resueltos.",
        [
            ("Porcentajes", [("P % de N", "N · P / 100"), ("Aumento de P %", "valor × (1 + P/100)"), ("Descuento de P %", "valor × (1 − P/100)"), ("Variación porcentual", "(final − inicial) / inicial × 100"), ("Descuentos sucesivos", "factor = (1 − p₁)(1 − p₂)…")],
             [(C + "finanzas/calculadora-de-porcentajes/", "Calculadora"), (C + "finanzas/descuentos-sucesivos/", "Sucesivos"), (G + "como-calcular-porcentajes/", "Guía")], ""),
            ("IVA", [("Precio con IVA", "neto × (1 + alícuota)"), ("Neto desde el total", "total / (1 + alícuota)"), ("IVA contenido", "total − neto"), ("Alícuotas habituales", "21 % · 10,5 % · 27 %")],
             [(C + "finanzas/calculadora-de-iva/", "Calculadora"), (G + "como-calcular-iva/", "Guía")], ""),
            ("Interés simple y compuesto", [("Interés simple", "I = C · i · t"), ("Monto simple", "M = C · (1 + i·t)"), ("Monto compuesto", "M = C · (1 + i)ⁿ"), ("Con aportes periódicos", "M = C(1+i)ⁿ + A·((1+i)ⁿ − 1) / i")],
             [(C + "finanzas/calculadora-de-interes-simple/", "Interés simple"), (C + "finanzas/interes-compuesto/", "Compuesto"), (G + "interes-simple-vs-compuesto/", "Guía")], "La tasa y el tiempo tienen que estar en la misma unidad."),
            ("Tasas", [("TEA desde la TNA", "TEA = (1 + TNA/m)ᵐ − 1"), ("TNA mensual", "TNA / 12"), ("Mensual equivalente", "(1 + TEA)^(1/12) − 1"), ("Inflación acumulada", "Π(1 + πᵢ) − 1")],
             [(C + "finanzas/calculadora-de-plazo-fijo/", "Plazo fijo"), (C + "finanzas/calculadora-de-inflacion-acumulada/", "Inflación"), (G + "como-calcular-un-plazo-fijo-tna-y-tea/", "Guía")], "m: veces que capitaliza por año."),
            ("Préstamos (sistema francés)", [("Cuota", "C = P · i / (1 − (1 + i)⁻ⁿ)"), ("Interés del período", "saldo × i"), ("Total pagado", "cuota × n")],
             [(C + "finanzas/amortizacion-prestamos/", "Calculadora"), (G + "como-calcular-cuota-de-prestamo/", "Guía"), (C + "finanzas/cuotas-vs-contado/", "Cuotas vs contado")], ""),
            ("Margen y markup", [("Markup", "(precio − costo) / costo"), ("Margen", "(precio − costo) / precio"), ("Precio con markup", "costo × (1 + markup)")],
             [(C + "finanzas/calculadora-de-margen-y-markup/", "Calculadora"), (G + "diferencia-entre-margen-y-markup/", "Guía")], "El margen nunca llega al 100 %; el markup sí puede superarlo."),
            ("Meta de ahorro", [("Aporte mensual", "A = (Meta − P·(1+i)ⁿ) · i / ((1+i)ⁿ − 1)"), ("Sin interés", "A = (Meta − P) / n")],
             [(C + "finanzas/calculadora-de-meta-de-ahorro/", "Calculadora"), (G + "como-calcular-cuanto-ahorrar-para-una-meta/", "Guía")], "i = TNA / 12 con capitalización mensual."),
            ("Salud y nutrición", [("IMC", "peso (kg) / altura² (m)"), ("TMB hombres", "10·peso + 6,25·altura − 5·edad + 5"), ("TMB mujeres", "10·peso + 6,25·altura − 5·edad − 161"), ("Calorías de mantenimiento", "TMB × factor de actividad")],
             [(C + "vida-diaria/calculadora-de-imc/", "IMC"), (C + "vida-diaria/calculadora-de-calorias-y-metabolismo-basal/", "Calorías"), (G + "como-calcular-el-imc/", "Guía")], "Peso en kg, altura en cm en la fórmula de TMB. Son estimaciones orientativas."),
            ("Auto y combustible", [("Consumo", "L/100 km = 100 / (km/L)"), ("Litros de un viaje", "km × (L/100 km) / 100"), ("Autonomía", "litros / (L/100 km) × 100")],
             [(C + "vida-diaria/calculadora-de-consumo-de-combustible/", "Calculadora"), (G + "como-calcular-el-consumo-de-combustible-de-un-auto/", "Guía")], ""),
            ("Propina y cuenta", [("Propina", "cuenta × % / 100"), ("Por persona", "(cuenta + propina) / personas")],
             [(C + "vida-diaria/calculadora-de-propina/", "Calculadora"), (G + "como-calcular-la-propina-y-dividir-la-cuenta/", "Guía")], ""),
        ])


def sub(pattern, repl, text, flags=0):
    new, n = re.subn(pattern, lambda _m: repl, text, count=1, flags=flags)
    assert n == 1, pattern
    return new


def make_page(path_slug, title, desc, h1, main_html, jsonld_name, crumbs, pdf=None):
    url = f"{BASE}/formularios/{path_slug}/" if path_slug else f"{BASE}/formularios/"
    pdf_ld = ""
    if pdf:
        pdf_ld = f'\n      "encoding": {{ "@type": "MediaObject", "contentUrl": "{BASE}{pdf}", "encodingFormat": "application/pdf" }},'
    s = TEMPLATE
    s = sub(r"<title>.*?</title>", f"<title>{E(title)} | Calculadora Científica</title>", s)
    s = sub(r'<meta name="description" content="[^"]*" />', f'<meta name="description" content="{E(desc)}" />', s)
    s = sub(r'<link rel="canonical" href="[^"]*" />', f'<link rel="canonical" href="{url}" />', s)
    s = sub(r'<link rel="alternate" hreflang="es-AR" href="[^"]*" />', f'<link rel="alternate" hreflang="es-AR" href="{url}" />', s)
    s = sub(r'<link rel="alternate" hreflang="es" href="[^"]*" />', f'<link rel="alternate" hreflang="es" href="{url}" />', s)
    s = sub(r'<meta property="og:title" content="[^"]*" />', f'<meta property="og:title" content="{E(h1)}" />', s)
    s = sub(r'<meta property="og:description" content="[^"]*" />', f'<meta property="og:description" content="{E(desc)}" />', s)
    s = sub(r'<meta property="og:url" content="[^"]*" />', f'<meta property="og:url" content="{url}" />', s)
    items = ",\n        ".join(f'{{ "@type": "ListItem", "position": {i + 1}, "name": "{E(n)}", "item": "{BASE}{u}" }}' for i, (n, u) in enumerate(crumbs))
    jsonld = f"""<script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@graph": [
    {{
      "@type": "LearningResource",
      "name": "{E(h1)}",
      "url": "{url}",
      "description": "{E(desc)}",
      "inLanguage": "es-AR",
      "learningResourceType": "Formulario",
      "isAccessibleForFree": true,{pdf_ld}
      "educationalLevel": "Secundario y universitario básico",
      "publisher": {{ "@type": "Organization", "name": "Calculadora Científica", "url": "{BASE}/" }}
    }},
    {{
      "@type": "BreadcrumbList",
      "itemListElement": [
        {items}
      ]
    }}
  ]
}}
</script>"""
    s = sub(r'<script type="application/ld\+json">.*?</script>', jsonld, s, re.S)
    s = sub(r"</head>", STYLE + "\n</head>", s)
    # migas de pan
    crumb_html = '<li><a href="/" class="hover:text-[var(--color-primary-link)]">Inicio</a></li>'
    for n, u in crumbs[1:-1]:
        crumb_html += f'\n        <li aria-hidden="true">/</li>\n        <li><a href="{u}" class="hover:text-[var(--color-primary-link)]">{E(n)}</a></li>'
    crumb_html += f'\n        <li aria-hidden="true">/</li>\n        <li class="text-[var(--color-text)] font-medium" aria-current="page">{E(crumbs[-1][0])}</li>'
    main = f"""<main id="main-content" class="max-w-6xl mx-auto px-4 sm:px-6 py-8">
    <nav aria-label="Breadcrumb" class="text-sm text-[var(--color-text-muted)] mb-4">
      <ol class="flex flex-wrap items-center gap-1">
        {crumb_html}
      </ol>
    </nav>
{main_html}
  </main>"""
    s = sub(r"<main .*?</main>", main, s, re.S)
    out = ROOT / "formularios" / (path_slug or "") / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(s, encoding="utf-8")
    print("escrito:", out.relative_to(ROOT))


def card(title, rows, links, note):
    body = "\n".join(f'        <div class="fx-row"><span class="fx-l">{E(l)}</span><span class="fx-f">{E(f)}</span></div>' for l, f in rows)
    lk = ""
    if links:
        lk = '\n        <div class="fx-links no-print">' + "".join(f'<a href="{h}">{E(t)} →</a>' for h, t in links) + "</div>"
    nt = f'\n        <p class="fx-note">{E(note)}</p>' if note else ""
    return f'      <section class="surface rounded-2xl fx-card">\n        <h2>{E(title)}</h2>\n{body}{nt}{lk}\n      </section>'


PRINT_BTN = '<button id="fx-print" type="button" class="calc-btn calc-btn--op px-5 py-2.5 font-semibold no-print">🖨 Imprimir</button>'
DL_BTN = '<a href="/formularios/pdf/formulario-{slug}.pdf" download class="calc-btn calc-btn--op inline-block px-5 py-2.5 font-semibold no-print">⬇ Descargar PDF</a>'
PRINT_JS = """<script>
  (function () {
    var b = document.getElementById("fx-print");
    if (b) b.addEventListener("click", function () { window.print(); });
  })();
</script>"""

for sj in SUBJECTS:
    cards = "\n".join(card(*sec) for sec in sj["sections"])
    main = f"""    <h1 class="font-display font-extrabold text-2xl sm:text-3xl">{E(sj['h1'])}</h1>
    <p class="fx-intro mt-2 text-[var(--color-text-muted)] leading-relaxed">{E(sj['intro'])}</p>
    <p class="mt-4 no-print flex flex-wrap gap-3">{DL_BTN.format(slug=sj['slug'])}{PRINT_BTN}</p>
    <p class="mt-2 text-xs text-[var(--color-text-muted)] no-print">PDF de una hoja A4 (unos 200 KB), listo para imprimir o compartir. También podés usar "Imprimir" y elegir "Guardar como PDF". Los enlaces a las calculadoras y guías están solo en esta página.</p>
    <div class="fx-grid mt-6">
{cards}
    </div>
    <p class="fx-print-foot">calculadoracientifica.com.ar · {E(sj['h1'])} · Fórmulas de referencia: verificá las condiciones de cada una antes de aplicarlas.</p>
    <section class="no-print mt-6 surface rounded-2xl p-5 text-sm text-[var(--color-text-muted)] leading-relaxed">
      <h2 class="font-display font-semibold text-lg text-[var(--color-text)] mb-1">¿Para qué sirve este formulario?</h2>
      <p>Para repasar, resolver ejercicios y tener a mano las fórmulas con sus unidades. Cada tarjeta enlaza a la calculadora que hace la cuenta con el desarrollo paso a paso y a la guía con ejemplos resueltos. Podés compartir esta página con tus estudiantes o compañeros: es gratuita y no requiere registro. Si encontrás un error, escribinos desde <a class="text-[var(--color-primary-link)] hover:underline" href="/contacto/">Contacto</a>.</p>
      <p class="mt-2">Otros formularios: <a class="text-[var(--color-primary-link)] hover:underline" href="/formularios/">ver todos</a>.</p>
    </section>
    {PRINT_JS}"""
    make_page(sj["slug"], sj["title"], sj["desc"], sj["h1"], main, sj["h1"], [("Inicio", "/"), ("Formularios", "/formularios/"), (sj["h1"], f"/formularios/{sj['slug']}/")],
              pdf=f"/formularios/pdf/formulario-{sj['slug']}.pdf")

# ---------------------------------------------------------------- índice
cards_idx = "\n".join(
    f"""      <a href="/formularios/{sj['slug']}/" class="surface block rounded-2xl p-5 shadow-sm hover:shadow-md hover:-translate-y-0.5 transition-all duration-150">
        <h2 class="font-display font-semibold text-lg text-[var(--color-text)]">{E(sj['h1'])}</h2>
        <p class="mt-1.5 text-sm text-[var(--color-text-muted)] leading-relaxed">{E(sj['intro'].split('. Cada')[0])}.</p>
        <p class="mt-2 text-xs text-[var(--color-text-muted)]">{len(sj['sections'])} temas · {sum(len(s[1]) for s in sj['sections'])} fórmulas</p>
        <span class="mt-3 inline-flex items-center gap-1 text-sm font-semibold text-[var(--color-primary-link)]">Abrir formulario →</span>
      </a>"""
    for sj in SUBJECTS)
pdf_list = "\n".join(f'        <li><a class="text-[var(--color-primary-link)] hover:underline" href="/formularios/pdf/formulario-{sj["slug"]}.pdf" download>⬇ {E(sj["h1"])} (PDF)</a></li>' for sj in SUBJECTS)
idx_main = f"""    <h1 class="font-display font-extrabold text-2xl sm:text-3xl">Formularios para imprimir</h1>
    <p class="mt-2 text-[var(--color-text-muted)] leading-relaxed">Hojas de fórmulas por materia, listas para imprimir en A4 o guardar como PDF. Gratis, sin registro, con las unidades y condiciones de cada fórmula. Cada tema enlaza a la calculadora que hace la cuenta paso a paso y a la guía con ejemplos resueltos.</p>
    <div class="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-6">
{cards_idx}
    </div>
    <section class="mt-8 surface rounded-2xl p-5 text-sm text-[var(--color-text-muted)] leading-relaxed">
      <h2 class="font-display font-semibold text-lg text-[var(--color-text)] mb-2">Descargas directas (PDF, una hoja A4)</h2>
      <ul class="space-y-1">
{pdf_list}
      </ul>
    </section>
    <section class="mt-4 surface rounded-2xl p-5 text-sm text-[var(--color-text-muted)] leading-relaxed">
      <h2 class="font-display font-semibold text-lg text-[var(--color-text)] mb-1">Para docentes y estudiantes</h2>
      <ul class="list-disc list-inside space-y-1">
        <li>Podés imprimir las hojas para tus clases o compartir el enlace en el aula virtual: no hace falta registrarse.</li>
        <li>Los PDF se pueden descargar, imprimir y compartir libremente; si los usás en clase, agradecemos que cites calculadoracientifica.com.ar.</li>
        <li>Si falta una fórmula o hay algún error, escribinos desde <a class="text-[var(--color-primary-link)] hover:underline" href="/contacto/">Contacto</a>.</li>
      </ul>
    </section>"""
make_page("", "Formularios para Imprimir (PDF): Matemática, Física, Química, Estadística y Finanzas", "Hojas de fórmulas por materia, listas para imprimir en A4 o guardar como PDF: matemática, física, química, estadística y probabilidad, finanzas y vida cotidiana. Gratis y sin registro.",
          "Formularios para imprimir", idx_main, "Formularios para imprimir", [("Inicio", "/"), ("Formularios para imprimir", "/formularios/")])
print("formulas totales:", sum(len(s[1]) for sj in SUBJECTS for s in sj["sections"]))
