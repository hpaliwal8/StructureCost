#!/usr/bin/env python3
"""Independently compare preserved captures with saved analysis trees.

This checks structural/content preservation, not NVDA or human performance.
It deliberately does not import either parser implementation.
"""

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path


def text(value):
    return re.sub(r"\s+", " ", str(value)).strip() if value is not None else ""


def inline(segments):
    return text("".join("\n" if s["type"] == "line_break" else s["text"] for s in segments))


def control(value):
    return [text(value.get(k)) for k in ("role", "name", "value", "value_min", "value_max")] + [
        value.get("disabled", False), value.get("checked")
    ]


def empty():
    return {"content_units": [], "headings": [], "lists": [], "tables": [],
            "controls": [], "links": [], "quotes": 0, "separators": 0}


def expected_capture(dom):
    result = empty()

    def segments(values):
        result["links"].extend([s["text"], s["href"]] for s in values if s["type"] == "link")
        return inline(values)

    def visit(blocks, depth=0):
        for b in blocks:
            kind = b["type"]
            if kind in ("heading", "paragraph"):
                content = segments(b["segments"])
                if content:
                    result["content_units"].append(content)
                if kind == "heading":
                    result["headings"].append([b["level"], content])
            elif kind == "list":
                result["lists"].append([b["ordered"], b.get("start", 1) if b["ordered"] else None,
                                        depth + 1, len(b["items"])])
                for item in b["items"]:
                    visit(item["blocks"], depth + 1)
            elif kind == "table":
                result["tables"].append([len(b["rows"]), len(b["rows"][0]), b["header_rows"]])
                for row in b["rows"]:
                    for cell in row:
                        content = segments(cell)
                        if content:
                            result["content_units"].append(content)
            elif kind == "quote":
                result["quotes"] += 1
                visit(b["blocks"], depth)
            elif kind == "code":
                if b["text"]:
                    result["content_units"].append(b["text"])
            elif kind == "control":
                result["controls"].append(control(b))
                content = text(b.get("name") or b.get("value") or "")
                if content:
                    result["content_units"].append(content)
            elif kind == "thematic_break":
                result["separators"] += 1
            else:
                raise ValueError(f"Unrecognized captured block: {kind}")

    visit(dom["blocks"])
    return result


def observed_analysis(document):
    result = empty()
    node_ids = []
    spans_valid = True
    document_end = document["source"]["end_line"]

    def visit(n, parent=None):
        nonlocal spans_valid
        kind = n["kind"]
        node_ids.append(n["id"])
        span = n["source"]
        spans_valid &= bool(span and 1 <= span["start_line"] <= span["end_line"] <= document_end)
        if parent:
            spans_valid &= parent["source"]["start_line"] <= span["start_line"] <= span["end_line"] <= parent["source"]["end_line"]
        if kind in {"heading", "paragraph", "list_item", "table_cell", "control", "code_block"} and n["text"]:
            result["content_units"].append(n["text"])
        result["links"].extend([e["text"], e["destination"]] for e in n["inline_elements"] if e["kind"] == "link")
        if kind == "heading":
            result["headings"].append([n["attributes"]["level"], n["text"]])
        elif kind == "list":
            ordered = n["attributes"]["ordered"]
            start = int(re.match(r"\d+", n["children"][0]["attributes"]["marker"])[0]) if ordered else None
            result["lists"].append([ordered, start, n["depth"], len(n["children"])])
        elif kind == "table":
            result["tables"].append([n["attributes"]["rows"], n["attributes"]["columns"],
                                     sum(row["attributes"]["role"] == "header" for row in n["children"])])
        elif kind == "control":
            result["controls"].append(control(n["attributes"]))
        elif kind == "block_quote":
            result["quotes"] += 1
        elif kind == "thematic_break":
            result["separators"] += 1
        for child in n["children"]:
            visit(child, n)

    visit(document)
    return result, spans_valid, len(node_ids) == len(set(node_ids))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("analysis", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    records = [json.loads(s) for s in args.corpus.read_text().splitlines() if s.strip()]
    analyses = [json.loads(s) for s in args.analysis.read_text().splitlines() if s.strip()]
    by_id = {a["record_id"]: a for a in analyses}
    if len(by_id) != len(analyses) or len({r["record_id"] for r in records}) != len(records):
        raise ValueError("Duplicate record IDs")
    if set(by_id) != {r["record_id"] for r in records}:
        raise ValueError("Corpus and analysis membership differs")
    results = []
    for r in records:
        a = by_id[r["record_id"]]
        expected = expected_capture(r["response_semantic_dom"])
        actual, spans, ids = observed_analysis(a["document"])
        checks = {k: expected[k] == actual[k] for k in expected}
        checks.update(source_spans_in_bounds=spans, unique_node_ids=ids,
                      captured_structure_used=a["source"].get("structure_source") == "captured_semantic_dom",
                      markdown_unchanged=a["source"]["response_markdown"] == r["response_markdown"],
                      metadata_unchanged=a["source"]["metadata"] == r["metadata"])
        results.append({"record_id": r["record_id"], "pass": all(checks.values()), "checks": checks,
                        "counts": {k: len(v) if isinstance(v, list) else v for k, v in expected.items()}})
    report = {"method": "independent_capture_to_analysis_comparison_v1", "reviewer_type": "automated",
              "corpus_sha256": hashlib.sha256(args.corpus.read_bytes()).hexdigest(),
              "analysis_sha256": hashlib.sha256(args.analysis.read_bytes()).hexdigest(),
              "records_checked": len(results), "records_passed": sum(r["pass"] for r in results),
              "records": results,
              "limitations": ["Not an independent human annotation or a live-page comparison.",
                              "Does not validate NVDA speech, commands, or participant outcomes.",
                              "Whitespace is normalized for prose and accessible names; code text is preserved exactly."]}
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x") as f:
            f.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"records_checked": report["records_checked"], "records_passed": report["records_passed"],
                      "failed_ids": [r["record_id"] for r in results if not r["pass"]]}))
    return 0 if all(r["pass"] for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
