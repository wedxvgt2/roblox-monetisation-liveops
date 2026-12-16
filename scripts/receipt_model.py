#!/usr/bin/env python3
"""receipt_model - fault-injection check of the receipt rules in references/implementation.md (stdlib only).

  python receipt_model.py [--runs 600]

A model of the rules, not code to ship, and not proof of how Roblox or your profile library behaves.

Part 1, receipts: a store that can fail before or after it commits, lost acknowledgements, crashes, a second server acting
in between, and Roblox redelivering any unacknowledged receipt whenever it likes.
Part 2, sessions: what a live server adds: a profile kept in memory, a session lock that another server can take over,
delayed writes that arrive late, effects and analytics that run again, event leftovers converted once, and an old save
version being restored. Each rule is also removed on its own, to show that the model notices.
"""
import argparse, copy, random

INLINE = 4  # ids kept in the profile before the oldest move to a sealed archive page; tiny here so the path is exercised


class Store:
    """Key-value store with atomic updates. `unknown`: the write landed, but the caller is told it failed."""
    def __init__(self, rng, faults):
        self.d, self.rng, self.faults = {}, rng, faults
        self.between = lambda: None  # another server acting between this server's read and write

    def read(self, key):
        if self.rng.random() < self.faults:
            raise IOError("read failed")
        return copy.deepcopy(self.d.get(key))

    def update(self, key, fn):
        roll = self.rng.random()
        if roll < self.faults:
            raise IOError("write failed")
        new = fn(copy.deepcopy(self.d.get(key)))
        if new is None:
            return None
        self.d[key] = copy.deepcopy(new)
        if roll > 1 - self.faults:
            raise IOError("unknown outcome")
        return new


def fresh():
    return {"grants": {}, "ids": [], "pages": 0}


def contract(store, pid, crash):
    """P3-P5: grant and id in one atomic write; ids are never dropped; archive first, trim second."""
    prof = store.read("p") or fresh()
    for n in range(prof["pages"]):  # an unreadable page raises: the caller answers NotProcessedYet
        if pid in (store.read(f"a{n}") or []):
            return True
    store.between()

    def grant(p):
        p = p or fresh()
        if p["pages"] != prof["pages"]:
            return None  # archive changed under us: look again on the next delivery
        if pid not in p["ids"]:
            p["grants"][pid] = p["grants"].get(pid, 0) + 1
            p["ids"].append(pid)
        return p
    saved = store.update("p", grant)
    if saved is None:
        return False
    if len(saved["ids"]) > 2 * INLINE:  # housekeeping: any crash point leaves ids in one place or in both, never in none
        page, n = saved["ids"][:INLINE], saved["pages"]
        try:
            store.update(f"a{n}", lambda old: sorted(set(old or []) | set(page)))
            crash()
            store.update("p", lambda p: {**p, "ids": [i for i in p["ids"] if i not in page], "pages": n + 1} if p["pages"] == n else None)
        except IOError:
            pass  # the purchase is already saved; try again after the next one
    return True


def capped(store, pid, crash):
    """The old advice: keep only the latest few ids."""
    def grant(p):
        p = p or fresh()
        if pid not in p["ids"]:
            p["grants"][pid] = p["grants"].get(pid, 0) + 1
            p["ids"] = (p["ids"] + [pid])[-INLINE:]
        return p
    store.update("p", grant)
    return True


def separate_ledger(store, pid, crash):
    """One store key per PurchaseId, written after the profile."""
    if store.read("r" + pid):
        return True
    store.between()
    def grant(p):
        p = p or fresh()
        p["grants"][pid] = p["grants"].get(pid, 0) + 1
        return p
    store.update("p", grant)
    crash()
    store.update("r" + pid, lambda _: True)
    return True


def ack_first(store, pid, crash):
    """Acknowledge when the grant is in memory and let autosave write it."""
    crash_later = store.rng.random() < store.faults
    if not crash_later:
        contract(store, pid, crash)
    return True


class Crash(Exception):
    pass


