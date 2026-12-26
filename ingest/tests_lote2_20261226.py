"""Lote 2 y 3 (orden de Sander, 26-dic-2026: «arregla todo lo que se necesita ser arreglado»): tabla de las ocho, motivos, intereses,
fechas del ranking, página en inglés, libra sin la web del BoE y subastas de Japón con su parte no competitiva."""
import json
import os
import re
import tempfile
import unittest
from datetime import date, timedelta

from . import g8_flows as G
from . import providers_jpy as PJ
from . import weekly_web_gbp as WW

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _csv(root, ccy, name, rows):
    p = os.path.join(root, "history", ccy)
    os.makedirs(p, exist_ok=True)
    with open(os.path.join(p, name + ".csv"), "w", encoding="utf-8") as fh:
        fh.write("date,v\n" + "".join("%s,%s\n" % r for r in rows))


class Windows(unittest.TestCase):
    """Astra 4: un hueco nunca es un 0 ni una suma a medias; se dice qué falta."""
    S = {"2026-12-14": 1.0, "2026-12-15": 2.0, "2026-12-16": 4.0}

    def test_level_needs_both_ends(self):
        s = {"2026-12-09": 10.0, "2026-12-16": 7.0}
        self.assertEqual(G.level(s, "2026-12-09", "2026-12-16")["bn"], -3.0)
        self.assertIsNone(G.level(s, "2026-11-09", "2026-12-16")["bn"])
        self.assertEqual(G.level(s, "2026-12-16", "2026-12-30")["status"], "STALE")

    def test_daily_complete(self):
        c = G.daily(self.S, "2026-12-11", "2026-12-16")
        self.assertEqual((c["bn"], c["status"]), (7.0, "COMPLETE"))

    def test_daily_inner_gap(self):
        s = {k: v for k, v in self.S.items() if k != "2026-12-15"}
        c = G.daily(s, "2026-12-11", "2026-12-16")
        self.assertEqual((c["bn"], c["status"]), (None, "PARTIAL"))
        self.assertIn("2026-12-15", c["why"])
        self.assertEqual(G.daily(s, "2026-12-11", "2026-12-16", {"2026-12-15"})["bn"], 5.0)  # festivo declarado

    def test_daily_late_and_short(self):
        self.assertEqual(G.daily(self.S, "2026-12-11", "2026-12-18")["status"], "STALE")
        self.assertEqual(G.daily(self.S, "2026-12-01", "2026-12-16")["status"], "NA")

    def test_weekly_names_the_missing_week(self):
        c = G.weekly({"2026-12-02": 1.0, "2026-12-16": 2.0}, "2026-11-25", "2026-12-16")
        self.assertEqual((c["bn"], c["status"]), (None, "PARTIAL"))
        self.assertIn("2026-12-09", c["why"])

    def test_a_missing_leg_removes_the_total(self):
        self.assertIsNone(G.add(G.DER, G._cell(5.0, G.OBS), G._na(G.OBS, "x"))["bn"])

    def test_us_holidays_are_proved_by_the_cash_balance(self):
        opn = {"2026-11-25": 10.0, "2026-11-27": 12.0, "2026-12-01": 20.0}
        cls = {"2026-11-25": 12.0, "2026-11-27": 15.0, "2026-12-01": 21.0}
        off = G.chain_closed(opn, cls)
        self.assertIn("2026-11-26", off)      # Acción de Gracias: el saldo enlaza
        self.assertNotIn("2026-11-30", off)   # sesión perdida: 15 no enlaza con 20

    def test_linked_balances_alone_do_not_prove_a_holiday(self):
        """Astra 4 (2.ª revisión): un martes perdido cuyo saldo enlaza por casualidad sigue siendo un hueco."""
        opn = {"2026-11-25": 10.0, "2026-11-27": 12.0, "2026-12-01": 12.0, "2026-12-03": 12.0}
        cls = {"2026-11-25": 12.0, "2026-11-27": 12.0, "2026-12-01": 12.0, "2026-12-03": 9.0}
        self.assertEqual(G.us_closed(opn, cls), {"2026-11-26"})

    def test_federal_holidays_match_the_archive(self):
        """Los días laborables sin DTS desde junio de 2025 son exactamente los festivos federales."""
        s = G.Desk("usd", ROOT).csv("DTS:tga_open")
        a, b = date.fromisoformat(min(s)), date.fromisoformat(max(s))
        gone = {d.isoformat() for d in (a + timedelta(days=i) for i in range((b - a).days)) if d.weekday() < 5 and d.isoformat() not in s}
        fed = {d for y in range(a.year, b.year + 1) for d in G.fed_holidays(y) if a.isoformat() < d < b.isoformat() and date.fromisoformat(d).weekday() < 5}
        self.assertEqual(gone, fed)


