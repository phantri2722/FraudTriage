"""Run current RAG code with evaluation-only Gemini transport and per-model RPM."""
import hashlib
import json
import math
import os
import re
import sys
import threading
import time
from collections import Counter
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]
from app.copilot import gemini_provider  # noqa: E402
from app.copilot.openai_provider import ProviderError  # noqa: E402
from app.copilot.reranker import POLICY_QUERY  # noqa: E402
from app.copilot.topics import topic_plan  # noqa: E402
from app.core.config import settings  # noqa: E402

from scripts import evaluate_rag  # noqa: E402


class EvaluationTransport:
    def __init__(self, key, interval=4.1):
        self.key = key
        self.interval = interval
        self.state_lock = threading.Lock()
        self.model_locks = {}
        self.next_request = {}
        self.counts = Counter()
        self.embedding_lock = threading.Lock()
        self.cache_path = ROOT / ".cache/ragas-resume/lite_embeddings.json"
        self.cache = (json.loads(self.cache_path.read_text(encoding="utf-8"))
                      if self.cache_path.exists() else {})

    def post(self, model, method, body):
        if not re.fullmatch(r"[a-zA-Z0-9._-]+", model):
            raise ProviderError("Invalid Gemini model name")
        with self.state_lock:
            lock = self.model_locks.setdefault(model, threading.Lock())
        for attempt in range(3):
            # Reserve starts independently per model, counting retries as requests.
            with lock:
                time.sleep(max(0, self.next_request.get(model, 0) - time.monotonic()))
                self.next_request[model] = time.monotonic() + self.interval
                self.counts[model] += 1
                number = self.counts[model]
            print(f"request {model} #{number} {method}", flush=True)
            try:
                response = httpx.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:{method}",
                    headers={"x-goog-api-key": self.key}, json=body, timeout=90)
            except httpx.RequestError as exc:
                if attempt == 2:
                    raise ProviderError(f"Gemini {type(exc).__name__}") from None
                continue
            print(f"{model} HTTP={response.status_code}", flush=True)
            if response.status_code in {429, 500, 502, 503, 504} and attempt < 2:
                with lock:
                    self.next_request[model] = max(
                        self.next_request[model], time.monotonic() + 60)
                continue
            if response.status_code != 200:
                raise ProviderError(f"Gemini {model} HTTP {response.status_code}")
            try:
                return response.json()
            except ValueError:
                raise ProviderError("Invalid Gemini JSON response") from None

    def embed(self, texts):
        if not texts:
            return []
        config = settings()
        def cache_key(text):
            return hashlib.sha256(json.dumps(
                [config.embedding_model, config.embedding_dimensions, text],
                ensure_ascii=False).encode()).hexdigest()
        with self.embedding_lock:
            missing = list(dict.fromkeys(t for t in texts if cache_key(t) not in self.cache))
            for offset in range(0, len(missing), 32):
                batch = missing[offset:offset + 32]
                result = self.post(config.embedding_model, "batchEmbedContents", {
                    "requests": [{"model": "models/" + config.embedding_model,
                                  "content": {"parts": [{"text": text}]},
                                  "outputDimensionality": config.embedding_dimensions}
                                 for text in batch]})
                try:
                    vectors = [item["values"] for item in result["embeddings"]]
                    if len(vectors) != len(batch) or not all(
                        len(v) == config.embedding_dimensions and any(v)
                        and all(type(x) in (int, float) and math.isfinite(x) for x in v)
                        for v in vectors
                    ):
                        raise ValueError()
                except (KeyError, TypeError, ValueError):
                    raise ProviderError("Invalid Gemini batch embedding response") from None
                self.cache.update((cache_key(t), v) for t, v in zip(batch, vectors, strict=True))
                self.cache_path.parent.mkdir(parents=True, exist_ok=True)
                temporary = self.cache_path.with_suffix(".json.next")
                temporary.write_text(json.dumps(self.cache), encoding="utf-8")
                temporary.replace(self.cache_path)
            return [self.cache[cache_key(t)] for t in texts]


def main():
    os.chdir(ROOT)
    output = ROOT / "reports/rag_gemini31lite_judge35lite.json"
    os.environ.update(LLM_MODEL="gemini-3.1-flash-lite",
                      EMBEDDING_MODEL="gemini-embedding-2",
                      RAGAS_JUDGE_MODEL="gemini-3.5-flash-lite")
    settings.cache_clear()
    transport = EvaluationTransport(settings().gemini_api_key.get_secret_value())
    gemini_provider._post = transport.post
    gemini_provider.embed = transport.embed
    # Prime identical retrieval query embeddings without changing retrieval logic.
    dataset = json.loads((ROOT / "evaluation/datasets/real_test_31.json").read_text(encoding="utf-8"))
    queries = [q["query"] for row in dataset["cases"] for q in topic_plan(row["evidence"])["queries"]]
    transport.embed(list(dict.fromkeys([*queries, POLICY_QUERY])))
    files = ["backend/app/copilot/service.py", "backend/app/copilot/grounding.py",
             "backend/app/copilot/prompt_context.py", "backend/app/copilot/knowledge.py",
             "backend/app/copilot/reranker.py", "backend/app/copilot/topics.py",
             "evaluation/inputs.py", "evaluation/vertex_judge.py", "scripts/evaluate_rag.py",
             "scripts/evaluate_gemini_lite.py"]
    hashes = {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in files}
    original_save = evaluate_rag.save
    def save(report, path):
        previous = report.get("evaluation_code_sha256")
        if previous is not None and previous != hashes:
            raise ValueError("Evaluation code changed; use a fresh report")
        report["evaluation_code_sha256"] = hashes
        report["evaluation_rate_limit"] = {"rpm_per_model": 15, "spacing_seconds": 4.1}
        report["evaluation_requests_this_run"] = dict(transport.counts)
        original_save(report, path)
    evaluate_rag.save = save
    sys.argv = ["evaluate_rag.py", "--init-db", "--judge-workers", "8", "--output", str(output)]
    if output.exists():
        sys.argv.append("--resume")
    evaluate_rag.main()


if __name__ == "__main__":
    main()
