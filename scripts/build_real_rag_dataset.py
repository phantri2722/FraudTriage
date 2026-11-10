"""Freeze stratified RAG cases from actual held-out ML rows and causal snapshots."""

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

from app.scoring.service import route  # noqa: E402

from scripts.analyze_real_rag_topics import topic_masks  # noqa: E402

VERSION = "real-test-rows-v2"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--per-stratum", type=int, default=1)
    parser.add_argument("--output", type=Path, default=ROOT / "reports/rag_dataset_preview.json")
    args = parser.parse_args()
    if args.per_stratum < 1:
        parser.error("--per-stratum must be positive")
    data = pd.read_pickle(ROOT / ".cache/rag-evaluation/real_rag_test.pkl")
    identity = json.loads((ROOT / ".cache/rag-evaluation/real_rag_test_cache.json").read_text())
    frame, rows, scores = data["features"], data["rows"], data["scores"]
    masks = topic_masks(frame)
    counts = sum(mask.astype(int) for mask in masks.values())
    strata = defaultdict(list)
    # Hash ordering avoids taking the first few transactions of each temporal stratum.
    for i, (tx, account, label) in enumerate(rows[[
        "trans_num", "account_token", "is_fraud"]].itertuples(index=False, name=None)):
        key = (int(label), int(counts.iat[i]),
               route(float(scores[i]), data["thresholds"]))
        rank = hashlib.sha256(("rag-sample-v1:" + tx).encode()).hexdigest()
        bucket = strata[key]
        bucket.append((rank, i))
        bucket.sort()
        del bucket[args.per_stratum:]
    selected = sorted(i for bucket in strata.values() for _, i in bucket)
    cases = []
    for i in selected:
        row, features = rows.iloc[i], frame.iloc[i].to_dict()
        case_id = "mltest-" + hashlib.sha256(str(row.trans_num).encode()).hexdigest()[:16]
        evidence = {
            "processing": "scored", "feature_version": data["feature_version"],
            "model_version": data["model_version"], "routing_version": data["routing_version"],
            "score": float(scores[i]), "risk": route(float(scores[i]), data["thresholds"]),
            "transaction": {"amt": float(row.amt), "category": str(row.category),
                            "trans_date_trans_time": row.trans_date_trans_time.isoformat()},
            "features": features,
            "limitations": ["Feature lịch sử được replay causal từ đầu tập test; "
                            "chưa có chứng từ gốc hoặc xác minh khách hàng."],
        }
        cases.append({"case_id": case_id,
                      "source_row_index": i, "offline_is_fraud": int(row.is_fraud),
                      "account_group_hash": hashlib.sha256(row.account_token.encode()).hexdigest(),
                      "evidence": evidence})
    result = {"version": f"{VERSION}-sample{args.per_stratum}-nosplit", "identity": identity,
              "model_version": data["model_version"], "feature_version": data["feature_version"],
              "per_stratum": args.per_stratum,
              "sampling": f"{args.per_stratum} per available true-label x eligible-topic-count "
              "x model-risk stratum; hash ordered. Deliberately enriched, not prevalence weighted.",
              "limitations": ["Rows are from the real ML test file, which itself is synthetic Sparkov data.",
                              "Retrieval labels are reviewed separately; no reference answers generated.",
                              "Fraud label is offline only; never evidence or LLM input.",
                              "Single evaluation set without development/holdout split. "
                              "The source test topic distribution informed the topic policy."],
              "summary": {"cases": len(cases),
                          "labels": dict(Counter(c["offline_is_fraud"] for c in cases)),
                          "topic_counts": dict(Counter(int(counts.iat[i]) for i in selected))},
              "cases": cases}
    output = args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