def usd_desk(r, skip=(), zero=()):
    """Semana al 16-dic-2026 en miniatura y caja diaria hasta el 23: 5 × −15 y 5 × +8."""
    days = [d for d in ((date(2026, 12, 7) + timedelta(days=i)) for i in range(17)) if d.weekday() < 5]
    bal, rows = 800000.0, {k: [] for k in ("debt_issues", "debt_redemptions", "tga_open", "tga_close")}
    for d in (x.isoformat() for x in days):
        step = 0 if d in zero else 15000 if d <= "2026-12-16" else -8000
        if d not in skip:
            for k, v in (("debt_issues", 30000), ("debt_redemptions", 20000), ("tga_open", bal), ("tga_close", bal + step)):
                rows[k].append((d, v))
        bal += step
    rows = {"DTS:" + k: v for k, v in rows.items()}
    rows.update(WRBWFRBL=[("2026-12-09", 3000000), ("2026-12-16", 2900000)], WRESBAL=[("2026-12-09", 1), ("2026-12-16", 2)],
                TREAST=[("2026-12-09", 100), ("2026-12-16", 4100)], WSHOMCB=[("2026-12-09", 50), ("2026-12-16", 50)],
                RRPONTTLD=[("2026-12-09", 1000), ("2026-12-16", 3000)], WLFN=[("2026-12-09", 1000), ("2026-12-16", 7000)])
    for k, v in rows.items():
        _csv(r, "usd", k, v)


class Usd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def test_sum_closes_and_says_what_is_unexplained(self):
        usd_desk(self.tmp.name)
        r = G.flows("usd", self.tmp.name, 30000.0)
        w = {k: v["bn"] for k, v in r["week"].items()}
        self.assertEqual((r["from"], r["to"]), ("2026-12-09", "2026-12-16"))
        self.assertEqual((w["treasury"], w["debt"], w["net"], w["cb"], w["reserves"], w["other"]), (-75.0, -50.0, -25.0, 2.0, -100.0, -27.0))
        self.assertEqual(r["factors"]["unexplained"], -21.0)  # −27 de otros − (−6 de billetes); el repo extranjero no está y no se inventa
        self.assertEqual(r["week"]["net"]["kind"], G.DER)
        self.assertIsNone(r["quarter"]["net"]["bn"])

    def test_three_clocks(self):
        usd_desk(self.tmp.name)
        L = G.flows("usd", self.tmp.name, 30000.0)["latest"]
        five = [x for x in L["rows"] if x["sessions"] == 5][0]
        self.assertEqual((L["to"], five["treasury"]["bn"], five["debt"]["bn"], five["net"]["bn"]), ("2026-12-23", 40.0, -50.0, 90.0))

    def test_a_zero_flow_session_counts(self):
        """Astra 4 (2.ª revisión): variación de caja 0 = sesión válida. Cinco son cinco, no seis."""
        usd_desk(self.tmp.name, zero=("2026-12-21",))
        five = G.flows("usd", self.tmp.name, 30000.0)["latest"]["rows"][0]
        self.assertEqual((five["sessions"], five["start"]), (5, "2026-12-16"))
        self.assertEqual((five["debt"]["bn"], five["treasury"]["bn"], five["net"]["bn"], five["debt"]["status"]), (-50.0, 32.0, 82.0, "COMPLETE"))

    def test_latest_does_not_replace_a_lost_session_with_an_older_one(self):
        for zero in ((), ("2026-12-21",)):  # también cuando el saldo enlaza
            with tempfile.TemporaryDirectory() as r:
                usd_desk(r, skip=("2026-12-21",), zero=zero)
                five = G.flows("usd", r, 30000.0)["latest"]["rows"][0]
                self.assertEqual((five["treasury"]["bn"], five["net"]["bn"], five["treasury"]["status"]), (None, None, "PARTIAL"))
                self.assertIn("2026-12-21", five["treasury"]["why"])

    def test_a_lost_session_leaves_no_figure(self):
        usd_desk(self.tmp.name, skip=("2026-12-14",))
        c = G.flows("usd", self.tmp.name, 30000.0)["week"]["treasury"]
        self.assertEqual((c["bn"], c["status"]), (None, "PARTIAL"))


