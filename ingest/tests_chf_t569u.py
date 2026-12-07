"""CHF calculations and published contract for t569u."""
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import unittest

from . import blocks_chf_t569u as chf
from . import funding_chf
from .providers_chf import EfvAuctionsProvider, SnbDailyOperationsProvider, SnbOpsProvider

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "config/chf.json").read_text(encoding="utf-8"))


class Methodology(unittest.TestCase):
    def test_snb_example_rp36(self):
        periods = chf.headroom_periods(date(2026, 11, 30))
        self.assertEqual(len(periods), 36)
        self.assertEqual(periods[-1], (date(2026, 8, 20), date(2026, 9, 19)))
        self.assertEqual(periods[0], (date(2023, 9, 20), date(2023, 10, 19)))
        self.assertTrue(all(a[1] + timedelta(days=1) == b[0] for a, b in zip(periods, periods[1:])))
        gi = [("2026-11-27", 432)]
        req = [(start.isoformat(), 4.) for start, _ in periods] + [("2026-09-30", 700.)]
        self.assertEqual(chf.headroom(gi, [("2026-08-01", 13.5)], req, 36, 3), [("2026-11-27", 8.0)])
        self.assertEqual(chf.headroom(gi, [("2026-08-01", 13.5)], req[1:], 36, 3), [])

    def test_reserve_and_base_as_of_release(self):
        gu = [("2026-09-04", 80), ("2026-09-11", 120), ("2026-09-19", 300), ("2026-09-25", 200)]
        req = [("2026-07-31", 50), ("2026-08-31", 100)]
        clock = {"lag": 1, "release_day": 23}
        self.assertEqual([v for _, v in chf.reserve_compliance(gu, req, clock)], [160, 200, 600, 200])
        self.assertEqual([v for _, v in chf.monetary_base(gu, req, clock)], [130, 150, 216.6667, 275])

    def test_mmdrc_filter_and_unit(self):
        rows = [{"_date": f"2026-12-{i:02d}", "maturity period (days)": days, "yield p.a.": -0.000237348,
                 "total bids": 10, "amount of issue": 2} for i, days in enumerate([79, 80, 91, 100, 101], 1)]
        scoped = EfvAuctionsProvider.mmdrc_3m(rows, CFG["t569u"]["mmdrc_tenor_days"]["value"])
        values = EfvAuctionsProvider.series_mmdrc(scoped)
        self.assertEqual(values["mmdrc_yield"], [(f"2026-12-0{i}", -0.0237) for i in (2, 3, 4)])
        self.assertEqual(values["mmdrc_btc"][-1][1], 5)

    def test_snb_bills_and_chf_repo_pdfs(self):
        pdf = "03.12.2026 CH1478193316 1'000'000 N 28 07.12.2026 04.01.2027 VR, A 100.0015 -0.019"
        terms = SnbDailyOperationsProvider.bills(pdf)
        self.assertEqual(terms[0]["term_days"], 28)
        self.assertAlmostEqual(100 * (terms[0]["yield_pct"] - (-0.04)), 2.1)
        ops = "03.12.2026 CT NON 07.12.2026 14.12.2026 FR I -5.00\n04.12.2026 1/1"
        publication, rows = SnbDailyOperationsProvider.repos(ops)
        self.assertEqual(publication, "2026-12-04")
        self.assertEqual((rows[0]["side"], rows[0]["term_days"], rows[0]["spread_bps"]), ("CT", 7, -5.0))
        self.assertNotIn("amount", rows[0])

    def test_funding_needs_all_gates_and_exits(self):
        days = []
        d = date(2025, 6, 20)
        while len(days) < 130:
            if d.weekday() < 5:
                days.append(d.isoformat())
            d += timedelta(days=1)
        spec = CFG["t569u"]["funding"]
        floor = CFG["t569u"]["decided"]["stress_floor_bps"]["value"]
        spread = list(zip(days, [-4] * 125 + [160, 160, 2, 2, -4]))
        no_support = funding_chf.replay(spec, spread, set(), floor)
        self.assertEqual(no_support[-5]["level"], "FRICTION")
        self.assertNotIn("STRESS", {row["level"] for row in no_support})
        with_support = funding_chf.replay(spec, spread, {days[125]}, floor)
        self.assertEqual(with_support[-5]["level"], "STRESS")
        self.assertEqual(with_support[-1]["level"], "FRICTION")
        self.assertEqual(with_support[-5]["p97"], -4)
        short = funding_chf.replay(spec, spread[:5] + list(zip(days[5:9], [160] * 4)), {days[5]}, floor)
        self.assertTrue(short[-1]["era_thin"])
        self.assertNotIn("STRESS", {row["level"] for row in short})
        self.assertEqual(floor, 5)  # t576u: +5 bp (common desk rule with the SNB term-repo floor at policy − 5 bp)
        for mean, level in ((4, "FRICTION"), (5, "STRESS"), (6, "STRESS")):
            near_floor = list(zip(days, [-4] * 125 + [mean] * 5))
            self.assertEqual(funding_chf.replay(spec, near_floor, {days[125]}, floor)[-1]["level"], level)
        falls_below_floor = list(zip(days, [-4] * 124 + [6] * 5 + [0]))
        result = funding_chf.replay(spec, falls_below_floor, {days[125]}, floor)
        self.assertEqual([r["level"] for r in result[-2:]], ["STRESS", "FRICTION"])

    def test_band_position_uses_absorption_anchor_and_derived_stress_cut(self):
        from . import blocks_chf
        floor = CFG["t569u"]["decided"]["stress_floor_bps"]["value"]
        self.assertEqual(floor, 5)
        self.assertNotIn("stress_above", CFG["blocks"]["rates"]["thresholds"]["band_position"])
        self.assertEqual(CFG["blocks"]["rates"]["derived"]["band_position"]["formula"],
                         "(saron − (policy_rate − 0.05)) / (special_rate − (policy_rate − 0.05))")
        self.assertEqual(CFG["blocks"]["rates"]["derived"]["band_position"]["note"],
                         "0 = absorption anchor (term repo, policy − 5 bp), 1 = special rate ceiling")
        data = {"snbgwdzid:SARON": [("2026-12-03", -0.04), ("2026-12-04", 0.05)],
                "snbgwdzid:LZ": [("2026-12-03", 0.0), ("2026-12-04", 0.0)],
                "snbgwdzid:ENG": [("2026-12-03", 0.25), ("2026-12-04", 0.25)]}
        band = blocks_chf.band_position_series(data["snbgwdzid:SARON"], data["snbgwdzid:LZ"], data["snbgwdzid:ENG"])
        self.assertEqual(band, [("2026-12-03", 0.0333), ("2026-12-04", 0.3333)])
        self.assertEqual(blocks_chf.band_stress_cut(floor, 0.0, 0.25), 0.3333)

    def test_band_position_four_cuts_are_derived_from_offsets_and_special_rate(self):
        from . import blocks_chf
        spec = CFG["blocks"]["rates"]["thresholds"]["band_position"]
        floor = CFG["t569u"]["decided"]["stress_floor_bps"]["value"]
        offsets = spec["offsets_bps"]
        self.assertEqual({k: v.get("value") for k, v in offsets.items() if "value" in v},
                         {"watch_above": 0, "watch_below": -5, "stress_below": -10})
        self.assertEqual(offsets["stress_above"]["from"], "t569u.decided.stress_floor_bps")
        for key, item in offsets.items():
            self.assertTrue(item["origin"], key)
        cuts = blocks_chf.band_cuts(spec, floor, 0.0, 0.25)
        self.assertEqual(cuts, {"watch_above": 0.1667, "stress_above": 0.3333, "watch_below": 0.0, "stress_below": -0.1667})
        self.assertLess(cuts["watch_above"], cuts["stress_above"])
        # a different special rate (+30 bp over the policy rate: band 35 bp) recomputes every cut by itself
        wider = blocks_chf.band_cuts(spec, floor, 0.0, 0.30)
        self.assertEqual(wider, {"watch_above": round(5 / 35, 4), "stress_above": round(10 / 35, 4), "watch_below": 0.0, "stress_below": round(-5 / 35, 4)})
        # a different stress floor moves only stress_above
        self.assertEqual(blocks_chf.band_cuts(spec, 8, 0.0, 0.25)["stress_above"], round(13 / 30, 4))

    def test_band_position_states_at_the_boundaries(self):
        from . import blocks_chf
        spec = CFG["blocks"]["rates"]["thresholds"]["band_position"]
        floor = CFG["t569u"]["decided"]["stress_floor_bps"]["value"]
        for spread_bp, expected in ((-11, ("STRESS", "low")), (-10, ("STRESS", "low")), (-6, ("WATCH", "low")),
                                    (-5, ("SAFE", None)), (-4, ("SAFE", None)), (-1, ("SAFE", None)),
                                    (0, ("WATCH", "high")), (4, ("WATCH", "high")), (5, ("STRESS", "high"))):
            saron_pct = spread_bp / 100
            series = blocks_chf.band_position_series([("2026-12-04", saron_pct)], [("2026-12-04", 0.0)], [("2026-12-04", 0.25)])
            cuts = blocks_chf.band_cuts(spec, floor, 0.0, 0.25)
            self.assertEqual(blocks_chf.band_level(series[-1][1], cuts), expected, spread_bp)
        self.assertEqual(blocks_chf.band_level(None, cuts), ("NO DATA", None))

    def test_band_position_has_no_typed_cut_and_low_side_is_called_floor_leak(self):
        spec = CFG["blocks"]["rates"]["thresholds"]["band_position"]
        for key in ("watch_above", "stress_above", "watch_below", "stress_below"):
            self.assertNotIn(key, spec)
        self.assertEqual(set(spec["offsets_bps"]), {"watch_above", "stress_above", "watch_below", "stress_below"})
        import json, re
        from pathlib import Path
        source = (Path(__file__).parent / "blocks_chf.py").read_text()
        self.assertEqual(re.findall(r"0\.1667|0\.3333|-0\.1667", source), [])
        self.assertIn("floor leak", spec["note"])
        self.assertNotIn("stress", spec["note"].split("lado bajo")[1].lower().split(";")[0])
        rates = json.loads((Path(__file__).parent.parent / "data" / "chf" / "rates.json").read_text())["derived"]["band_position"]
        self.assertIn("floor leak", rates["label_es"])
        self.assertIn("floor leak", rates["side_note_en"])
        self.assertEqual(set(rates["thresholds"]["levels"]), {"WATCH_high", "STRESS_high", "FLOOR_LEAK_WATCH_low", "FLOOR_LEAK_low"})

    def test_crisis_needs_three_consecutive_sessions_at_the_special_rate(self):
        t = CFG["t569u"]
        days = ["2026-11-24", "2026-11-25", "2026-11-26", "2026-11-27", "2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03"]
        spread = list(zip(days, [0, 0, 0, 0, 25, 26, 25, 24]))
        ceiling = dict.fromkeys(days, 25)
        kwargs = {"ceiling_spread": ceiling, "crisis_days": t["decided"]["crisis_trigger"]["value"]["consecutive_days"]}
        floor = t["decided"]["stress_floor_bps"]["value"]
        levels = funding_chf.replay(t["funding"], spread, set(), floor, **kwargs)
        self.assertEqual([r["crisis_3d"] for r in levels], [False, False, True, False])
        higher_ceiling = {**ceiling, days[-2]: 50}
        self.assertFalse(any(r["crisis_3d"] for r in funding_chf.replay(
            t["funding"], spread, set(), floor, **{**kwargs, "ceiling_spread": higher_ceiling})))
        gap = spread[:5] + spread[6:]
        self.assertFalse(any(r["crisis_3d"] for r in funding_chf.replay(t["funding"], gap, set(), floor, **kwargs)))

    def test_complete_month_without_cp_is_zero_and_uncovered_month_is_retained(self):
        rows = [{"date": "2026-10-20", "side": "CT", "allocation": 7, "type": "Repo", "term": "7T"}]
        data = SnbOpsProvider.series(rows)
        self.assertEqual(data["ops_supplied_month"], [("2026-10-31", 0)])
        cb = {"mm_operations_supplied_month": {"date": "2026-10-31", "value": 0},
              "mm_operations_absorbed_month": {"date": "2026-10-31", "value": 7},
              "snb_bills_auction_month": {"date": None, "value": None}}
        chf._monthly_operations_freshness(cb, date(2026, 12, 7), ())
        cp = cb["mm_operations_supplied_month"]
        self.assertEqual((cp["status"], cp["note"]), ("fresh", "no liquidity-providing operations in the month"))
        chf._monthly_operations_freshness(cb, date(2027, 1, 4), ())
        self.assertEqual((cp["date"], cp["status"]), ("2026-10-31", "stale"))
        self.assertIsNone(cb["snb_bills_auction_month"]["value"])
        self.assertEqual(SnbOpsProvider.series([{**rows[0], "side": "CP"}])["ops_absorbed_month"], [("2026-10-31", 0)])

    def test_phase_ignores_revaluation_without_sales(self):
        months = ["2026-08-31", "2026-09-30", "2026-10-31"]
        data = {"snbfxtr:T0": [("2026-03-31", 2000), ("2026-06-30", 0)],
                "snbbipo:D": list(zip(months, [10000, 10000, 8500])),
                "snbbipo:ES": list(zip(months, [100, 110, 111])),
                "snbbipo:VRGSF": list(zip(months, [10, 10, 10]))}
        releases = {"snbfxtr:T0": {"observation": "2026-06-30", "published": "2026-11-30"}}
        supply = {"date": months[-1], "value": 0, "status": "fresh"}
        phase = chf.balance_phase(CFG["t569u"]["phases"], data, releases, supply, {}, [], date(2026, 12, 7))
        self.assertEqual(phase["phase"], "STEADY")
        self.assertIn("2026-06-30, publicación 2026-11-30", phase["origin"])
        self.assertEqual(phase["components"]["absorption"]["sample_n"], 1)

    def test_phase_threshold_origin_period_and_n_match_source_history(self):
        # t574u: periodo y n de la mediana citados en config/chf.json, recalculados de los CSV fuente
        import csv, statistics
        def read(name):
            return [(r[0], float(r[1])) for r in list(csv.reader(open(ROOT / "history/chf" / name)))[1:] if r[1] != ""]
        pc = CFG["t569u"]["phases"]["percentiles"]
        fx = read("snbfxtr:T0.csv")[:-1]
        self.assertEqual(len(fx), 25)
        self.assertEqual((fx[0][0], fx[-1][0]), ("2020-03-31", "2026-03-31"))
        self.assertEqual(statistics.median(abs(v) for _, v in fx), 5058.0)
        self.assertIn("2020-03-31 a 2026-03-31", pc["fx"]["origin"])
        self.assertIn("n = 25", pc["fx"]["origin"])
        es, vr = dict(read("snbbipo:ES.csv")), dict(read("snbbipo:VRGSF.csv"))
        days = sorted(set(es) & set(vr))
        stock = [(d, es[d] + vr[d]) for d in days]
        chg = [(d, b - a) for (p, a), (d, b) in zip(stock, stock[1:])
               if p >= "2022-09-22" and (int(p[:4]) * 12 + int(p[5:7]) + 1) == int(d[:4]) * 12 + int(d[5:7])]
        sample = chg[:-1]
        self.assertEqual(len(sample), 48)
        self.assertEqual((sample[0][0], sample[-1][0]), ("2022-10-31", "2026-09-30"))
        self.assertAlmostEqual(statistics.median(abs(v) for _, v in sample), 9668.0641, places=3)
        self.assertIn("2022-10-31 a 2026-09-30", pc["absorption"]["origin"])
        self.assertIn("n = 48", pc["absorption"]["origin"])

    def test_refresh_clock_uses_workdays_and_six_list(self):
        generated = "2026-12-04T18:00:00+00:00"
        monday = datetime(2026, 12, 7, 9, 50, tzinfo=timezone.utc)
        self.assertEqual(chf.refresh_business_days(generated, monday, CFG, "ch_holidays"), 0)
        self.assertEqual(chf.refresh_business_days(generated, monday + timedelta(hours=1), CFG, "ch_holidays"), 1)
        cfg = {"calendar": {**CFG["calendar"], "ch_holidays_2026": ["2026-12-07"]}}
        self.assertEqual(chf.refresh_business_days(generated, monday + timedelta(hours=1), cfg, "ch_holidays"), 0)


    def test_six_sic_holiday_list(self):
        cal = CFG["calendar"]
        # SIX SIC (PCR_P) weekday non-clearing days, 2026-2027 (config ch_holidays_source, verified 2026-12-07).
        self.assertEqual(cal["ch_holidays_2026"], ["2026-01-01", "2026-01-02", "2026-04-03", "2026-04-06",
                                                   "2026-05-01", "2026-05-14", "2026-05-25", "2026-12-25"])
        self.assertEqual(cal["ch_holidays_2027"], ["2027-01-01", "2027-03-26", "2027-03-29", "2027-05-06", "2027-05-17"])
        self.assertTrue(all(date.fromisoformat(d).weekday() < 5 for d in cal["ch_holidays_2026"] + cal["ch_holidays_2027"]))
        self.assertIn("api.six-group.com", cal["ch_holidays_source"]["primary"])
        # 24-dec and 31-dec are SIC clearing days.
        self.assertNotIn("2026-12-24", cal["ch_holidays_2026"])
        self.assertNotIn("2026-12-31", cal["ch_holidays_2026"])
        # Friday 25-dec-2026 holiday: the next refresh after Thursday 24-dec is Monday 28-dec.
        generated = "2026-12-24T11:00:00+00:00"
        self.assertEqual(chf.refresh_business_days(generated, datetime(2026, 12, 28, 9, 0, tzinfo=timezone.utc), CFG, "ch_holidays"), 0)

    def test_sight_deposits_identity_and_holiday_horizon(self):
        observed = "2026-11-27"
        entries = {key: {"history": {"dates": [observed], "values": [value]}}
                   for key, value in (("sight_deposits_total_weekly", 449186),
                                      ("sight_deposits_domestic_weekly", 427618),
                                      ("other_sight_deposits_weekly", 21568))}
        blocks = {"central_bank": {"series": entries}, "rates": {"derived": {}}}
        today = date(2026, 12, 7)
        cfg = {**CFG, "calendar": {**CFG["calendar"], "ch_holidays_2026": ["2026-12-25"], "ch_holidays_2027": []}}
        self.assertEqual([c["code"] for c in chf.quality_checks(cfg, blocks, today)], ["CHF_HOLIDAYS_EXPIRING"])
        self.assertEqual([c["code"] for c in chf.quality_checks(CFG, blocks, today)], [])
        entries["sight_deposits_total_weekly"]["history"]["values"] = [449190]
        self.assertIn("CHF_SIGHT_DEPOSITS_IDENTITY", [c["code"] for c in chf.quality_checks(cfg, blocks, today)])


