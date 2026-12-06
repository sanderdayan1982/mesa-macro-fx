"""t547u / t548u · orden expresa de Sander 6-dic-2026: textos libres del panel en inglés (CAD y AUD).

Los textos que nacen en la configuración llevan su inglés fijo al lado, en config/aud.json y config/cad.json (label_en, note_en, origin_en,
rule_en, calendar_label_en…). Los que escriben los generadores del motor (badges, estados, causas, detalles con cifras) tienen aquí su gemelo
inglés fijo: TEXT_EN (frase fija → inglés) y PATTERNS_EN (plantilla con cifras → la misma plantilla en inglés, con las mismas cifras).
Las citas literales de una fuente se quedan en su idioma original. Un texto español sin inglés no se inventa: queda en la lista de
faltantes, el panel muestra el código y el test falla."""
from __future__ import annotations

import re
from typing import Callable, List, Optional, Tuple

# palabras que delatan un texto en español (minúsculas, palabra completa) y letras propias del español
_ES_WORDS = r"de|del|la|las|los|el|en|sin|con|por|para|según|desde|hasta|una|y|que|se|al|semana|semanal|mensual|diario|diaria|saldo|saldos|caja|vota|fresca|referencia|dato|datos|contexto|banda|tipo|tipos|cartera|vencimientos|vencimiento|toma|objetivo|fuente|cuenta|también|más|menos|sobre|entre|cuando|sube|baja|bancos|banca|crédito|dinero|emisión|subasta|subastas|nivel|régimen|plazo|operaciones|activo|pasivo|ninguna|ninguno|solo|sólo|no vota|retenida|retenido|publicado|publica|próxima|lectura"
_ES_RX = re.compile(r"[áéíóúñÁÉÍÓÚÑ¿¡]|(?<![\w])(%s)(?![\w])" % _ES_WORDS)


def looks_spanish(s: str) -> bool:
    return isinstance(s, str) and bool(_ES_RX.search(s))


# ───────────── frases fijas de los generadores (español → inglés) ─────────────
TEXT_EN = {
}

# ───────────── plantillas con cifras: (regex sobre el texto español, plantilla inglesa con los mismos grupos) ─────────────
PATTERNS_EN: List[Tuple[re.Pattern, Callable[[re.Match], str]]] = [
]


def to_en(s: str, extra: Optional[dict] = None) -> Tuple[str, bool]:
    """Inglés de un texto libre: frase fija (configuración o TEXT_EN) → plantilla con cifras → tal cual si no es español. ok=False si falta."""
    if not isinstance(s, str):
        return s, True
    if extra and s in extra:
        return extra[s], True
    if s in TEXT_EN:
        return TEXT_EN[s], True
    for rx, fn in PATTERNS_EN:
        m = rx.fullmatch(s)
        if m:
            return fn(m), True
    if not looks_spanish(s):
        return s, True
    return s, False
