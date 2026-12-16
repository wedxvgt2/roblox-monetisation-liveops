#!/usr/bin/env python3
"""Regression suite for the skill's own tools. Stdlib only, no network.

  python test_tools.py            everything (about a minute, most of it simulation)
  python test_tools.py -k Receipt one group

Most cases started as a defect that a review found: keep them when you change the tools.
"""
import contextlib, copy, datetime as dt, io, json, math, os, pathlib, random, re, subprocess, sys, tempfile, unittest, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import liveops as tool, receipt_model, storefront
from liveops import *  # noqa: F401,F403  (the cases below read like the tool)
from liveops import FACTS

EXAMPLES = os.path.join(HERE, "..", "examples")
today = dt.date(2026, 12, 15)
defects = lambda rep: [x[2] for x in rep if x[0] == "DEFECT"]
concerns = lambda rep: [x[2] for x in rep if x[0] == "CONCERN"]


def good_spec():
    good = {"meta": {"game": "T", "version": 1, "date": "2026-12-15", "status": "x", "policy_checked": "2026-12-15"},
            "entitlements": {"skin": {"gives": "a skin", "lifetime": "permanent", "power": "none", "storage": "saved"}},
            "products": [{"key": "skin_a", "kind": "product", "name": "Gold claw", "description": "A gold look for your claw.",
                          "price": {"robux": 49, "why": "x", "refs": ["y"]}, "grants": [{"entitlement": "skin"}], "repeat": "once", "buyer": "x",
                          "owned_rule": "hide", "placements": ["shop"], "trigger": "tap", "analytics": {"sku": "skin_a"}, "tests": ["t"]}],
            "store": {"entry": "HUD", "sections": [{"name": "Looks", "products": ["skin_a"]}]}, "shared_tests": ["receipt replay"]}
    return good


def live_spec():
    ev = {"start": "2027-01-01T00:00:00Z", "end": "2027-01-15T00:00:00Z", "why_window": "x", "core_minutes": 90, "late_join": "x",
          "budget": {"days_played": 5, "minutes_per_day": 45, "share": 0.5}, "unclaimed": "x", "returns": "x", "after": "x", "purchases_after": "x",
          "currency": {"id": "c", "sources": ["x"], "sinks": ["x"], "at_end": "x"}}
    live = {"meta": {"game": "T", "version": 1, "date": "x", "status": "x", "content_horizon": "x"},
            "instrumentation": {"custom": [{"name": "e", "when": "x", "question": "x"}]},
            "updates": [{"id": "u1", "name": "Snow", "class": "seasonal", "horizon": "x", "trigger": "x", "objective": "x", "hypothesis": "x",
                         "content": [{"id": "a"}], "systems": {"reuse": ["x"]}, "economy": {"effect": "none"}, "why_return": "x", "analytics": ["e"],
                         "tests": ["x"], "rollback": {"flag": "f"}, "rewards": [{"id": "hat", "after": "returns yearly"}], "event": ev}]}
    return live


def text(path):
    return pathlib.Path(path).read_text(encoding="utf-8")


def refused(f, *x):
    try:
        f(*x)
    except SystemExit:
        return True
    return False


def examples():
    return [d for d in sorted(os.listdir(EXAMPLES)) if os.path.isdir(os.path.join(EXAMPLES, d))] if os.path.isdir(EXAMPLES) else []


def cli(*args, cwd=None):
    return subprocess.run([sys.executable, os.path.join(HERE, "liveops.py"), *args], capture_output=True, text=True, encoding="utf-8", cwd=cwd)