class SameDate(unittest.TestCase):
    """Astra 2 y 3: «vs G8» solo con las ocho y la misma fecha límite."""
    GDP = dict.fromkeys(G.CCYS, 100.0)

    def cut(self, last):
        def legs(c, D):
            end = last.get(c, "2026-12-16")
            e = date.fromisoformat(end)
            return {"reserves": {(e - timedelta(days=7 * k)).isoformat(): 100.0 - k for k in range(16)}}
        old, G._legs = G._legs, legs
        try:
            return G.common_cut(ROOT, [{"to": last.get(c, "2026-12-16")} for c in G.CCYS], self.GDP)
        finally:
            G._legs = old

    def test_eight_of_eight(self):
        o = self.cut({"jpy": "2026-12-23", "chf": "2026-12-18"})
        self.assertEqual((o["status"], o["cut"], o["n"]["week"]), ("COMPLETE", "2026-12-16", 8))
        chf = [r for r in o["rows"] if r["ccy"] == "CHF"][0]
        self.assertEqual((chf["date"], chf["lag"]), ("2026-12-11", 5))
        self.assertTrue(all("vs_g8" in r["week"] for r in o["rows"]))

    def test_seven_is_not_g8(self):
        o = self.cut({"nzd": "2026-11-20"})
        self.assertEqual((o["status"], o["cut"], o["n"]["week"]), ("PARTIAL UNIVERSE", "2026-12-16", 7))
        self.assertFalse(any("vs_g8" in r["week"] for r in o["rows"]))


class PublishedData(unittest.TestCase):
    def setUp(self):
        self.o = G.build(ROOT)

    def test_identities_hold_in_every_currency(self):
        for r in self.o["rows"]:
            w = {k: c["bn"] for k, c in (r.get("week") or {}).items()}
            if None not in (w.get("net"), w.get("debt"), w.get("treasury")):
                self.assertAlmostEqual(w["net"] + w["debt"], w["treasury"], 2, r["ccy"])
            if None not in [w.get(k) for k in ("treasury", "cb", "other", "reserves")]:
                self.assertAlmostEqual(w["treasury"] + w["cb"] + w["other"], w["reserves"], 2, r["ccy"])

    def test_eight_rows_eight_reasons_eight_interest_lines(self):
        o = self.o
        self.assertEqual([len(o["rows"]), len(o["reasons"]), len(o["interest"]), len(o["inputs"])], [8, 8, 8, 8])
        self.assertFalse([r for r in o["rows"] + o["interest"] if r.get("error")])

    def test_every_cell_says_its_origin(self):
        """Astra 6: AUD y CAD no enseñan más precisión que GBP o NZD; el EST va por celda, no por fila."""
        W = {r["ccy"]: r["week"] for r in self.o["rows"] if r.get("week")}
        for c, kind in (("GBP", G.CIR), ("JPY", G.EST), ("CAD", G.EST), ("AUD", G.EST), ("NZD", G.CIR)):
            self.assertEqual(W[c]["net"]["kind"], kind, c)
            self.assertEqual(W[c]["reserves"]["kind"], G.OBS, c)
        self.assertEqual(W["JPY"]["treasury"]["kind"], G.OBS)

    def test_a_column_worked_out_from_the_others_is_no_source(self):
        """Astra 12 (2.ª revisión): el flujo fiscal de EE. UU. sale de restar dos columnas: 4 fuentes propias, no 5."""
        C = {r["ccy"]: r["coverage"] for r in self.o["rows"] if r.get("coverage")}
        with tempfile.TemporaryDirectory() as r:  # el archivo del dólar trae WRBWFRBL desde el primer refresco tras publicar
            usd_desk(r)
            usd = G.flows("usd", r, 30000.0)["coverage"]
        self.assertEqual((len(usd["own"]), usd["from_columns"]), (4, ["net"]))
        for c in ("GBP", "NZD"):
            self.assertEqual((len(C[c]["own"]), sorted(C[c]["circular"])), (3, ["net", "treasury"]), c)
        self.assertTrue(all(len(x["own"]) + len(x["from_columns"]) + len(x["circular"]) <= 5 for x in C.values()))

    def test_euro_never_shows_a_fiscal_balance(self):
        c = [x for x in self.o["rows"] if x["ccy"] == "EUR"][0]["week"]["net"]
        self.assertIsNone(c["bn"])
        self.assertIn("NOT APPLICABLE", c["why"])

    def test_a_low_confidence_figure_is_no_peer(self):
        for r in self.o["rows"]:
            if (r.get("check") or {}).get("confidence") == "LOW":
                self.assertNotIn(r["ccy"], self.o["peers"]["members"])