def run(handler, seed, faults=0.12, purchases=40):
    rng = random.Random(seed)
    store, open_, bought = Store(rng, faults), [], []

    def crash():
        if rng.random() < faults:
            raise Crash

    def deliver(pid):
        try:
            done = handler(store, pid, crash)
        except (IOError, Crash):
            return
        if done and rng.random() > faults and pid in open_:  # the acknowledgement itself can be lost
            open_.remove(pid)
    busy = []

    def other_server():
        if open_ and not busy and rng.random() < 0.3:
            busy.append(1)
            for pid in rng.sample(open_, min(len(open_), 2 * INLINE)):
                deliver(pid)
            busy.clear()
    store.between = other_server
    for n in range(purchases):
        pid = f"id{n}"
        open_.append(pid); bought.append(pid)
        deliver(pid)
        for old in rng.sample(open_, len(open_)):  # redelivery order is not fixed, and some receipts wait a long time
            if rng.random() < 0.15:
                deliver(old)
    store.faults, faults = 0.0, 0.0
    for _ in range(5):  # the player comes back much later, a few times; everything unresolved arrives again
        for pid in list(open_):
            deliver(pid)
    got = (store.d.get("p") or fresh())["grants"]
    return sum(got.get(p, 0) > 1 for p in bought), sum(got.get(p, 0) == 0 for p in bought), len(open_)


# ---------------------------------------------------------------- part 2: sessions

RULES = {  # rule: what its absence looks like
    "fence": "a server that lost the lock can still write (no session check inside the update)",
    "saved_before_ack": "a receipt whose id is only in memory is acknowledged",
    "pair": "the id is saved, but the grant only reaches memory",
    "effects_once": "analytics and one-time effects run on every delivery, not only when the grant was new",
    "owed_saved": "a one-time effect is not written down as owed, so a crash loses it",
    "convert_marker": "event leftovers are converted without a marker in the same write",
    "restore_merge": "an old save version is restored without merging later purchases back in",
}


def blank():
    return {"owner": 0, "have": {}, "ids": [], "owed": [], "done": [], "leftover": 5, "converted": 0, "marker": False}


class Server:
    """One Roblox server holding the player's profile in memory."""
    def __init__(self, world, number):
        self.w, self.n, self.mem = world, number, None

    def load(self):
        def claim(d):
            d["owner"] = self.n
            return d
        self.mem = self.w.write(claim)
        return self.mem is not None

    def save(self, mem):
        """Write the whole profile. Returns True only when the store confirmed it."""
        def put(d):
            if "fence" in self.w.rules and d["owner"] != self.n:
                return None  # someone else holds the player now: never overwrite their version
            return copy.deepcopy(mem)
        return self.w.write(put) is not None

    def receipt(self, pid):
        w, m = self.w, self.mem
        new = pid not in m["ids"]
        if new:
            m["ids"].append(pid)
            if "pair" in w.rules:
                m["have"][pid] = m["have"].get(pid, 0) + 1
            if "owed_saved" in w.rules:
                m["owed"].append(pid)
        if not self.save(m) and "saved_before_ack" in w.rules:
            return False  # memory keeps id and grant together, so the next attempt only has to save
        if new and "pair" not in w.rules:
            m["have"][pid] = m["have"].get(pid, 0) + 1  # bug: after the save
        if "owed_saved" in w.rules:
            self.settle()
        elif new and w.rng.random() > w.faults:  # bug: a crash here forgets the effect for good
            w.effects[pid] = w.effects.get(pid, 0) + 1
        if "effects_once" not in w.rules:
            w.effects[pid] = w.effects.get(pid, 0) + 1
        return True

    def settle(self):
        """Pay out owed effects: strike them off in a confirmed save, then run them."""
        m = self.mem
        ready = [p for p in m["owed"] if p not in m["done"]]
        if not ready:
            return
        trial = {**copy.deepcopy(m), "owed": [], "done": m["done"] + ready}
        if self.save(trial):
            self.mem = trial
            for pid in ready:
                self.w.effects[pid] = self.w.effects.get(pid, 0) + 1

    def convert(self):
        """After the event: leftover event money becomes something lasting, once."""
        m = self.mem
        if m["leftover"] and not ("convert_marker" in self.w.rules and m["marker"]):
            trial = {**copy.deepcopy(m), "converted": m["converted"] + m["leftover"], "marker": True}
            if "convert_marker" in self.w.rules:
                trial["leftover"] = 0
            if self.save(trial):
                self.mem = trial