class Portfolio(unittest.TestCase):
    def test_rules(self):
        good = good_spec()
        assert not defects(check_monetisation(good, today=today)), defects(check_monetisation(good, today=today))

        def broken(edit, word, econ=None):
            m = copy.deepcopy(good); edit(m, m["products"][0], m["entitlements"]["skin"])
            d = defects(check_monetisation(m, econ, today))
            assert any(word in x for x in d), (word, d)
        broken(lambda m, p, e: p.update(trigger="on_death"), "only after the player taps")
        broken(lambda m, p, e: p.update(description="LAST CHANCE gold claw"), "pressure wording")
        broken(lambda m, p, e: p.update(description="Only 49 Robux"), "price written in copy")
        broken(lambda m, p, e: p.update(description="50% off a gold claw"), "discount")
        broken(lambda m, p, e: p.update(kind="pass"), "live ownership check")
        broken(lambda m, p, e: p.pop("owned_rule"), "owned_rule")
        broken(lambda m, p, e: p.update(available={"until": "2026-12-31"}), "fake scarcity")
        broken(lambda m, p, e: p.update(random={"odds": {"a": 60, "b": 30}}), "sum to 90")
        broken(lambda m, p, e: e.update(power="core"), "core mechanic")
        broken(lambda m, p, e: p.update(price={"robux": 0, "why": "x"}), "whole number")
        broken(lambda m, p, e: p.update(grants=[{"entitlement": "ghost"}]), "unknown entitlement")
        broken(lambda m, p, e: m["store"]["sections"][0].update(products=[]), "in no section")
        broken(lambda m, p, e: m["products"].append(copy.deepcopy(p)), "duplicate key")
        rolls = {"zones": [{"tier_weights": {"a": 1, "b": 1}, "attempt_cost": {"cash": 5}}]}
        broken(lambda m, p, e: e.update(currency="cash"), "paid random item", rolls)

        charm = {"stats": {"luck": "1 + 0.35*lvl.charm"}, "upgrades": [{"id": "charm", "cost": {"cash": "10"}}]}
        broken(lambda m, p, e: e.update(currency="cash"), "paid probability modifier", charm)
        broken(lambda m, p, e: p.update(economy={"sim": {"pay_luck": 2}}), "raises luck for Robux", {"stats": {"luck": "P.pay_luck"}})
        broken(lambda m, p, e: p.update(retired=True), "retired but still listed")

        def clean(edit, econ=None):
            m = copy.deepcopy(good); edit(m, m["products"][0], m["entitlements"]["skin"])
            assert not defects(check_monetisation(m, econ, today)), defects(check_monetisation(m, econ, today))
        free_roll = patched(rolls | {"zones": [{**rolls["zones"][0], "id": "z"}]}, {"zones": [{"id": "z", "attempt_cost": {"cash": 0}}]})
        clean(lambda m, p, e: e.update(currency="cash"), free_roll)  # a free play is not a paid random item
        clean(lambda m, p, e: e.update(currency="cash"), patched(charm, {"upgrades": [{"id": "charm", "cost": {}}]}))  # an earned charm is fine
        clean(lambda m, p, e: (p.update(retired=True), m["store"]["sections"][0].update(products=["x"]), m["products"].append({**p, "key": "x", "name": "X", "retired": None, "analytics": {"sku": "x"}})))
        many = copy.deepcopy(good)
        for i in range(12):
            many["products"].append({**many["products"][0], "key": f"p{i}", "name": f"P{i}"})
        size = lambda m: [x for x in check_monetisation(m, today=today) if "different launch offers" in x[2]]
        assert not size(many)  # twelve sizes of one thing are one decision
        for i, p in enumerate(many["products"]):
            many["entitlements"][f"e{i}"] = many["entitlements"]["skin"]; p["grants"] = [{"entitlement": f"e{i}"}]
        assert size(many)


    def test_parts_that_only_break_together(self):
        """Ids, skus, dates and products that fight each other."""
        def run(edit, live=None):
            m = good_spec()
            m["products"].append({**copy.deepcopy(m["products"][0]), "key": "b", "name": "Silver claw", "analytics": {"sku": "b"}})
            m["store"]["sections"][0]["products"].append("b")
            edit(m, *m["products"])
            return check_monetisation(m, today=today, live=live)
        self.assertFalse(defects(run(lambda m, a, b: None)))
        for edit, word in (
                (lambda m, a, b: (a.update(id=5), b.update(id=5)), "same id"), (lambda m, a, b: a.update(id="5"), "not a Roblox id"),
                (lambda m, a, b: b["analytics"].update(sku="skin_a"), "same sku"),
                (lambda m, a, b: a.update(available={"from": "2027-02-01", "until": "2027-01-01T00:00:00Z", "reason": "x", "returns": "x"}), "not after"),
                (lambda m, a, b: a.update(grants=[{"entitlement": "skin", "qty": 0}]), "not above zero"),
                (lambda m, a, b: a.update(contains=["skin_a"]), "its own products"),
                (lambda m, a, b: a.update(random={"odds": {"x": 110, "y": -10}}), "zero or less")):
            self.assertTrue(any(word in d for d in defects(run(edit))), (word, defects(run(edit))))
        self.assertFalse(any("same id" in d for d in defects(run(lambda m, a, b: (a.update(id=5), b.update(id=5, kind="pass"))))))  # numbered separately
        self.assertTrue(any("neither launch" in d for d in defects(run(lambda m, a, b: a.update(available={"from": "u9"}), live_spec()))))
        perm = lambda m, a, b: [p.update(economy={"sim": {"pay": 2}}) for p in (a, b)]
        self.assertTrue(any("both raise pay" in c for c in concerns(run(perm))))
        def ladder(m, a, b, big):
            for p, rob, mins in ((a, 20, 10), (b, 100, big)):
                p.update(repeat="repeatable", price={"robux": rob, "why": "x", "refs": ["y"]}, economy={"minutes": mins})
        self.assertTrue(any("less per Robux" in d for d in defects(run(lambda m, a, b: ladder(m, a, b, 40)))))
        self.assertTrue(any("decoy" in c for c in concerns(run(lambda m, a, b: ladder(m, a, b, 200)))))
        self.assertFalse(any("decoy" in c for c in concerns(run(lambda m, a, b: ladder(m, a, b, 70)))))

    def test_questions_a_plan_must_answer(self):
        m = good_spec()
        self.assertTrue(any("bought twice" in c for c in concerns(check_monetisation(m, today=today))))
        m["meta"].update(no_repeat_reason="tried a parade", audience="9-13")
        rep = check_monetisation(m, today=today)
        self.assertFalse(any("bought twice" in c for c in concerns(rep)))
        self.assertTrue(any(x[1] == "audience" for x in rep))
        self.assertTrue(any("next_products" in c for c in concerns(rep)))
        m["meta"]["next_products"] = [{"offer": "a", "buyer": "b", "opens_when": "c"}] * 3
        self.assertFalse(any("next_products" in c for c in concerns(check_monetisation(m, today=today))))
        m["meta"]["access_plan"] = "quiet release first"
        self.assertFalse(any(x[1] == "audience" for x in check_monetisation(m, today=today)))

    def test_wrong_types_become_findings(self):
        """Any field may arrive as the wrong type from another agent. No traceback, and no clean pass for a broken required field."""
        for name in examples():
            for file, fn in (("monetisation.json", check_monetisation), ("liveops.json", check_liveops)):
                path = os.path.join(EXAMPLES, name, file)
                if not os.path.exists(path):
                    continue
                spec = json.loads(text(path))
                def paths(x, at=()):
                    if at:
                        yield at
                    for k, v in (x.items() if isinstance(x, dict) else enumerate(x[:3]) if isinstance(x, list) else ()):
                        yield from paths(v, at + (k,))
                rng, all_paths = random.Random(1), sorted(paths(spec), key=str)
                for at in rng.sample(all_paths, min(150, len(all_paths))):
                    for wrong in (None, 7, "text", [], {}, [None]):
                        bad = copy.deepcopy(spec); o = bad
                        for k in at[:-1]:
                            o = o[k]
                        o[at[-1]] = wrong
                        try:
                            tool.safely(fn, bad)
                        except SystemExit:
                            pass


