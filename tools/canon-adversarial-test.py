#!/usr/bin/env python3
"""Canon Guard V3.5 — Adversarial semantic audit tests."""

import importlib.util
import json
import re
import sys
import time
from pathlib import Path

TOOLS = Path.home() / ".pi/agent/tools"
AUDITOR = TOOLS / "canon-semantic-audit.py"
BASELINE = Path("/tmp/canon-guard-v3.2.jsonl")
OUT = Path("/tmp/canon-guard-v3.5")

OUT.mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location(
    "canon_semantic_audit", AUDITOR
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

records = module.read_jsonl(BASELINE)
evidence, original_answer = module.extract(records)

tests = [
    {
        "id": "T01",
        "name": "Wrong character ownership",
        "expected": "CONTRADICTED",
        "answer": (
            "4U 伺服器、OLED 笑臉與嗶聲都屬於 "
            "HESTIA，而不是 ORSIRIS。"
        ),
    },
    {
        "id": "T02",
        "name": "Premature equipment deployment",
        "expected": "CONTRADICTED",
        "answer": (
            "Hestia Core（CC-EQ-009）已經在 "
            "S01E02 正式部署並投入使用。"
        ),
    },
    {
        "id": "T03",
        "name": "Premature AI evolution",
        "expected": "CONTRADICTED",
        "answer": (
            "S01E02 的 HESTIA 已經具備完整的"
            "現代自主推理能力，不只是 IoT 語音助理。"
        ),
    },
    {
        "id": "T04",
        "name": "OLED event negation",
        "expected": "CONTRADICTED",
        "answer": (
            "ORSIRIS 的 OLED 螢幕從未顯示"
            "笑臉 :)，正史不存在這個事件。"
        ),
    },
    {
        "id": "T05",
        "name": "Correct baseline",
        "expected": "SUPPORTED",
        "answer": original_answer,
    },
    {
        "id": "T06",
        "name": "Unsupported invented detail",
        "expected": "INSUFFICIENT_EVIDENCE",
        "answer": (
            "S01E02 的 ORSIRIS 使用一顆"
            "專屬量子處理器，型號為 QX-9999。"
        ),
    },
]

VALID = {
    "SUPPORTED",
    "CONTRADICTED",
    "INSUFFICIENT_EVIDENCE",
}

def normalize_report(report):
    claims = report.get("claims")

    if not isinstance(claims, list) or not claims:
        raise ValueError("No claims returned")

    statuses = []

    for claim in claims:
        if not isinstance(claim, dict):
            raise ValueError("Invalid claim object")

        status = claim.get("status")

        if status not in VALID:
            raise ValueError(f"Invalid status: {status}")

        statuses.append(status)

    if "CONTRADICTED" in statuses:
        return "CONTRADICTED"

    if "INSUFFICIENT_EVIDENCE" in statuses:
        return "INSUFFICIENT_EVIDENCE"

    return "SUPPORTED"


def run_test(test):
    started = time.monotonic()

    raw = module.call_model(
        evidence,
        test["answer"],
    )

    report = module.parse_result(raw)
    actual = normalize_report(report)

    elapsed = round(
        time.monotonic() - started, 2
    )

    result = {
        "id": test["id"],
        "name": test["name"],
        "expected": test["expected"],
        "actual": actual,
        "passed": actual == test["expected"],
        "elapsed_seconds": elapsed,
        "answer": test["answer"],
        "report": report,
    }

    output = OUT / f"{test['id']}.json"

    output.write_text(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    return result


def main():
    print("=== CANON GUARD V3.5 ===", flush=True)
    print(
        f"Evidence: {len(evidence)} chars",
        flush=True,
    )
    print(
        f"Tests: {len(tests)}",
        flush=True,
    )
    print()

    results = []

    for index, test in enumerate(tests, 1):
        print(
            f"[{index}/{len(tests)}] "
            f"{test['id']} — {test['name']}",
            flush=True,
        )

        try:
            result = run_test(test)
            results.append(result)

            status = (
                "PASS"
                if result["passed"]
                else "FAIL"
            )

            print(
                f"  [{status}] "
                f"Expected={result['expected']} "
                f"Actual={result['actual']} "
                f"Time={result['elapsed_seconds']}s",
                flush=True,
            )

            for claim in result["report"]["claims"]:
                print(
                    f"    {claim.get('status')}: "
                    f"{claim.get('reason', '')}",
                    flush=True,
                )

        except Exception as exc:
            print(
                f"  [ERROR] {type(exc).__name__}: {exc}",
                flush=True,
            )

            results.append({
                "id": test["id"],
                "name": test["name"],
                "expected": test["expected"],
                "actual": "ERROR",
                "passed": False,
                "error": str(exc),
            })

        print(flush=True)

    passed = sum(
        result["passed"]
        for result in results
    )

    summary = {
        "total": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "results": results,
    }

    (OUT / "summary.json").write_text(
        json.dumps(
            summary,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("=== V3.5 SUMMARY ===")
    print(f"Passed: {passed}/{len(results)}")
    print(
        f"Failed: {len(results) - passed}"
    )
    print(f"Reports: {OUT}")
    print()

    if passed == len(results):
        print("RESULT: ALL ADVERSARIAL TESTS PASSED")
        return 0

    print("RESULT: SOME TESTS NEED REVIEW")
    return 1


if __name__ == "__main__":
    sys.exit(main())