class JapanCheck(unittest.TestCase):
    def test_error_bigger_than_the_measure_is_low(self):
        class D:
            def js(self, _b, k):
                if k == "net_fiscal_payments_monthly":
                    return {"2026-0%d-28" % m: 1.0 for m in range(2, 6)}
                return {"2026-0%d-10" % m: 9.0 for m in range(1, 8)}
        o = G.jpy_check(D())
        self.assertEqual((o["confidence"], o["mean_abs_error"], len(o["months"])), ("LOW", 8.0, 4))


class OneWriter(unittest.TestCase):
    """Astra 7: un solo proceso escribe la tabla y nunca publica entradas más viejas."""

    def test_refreshes_do_not_write_it(self):
        self.assertNotIn("g8_flows", open(os.path.join(ROOT, "ingest", "run.py"), encoding="utf-8").read())
        y = open(os.path.join(ROOT, ".github", "workflows", "mesa-g8.yml"), encoding="utf-8").read()
        for c in G.CCYS:
            self.assertIn("refresh-" + c, y)
        self.assertIn("group: mesa-g8", y)
        self.assertNotRegex(y, r"--force|-X theirs")

    def test_no_other_job_can_restore_an_old_table(self):
        """Astra 7 (2.ª revisión): choque real. Un trabajo parte de la tabla vieja, main avanza con la nueva y su rebase falla:
        se ejecuta tal cual su paso de publicación (git add, rebase, reset y checkout de rescate) y la tabla nueva sigue ahí."""
        import subprocess
        import yaml
        jobs = {"refresh-usd.yml": "Commit data", "refresh-eur.yml": "Commit data", "mesa-digest.yml": "Commit outbox"}
        poly = 'type mapfile >/dev/null 2>&1 || mapfile(){ paths=(); while IFS= read -r l; do paths+=("$l"); done; }\n'  # bash 3 de macOS
        for wf, step in jobs.items():
            with self.subTest(wf=wf), tempfile.TemporaryDirectory() as t:
                y = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", wf), encoding="utf-8"))
                sh = [x["run"] for j in y["jobs"].values() for x in j["steps"] if x.get("name") == step][0]
                sh = sh.replace("${{ steps.pubgate.outputs.ok }}", "true").replace("${{ github.ref_name }}", "main").replace("${{ steps.lane.outputs.lane }}", "daily")
                self.assertNotIn("${{", sh)

                def git(d, *a):
                    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", d] + list(a), check=True, capture_output=True, text=True).stdout

                def put(d, rel, txt):
                    os.makedirs(os.path.dirname(os.path.join(d, rel)), exist_ok=True)
                    with open(os.path.join(d, rel), "w", encoding="utf-8") as fh:
                        fh.write(txt)
                bare, one, two = (os.path.join(t, x) for x in ("bare", "one", "two"))
                subprocess.run(["git", "init", "-q", "--bare", "-b", "main", bare], check=True)
                subprocess.run(["git", "clone", "-q", bare, one], check=True, capture_output=True)
                git(one, "checkout", "-q", "-B", "main")
                tool = "tools/t564u_commit_paths.sh"
                put(one, tool, open(os.path.join(ROOT, tool), encoding="utf-8").read())
                put(one, "data/g8/flows.json", "OLD")
                for d in ["data/mesa/outbox.json", "history/mesa/a"] + ["%s/%s/a" % (x, c) for x in ("data", "history", "logs") for c in ("usd", "eur")]:
                    put(one, d, "0\n")
                git(one, "add", "-A"), git(one, "commit", "-qm", "base"), git(one, "push", "-q", "-u", "origin", "main")
                subprocess.run(["git", "clone", "-q", bare, two], check=True, capture_output=True)  # el trabajo lento parte de aquí
                put(one, "data/g8/flows.json", "NEW")
                git(one, "rm", "-q", "data/mesa/outbox.json")  # modificar/borrar: el rebase no se resuelve solo y entra el rescate
                git(one, "add", "-A"), git(one, "commit", "-qm", "table"), git(one, "push", "-q")
                put(two, "data/mesa/outbox.json", "1\n")
                r = subprocess.run(["bash", "-e", "-c", poly + sh], cwd=two, capture_output=True, text=True, timeout=60)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn("CONFLICT", r.stdout + r.stderr)  # se ha pasado de verdad por el rescate
                git(one, "pull", "-q")
                self.assertEqual(open(os.path.join(one, "data/g8/flows.json"), encoding="utf-8").read(), "NEW")
                self.assertEqual(open(os.path.join(one, "data/mesa/outbox.json"), encoding="utf-8").read(), "1\n")

    def test_the_table_lives_apart(self):
        import glob
        for f in glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")) + glob.glob(os.path.join(ROOT, "tools", "*.sh")):
            if not f.endswith("mesa-g8.yml"):
                self.assertNotIn("data/g8", open(f, encoding="utf-8").read(), f)

    def test_older_input_is_refused(self):
        a = {"inputs": {"USD": "2026-12-26T01:00:00+00:00", "EUR": "2026-12-26T00:00:00+00:00"}}
        b = {"inputs": {"USD": "2026-12-25T01:00:00+00:00", "EUR": "2026-12-26T02:00:00+00:00"}}
        self.assertEqual(G.went_back(a, b), ["USD"])
        self.assertEqual(G.went_back(b, b), [])
        self.assertEqual(G.went_back({}, a), [])


