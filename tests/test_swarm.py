import json
import sys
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

def test_config_validation_names_field_and_expected_range():
    cfg = load_config(CFG)
    cfg["proof"] = 11
    path = CFG.with_name("invalid-proof.json")
    path.write_text(json.dumps(cfg), encoding="utf-8")
    try:
        load_config(path)
    except SystemExit as error:
        message = str(error)
        assert "'proof'" in message
        assert "between 0 and 10" in message
        assert "got 11" in message
    else:
        raise AssertionError("proof=11 should fail validation")
    finally:
        path.unlink(missing_ok=True)

def test_config_validation_names_wrong_type():
    cfg = load_config(CFG)
    cfg["name"] = 42
    path = CFG.with_name("invalid-name.json")
    path.write_text(json.dumps(cfg), encoding="utf-8")
    try:
        load_config(path)
    except SystemExit as error:
        message = str(error)
        assert "'name'" in message
        assert "expected text" in message
        assert "got int" in message
    else:
        raise AssertionError("numeric name should fail validation")
    finally:
        path.unlink(missing_ok=True)

if __name__ == "__main__":
    for name, fn in sorted(dict(globals()).items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
    print("all tests passed")