class Publication(unittest.TestCase):
    def block(self, name):
        return json.loads((ROOT / "data/chf" / (name + ".json")).read_text(encoding="utf-8"))

    def test_complete_cp_month_is_published_fresh(self):
        cb = self.block("central_bank")
        cp = cb["series"]["mm_operations_supplied_month"]
        if cp["date"] == "2026-10-31":
            self.assertEqual((cp["value"], cp["status"], cp["estado"]), (0, "fresh", "FRESCA"))
            self.assertEqual(cp["note_es"], "sin operaciones de aportación de liquidez en el mes")
        self.assertTrue(cb["derived"]["balance_sheet_phase"]["origin"])

    def test_shared_filtered_auction_series(self):
        self.assertEqual(self.block("fiscal")["series"]["mmdrc_3m_auction_yield"], self.block("rates")["series"]["mmdrc_3m_yield"])

    def test_clean_json_and_approximation_labels(self):
        for f in sorted((ROOT / "data/chf").glob("*.json")):
            self.assertNotIn("intervention", f.read_text(encoding="utf-8").lower(), f.name)
        specs = {
            "central_bank": ("min_reserve_compliance_pct", "monetary_base", "threshold_utilisation"),
            "fiscal": ("mmdrc_3m_auction_yield",),
            "banking": ("mortgage_fixed_5y", "mortgage_fixed_10y"),
        }
        for name, keys in specs.items():
            doc = self.block(name)
            entries = {**doc["series"], **doc["derived"]}
            for key, entry in entries.items():
                if "status" in entry:
                    self.assertIn(entry["status"], ("fresh", "reference"), (name, key))
                self.assertGreaterEqual(entry.get("age_days") or 0, 0)
                if "label" in entry:
                    self.assertTrue(entry.get("label_en"), (name, key))
            for key in keys:
                e = entries.get(key)
                if e:
                    self.assertIn("approximation", e["label_en"])
                    self.assertIn("aproximación", e["label_es"])
                else:
                    self.assertIn(key, {r["clave"] for r in self.block("quality")["retenidas"]})

    def test_publication_config_and_calendar(self):
        weights = self.block("regime")["weights"]
        self.assertEqual(weights, {"central_bank": 0.45, "rates": 0.30, "fiscal": 0.10, "banking": 0.15})
        t = CFG["t569u"]
        self.assertEqual(t["layer_mix"]["A"] + t["layer_mix"]["B"], 1)
        self.assertNotIn("pending", t)
        for item in t["decided"].values():
            self.assertTrue(item["origin"])
        for spec in CFG["charts"]["event_series"].values():
            self.assertTrue(spec["reason_en"] and spec["origin"])
        next_events = self.block("agent")["calendar_next"]
        if date.today().isoformat() <= "2026-12-10":
            event = next(x for x in next_events if x["date"] == "2026-12-10" and "policy" in x["title"])
            self.assertEqual((event["time_local"], event["conference_time_local"]), ("09:30 CET", "10:00 CET"))
        rates = self.block("rates")
        for key in ("sar1w", "sar1m", "sar3m"):
            self.assertEqual(rates["series"][key]["status"], "reference")
        self.assertEqual(rates["signals"]["mix"]["B"], 0)
        for item in CFG["scenarios"]["items"]:
            for condition in item.get("conditions", []) + item.get("required", []):
                path = condition.split()[0]
                group, key = path.split(".")
                if group == "regime" or key == "b_confirmation":
                    continue
                self.assertNotIn(key, t["layers"][group]["reference"])
                d = self.block(group)
                entry = d.get("series", {}).get(key) or d.get("derived", {}).get(key) or {}
                self.assertNotIn(entry.get("frequency"), ("monthly", "quarterly"))


if __name__ == "__main__":
    unittest.main()