class Reasons(unittest.TestCase):
    CUTS = {"injection_enter": 0.25, "injection_exit": 0.125, "drain_enter": -0.5, "drain_exit": -0.31}

    def test_neutral_says_distance(self):
        t = G.reason({"confirmed": "NEUTRAL", "cuts": self.CUTS, "state": {"effective_score": -0.38, "confirmed": "NEUTRAL"}})
        self.assertIn("0.12 above DRAIN", t)

    def test_sign_guard_is_explained(self):
        t = G.reason({"confirmed": "NEUTRAL", "cuts": self.CUTS, "state": {"effective_score": -0.6, "confirmed": "DRAIN"}})
        self.assertIn("opposite sign", t)

    def test_no_signal_gives_the_cause(self):
        self.assertIn("FR", G.reason({"confirmed": "NO SIGNAL", "coverage_note": "Auction results missing: FR"}))


class Interest(unittest.TestCase):
    def test_short_archive_does_not_pretend_a_year(self):
        with tempfile.TemporaryDirectory() as r:
            days = [date(2026, 9, 8) + timedelta(days=i) for i in range(109)]
            _csv(r, "cad", "bond_coupons_net_daily", [(d.isoformat(), 5000 if d == date(2026, 12, 1) else 0) for d in days])
            row = G.interest("cad", r, 3000.0, "2026-12-25")
        self.assertEqual(row["w13"]["bn"], 5.0)
        self.assertIsNone(row["w52"]["bn"])
        self.assertIn("archive starts", row["w52"]["why"])
        self.assertEqual(row["kind"], G.EST)

    def test_partial_scope_has_no_gdp(self):
        self.assertIsNone(G.interest("eur", ROOT, 16000.0, "2026-12-26")["w52"]["gdp"])

    def test_nzd_is_not_measured(self):
        self.assertEqual(G.interest("nzd", ROOT, 450.0, "2026-12-26")["status"], "NOT MEASURED")


class Sterling(unittest.TestCase):
    CFG = {"t604u": {"weekly_report_web": {"pause_seconds": {"value": 0}, "url_template": "x"}}}

    def test_unreachable_page_is_a_reason_not_a_crash(self):
        def dead(_url):
            raise ConnectionError("no route")
        old, WW.edition_url = WW.edition_url, lambda *_: "https://example.invalid"
        try:
            values, note = WW.fetch_edition(date(2026, 12, 23), self.CFG, http=dead)
        finally:
            WW.edition_url = old
        self.assertIsNone(values)
        self.assertTrue(note.startswith("UNREACHABLE"))


