"""t578u · CHF definitive close: floor-leak lines, one fiscal sign convention, fiscal layer A on net issuance, EFV calendar."""
from datetime import date, datetime, timedelta
import json
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

from . import blocks_chf, blocks_chf_t569u as chf
from .providers_chf import SnbDailyOperationsProvider

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "ingest/fixtures/t578u"
CFG = json.loads((ROOT / "config/chf.json").read_text(encoding="utf-8"))


def _data(name):
    return json.loads((ROOT / f"data/chf/{name}.json").read_text(encoding="utf-8"))


class Calendar(unittest.TestCase):
    def test_december_gmbf_dates_match_official_pdf(self):
        rows = SnbDailyOperationsProvider.efv_calendar((FIX / "GMBF-Kalender-2026.txt").read_text(encoding="utf-8"), "mmdrc")
        dec = sorted({r["_date"] for r in rows if r["_date"].startswith("2026-12")})
        self.assertEqual(dec, ["2026-12-01", "2026-12-08", "2026-12-15", "2026-12-22", "2026-12-29"])
        long = [r for r in rows if r["_date"] == "2026-12-22"]
        self.assertEqual([(r["term_days"], r["settlement_date"]) for r in long], [(364, "2026-12-24")])
        # every GMBF tenor reaches the calendar; the 80–100-day filter only applies to mmdrc_3m_auction_yield
        fiscal = _data("fiscal")
        today = fiscal["generated_at"][:10]
        published = sorted({r["date"] for r in fiscal["scheduled_mmdrc_auctions"] if r["date"].startswith("2026-12")})
        self.assertEqual(published, [d for d in dec if d >= today])
        if today <= "2026-12-22":
            self.assertIn(("2026-12-22", 364, "2026-12-24"),
                          {(r["date"], r["term_days"], r["settlement_date"]) for r in fiscal["scheduled_mmdrc_auctions"]})

    def test_optional_bond_date_and_rule(self):
        rows = SnbDailyOperationsProvider.efv_calendar((FIX / "Kalender-Anleihen-2026.txt").read_text(encoding="utf-8"), "bonds")
        opt = {r["_date"] for r in rows if r.get("optional")}
        self.assertIn("2026-12-09", opt)
        self.assertNotIn("2026-12-09", {r["_date"] for r in rows if not r.get("optional")})
        rows27 = SnbDailyOperationsProvider.efv_calendar((FIX / "Kalender-Anleihen-2027.txt").read_text(encoding="utf-8"), "bonds")
        self.assertEqual(sorted(r["_date"] for r in rows27 if r.get("optional")), ["2027-10-13", "2027-12-08"])
        z = ZoneInfo("Europe/Zurich")
        cal = [r for r in rows if r["_date"] >= "2026-12-01"]
        before = chf.bond_auction_schedule(CFG, cal, [], date(2026, 12, 7), datetime(2026, 12, 7, 12, 0, tzinfo=z))[0]
        self.assertEqual((before["date"], before["status"], before["optional"], before["eve"]), ("2026-12-09", "optional", True, "2026-12-08"))
        self.assertEqual(before["title_en"], "Confederation bond auction — optional date, EFV confirms the day before")
        self.assertEqual(before["time_local"], "11:00 Zurich")
        ann = [{"_date": "2026-12-09", "isin": "CH0000000001", "settlement": 46370}]
        conf = chf.bond_auction_schedule(CFG, cal, ann, date(2026, 12, 8), datetime(2026, 12, 8, 8, 5, tzinfo=z))[0]
        self.assertEqual((conf["status"], conf["isins"]), ("confirmed", ["CH0000000001"]))
        self.assertTrue(conf["settlement_date"])
        gone = chf.bond_auction_schedule(CFG, cal, [], date(2026, 12, 8), datetime(2026, 12, 8, 8, 0, tzinfo=z))[0]
        self.assertEqual(gone["status"], "retired")
        early = chf.bond_auction_schedule(CFG, cal, [], date(2026, 12, 8), datetime(2026, 12, 8, 7, 59, tzinfo=z))[0]
        self.assertEqual(early["status"], "optional")
        upcoming = {(e["date"], e.get("status")) for e in _data("calendar")["upcoming"] if "bond auction" in e["title"]}
        if _data("calendar")["generated_at"][:10] < "2026-12-08":
            self.assertIn(("2026-12-09", "optional"), upcoming)

    def test_calendar_times_and_january(self):
        up = _data("calendar")["upcoming"]
        times = {e["title"]: e.get("time_local") for e in up}
        self.assertEqual(times.get("Confederation Treasury bill auction"), "10:30–11:00 Zurich")
        self.assertTrue(any(e.get("time_local") == "11:00–11:30 Zurich" and "SNB Bills" in e["title"] for e in up))
        self.assertTrue(any(e["date"].startswith("2027-01") for e in up))


class FiscalSign(unittest.TestCase):
    def test_f3_and_f4_share_the_net_sign(self):
        agent = _data("agent")
        for log, word in ((agent["daily_log_en"], r"net issuance to the private sector: week \(five sessions\) ([−+-]?[\d.,]+)"),
                          (agent["daily_log"], r"emisión neta al sector privado: semana \(cinco sesiones\) ([−+-]?[\d.,]+)")):
            f3 = re.search(word, log["F3"])
            # orden expresa de Sander, 26-dic-2026: «Sí, publica» (lote 1 y corregir las cuatro pruebas antiguas): a small week prints in millions
            f4 = re.search(r"\bneta? ([−+-]?[\d.,]+) (?:bn|mm|mn|M) CHF \((drain|drena|injection|inyecta)\)", log["F4"])
            self.assertTrue(f3 and f4, (log["F3"], log["F4"]))
            neg3, neg4 = f3.group(1).startswith(("−", "-")), f4.group(1).startswith(("−", "-"))
            self.assertEqual(neg3, neg4)
            self.assertEqual(neg4, f4.group(2) in ("drain", "drena"))


