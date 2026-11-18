"""Project retrieval audit data into the context needed to write a brief."""

GENERATION_PLAN_VERSION = "topic-queries-only-v1"


def generation_plan(plan):
    result = {key: plan[key] for key in (
        "version", "feature_version", "eligible_topics", "fallback_reason") if key in plan}
    result["queries"] = [
        {key: item[key] for key in ("topic", "query", "evidence_paths") if key in item}
        for item in plan.get("queries", [])
    ]
    return result
