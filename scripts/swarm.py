#!/usr/bin/env python3
"""SwarmFish Free: an original, dependency-free simulated-customer swarm.

This is original code written for this workspace. It is not MiroFish, does not
copy MiroFish/AGPL code, calls no network/API, and needs no keys. You (the
reasoning layer) supply the product assumptions; this script makes those
assumptions explicit, runs many persona agents through exposure -> interest ->
trial -> pay rounds with social influence, and reports where they drop off.

Simulated agents are NOT customers. Results are an upper-bound sanity check
for finding objections and designing a real-world test, never a forecast,
testimonial, or revenue claim.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import statistics
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

# name, share, pain(0-10), budget$/mo, trust_need, setup_tol_min,
# free_preference(0-1), social(0-1), trigger_prob/round, main objection
ARCHETYPES = [
    ("Indie MCP builder",        0.20, 6.5, 15,  5.5, 30, 0.85, 0.55, 0.10, "Free core already does the job"),
    ("Agent startup founder",    0.14, 7.5, 60,  7.0, 45, 0.55, 0.65, 0.14, "Need proof it catches real attacks"),
    ("Security engineer",        0.10, 8.0, 80,  9.0, 60, 0.35, 0.35, 0.08, "Show false-positive rate on real peers"),
    ("Agent directory operator", 0.08, 7.0, 120, 8.0, 90, 0.30, 0.50, 0.12, "Need a pilot + badge/API that fits listings"),
    ("Hackathon peer",           0.14, 4.0, 0,   4.0, 20, 0.95, 0.80, 0.05, "Cool demo, no budget / no live users yet"),
    ("Enterprise platform lead", 0.07, 8.5, 500, 9.5, 120, 0.15, 0.25, 0.05, "Needs SSO, audit logs, vendor review"),
    ("Hobbyist tinkerer",        0.11, 3.5, 5,   3.5, 15, 0.95, 0.70, 0.04, "Just playing, will not pay"),
    ("Agency builder",           0.07, 7.0, 50,  7.5, 40, 0.50, 0.45, 0.11, "Must save client time this week"),
    ("OSS maintainer",           0.05, 6.0, 10,  6.5, 35, 0.90, 0.60, 0.07, "Prefer open + self-hosted, wary of lock-in"),
    ("Compliance manager",       0.04, 8.0, 300, 9.5, 90, 0.20, 0.20, 0.06, "Needs evidence trail an auditor accepts"),
]

REQUIRED = {
    "name": str, "pitch": str, "price_monthly": (int, float),
    "pain_solved": (int, float), "proof": (int, float), "ease": (int, float),
    "differentiation": (int, float), "free_value": (int, float),
    "paid_value": (int, float), "setup_minutes": (int, float),
    "distribution": (int, float), "category_timing": (int, float),
}
SCORES_0_10 = ["pain_solved", "proof", "ease", "differentiation",
               "free_value", "paid_value", "distribution", "category_timing"]


def load_config(path: Path) -> dict:
    cfg = json.loads(path.read_text(encoding="utf-8"))
    for key, types in REQUIRED.items():
        if key not in cfg or not isinstance(cfg[key], types):
            raise SystemExit(f"config error: '{key}' missing or wrong type")
    for key in SCORES_0_10:
        if not 0 <= cfg[key] <= 10:
            raise SystemExit(f"config error: '{key}' must be 0-10, got {cfg[key]}")
    if cfg["price_monthly"] < 0 or cfg["setup_minutes"] < 0:
        raise SystemExit("config error: price/setup_minutes cannot be negative")
    cfg.setdefault("assumptions", [])
    cfg.setdefault("real_evidence", [])
    return cfg


@dataclass
class Agent:
    segment: str
    pain: float
    budget: float
    trust_need: float
    setup_tol: float
    free_pref: float
    social: float
    trigger_p: float
    objection: str
    state: str = "unaware"          # unaware|aware|interested|trial|paying|passed
    reason: str = ""
    triggered: bool = False
    history: list = field(default_factory=list)


def make_agents(n: int, rng: random.Random) -> list[Agent]:
    agents = []
    for _ in range(n):
        r, acc, chosen = rng.random(), 0.0, ARCHETYPES[-1]
        for a in ARCHETYPES:
            acc += a[1]
            if r <= acc:
                chosen = a
                break
        name, _, pain, budget, trust, setup, free_p, social, trig, obj = chosen
        jitter = lambda v, s: max(0.0, rng.gauss(v, s))
        agents.append(Agent(
            segment=name, pain=min(10, jitter(pain, 1.2)),
            budget=jitter(budget, budget * 0.35 + 2),
            trust_need=min(10, jitter(trust, 0.8)),
            setup_tol=jitter(setup, setup * 0.3 + 3),
            free_pref=min(1, max(0, rng.gauss(free_p, 0.12))),
            social=min(1, max(0, rng.gauss(social, 0.15))),
            trigger_p=trig, objection=obj))
    return agents


def sigmoid(x: float) -> float:
    return 1 / (1 + math.exp(-x))


def run_swarm(cfg: dict, n: int, seed: int, rounds: int = 4) -> dict:
    rng = random.Random(seed)
    agents = make_agents(n, rng)
    price = float(cfg["price_monthly"])
    round_log = []

    for rnd in range(1, rounds + 1):
        paying_frac = sum(a.state == "paying" for a in agents) / n
        trial_frac = sum(a.state in ("trial", "paying") for a in agents) / n
        for a in agents:
            if rng.random() < a.trigger_p:
                a.triggered = True
            if a.state == "unaware":
                # Exposure: distribution quality + word of mouth from triallists.
                p = sigmoid(-2.6 + 0.38 * cfg["distribution"]
                            + 2.2 * trial_frac * a.social + 0.15 * rnd)
                if rng.random() < p:
                    a.state = "aware"
            elif a.state == "aware":
                fit = (0.32 * min(a.pain, cfg["pain_solved"])
                       + 0.18 * cfg["differentiation"]
                       + 0.14 * cfg["category_timing"]
                       + 0.16 * cfg["proof"] - 0.22 * a.trust_need
                       + 1.6 * trial_frac * a.social - 1.55)
                if rng.random() < sigmoid(fit):
                    a.state = "interested"
                elif rnd == rounds:
                    a.state, a.reason = "passed", "Did not see the pain / not now"
            elif a.state == "interested":
                setup_ok = cfg["setup_minutes"] <= a.setup_tol
                p = sigmoid(-0.7 + 0.30 * cfg["ease"] + 0.22 * cfg["free_value"]
                            + (0.9 if setup_ok else -1.4)
                            + 1.2 * paying_frac * a.social)
                if rng.random() < p:
                    a.state = "trial"
                elif rnd == rounds:
                    a.state = "passed"
                    a.reason = ("Setup looks like too much work" if not setup_ok
                                else "Interested, never got round to trying")
            elif a.state == "trial":
                if price == 0:
                    a.state, a.reason = "paying", "Free tier (no payment modelled)"
                    continue
                afford = a.budget >= price
                value_gap = cfg["paid_value"] - cfg["free_value"] * (0.55 + 0.45 * a.free_pref)
                score = (-2.35 + 0.34 * value_gap + 0.20 * cfg["proof"]
                         - 0.16 * a.trust_need + 0.16 * a.pain
                         + (1.55 if a.triggered else 0.0)
                         + (0.7 if afford else -2.6)
                         - 0.035 * price + 1.5 * paying_frac * a.social)
                if rng.random() < sigmoid(score):
                    a.state, a.reason = "paying", "Paid value + trigger beat free core"
                elif rnd == rounds:
                    a.state = "passed"
                    a.reason = (a.objection if afford else "No budget for this")
            a.history.append(a.state)
        counts = Counter(a.state for a in agents)
        round_log.append({"round": rnd, **{s: counts.get(s, 0) for s in
                          ["unaware", "aware", "interested", "trial", "paying", "passed"]}})

    funnel = Counter(a.state for a in agents)
    # Anyone still mid-funnel at the end counts as not converted, with a reason.
    for a in agents:
        if a.state in ("aware", "interested", "trial"):
            a.reason = a.reason or {"aware": "Saw it, shrugged",
                                    "interested": "Interested, never tried",
                                    "trial": a.objection}[a.state]
    by_segment = {}
    for seg in sorted({a.segment for a in agents}):
        group = [a for a in agents if a.segment == seg]
        by_segment[seg] = {
            "agents": len(group),
            "trial_or_paying": sum(a.state in ("trial", "paying") for a in group),
            "paying": sum(a.state == "paying" for a in group),
        }
    objections = Counter(a.reason for a in agents if a.state != "paying" and a.reason)
    paying = funnel.get("paying", 0)
    return {
        "product": cfg["name"], "price_monthly": price, "agents": n, "seed": seed,
        "rounds": round_log,
        "final": {s: funnel.get(s, 0) for s in
                  ["unaware", "aware", "interested", "trial", "paying", "passed"]},
        "paying_pct": round(100 * paying / n, 2),
        "trial_or_paying_pct": round(100 * (funnel.get("trial", 0) + paying) / n, 2),
        "by_segment": by_segment,
        "top_objections": objections.most_common(8),
        "simulated_mrr_per_1000_reached": round(1000 * paying / n * price, 2),
        "note": "SIMULATED agents, not customers. Upper-bound sanity check only; "
                "not a forecast, testimonial, or revenue claim.",
    }


def render_md(cfg: dict, main: dict, sweep: list[dict]) -> str:
    f, n = main["final"], main["agents"]
    lines = [
        f"# Swarm simulation — {cfg['name']} (SIMULATED, not real customers)",
        "", f"Pitch: {cfg['pitch']}",
        f"Agents: {n} persona agents, seed {main['seed']}, price ${main['price_monthly']:g}/mo.",
        "", "## Funnel (final state)", "",
        "| Stage | Agents | % |", "|---|---:|---:|",
    ]
    for stage in ["unaware", "aware", "interested", "trial", "paying", "passed"]:
        lines.append(f"| {stage} | {f[stage]} | {100*f[stage]/n:.1f}% |")
    lines += ["", f"**Paying: {main['paying_pct']}%** · trial-or-paying: "
              f"{main['trial_or_paying_pct']}% · simulated MRR per 1,000 reached: "
              f"${main['simulated_mrr_per_1000_reached']:,.2f} (illustrative only).",
              "", "## By segment", "", "| Segment | Agents | Tried | Paying | Paying % |",
              "|---|---:|---:|---:|---:|"]
    for seg, s in sorted(main["by_segment"].items(),
                         key=lambda kv: -kv[1]["paying"] / max(1, kv[1]["agents"])):
        lines.append(f"| {seg} | {s['agents']} | {s['trial_or_paying']} | {s['paying']} "
                     f"| {100*s['paying']/max(1,s['agents']):.1f}% |")
    lines += ["", "## Top objections (simulated)", ""]
    lines += [f"- {reason} — {count}" for reason, count in main["top_objections"]]
    if sweep:
        lines += ["", "## Price sensitivity (same seed/personas)", "",
                  "| Price/mo | Paying % | Simulated MRR / 1,000 reached |", "|---:|---:|---:|"]
        for s in sweep:
            lines.append(f"| ${s['price_monthly']:g} | {s['paying_pct']}% "
                         f"| ${s['simulated_mrr_per_1000_reached']:,.2f} |")
    if cfg.get("assumptions"):
        lines += ["", "## Assumptions fed in (challenge these)", ""]
        lines += [f"- {a}" for a in cfg["assumptions"]]
    if cfg.get("real_evidence"):
        lines += ["", "## Real evidence (separate from simulation)", ""]
        lines += [f"- {e}" for e in cfg["real_evidence"]]
    lines += ["", "> Simulated agents are not customers. Use this to find objections "
              "and design a real test (outreach, concierge pilot, fake-door) — "
              "never as a forecast or testimonial."]
    return "\n".join(lines) + "\n"


def write_csv_reports(out: Path, main: dict) -> None:
    # Repeat the simulation warning in every row, including when a table is copied.
    note = main["note"] + " At zero price, paying is a free-tier state, not payment."
    with (out / "swarm-funnel.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["stage", "simulated_agents", "note"])
        for stage, count in main["final"].items():
            writer.writerow([stage, count, note])
    with (out / "swarm-segments.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["segment", "simulated_agents", "simulated_trial_or_paying",
                         "simulated_paying_state", "note"])
        for segment, counts in main["by_segment"].items():
            writer.writerow([segment, counts["agents"], counts["trial_or_paying"],
                             counts["paying"], note])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", required=True)
    ap.add_argument("--agents", type=int, default=500)
    ap.add_argument("--seed", type=int, default=20261226)
    ap.add_argument("--rounds", type=int, default=4)
    ap.add_argument("--prices", default="", help="comma list for sensitivity sweep")
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--csv", action="store_true", help="also write simulated funnel and segment CSVs")
    args = ap.parse_args(argv)
    if args.agents < 10 or args.rounds < 1:
        raise SystemExit("--agents must be >=10 and --rounds >=1")
    cfg = load_config(Path(args.config))
    main_result = run_swarm(cfg, args.agents, args.seed, args.rounds)
    sweep = []
    for raw in [p for p in args.prices.split(",") if p.strip()]:
        variant = dict(cfg, price_monthly=float(raw))
        sweep.append(run_swarm(variant, args.agents, args.seed, args.rounds))
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "swarm-results.json").write_text(json.dumps(
        {"main": main_result, "price_sweep": sweep}, indent=2), encoding="utf-8")
    (out / "swarm-results.md").write_text(render_md(cfg, main_result, sweep), encoding="utf-8")
    if args.csv:
        write_csv_reports(out, main_result)
    print(f"{cfg['name']}: paying {main_result['paying_pct']}% of {args.agents} "
          f"simulated agents at ${main_result['price_monthly']:g}/mo -> {out}/swarm-results.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
