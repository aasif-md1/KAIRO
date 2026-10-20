"""KAIRO Benchmark Scoring Engine (Gate 1, Gate 2, Gate 5, TRD Section 16)."""

import shutil
import tempfile
from pathlib import Path
from typing import Dict, Optional

from kairo_analysis import StaticAnalysisEngine

BENCHMARK_DIR = Path("benchmark")


def find_seed_file(directory: Path, prefix: str) -> Optional[Path]:
    """Find seed file starting with prefix regardless of extension."""
    for p in directory.glob(f"{prefix}.*"):
        if p.suffix in (".js", ".ts", ".py"):
            return p
    return None


def execute_full_benchmark() -> Dict[str, Dict[str, float]]:
    """Execute benchmark over all labeled seeds and compute per-class precision and recall."""
    engine = StaticAnalysisEngine()

    scores: Dict[str, Dict[str, int]] = {
        "V01": {"tp": 0, "fp": 0, "tn": 0, "fn": 0},
        "V05": {"tp": 0, "fp": 0, "tn": 0, "fn": 0},
        "V08": {"tp": 0, "fp": 0, "tn": 0, "fn": 0},
    }

    dir_to_class = {
        "v01_missing_auth": "V01",
        "v05_hardcoded_secrets": "V05",
        "v08_sqli": "V08",
    }

    for folder_name, expected_class in dir_to_class.items():
        sub_dir = BENCHMARK_DIR / folder_name
        if not sub_dir.exists():
            continue

        vuln_file = find_seed_file(sub_dir, "vulnerable")
        safe_file = find_seed_file(sub_dir, "safe")

        # 1. Test vulnerable seed (Expect True Positive)
        if vuln_file and vuln_file.exists():
            with tempfile.TemporaryDirectory() as tmpdir:
                dest = Path(tmpdir) / vuln_file.name
                shutil.copy(vuln_file, dest)
                res = engine.analyze(Path(tmpdir))
                matched = any(f.vulnerability_class.value == expected_class for f in res.findings)
                if matched:
                    scores[expected_class]["tp"] += 1
                else:
                    scores[expected_class]["fn"] += 1

        # 2. Test safe seed (Expect True Negative, No False Positive)
        if safe_file and safe_file.exists():
            with tempfile.TemporaryDirectory() as tmpdir:
                dest = Path(tmpdir) / safe_file.name
                shutil.copy(safe_file, dest)
                res = engine.analyze(Path(tmpdir))
                matched = any(f.vulnerability_class.value == expected_class for f in res.findings)
                if matched:
                    scores[expected_class]["fp"] += 1
                else:
                    scores[expected_class]["tn"] += 1

    # Calculate metrics
    results: Dict[str, Dict[str, float]] = {}
    print("\n==================== KAIRO BENCHMARK SCORECARD ====================")
    print(f"{'Class':<8} {'TP':<5} {'FP':<5} {'TN':<5} {'FN':<5} {'Precision':<12} {'Recall':<12} {'F1-Score':<10}")
    print("-" * 68)

    for cls_name, counts in scores.items():
        tp = counts["tp"]
        fp = counts["fp"]
        tn = counts["tn"]
        fn = counts["fn"]

        precision = tp / (tp + fp) if (tp + fp) > 0 else 1.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 1.0
        f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

        results[cls_name] = {
            "precision": round(precision, 3),
            "recall": round(recall, 3),
            "f1": round(f1, 3),
        }
        print(f"{cls_name:<8} {tp:<5} {fp:<5} {tn:<5} {fn:<5} {precision:<12.1%} {recall:<12.1%} {f1:<10.3f}")

    print("===================================================================\n")
    return results


if __name__ == "__main__":
    execute_full_benchmark()
