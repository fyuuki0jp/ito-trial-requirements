"""SleepTimer.tla を Python に書き写し、届く順番を全部試す。

動かし方: python3 ito/sources/sleep-timer/check_model.py
TLA+ の正規の道具（TLC）ではない。書き写しの誤りは、この結果では分からない。
"""
import csv
import re
from collections import deque
from pathlib import Path

HERE = Path(__file__).parent


def read_cfg(name):
    text = (HERE / name).read_text()
    max_timers = int(re.search(r"MaxTimers = (\d+)", text).group(1))
    require_current = re.search(r"RequireCurrent = (\w+)", text).group(1) == "TRUE"
    return max_timers, require_current


# 状態: (playing, issued, active, pending, stoppedBy, ownerAtStop)
INIT = (True, 0, 0, frozenset(), 0, 0)


def steps(state, max_timers, require_current):
    playing, issued, active, pending, stopped_by, owner = state
    if not playing:
        return
    if issued < max_timers:
        new = issued + 1
        yield ("セット", new), (True, new, new, pending | {new}, stopped_by, owner)
    if active:
        yield ("取り消し", active), (True, issued, 0, pending, stopped_by, owner)
    for k in sorted(pending):
        rest = pending - {k}
        if active and (not require_current or k == active):
            yield ("通知", k), (False, issued, 0, rest, k, active)
        else:
            yield ("通知", k), (True, issued, active, rest, stopped_by, owner)


def explore(max_timers, require_current):
    seen = {INIT: ()}
    queue = deque([INIT])
    transitions = []
    while queue:
        state = queue.popleft()
        for action, after in steps(state, max_timers, require_current):
            transitions.append((state, action, after))
            if after not in seen:
                seen[after] = seen[state] + (action,)
                queue.append(after)
    return seen, transitions


def invariants_hold(state):
    playing, issued, active, pending, stopped_by, owner = state
    type_ok = (
        0 <= active <= issued
        and all(1 <= k <= issued for k in pending)
        and 0 <= stopped_by <= issued
        and 0 <= owner <= issued
    )
    only_current = playing or (stopped_by != 0 and stopped_by == owner)
    active_pending = active == 0 or (playing and active in pending)
    return type_ok, only_current, active_pending


def show(actions):
    return " → ".join(f"{name} {k}" for name, k in actions)


def run(actions, max_timers, require_current):
    state = INIT
    out = []
    for action in actions:
        options = dict(steps(state, max_timers, require_current))
        if action not in options:
            out.append(f"{action[0]} {action[1]}: 起きない（すでに停止）")
            break
        state = options[action]
        out.append(f"{action[0]} {action[1]}: {'再生中' if state[0] else '停止'}")
    return " / ".join(out)


def check_rules(transitions):
    for rule in csv.DictReader((HERE / "rules.csv").open()):
        matched = wrong = 0
        for before, (name, k), after in transitions:
            if name != "通知":
                continue
            active = before[2]
            if active == 0:
                relation = "not_applicable"
            else:
                relation = "equal" if k == active else "different"
            if relation != rule["id_relation"]:
                continue
            matched += 1
            playback = "playing" if after[0] else "stopped"
            reservation = "none" if after[2] == 0 else "keep"
            if (playback, reservation) != (rule["playback_after"], rule["reservation_after"]):
                wrong += 1
        print(f"  {rule['rule_id']}: 当てはまる通知 {matched} 件、判定表と違う {wrong} 件")


SET1, SET2 = ("セット", 1), ("セット", 2)
CANCEL1 = ("取り消し", 1)
RING1, RING2 = ("通知", 1), ("通知", 2)
EXAMPLES = [
    ("延長", [SET1, SET2, RING1, RING2]),
    ("取り消して入れ直し", [SET1, CANCEL1, SET2, RING1, RING2]),
    ("セットしたまま", [SET1, RING1]),
    ("取り消したまま", [SET1, CANCEL1, RING1]),
]

for label, cfg in [("今の動き", "stale.cfg"), ("直した案", "current.cfg")]:
    max_timers, require_current = read_cfg(cfg)
    seen, transitions = explore(max_timers, require_current)
    print(f"{label}（{cfg}）")
    print(f"  セットは {max_timers} 回まで。状態 {len(seen)} 個、移り変わり {len(transitions)} 件を全部見た")
    names = ("TypeOK", "OnlyCurrentStops", "ActiveIsPending")
    for i, name in enumerate(names):
        bad = [path for state, path in seen.items() if not invariants_hold(state)[i]]
        if bad:
            shortest = min(bad, key=len)
            print(f"  {name}: 破れる状態 {len(bad)} 個。最短の例: {show(shortest)}")
        else:
            print(f"  {name}: 破れない")
    check_rules(transitions)
    for title, actions in EXAMPLES:
        print(f"  例「{title}」 {run(actions, max_timers, require_current)}")
    print()