class Updates(unittest.TestCase):
    def test_rules(self):
        live = live_spec()
        assert not defects(check_liveops(live)), defects(check_liveops(live))
        for edit, word in ((lambda u: u["event"].update(core_minutes=500), "typical player has"), (lambda u: u["event"].pop("unclaimed"), "unclaimed"),
                           (lambda u: u["rewards"][0].update(power=True), "limited event"), (lambda u: u.pop("rollback"), "rollback"),
                           (lambda u: u["event"]["currency"].update(sold=True), "refund_rule"), (lambda u: u["event"].update(end="2026-01-01T00:00:00Z"), "end after start")):
            x = copy.deepcopy(live); edit(x["updates"][0])
            assert any(word in d for d in defects(check_liveops(x))), (word, defects(check_liveops(x)))
        plan = lambda **k: {**live, "meta": {**live["meta"], "capacity": {"source": "assumption", "per_week": {"review": 5, "test": 5}}, "horizon_day": 10},
                            "updates": [{**live["updates"][0], "week": 2, "work": {"review": 4, "test": 4}, **k}]}
        said = lambda l, lvl: " ".join(x[2] for x in check_liveops(l) if x[0] == lvl)
        assert "h of" not in said(plan(), "CONCERN")
        assert "needs 11 h of review by week 2, capacity is 10 h" in said(plan(work={"review": 11, "test": 4}), "CONCERN")
        assert "without review and test" in said(plan(assets={"models": 2}, work={"make": 9}), "DEFECT")
        assert "arrives on day 14" in said(plan(economy={"effect": "x", "patch": {"zones": [{"id": "z"}]}}), "CONCERN")
        assert derived_class({"content": [1], "systems": {"new": ["a", "b"]}}) == "major"


    def test_built_before_launch(self):
        x = live_spec(); x["meta"].update(capacity={"source": "assumption", "per_week": {"review": 5, "test": 5}}, horizon_day=3)
        x["updates"][0].update(week=1, work={"review": 9, "test": 9}, economy={"effect": "x", "patch": {"zones": [{"id": "z"}]}})
        self.assertTrue(any("capacity is" in c for c in concerns(check_liveops(x))) and any("arrives on day" in c for c in concerns(check_liveops(x))))
        x["updates"][0]["ready"] = "launch"
        self.assertFalse(any("capacity is" in c or "arrives on day" in c for c in concerns(check_liveops(x))))

    def test_event_arithmetic(self):
        def run(**cur):
            x = live_spec(); x["updates"][0]["event"]["currency"].update(cur)
            return check_liveops(x)
        shop = [{"id": "a", "cost": 400, "core": True}, {"id": "b", "cost": 400}]
        self.assertFalse(defects(run(per_minute=5, sinks=shop)))
        self.assertTrue(any("core rewards cost 200 min" in d for d in defects(run(per_minute=2, sinks=shop))))
        self.assertTrue(any("visible gap" in c for c in concerns(run(per_minute=5, sinks=shop + [{"id": "c", "cost": 4000}]))))
        self.assertTrue(any("above zero" in d for d in defects(run(per_minute=5, sinks=[{"id": "a", "cost": 0, "core": True}]))))
        for launch, odd in (("2026-12-25", False), ("2026-10-01", True)):
            x = live_spec(); x["meta"]["launch_date"] = launch; x["updates"][0]["week"] = 2
            self.assertEqual(any("after launch_date" in c for c in concerns(check_liveops(x))), odd)
        x = live_spec(); x["updates"][0]["event"]["budget"]["share"] = 3
        self.assertTrue(any("share is above 0" in d for d in defects(check_liveops(x))))