class World:
    def __init__(self, rng, faults, rules):
        self.rng, self.faults, self.rules = rng, faults, rules
        self.disk, self.old, self.effects = blank(), blank(), {}

    def write(self, fn):
        """Atomic update. None: refused, failed, or unknown (it may have been written all the same)."""
        roll = self.rng.random()
        if roll < self.faults:
            return None
        new = fn(copy.deepcopy(self.disk))
        if new is None:
            return None
        self.disk = copy.deepcopy(new)
        return None if roll > 1 - self.faults else copy.deepcopy(new)

    def restore(self):
        """Support brings back an older version after a bad update."""
        now, self.disk = self.disk, copy.deepcopy(self.old)
        if "restore_merge" in self.rules:
            for k in ("ids", "have", "owed", "done", "leftover", "converted", "marker"):  # purchases and one-time records come from the newest version
                self.disk[k] = copy.deepcopy(now[k])
        self.disk["owner"] = 0


def session_run(rules, seed, faults=0.1, purchases=25):
    """Returns (granted twice, lost, effect twice, effect lost, leftovers converted wrongly)."""
    rng = random.Random(seed)
    w, open_, bought, number = World(rng, faults, rules), [], [], 0
    stale = None

    def join():
        nonlocal number
        for _ in range(50):
            number += 1
            s = Server(w, number)
            if s.load():
                return s
        raise RuntimeError("no server could load")
    live = join()
    restore_at = rng.randrange(purchases // 2, purchases)
    for n in range(purchases):
        pid = f"id{n}"
        open_.append(pid); bought.append(pid)
        for p in rng.sample(open_, len(open_)):
            if (p == pid or rng.random() < 0.3) and live.receipt(p) and rng.random() > faults:
                open_.remove(p)
        if n == purchases // 3:
            w.old = copy.deepcopy(w.disk)
        if rng.random() < 0.3:
            live.convert()
        if rng.random() < 0.25:  # the player turns up elsewhere while the first server still believes it owns them
            stale, live = live, join()
        if stale and rng.random() < 0.5:
            stale.save(stale.mem)  # a delayed autosave from the server that lost the player
        if rng.random() < 0.1:
            live = join()          # crash: memory is gone
        if n == restore_at:
            w.restore()
            stale, live = None, join()
    w.faults = 0.0
    for _ in range(3):
        live = join()
        live.convert()
        for p in list(open_):
            if live.receipt(p):
                open_.remove(p)
        live.settle()
    have, fx = w.disk["have"], w.effects
    return (sum(have.get(p, 0) > 1 for p in bought), sum(have.get(p, 0) == 0 for p in bought),
            sum(fx.get(p, 0) > 1 for p in bought), sum(fx.get(p, 0) == 0 for p in bought), int(w.disk["converted"] != 5))


def sessions(runs):
    """Totals per variant: the full contract first, then each rule removed."""
    total = lambda rules: [sum(x) for x in zip(*(session_run(rules, s) for s in range(runs)))]
    return {"contract": total(set(RULES)), **{f"without {r}": total(set(RULES) - {r}) for r in RULES}}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", type=int, default=600)
    a = ap.parse_args()
    print(f"{a.runs} simulated players, 40 purchases each, 12 % fault rate at every step")
    res = {}
    for h in (contract, capped, separate_ledger, ack_first):
        out = [run(h, s) for s in range(a.runs)]
        res[h.__name__] = [sum(o[i] for o in out) for i in range(3)]
        print(f"  {h.__name__:16s} double grants {res[h.__name__][0]:>6}  lost purchases {res[h.__name__][1]:>6}")
    assert res["contract"] == [0, 0, 0], "the contract must grant every purchase exactly once"
    assert res["capped"][0] and res["separate_ledger"][0] and res["ack_first"][1], "the model no longer shows why the shortcuts fail"
    print(f"\n{a.runs} simulated players, 25 purchases each, moving between servers, one old save restored, 10 % fault rate")
    print(f"  {'':26s} {'twice':>7s} {'lost':>7s} {'effect twice':>13s} {'effect lost':>12s} {'wrong leftovers':>16s}")
    res = sessions(a.runs)
    for k, v in res.items():
        print(f"  {k:26s} {v[0]:>7} {v[1]:>7} {v[2]:>13} {v[3]:>12} {v[4]:>16}")
    assert not any(res["contract"][:2] + res["contract"][4:]), "the session contract must grant and convert exactly once"
    print("contract holds. Effects can still be missed when a server dies between striking them off and running them: never put anything of value in them")


if __name__ == "__main__":
    main()
