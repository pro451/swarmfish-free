import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from swarm import load_config, run_swarm, ARCHETYPES

CFG = Path(__file__).resolve().parents[1] / "examples" / "aegis.json"

def test_shares_sum_to_one():
    assert abs(sum(a[1] for a in ARCHETYPES) - 1.0) < 1e-9

def test_deterministic_and_funnel_sums():
    cfg = load_config(CFG)
    a, b = run_swarm(cfg, 300, 42), run_swarm(cfg, 300, 42)
    assert a == b
    assert sum(a["final"].values()) == 300
    assert 0 <= a["paying_pct"] <= 100

def test_report_summary_and_table_captions():
    from swarm import render_md

    cfg = dict(load_config(CFG), price_monthly=12, assumptions=[], real_evidence=[])
    paid = run_swarm(cfg, 100, 42)
    free = run_swarm(dict(cfg, price_monthly=0), 100, 42)
    report = render_md(cfg, paid, [free, paid])
    summary = report.split("Pitch:", 1)[0]
    assert f"{paid['final']['paying']} of 100 simulated agents ({paid['paying_pct']}%)" in summary
    assert "$12 per month" in summary
    assert paid["top_objections"][0][0] in summary
    assert "cannot predict sales" in summary
    assert "At $0, Paying means joining the free plan" in summary

    paragraphs = report.split("\n\n")
    tables = [i for i, block in enumerate(paragraphs) if block.startswith("|")]
    assert len(tables) == 3
    captions = [paragraphs[i - 1] for i in tables]
    assert "all simulated agents" in captions[0]
    assert "Tried includes Paying" in captions[1]
    assert "in that segment" in captions[1]
    assert "monthly recurring revenue" in captions[2]

def test_free_report_without_sweep_or_objections():
    from swarm import render_md

    cfg = dict(load_config(CFG), price_monthly=0, assumptions=[], real_evidence=[])
    result = run_swarm(cfg, 100, 42)
    report = render_md(cfg, dict(result, top_objections=[]), [])
    summary = report.split("Pitch:", 1)[0]
    assert f"{result['final']['paying']} of 100 simulated agents" in summary
    assert "chose the free plan" in summary
    assert "No payment is modeled" in summary
    assert "per month" not in summary
    assert "Table 3" not in report
    assert "Price sensitivity" not in report

def test_free_converts_at_least_as_much_as_paid():
    cfg = load_config(CFG)
    free = run_swarm(dict(cfg, price_monthly=0), 300, 7)
    paid = run_swarm(dict(cfg, price_monthly=19), 300, 7)
    assert free["paying_pct"] >= paid["paying_pct"]

def test_stronger_proof_helps():
    cfg = load_config(CFG)
    weak = run_swarm(dict(cfg, proof=1), 500, 7)
    strong = run_swarm(dict(cfg, proof=10), 500, 7)
    assert strong["trial_or_paying_pct"] >= weak["trial_or_paying_pct"]

if __name__ == "__main__":
    for name, fn in sorted(dict(globals()).items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
    print("all tests passed")