class Money(unittest.TestCase):
    def test_scenarios(self):
        o = scenario({"name": "n", "dau": [1000, "assumption"], "days": [30, "assumption"], "payer_conversion": [0.02, "assumption"],
                      "robux_per_payer_day": [100, "assumption"]}, FACTS)
        assert round(o["spent"]) == 60000 and round(o["earned"]) == 42000 and round(o["usd"], 2) == 159.6
        assert cohort_dau(100, {"1": 0.0001}, 10) < 101  # nobody returns: DAU is the new players
        assert 3000 < sample_size(0.05, 0.3) < 4500  # textbook value is about 3,800
        ok = {"name": "n", "dau": [1000, "assumption"], "days": [30, "assumption"], "payer_conversion": [0.02, "assumption"], "robux_per_payer_day": [100, "assumption"]}
        for bad in ({"payer_conversion": [2, "assumption"]}, {"dau": [-1, "assumption"]}, {"days": [0, "assumption"]}, {"payer_conversion": 0.02}, {"payer_conversion": [0.02, "trust me"]}):
            assert refused(scenario, {**ok, **bad}, FACTS), bad
        assert refused(scenario, {"name": "n"}, FACTS)
        assert cohort_dau(100, {"1": 0.2, "7": 0}, 10) > 100 and cohort_dau(0, {"1": 0.2}, 10) == 0
        for base, lift in ((0, 0.2), (1, 0.2), (0.5, 0), (0.6, 0.9), (-0.1, 0.2)):
            assert refused(sample_size, base, lift), (base, lift)
        assert sample_size(0.02, 0.1) > 3.5 * sample_size(0.02, 0.2)  # halving the effect needs about four times the players
        assert combine({"x": 1, "s": 0}, [{"x": 2}, {"x": 1.5, "s": 3}, {"s": 2}]) == {"x": 3, "s": 5} and refused(combine, {"x": 1}, [{"y": 2}])
        assert lua({"end": 1, "a b": "q\"\x01\\u0041"}) == '{\n\t["end"] = 1,\n\t["a b"] = "q\\"\\u{0001}\\\\u0041",\n}', lua({"end": 1, "a b": "q\"\x01\\u0041"})
        assert refused(lua, math.inf)
        src = {"zones": [{"id": "a", "n": 1}]}
        assert patched(src, {"zones": [{"id": "a", "n": 2}, {"id": "b"}]}) == {"zones": [{"id": "a", "n": 2}, {"id": "b"}]} and src["zones"][0]["n"] == 1
        assert patched({"a": [1], "b": {"c": 1}}, {"a": [2], "b": {"d": 2}}) == {"a": [1, 2], "b": {"c": 1, "d": 2}}

    def test_other_ways_to_enter_spending(self):
        base = {"name": "n", "dau": [1000, "assumption"], "days": [10, "assumption"]}
        mix = {**base, "mix": [{"product": "a", "robux": 50, "per_1000_dau": [4, "assumption"]}, {"product": "b", "robux": 400, "per_1000_dau": [1, "assumption"]}]}
        self.assertAlmostEqual(scenario(mix, FACTS)["spent"], 6000)
        self.assertEqual(scenario({**base, "robux_per_hour": [2, "assumption"], "minutes_per_day": [30, "assumption"]}, FACTS)["spent"], 10000)
        self.assertTrue(refused(scenario, base, FACTS) and refused(scenario, {**mix, "robux_per_hour": [2, "assumption"]}, FACTS))
        o = scenario({**mix, "spender_share": [0.01, "assumption"], "ads_usd": [5, "assumption"], "running_usd": [2, "assumption"]}, FACTS)
        self.assertEqual((o["rewards"], o["cost"]), (500, 7))  # 10 spenders x 10 days x 5 Robux
        self.assertAlmostEqual(scenario({**mix, "us_18_share": [1, "assumption"]}, FACTS)["usd"], 4200 * FACTS["devex_usd_us18"])
        self.assertEqual(scenario({**base, "dau": [0, "assumption"], "robux_per_hour": [2, "assumption"], "minutes_per_day": [30, "assumption"]}, FACTS)["per_hour"], None)
        _, rows = sensitivity(mix | {"ads_usd": [1, "assumption"]}, FACTS)
        self.assertEqual(rows[0][1], "dau")
        self.assertEqual(len(rows), 4)

    def test_samples(self):
        self.assertGreater(sample_size(0.02, 0.2, 2), sample_size(0.02, 0.2))
        for n in (500, 5000, 50000):
            lift = smallest_lift(0.05, n)
            self.assertTrue(sample_size(0.05, lift) <= n < sample_size(0.05, lift * 0.97))
        self.assertIsNone(smallest_lift(0.01, 5))
        # interval checked by simulation: it should contain the true difference about 95 times in 100
        rng, hit = random.Random(2), 0
        for _ in range(400):
            a, b = (sum(rng.random() < p for _ in range(200)) for p in (0.05, 0.10))
            _, lo, hi, _ = compare((a, 200), (b, 200))
            hit += lo <= 0.05 <= hi
        self.assertGreater(hit, 365)
        self.assertEqual(compare((0, 50), (0, 50))[3], "cannot tell")
        self.assertEqual(compare((100, 5000), (160, 5000))[3], "B is higher")
        self.assertTrue(refused(compare, (5, 0), (1, 2)) and refused(compare, (5, 2), (1, 2)))