class JapanAuctions(unittest.TestCase):
    """Página real del MoF del 17-dic-2026 (3 meses, 1427): 2.397,77 competitivo + 702,20 no competitivo."""
    HEAD = ["Issue Number", "Auction Date", "Issue Date", "Maturity Date", "Amounts of Competitive Bids (billion yen)",
            "Amounts of Bids Accepted (billion yen)", "Lowest Accepted Price (per 100 yen)", "Yield at the Lowest Accepted Price",
            "Allotment for Bids at the Lowest Accepted Price", "Weighted Average Price (per 100 yen)", "Yield at the Average Price",
            "Amounts of Non- price -competitive Auction Ⅰ for JGB Market Special Participants (billion yen)"]
    ROW = ["1427", "12/17/2026", "12/21/2026", "3/29/2027", "10,641.60", "2,397.77", "99.6120", "1.4507%", "59.5111%", "99.6160", "1.4357%", "702.20"]
    AUCTION = {"date": "2026-12-17", "issue": "Treasury Discount Bills (3-month)(1427)", "result_href": "x"}

    def html(self):
        return "<table><tr>%s</tr><tr>%s</tr></table>" % ("".join("<th>%s</th>" % h for h in self.HEAD), "".join("<td>%s</td>" % v for v in self.ROW))

    def test_non_price_part_is_counted(self):
        r = PJ.MofAuctionHtmlProvider.parse_settlement(self.html(), self.AUCTION)[0]
        self.assertEqual((r["accepted"], r["npc1"], r["issued_total"]), (23977.7, 7022.0, 30999.7))

    def test_broken_symbol_is_an_error_never_a_silent_zero(self):
        broken = self.html().encode("utf-8").decode("iso-8859-1")
        with self.assertRaises(ValueError):
            PJ.MofAuctionHtmlProvider.parse_settlement(broken, self.AUCTION)

    def test_forty_year_page_only_has_the_second_auction(self):
        page = self.html().replace("Auction Ⅰ for", "Auction Ⅱ for")
        r = PJ.MofAuctionHtmlProvider.parse_settlement(page, self.AUCTION)[0]
        self.assertEqual((r["npc1"], r["npc2"]), (0.0, 7022.0))

    def test_pages_are_read_as_utf8(self):
        src = open(os.path.join(ROOT, "ingest", "providers_jpy.py"), encoding="utf-8").read()
        self.assertIn('return _http(url, encoding="utf-8")\n\n        for ym in months:', src)


class PageInEnglish(unittest.TestCase):
    """Todo texto de jefe.json que pinta /mesa/ tiene versión inglesa, y la página no lleva español escrito."""

    def setUp(self):
        self.page = open(os.path.join(ROOT, "mesa", "index.html"), encoding="utf-8").read()
        self.en = json.loads(re.search(r"^const EN=(\{.*\});$", self.page, re.M).group(1))
        pats = json.loads(re.search(r"^const ENP=(\[.*\])\.map", self.page, re.M).group(1))
        self.pats = [(re.compile(a), b) for a, b in pats]

    def english(self, t):
        if t in self.en:
            return self.en[t]
        for a, b in self.pats:
            t = a.sub(re.sub(r"\$(\d)", r"\\\1", b), t)
        return t

    def test_ranking_texts(self):
        J = json.load(open(os.path.join(ROOT, "data", "mesa", "jefe.json"), encoding="utf-8"))
        texts = [J.get("label"), J.get("numeraire"), J["treasury"].get("label"), J["treasury"].get("clock_note"), J["evidence"]["rule"]]
        texts += list((J.get("labels") or {}).values()) + list((J.get("labels_tercile") or {}).values()) + [r["object"] for r in J["ranking"]]
        for t in J["evidence"]["tests"]:
            texts += [t.get(k) for k in ("column", "hypothesis", "preregistered", "status")]
        for a in J["evidence"]["activations"]:
            texts += [a.get("note"), a.get("stability")]
        for c in J["completeness"].values():
            texts += [c["bc"]["truth"], c["treasury"]["truth"]]
        spanish = re.compile(r"[áéíóúñ]|\b(sin|con|que|los|las|del|para|semanas?)\b", re.I)
        left = sorted({t for t in texts if t and spanish.search(self.english(t))})
        self.assertEqual(left, [])

    def test_headings(self):
        for h in re.findall(r"<h2>(.*?)</h2>", self.page):
            self.assertIsNone(re.search(r"[áéíóúñ]|\b(de|los|las|por|y)\b", h), h)

    def test_new_tables_are_there_and_nothing_was_removed(self):
        for k in ("flows", "common", "pace", "liq_mmt", "issues", "week", "cards", "plumb", "jefe", "interest", "equiv", "evid", "outbox"):
            self.assertIn('id="%s"' % k, self.page)


class NoAutomaticDirection(unittest.TestCase):
    def test_injection_is_never_sold_as_a_weak_currency(self):
        """Regla de Sander, 26-dic-2026: «más inyección moneda débil no es una ley»."""
        page = open(os.path.join(ROOT, "mesa", "index.html"), encoding="utf-8").read()
        self.assertNotRegex(page, r"(?i)weaker currency|currency weaker|moneda débil|divisa más débil")
        self.assertGreaterEqual(page.count("CONTEXT ONLY · NO FX VOTE"), 3)


if __name__ == "__main__":
    unittest.main()