class FiscalLayer(unittest.TestCase):
    def test_layer_a_is_weekly_net_issuance_and_cover_does_not_vote(self):
        lay = CFG["t569u"]["layers"]["fiscal"]
        self.assertEqual(lay["vote_inputs"], ["net_issuance_private_weekly"])
        self.assertIn("sustituye a la cobertura de letras (t572u) porque no es un flujo; t578u",
                      CFG["t569u"]["decided"]["fiscal_direction"]["origin"])
        fiscal = _data("fiscal")
        cover = fiscal["derived"]["mmdrc_bid_to_cover"]
        self.assertFalse(cover["regime_vote"])
        self.assertEqual(cover["role"], "context_demand")
        weekly = fiscal["derived"]["net_issuance_private_weekly"]
        direction = fiscal["signals"]["components"]["direction"]
        self.assertEqual((direction["date"], direction["value"]), (weekly["date"], weekly["value"]))

    def test_reconciliation_has_zero_unexplained(self):
        weekly = _data("fiscal")["derived"]["net_issuance_private_weekly"]
        rec = weekly["reconciliation"]
        rows = {r["item_en"]: r["chf_mn"] for r in rec["rows"]}
        self.assertEqual(rows["Unexplained residual"], 0.0)
        # orden expresa de Sander, 26-dic-2026: «Sí, publica» (lote 1 y corregir las cuatro pruebas antiguas).
        # A week with a Swiss holiday has fewer than five sessions (25-Dec-2026: four).
        friday = date.fromisoformat(weekly["date"])
        week = [(friday - timedelta(days=n)).isoformat() for n in range(4, -1, -1)]
        closed = {d for k, v in CFG["calendar"].items() if k.startswith("ch_holidays_") for d in v}
        self.assertEqual(rec["sessions"], [d for d in week if d not in closed])


class FloorLeakLines(unittest.TestCase):
    def test_low_lines_derive_from_config(self):
        th = _data("rates")["derived"]["band_position"]["thresholds"]
        spec = CFG["blocks"]["rates"]["thresholds"]["band_position"]
        cuts = blocks_chf.band_cuts(spec, CFG["t569u"]["decided"]["stress_floor_bps"]["value"], 0.0, 0.25)
        self.assertEqual(th["levels"]["FLOOR_LEAK_WATCH_low"], cuts["watch_below"])
        self.assertEqual(th["levels"]["FLOOR_LEAK_low"], cuts["stress_below"])
        self.assertEqual(th["levels_en"], {"FLOOR_LEAK_WATCH_low": "FLOOR LEAK WATCH", "FLOOR_LEAK_low": "FLOOR LEAK"})
        html = (ROOT / "chf/index.html").read_text(encoding="utf-8")
        self.assertIn("function chLowBands(", html)
        self.assertIn("const lowB=chLowBands(ent);", html)


class SnbBillsOfficialCalendar(unittest.TestCase):
    """t579u · SNB Bills dates come from the SNB's own calendar (marketoperations.snb.ch, document CAL-202600006-1), never from a weekday rule."""

    def _official(self):
        ns = {"m": "http://www.snb.ch/MMX/BillsMMDRCCalendar"}
        root = ET.parse(FIX / "snb_bills_calendar_CAL-202600006-1.xml").getroot()
        return sorted({a.find("m:AuctionStart", ns).text[:10] for a in root.iter("{%s}Auction" % ns["m"])})

    def test_december_dates_follow_the_official_document(self):
        official = self._official()
        self.assertEqual([d for d in official if d.startswith("2026-12")], ["2026-12-10", "2026-12-17", "2026-12-24", "2026-12-31"])
        self.assertEqual([d for d in official if d.startswith("2027-01")], ["2027-01-07", "2027-01-14", "2027-01-21", "2027-01-28"])
        # the provider parses the official page table to the same dates, with the same ISINs and times (11:00–11:30 Zurich)
        rows = SnbDailyOperationsProvider.bills_calendar((FIX / "snb_bills_calendar_page_table.html").read_text(encoding="utf-8"))
        self.assertEqual(sorted({r["date"] for r in rows}), official)
        self.assertEqual({r["date"] for r in rows if r["date"].startswith("2026-12")} , set(d for d in official if d.startswith("2026-12")))

    def test_panel_shows_only_what_the_official_source_schedules(self):
        official = set(self._official())
        up = _data("calendar")["upcoming"]
        bills = [e for e in up if e["title"] == "SNB Bills auction"]
        self.assertTrue(bills)
        self.assertTrue(all(e["date"] in official for e in bills), [e["date"] for e in bills if e["date"] not in official])
        self.assertTrue(all(e.get("source") == "https://marketoperations.snb.ch/en/snb-bills" for e in bills))
        cb = _data("central_bank")
        self.assertTrue(all(r["date"] in official for r in cb["scheduled_bills_auctions"]))
        spec = CFG["t569u"]["calendar_sources"]["snb_bills_auction"]
        self.assertIn("«todos los jueves»", spec["origin"])


if __name__ == "__main__":
    unittest.main()