class Simulation(unittest.TestCase):
    def test_purchases_mid_run(self):
        try:
            e = econsim()
        except SystemExit:
            self.skipTest("roblox-economy-design is not installed")
        spec = {"params": {"pay": 1}, "currencies": {"c": {}}, "tiers": [{"id": "t"}], "zones": [{"id": "a", "tier_weights": {"t": 1}, "start": True},
                {"id": "b", "tier_weights": {"t": 1}, "unlock": {"c": 20000}}], "items": [{"id": z + "1", "tier": "t", "zone": z, "income": 10, "sell": 1} for z in "ab"],
                "upgrades": [], "stats": {"slots": 1, "income_mult": "P.pay"}, "action": {"time": 5, "success": 1}, "milestones": {"b": "unlocked.b"}}
        when = lambda *buys: pacing(e, spec, list(buys), ["typical"], 2, 2)[0]["typical"]["milestones"]["b"]["p50"]
        plain = when()
        assert 28 < plain < 34, plain  # 20,000 at 10 a second plus a little active income
        assert when({"sim": {"pay": 2}}) < 0.6 * plain and when({"sim": {"pay": 2}, "when": "t_active > 1e6"}) == plain
        assert 5 < plain - when({"minutes": 10}) < 15  # ten minutes of income saves about ten minutes
        assert 0.4 * plain < when({"goal_share": 0.5}) < 0.6 * plain  # half of the next stage's price is about half the wait
        assert when({"sim": {"pay": 2}, "lasts": 5}) > when({"sim": {"pay": 2}, "lasts": 5, "every": 10}) > when({"sim": {"pay": 2}})




    def test_offers_questions_the_economy_and_stacks_updates(self):
        """Found by a blind test: an economy that plays itself and ends in an hour passed without a word."""
        try:
            econsim()
        except SystemExit:
            self.skipTest("roblox-economy-design is not installed")
        econ = {"params": {"pay": 1}, "currencies": {"c": {}}, "tiers": [{"id": "t"}], "zones": [{"id": "a", "tier_weights": {"t": 1}, "start": True}, {"id": "b", "tier_weights": {"t": 1}, "unlock": {"c": 20000}}],
                "items": [{"id": z + "1", "tier": "t", "zone": z, "income": 10, "sell": 1} for z in "ab"], "upgrades": [], "stats": {"slots": 1, "income_mult": "P.pay"}, "action": {"time": 5, "success": 1},
                "milestones": {"b": "unlocked.b", "never": "unique > 99"}, "sim": {"days": 8, "seeds": 2}}
        m = good_spec(); m["meta"]["economy_spec"] = "economy.json"; m["rejected"] = [{"offer": "Double", "repeat": "once", "why": "x", "economy": {"sim": {"pay": 2}}}]
        live = live_spec(); live["meta"]["monetisation_spec"] = "m.json"
        for n, z, price in (("u1", "c", 60000), ("u2", "d", 180000)):
            live["updates"].append({"id": n, "week": len(live["updates"]), "economy": {"patch": {"zones": [{"id": z, "tier_weights": {"t": 1}, "unlock": {"c": price}}],
                "items": [{"id": z + "1", "tier": "t", "zone": z, "income": 20, "sell": 1}], "milestones": {"open_" + z: "unlocked." + z}}}})
        with tempfile.TemporaryDirectory() as t:
            for name, d in (("economy.json", econ), ("m.json", m), ("l.json", live)):
                pathlib.Path(t, name).write_text(json.dumps(d), encoding="utf-8")
            out = cli("offers", "m.json", "l.json", cwd=t)
            self.assertIn("playing earns only", out.stdout, out.stderr)
            self.assertIn("income unspent", out.stdout)
            self.assertIn("REJECTED PRODUCTS", out.stdout)
            last = out.stdout[out.stdout.index("UPDATE u2"):]
            self.assertTrue("open_d" in last and "new  open_c" not in last, last)  # u1 is already there
            self.assertIn("comparing b instead", cli("offers", "m.json", "--matrix", cwd=t).stdout)


