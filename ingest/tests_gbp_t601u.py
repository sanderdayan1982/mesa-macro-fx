"""GBP settlement cash and the DMO remit bridge, using the archived reports."""
import csv
import json
import re
import unicodedata
import unittest
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from unittest.mock import patch

import pdfplumber

from .fiscal_gbp import accrued_interest, gilt_cash
from .ops_gbp import parse_d21e_xml

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures/t601u"
FIRST_TRADE, LAST_TRADE = "2026-09-09", "2026-12-03"


def pdf_page(name, page=0):
    with pdfplumber.open(FIXTURES / f"{name}.pdf") as pdf:
        return pdf.pages[page].extract_text()


def decimal(text):
    return Decimal(text.replace(",", ""))


def gilt_name(name):
    return "".join(unicodedata.normalize("NFKC", name).split()).replace("⁄", "/")


def results(name):
    """First page of the 8-Dec capture, keyed by trade date and instrument name."""
    report = {}
    for line in pdf_page(name).splitlines():
        if not re.match(r"\d{2}-[A-Z][a-z]{2}-2026 ", line):
            continue
        fields = line.split()
        trade = datetime.strptime(fields[0], "%d-%b-%Y").date().isoformat()
        if name == "D2.1A":
            name_end = next(i + 1 for i, token in enumerate(fields) if re.fullmatch(r"20\d{2}", token))
            cash, price = fields[-5], fields[-3]
        else:
            name_end = len(fields) - 7
            cash, price = fields[-6], fields[-4]
        report[trade, gilt_name(" ".join(fields[1:name_end]))] = decimal(cash), decimal(price)
    return report


def remit_amounts(name):
    lines = pdf_page(name).splitlines()
    total = next(line for line in lines if line.startswith("Total gilt sales to date")).split()[-1]
    syndications = next(line for line in lines if line.startswith("Syndication sales to date")).split()
    return decimal(total), sum(map(decimal, syndications[-3:-1]))  # Long and index-linked columns.


class TreasuryFinancing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.auctions = results("D2.1A")
        cls.published = {key: value for key, value in (cls.auctions | results("D2.1PROF9")).items()
                         if FIRST_TRADE <= key[0] <= LAST_TRADE}

    def test_clean_cash_for_22_auctions_and_tenders(self):
        cfg = json.loads((ROOT / "config/gbp.json").read_text())
        spec = cfg["t597u"]["treasury_financing"]
        captured = parse_d21e_xml((ROOT / "logs/gbp/raw/dmo_d21e.xml").read_text())
        issues = {(row["settlement"], row["isin"]): row for row in captured if row["type"] == "Outright"}
        with (ROOT / "validation/gbp_t601u_clean_part.csv").open(newline="") as source:
            # Sander owns the outstanding reconciliation for both syndications.
            reference = [row for row in csv.DictReader(source) if row["kind"] in {"auction", "tender"}]
        self.assertEqual(len(reference), 22)
        self.assertEqual(len(self.published), 22)
        seen, clean_total = set(), Decimal(0)
        for ref in reference:
            day, isin = ref["settlement_date"], ref["isin"]
            with self.subTest(day=day, isin=isin):
                issue = issues[day, isin]
                name = issue["name"]
                key = (ref["auction_date"], gilt_name(name))
                dmo_cash, price = self.published[key]
                seen.add(key)
                self.assertEqual(Decimal(str(spec["clean_prices"][day][isin]["value"])), price)
                rows = {"d21e": [issue], "gilt_terms": {isin: {"name": name}}}
                with patch("ingest.fiscal_gbp.accrued_interest", return_value=0.0):
                    paid, _, missing = gilt_cash(cfg, rows, {day: {}}, day)
                self.assertFalse(missing)
                clean = Decimal(str(-paid[day])).quantize(Decimal(".000000001"))
                tolerance = decimal(issue["nominal_m"]) * Decimal(".0005") * decimal(ref["index_ratio"]) / 100
                self.assertLessEqual(abs(clean - dmo_cash), tolerance)
                clean_total += clean
        self.assertEqual(seen, self.published.keys())
        expected = sum(cash for cash, _ in self.published.values())
        self.assertEqual(expected, Decimal("55711.22"))
        self.assertLessEqual(abs(clean_total - expected), Decimal("1"))

    def test_accrued_interest_against_gbp_22(self):
        text = pdf_page("GBP_22", 4)
        terms = {"name": "6% Treasury Gilt", "dividend_dates": "7 Jun/Dec",
                 "first_issue_date": "1999-05-07", "first_coupon_date": "1999-12-07"}
        examples = re.findall(r"Settlement date = (\d{2}-\w{3}-99).*?Accrued Interest = (-?[\d.]+)", text, re.S)
        self.assertEqual(len(examples), 3)
        daily = re.findall(r"(\d{2}-\w{3}-99) \d+ (-?\d+(?:\.\d+)?)", text)
        self.assertEqual(len(daily), (date(1999, 12, 7) - date(1999, 5, 8)).days + 1)
        for settlement, published in examples + daily:
            day = datetime.strptime(settlement, "%d-%b-%y").date().isoformat()
            with self.subTest(settlement=day):
                expected = Decimal(published)
                precision = Decimal(1).scaleb(expected.as_tuple().exponent)
                actual = Decimal(str(accrued_interest(terms, day, set(), 7)))
                self.assertEqual(actual.quantize(precision, ROUND_HALF_UP), expected)

    def test_remit_bridge_uses_dmo_results(self):
        august_total, august_syndications = remit_amounts("remit_2026-08-12")
        december_total, december_syndications = remit_amounts("remit_2026-12-03")
        self.assertEqual((august_total, december_total), (111142, 184073))
        prior_days = {"2026-08-18", "2026-08-25", "2026-09-03"}
        prior = {day: cash for (day, _), (cash, _) in self.auctions.items() if day in prior_days}
        self.assertEqual(prior.keys(), prior_days)
        self.assertEqual(sum(prior.values()), Decimal("9662.10"))
        adjusted = december_total - august_total - sum(prior.values())
        published = sum(cash for cash, _ in self.published.values()) + december_syndications - august_syndications
        self.assertEqual(adjusted, Decimal("63268.90"))
        self.assertEqual(published, Decimal("63268.22"))
        self.assertEqual(adjusted - published, Decimal(".68"))


if __name__ == "__main__":
    unittest.main()
