"""t613u (orden de Sander, 9-dic-2026, punto 3) · NZD sin publicar: barrera «ingest.validate» en ERR con health=fresh y «SIN DATO NUEVO».
Archivo nuevo (no modifica ningún test existente). Cubre:
  1) causa: la regla vote_gate (t514u) deja la capa sin voto con traffic NONE y score null; el schema de bloque (t597u, 8-dic) añadió
     «else: score number» para todo lo que no es GBP y la rechazaba («None is not of type 'number'»). Aquí se reproduce el fallo con el
     else antiguo y se comprueba que el schema actual lo acepta;
  2) la barrera sigue cerrada: score null con semáforo distinto de NONE sigue fallando en cualquier moneda, y un score fuera de rango también;
  3) el gemelo inglés de «<sujeto> (referencia mensual de <mes> de <año>): SIN DATO NUEVO» (estado a secas de confirm_text) existe y
     no cambia ninguna de las plantillas con «SIN DATO NUEVO para …»."""
from __future__ import annotations

import copy
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ingest import publish_clean as PC  # noqa: E402
from ingest.texts_en import to_en  # noqa: E402

try:
    import jsonschema
except ImportError:  # el smoke instala requirements.txt; sin jsonschema el test no puede decir nada
    jsonschema = None

def _json(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return json.load(f)


SCHEMA = _json("schema", "block.schema.json")
# el else de t597u (eb3a4ba50) tal como estaba antes del arreglo
OLD_ELSE = {"properties": {"signals": {"properties": {"score": {"type": "number"}}}}}


def _load(ccy, block):
    return _json("data", ccy, "%s.json" % block)


def _errors(doc, schema=SCHEMA):
    return [e.message for e in jsonschema.Draft202012Validator(schema).iter_errors(doc)]


@unittest.skipIf(jsonschema is None, "jsonschema no instalado")
class SchemaVoteGate(unittest.TestCase):
    def _gated_rates(self):
        """data/nzd/rates.json con una entrada de voto sin dato al día, pasada por la misma vote_gate que usa el refresco"""
        cfg = _json("config", "nzd.json")
        rates = copy.deepcopy(_load("nzd", "rates"))
        rates["series"]["ocr"]["status"] = "stale"
        out = PC.vote_gate(cfg, {"rates": rates})
        self.assertEqual([o["block"] for o in out], ["rates"])
        return rates

    def test_base_valida(self):
        for b in ("central_bank", "fiscal", "banking", "rates"):
            self.assertEqual(_errors(_load("nzd", b)), [], b)

    def test_vote_gate_produce_none_y_null(self):
        sg = self._gated_rates()["signals"]
        self.assertEqual((sg["traffic_light"], sg["score"], sg["label"]), ("NONE", None, "SIN DATO NUEVO"))

    def test_reproduce_el_fallo_con_el_else_antiguo(self):
        old = copy.deepcopy(SCHEMA)
        old["else"] = OLD_ELSE
        msgs = _errors(self._gated_rates(), old)
        self.assertIn("None is not of type 'number'", msgs)

    def test_arreglo_acepta_el_estado_sin_voto(self):
        self.assertEqual(_errors(self._gated_rates()), [])

    def test_banking_sin_dato_tambien(self):
        d = copy.deepcopy(_load("nzd", "banking"))
        d["signals"].update({"traffic_light": "NONE", "score": None, "label": "NO DATA"})
        self.assertEqual(_errors(d), [])
        old = copy.deepcopy(SCHEMA)
        old["else"] = OLD_ELSE
        self.assertIn("None is not of type 'number'", _errors(d, old))

    def test_la_barrera_sigue_cerrada(self):
        for ccy in ("nzd", "cad", "aud", "usd", "eur", "jpy", "chf"):
            d = copy.deepcopy(_load(ccy, "rates"))
            d["signals"]["score"] = None  # semáforo vivo con score null: no es un estado de vote_gate
            if d["signals"]["traffic_light"] == "NONE":
                d["signals"]["traffic_light"] = "GREEN"
            self.assertTrue(_errors(d), "%s: GREEN/YELLOW/RED con score null debe seguir fallando" % ccy)
            d = copy.deepcopy(_load(ccy, "rates"))
            d["signals"]["score"] = 3
            self.assertTrue(_errors(d), "%s: score fuera de rango debe seguir fallando" % ccy)
            d = copy.deepcopy(_load(ccy, "rates"))
            d["signals"].update({"traffic_light": "NONE", "score": 3})
            self.assertTrue(_errors(d), "%s: el rango también vale con NONE" % ccy)

    def test_gbp_sin_cambios(self):
        d = copy.deepcopy(_load("gbp", "rates"))
        d["signals"]["score"] = None
        self.assertEqual([m for m in _errors(d) if "None is not of type 'number'" in m], [])


class GemeloIngles(unittest.TestCase):
    def test_estado_a_secas(self):
        casos = {
            "crédito, dinero y depósitos (referencia mensual de octubre de 2026): SIN DATO NUEVO":
                "credit, money and deposits (monthly reference for October 2026): NO NEW DATA",
            "crédito y dinero (referencia mensual de noviembre de 2026): SIN DATO NUEVO":
                "credit and money (monthly reference for November 2026): NO NEW DATA",
        }
        for es, en in casos.items():
            self.assertEqual(to_en(es), (en, True), es)

    def test_plantillas_existentes_igual(self):
        self.assertEqual(to_en("crédito, dinero y depósitos (referencia mensual de octubre de 2026): CONFIRMA la transmisión por precio"),
                         ("credit, money and deposits (monthly reference for October 2026): CONFIRMS the price transmission", True))
        self.assertEqual(to_en("crédito y dinero (referencia mensual de octubre de 2026): SIN DATO NUEVO para la lectura A"),
                         ("credit and money (monthly reference for October 2026): NO NEW DATA for reading A", True))
        self.assertEqual(to_en("crédito, dinero y depósitos (referencia mensual de octubre de 2026): SIN CONTRADICCIÓN con la transmisión por precio (no es confirmación)"),
                         ("credit, money and deposits (monthly reference for October 2026): NO CONTRADICTION with the price transmission (not a confirmation)", True))

    def test_texto_desconocido_sigue_sin_gemelo(self):
        self.assertFalse(to_en("tema inventado (referencia mensual de octubre de 2026): SIN DATO NUEVO")[1])


if __name__ == "__main__":
    unittest.main(verbosity=1)
