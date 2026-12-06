"""t332u: the GoC deposits-at-banks card shows the official next publication date.

Presentation only. The date 2026-12-26 is already in fiscal.json
(government_deposits_banks.next_publication). New tests; no existing
tests, thresholds or formulas are edited.
t510u (orden de Sander 5-dic-2026, autoriza actualizar los tests CAD que dependen de series retiradas): V36811 sale
del panel; la fecha oficial de próxima publicación se comprueba en la referencia mensual V41552773 (mismo calendario).
  python -m ingest.tests_cad_deposits_government_next_pub
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "cad" / "index.html").read_text(encoding="utf-8")
FISCAL = ROOT / "data" / "cad" / "fiscal.json"
BANKING = ROOT / "data" / "cad" / "banking.json"


def check(cond, msg, fails):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond:
        fails.append(msg)


def test_json_has_official_next_publication(fails):
    # t510u (orden de Sander 5-dic-2026): V36811 retired from both layers; the official StatCan/C2 next-publication
    # date is now carried by the block-B monthly reference on the same calendar (V41552773, 10-10-0116).
    fiscal = json.loads(FISCAL.read_text(encoding="utf-8"))
    banking = json.loads(BANKING.read_text(encoding="utf-8"))
    check("government_deposits_banks" not in fiscal["series"] and "deposits_government" not in banking["series"],
          "V36811 is no longer published in fiscal nor banking (t510u)", fails)
    dep = banking["series"]["deposits_public"]
    check(dep.get("next_publication") == "2026-12-26",
          "banking deposits_public.next_publication is 2026-12-26", fails)
    check(dep.get("date") == "2026-09-01",
          "banking deposits_public date stays 2026-09-01 (real month, never rolled forward)", fails)
    # t511u (decisión 8 de Sander): lo mensual vota con poco peso, solo agregado en el bloque B (0,15)
    check(dep.get("badge") == "mensual · referencia" and dep.get("regime_vote") == "bloque B (0.15)",
          "banking deposits_public is labelled «mensual · referencia» and votes only through block B (0.15)", fails)


def test_card_wires_fiscal_next_publication(fails):
    check("ent.next_publication||opts.next_publication" in HTML,
          "card() falls back to opts.next_publication for the on-screen date", fails)
    check("deposits_government" not in HTML and "government_deposits_banks" not in HTML,
          "the retired GoC deposits at banks card is gone from the panel (t510u)", fails)
    needle = "card('banking','deposits_public',"
    check(needle in HTML,
          "deposits held by the public card is on the panel (block B)", fails)


def test_rendered_card_src_contains_26_dic(fails):
    # Mirror of the card() source line («dato … · publicado … · próxima publicación esperada …»).
    banking = json.loads(BANKING.read_text(encoding="utf-8"))
    ent = banking["series"]["deposits_public"]
    nxt = ent.get("next_publication")
    src = "dato %s%s%s" % (ent.get("date") or "—", (" · publicado %s" % ent["published"]) if ent.get("published") else "",
                          (" · próxima publicación esperada %s" % nxt) if nxt else "")
    check("dato 2026-09-01" in src and "próxima publicación esperada 2026-12-26" in src,
          "card source line paints 2026-09-01 and next publication 2026-12-26", fails)
    check("data dated ${ent.date||'—'}${ent.published?' · published '+ent.published:''}${nextPub}" in HTML,  # t548u: rótulo inglés exacto (antes «dato … · publicado …»)
          "card() paints the real data date and the publication date", fails)


def main():
    fails = []
    test_json_has_official_next_publication(fails)
    test_card_wires_fiscal_next_publication(fails)
    test_rendered_card_src_contains_26_dic(fails)
    print("fails=%d" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
