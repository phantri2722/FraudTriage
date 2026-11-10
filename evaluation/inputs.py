"""Build evaluation samples from the captured generation call, never annotations."""

import hashlib
import json

JUDGE_INPUT_VERSION = "captured-task-and-response-v1"
RESPONSE_FIELDS = ("summary", "observations", "checklist", "limitations")


def generation_sample(row):
    brief = row["brief"]
    try:
        prompt = brief["prompt"]
        system = brief["system_instruction"]
        response = brief["raw_response"]
        payload = json.loads(prompt)
        answer = json.loads(response)
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("Missing captured generation call; regenerate this brief") from exc
    if not all(isinstance(value, str) and value.strip() for value in (prompt, system, response)):
        raise ValueError("Empty captured generation call")
    if not isinstance(payload, dict) or not isinstance(answer, dict):
        raise ValueError("Invalid captured generation JSON")
    if (payload.get("EVIDENCE") != row["evidence"]
            or payload.get("EVIDENCE") != brief.get("evidence_snapshot")
            or payload.get("DOCUMENTS") != brief["citations"]
            or payload.get("RETRIEVAL_PLAN") != brief["retrieval_plan"]):
        raise ValueError("Captured generation input differs from evaluation data")
    if answer != {key: brief[key] for key in RESPONSE_FIELDS}:
        raise ValueError("Captured generation response differs from evaluated brief")
    # Map the task actually seen by generation into Ragas' question/context fields.
    # Keep every selected topic's real query. Retrieved text and reranker notes
    # belong to context, not the question whose relevance that context is judged on.
    queries = [{key: item[key] for key in ("topic", "query", "evidence_paths") if key in item}
               for item in payload["RETRIEVAL_PLAN"].get("queries", [])]
    user_input = json.dumps({"SYSTEM": system, "EVIDENCE": payload["EVIDENCE"],
                             "TOPIC_QUERIES": queries}, ensure_ascii=False)
    contexts = [doc["content"] for doc in payload["DOCUMENTS"]]
    sample = {"user_input": user_input, "response": response, "retrieved_contexts": contexts,
              "evidence_context": json.dumps(payload["EVIDENCE"], ensure_ascii=False),
              "generation_call_sha256": hashlib.sha256(json.dumps(
                  [system, prompt, response], ensure_ascii=False).encode()).hexdigest()}
    sample["sha256"] = hashlib.sha256(json.dumps(
        sample, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return sample


def validate_cached_scores(row, sample):
    if row.get("ragas") or row.get("ragas_partial"):
        if (row.get("judge_input_sha256") != sample["sha256"]
                or row.get("judge_user_input") != sample["user_input"]):
            raise ValueError("Cached scores do not match the captured generation call")