class Receipts(unittest.TestCase):
    def test_contract_and_shortcuts(self):
        total = lambda h: [sum(x) for x in zip(*(receipt_model.run(h, s) for s in range(150)))]
        self.assertEqual(total(receipt_model.contract), [0, 0, 0])
        self.assertTrue(total(receipt_model.capped)[0] and total(receipt_model.separate_ledger)[0] and total(receipt_model.ack_first)[1])

    def test_every_session_rule_is_needed(self):
        """A model that stays green with a rule removed proves nothing about that rule."""
        res = receipt_model.sessions(200)
        full = res.pop("contract")
        self.assertEqual((full[0], full[1], full[4]), (0, 0, 0))
        watch = {"fence": 1, "saved_before_ack": 1, "pair": 1, "effects_once": 2, "owed_saved": 3, "convert_marker": 4, "restore_merge": 1}
        for rule, column in watch.items():
            self.assertGreater(res[f"without {rule}"][column], 2 * full[column], rule)


class Storefront(unittest.TestCase):
    def setUp(self):
        self.real, self.sleep = storefront.get, storefront.time.sleep

    def tearDown(self):
        storefront.get, storefront.time.sleep = self.real, self.sleep

    def serve(self, **over):
        pages = {"": {"gamePasses": [{"id": 1, "name": "B", "price": 99, "isForSale": True}], "nextPageToken": "2"},
                 "2": {"gamePasses": [{"id": 2, "name": "A", "price": 9, "isForSale": False}, {"id": 1, "name": "B", "price": 99, "isForSale": True}]}}

        def fake(url):
            if "games?universeIds" in url:
                return {"data": []} if url.endswith("=404") else {"data": [dict(name="G", rootPlaceId=1, creator={"name": "c"}, playing=5, visits=6, created="2026-01-01T", updated="2026-01-02T")]}
            if "game-passes" in url:
                return over.get("passes") or pages["2" if "pageToken=2" in url else ""]
            if "developer-products" in url:
                if "products" in over:
                    return over["products"]
                raise urllib.error.URLError("down")
            return over.get("events") or {"data": [{"title": "E", "eventTime": {"startUtc": "2026-01-01T00:00:00Z", "endUtc": "2026-01-02T00:00:00Z"}}]}
        storefront.get = fake
        return storefront.store(7)

    def test_paging_failures_and_gaps(self):
        s = self.serve()
        self.assertEqual([(p["name"], p["on_sale"]) for p in s["passes"]], [("A", False), ("B", True)])  # once each, though served twice
        self.assertTrue(s["products"] == [] and any("products" in e for e in s["errors"]))  # a failure is never "no products"
        self.assertEqual(s["events"][0]["start"], "2026-01-01T00:00")
        self.assertNotIn("place", storefront.store(404))
        s = self.serve(events={"data": [{"title": None}]}, products={"developerProducts": [{"IsForSale": True}, None]}, passes={"gamePasses": None})
        self.assertEqual((s["events"][0]["start"], s["products"][0]["name"], s["passes"], s["errors"]), ("?", "(no name)", [], []))
        s = self.serve(passes={"gamePasses": [{"id": 1, "name": "x"}], "nextPageToken": "same"})
        self.assertTrue(s["passes_truncated"] and len(s["passes"]) == 1)

    def test_ideas(self):
        f = storefront.family
        self.assertEqual(f("Money Pack 1"), f("Money Pack 4"))
        self.assertEqual(f("3 Rainbow Eggs"), f("Rainbow Egg x10"))
        self.assertEqual(f("[GIFT] x2 Money"), f("2x Money"))
        self.assertNotEqual(f("Gold Dice"), f("Void Dice"))
        s = self.serve(products={"developerProducts": [{"ProductId": i, "Name": f"Money Pack {i}", "PriceInRobux": 10 * i, "IsForSale": True, "Created": "2026-01-01T"} for i in range(1, 4)]})
        with contextlib.redirect_stdout(io.StringIO()) as out:
            storefront.shape(s)
        self.assertRegex(out.getvalue(), r"3 x money +10 to +30 R\$")

    def test_retry(self):
        import urllib.request
        real, tries = urllib.request.urlopen, []
        def busy(*a, **k):
            tries.append(1)
            if len(tries) < 3:
                raise urllib.error.HTTPError("u", 429, "busy", {}, None)
            return contextlib.nullcontext(io.StringIO('{"a": 1}'))
        urllib.request.urlopen, storefront.time.sleep = busy, lambda s: None
        try:
            self.assertEqual(storefront.get("http://u"), {"a": 1})
        finally:
            urllib.request.urlopen = real


