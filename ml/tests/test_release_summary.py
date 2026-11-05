import copy
import json

from scripts.write_release_ml_summary import main, render


def report(ap=.8):
    return {
        "model_version": "catboost-test", "evaluation_dataset_sha256": "same-test", "rows": 1000,
        "metrics": {"average_precision": ap, "pr_auc": ap - .05, "recall_at_top1pct": .9,
                    "precision": .1, "recall": .98, "f1": .18, "fraud_count": 5,
                    "routing": {"review_rate": .05, "frauds_missed": 1,
                                "false_positives_per_1000": 45}},
    }


def test_summary_shows_reported_scores_deltas_and_failed_gate():
    summary = render(report(.9), report(.8),
                     {"passed": False, "checks": {"review_capacity": False}}, "release-123")
    assert "Promotion gate: FAIL" in summary
    assert "| PR-AUC (trapezoidal) | 0.7500 | 0.8500 | +0.1000 |" in summary
    assert "| Average Precision (AP) | 0.8000 | 0.9000 | +0.1000 |" in summary
    assert "| Tỷ lệ review | 5.00% | 5.00% | +0.00 điểm % |" in summary
    assert "| review_capacity | FAIL" in summary
    assert "không xác nhận deploy đã hoàn tất" in summary


def test_missing_reports_never_claim_a_pass_or_invent_old_score():
    missing = render()
    assert "Chưa có kết quả" in missing
    assert "Chưa có báo cáo model mới" in missing
    first_release = render(report(), gate={"passed": True, "checks": {"minimum_pr_auc": True}})
    assert "Chưa có báo cáo champion" in first_release
    assert "| Average Precision (AP) | — | 0.8000 | — |" in first_release


def test_different_test_data_disables_comparison_and_escapes_model_names():
    old = copy.deepcopy(report())
    old["evaluation_dataset_sha256"] = "other-test"
    old["model_version"] = "<script>|\nunsafe"
    summary = render(report(.9), old, {"passed": False})
    assert "không xác nhận cùng tập test" in summary
    assert "| Average Precision (AP) | 0.8000 | 0.9000 | — |" in summary
    assert "<script>" not in summary and "&#124;" in summary


def test_cli_writes_downloadable_report_and_github_summary(tmp_path, monkeypatch, capsys):
    (tmp_path / "candidate_evaluation.json").write_text(json.dumps(report()))
    github_summary, artifact_summary = tmp_path / "job.md", tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(github_summary))
    monkeypatch.setattr("sys.argv", ["summary", "--directory", str(tmp_path), "--output",
                                     str(artifact_summary), "--release-id", "test-release"])
    main()
    assert artifact_summary.read_text(encoding="utf-8") == github_summary.read_text(encoding="utf-8")
    assert "test-release" in github_summary.read_text(encoding="utf-8")
    assert "PR-AUC" in capsys.readouterr().out


def test_legacy_ap_is_never_presented_as_pr_auc():
    old = report(.8)
    old["metrics"]["pr_auc_average_precision"] = old["metrics"].pop("average_precision")
    del old["metrics"]["pr_auc"]
    summary = render(report(.9), old)
    assert "| PR-AUC (trapezoidal) | — | 0.8500 | — |" in summary
    assert "| Average Precision (AP) | 0.8000 | 0.9000 | +0.1000 |" in summary
