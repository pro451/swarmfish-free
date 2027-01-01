# SwarmFish Free

By **Hanshik Raj Nagula**, Founder of **Veltrix Solutions** — https://pro451.github.io/ · GitHub [@pro451](https://github.com/pro451)

Free, original swarm-simulated customers. No API keys, no network, Python stdlib only.

**Website / live demo: https://pro451.github.io/swarmfish-free/**

Persona agents move unaware → aware → interested → trial → paying/passed over rounds, with word-of-mouth and random "trigger" events. Use it to stress-test an idea's pricing and objections **before** a real test.

> Simulated agents are NOT customers. Results are an upper-bound objection-finder — never a forecast, testimonial, traction claim, or investor material.

## Quick start

```sh
git clone https://github.com/pro451/swarmfish-free
cd swarmfish-free
python3 scripts/swarm.py --config examples/aegis.json --agents 500 --seed 20261226 --prices 5,9,12,19 --out-dir out
cat out/swarm-results.md
```

Python 3.10+. No dependencies to install.

## npm

Package `swarmfish-free@0.1.0` is prepared (`package.json` + `bin/swarmfish.js`, needs Python 3.10+ on PATH). Publish is pending a reconnected npm token — until it lands on the registry, use the git clone above. Once live:

```sh
npx -y swarmfish-free --config examples/aegis.json --agents 500 --out-dir out
```

## Make your own config

Copy `examples/aegis.json` and edit:

- Scores 0–10: `pain_solved`, `proof`, `ease`, `differentiation`, `free_value`, `paid_value`, `distribution`, `category_timing`
- `price_monthly`, `setup_minutes`, `name`, `pitch`
- `assumptions` — what you fed in; challenge these
- `real_evidence` — dated facts, kept separate from simulation in every report

Ground scores in real evidence first. Re-run only when real evidence changes a score.

## How it works

10 persona archetypes (indie MCP builder, agent founder, security engineer, directory operator, hackathon peer, enterprise lead, hobbyist, agency, OSS maintainer, compliance manager) with pain, budget, trust need, setup tolerance, free preference, social influence, and a per-round trigger chance.

Output: funnel, per-segment conversion, top objections, price sensitivity (same seed/personas).

Add `--csv` to also write `swarm-funnel.csv` and `swarm-segments.csv` in `--out-dir`.
The tables contain final simulated counts from the main run (not the price sweep), with a
simulation warning on every row. The `paying` state at zero price represents free-tier
conversion, not payment. CSVs exclude config text, real evidence and revenue estimates.
Without the flag, only the usual JSON and Markdown reports are written.

## Honesty rules

- Never quote paying % / simulated MRR as a forecast or revenue claim.
- Keep `real_evidence` separate and dated; no invented users/revenue/reviews.
- Turn the top 2–3 objections into a real $0 test (outreach question, concierge pilot, fake-door) with pre-set thresholds and a date.
- If two simulations agree, that is still simulation agreeing with simulation.

## Tests

```sh
python3 tests/test_swarm.py
# or: python3 -m pytest tests/ -q
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/GOOD_FIRST_ISSUES.md](docs/GOOD_FIRST_ISSUES.md). Good first contributions: new persona packs, example configs, objection wording, report charts (stdlib only).

## License

MIT — see [LICENSE](LICENSE). This is original code, not a copy of MiroFish or any AGPL project.