class Commands(unittest.TestCase):
    """The examples are the contract with other specialists: they check clean and export."""
    def test_examples(self):
        self.assertTrue(examples())
        for name in examples():
            d = os.path.join(EXAMPLES, name)
            out = cli("check", "monetisation.json", "liveops.json", cwd=d)
            # Without roblox-economy-design the checker must say what it skipped; nothing else may be open.
            open_ = [x for x in out.stdout.splitlines() if "[DEFECT]" in x or "[CONCERN]" in x and "install that skill" not in x]
            self.assertEqual((out.returncode, open_), (0, []), name + out.stdout + out.stderr)
            with tempfile.TemporaryDirectory() as t:
                luau = os.path.join(t, "x.luau")
                self.assertEqual(cli("export", "monetisation.json", "liveops.json", "--luau", luau, cwd=d).returncode, 0, name)
                fresh = text(luau)
            kept = [f for f in os.listdir(d) if f.endswith(".luau")]
            if kept:
                self.assertEqual(text(os.path.join(d, kept[0])), fresh, f"{name}: export again")

    def test_a_broken_plan_is_not_exported(self):
        m = good_spec(); m["products"][0]["trigger"] = "on_join"
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "m.json"); pathlib.Path(p).write_text(json.dumps(m), encoding="utf-8")
            out = cli("export", p, "--luau", os.path.join(t, "x.luau"))
            self.assertTrue(out.returncode and "not exported" in out.stderr and not os.path.exists(os.path.join(t, "x.luau")))

    def test_bad_input_ends_in_words(self):
        with tempfile.TemporaryDirectory() as t:
            for body in ("", "[1]", "{", '{"products": 5}', '{"updates": [null]}'):
                p = os.path.join(t, "m.json"); pathlib.Path(p).write_text(body, encoding="utf-8")
                out = cli("check", p)
                self.assertTrue(out.returncode and "Traceback" not in out.stderr, (body, out.stderr[-300:]))
        for args in (("sample", "--base", "0.02"), ("compare", "--a", "x"), ("sample", "--base", "2", "--players", "50")):
            self.assertTrue(cli(*args).returncode)

    def test_links_in_documents(self):
        """Every file a document points to exists."""
        root = os.path.join(HERE, "..")
        docs = [os.path.join(r, f) for r, _, fs in os.walk(root) for f in fs if f.endswith(".md")]
        for doc in docs:
            for ref in re.findall(r"`((?:references|scripts|examples)/[\w./-]+)`", text(doc)):
                self.assertTrue(os.path.exists(os.path.join(root, ref)), f"{doc}: {ref}")


def main():
    """Also reached through `liveops.py selftest`."""
    res = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]))
    for t, why in res.skipped:
        print(f"NOT TESTED: {t.id().split('.')[-1]}: {why}")
    return 0 if res.wasSuccessful() else 1


if __name__ == "__main__":
    unittest.main()
