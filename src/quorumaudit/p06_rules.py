"""C42-2027-06 Quorum Law Audit — deterministic evaluator.

Ported for compatibility with public 2027 demo rules (cainstudio.online/2027.html).
"""
from __future__ import annotations
from typing import Any

def _c(i, ok, detail): return {"id":i,"ok":bool(ok),"detail":detail}

def evaluate_quorum_law(sample: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(sample, dict):
        return {"product":"C42-2027-06","name":"Quorum Law Audit","verdict":"ERROR","checks":[],"extra":{"error":"sample must be object"}}
    layers = sample.get("layers") or []
    if not isinstance(layers, list) or len(layers) > 200:
        return {"product":"C42-2027-06","name":"Quorum Law Audit","verdict":"ERROR","checks":[],"extra":{"error":"layers must be list (max 200)"}}
    checks=[]; margins=[]
    def add(i,ok,d): checks.append(_c(i,ok,d))
    for l in layers:
        n = int(l.get("n") or 0); m = int(l.get("m") or 0)
        corr = float(l.get("correlation") or 0); sample_size = int(l.get("sample_size") or 0)
        name = str(l.get("name") or "layer")
        margins.append({"layer":name,"n":n,"m":m,"margin":n-2*m})
        add(f"Q_{name.upper()}_N_GT_2M", n > 2*m, f"{name}: n={n}, m={m}, n-2m={n-2*m} (>0)")
        add(f"I_{name.upper()}_INDEPENDENCE", corr < 0.10, f"{name}: correlated fraction={corr:.3f} (<0.10)")
        add(f"S_{name.upper()}_SAMPLE", sample_size >= 24, f"{name}: sample={sample_size} (>=24)")
    audit = [l for l in layers if str(l.get("role") or "").lower()=="audit"]
    pf = float(sample.get("portfolio_coverage") or 0)
    win = float(sample.get("single_winner_coverage") or 0)
    add("C1_TWO_LAYERS", len(layers) >= 2, f"layers={len(layers)}")
    add("C2_AUDIT_HAS_QUORUM", len(audit)>0 and all(int(a.get('n') or 0) > 2*int(a.get('m') or 0) for a in audit), f"audit layers={len(audit)}")
    add("C3_KEEP_THE_SET", int(sample.get("portfolio_size") or 0) >= 2, f"portfolio_size={sample.get('portfolio_size')}")
    add("C4_PORTFOLIO_COVERAGE", pf >= 0.85 and pf > win, f"portfolio={pf:.3f} vs winner={win:.3f}")
    add("C5_MARGIN_POSITIVE", len(margins)>0 and all(x['margin']>0 for x in margins), f"min margin={min((x['margin'] for x in margins), default=0)}")
    failed=[x['id'] for x in checks if not x['ok']]
    return {"product":"C42-2027-06","name":"Quorum Law Audit","verdict":"SOUND" if not failed else "UNSOUND","checks":checks,
            "extra":{"layers":margins,"audit_layers":len(audit),"portfolio_coverage":pf,"single_winner_coverage":win,"failed":failed}}
