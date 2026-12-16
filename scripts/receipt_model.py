#!/usr/bin/env python3
"""receipt_model - fault-injection check of the receipt rules in references/implementation.md (stdlib only).

  python receipt_model.py [--runs 600]

A model of the rules, not code to ship: one player, a store that can fail before or after it commits, acknowledgements
that get lost, servers that crash, a second server handling receipts in between, and Roblox redelivering any unacknowledged receipt whenever it likes. It compares the
shipped contract with three common shortcuts. Every paid receipt must end up granted exactly once.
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
        if pid in store.read(f"a{n}"):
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
    print("contract holds")


if __name__ == "__main__":
    main()
