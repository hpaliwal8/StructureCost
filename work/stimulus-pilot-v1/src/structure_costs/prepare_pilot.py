"""Validate manual stimulus files and assemble pairs after all edits are made."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from .comparison import CONTENT_NODE_KINDS, analyze_pair
from .corpus import canonical_json_sha256, response_sha256
from .metrics import find_target_node
from .pair_preservation import resolve_pointer, validate_heading_promotions
from .semantic_parser import parse_semantic_dom
from .session_capture import render_semantic_dom
from .simulator import walk_nodes


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _inside(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"Stimulus file must be inside its directory: {relative}")
    return path


def _normal(text):
    return re.sub(r"\s+", " ", text).strip().casefold()


def unique_target_matches(pair_id, target, variants):
    matches = {}
    for condition, variant in variants.items():
        dom, markdown = variant["response_semantic_dom"], variant["response_markdown"]
        tree = parse_semantic_dom(dom, markdown)
        needle = _normal(target["exact_text"])
        targets = [n for n in walk_nodes(tree) if n.kind in CONTENT_NODE_KINDS and needle in _normal(n.text)]
        if len(targets) != 1 or sum(_normal(n.text).count(needle) for n in targets) != 1:
            raise ValueError(f"{pair_id}: target must occur exactly once in content in {condition}")
        matched = find_target_node(tree, target["exact_text"])
        matches[condition] = {"node_kind": matched.kind, "source_start_line": matched.source.start_line,
                              "source_end_line": matched.source.end_line, "unique": True}
    return matches


def validate_templates(stimuli, corpus):
    selection = _json(stimuli / "selection.json")
    if _sha(corpus) != selection["baseline_corpus_sha256"]:
        raise ValueError("Baseline corpus checksum differs from the selected frozen release")
    records = [json.loads(s) for s in corpus.read_text(encoding="utf-8").splitlines() if s.strip()]
    by_id = {r["record_id"]: r for r in records}
    if len(by_id) != len(records):
        raise ValueError("Baseline corpus has duplicate record IDs")
    pairs, reports, seen = [], [], set()
    for entry in selection["tasks"]:
        task_path = _inside(stimuli, entry["task_file"])
        task = _json(task_path)
        definition = {k: v for k, v in task.items() if k not in {"status", "content_equivalence_review"}}
        if canonical_json_sha256(definition) != entry["task_definition_sha256"]:
            raise ValueError("Task question, answer, edit plan, or provenance changed since selection")
        pair_id = task["pair_id"]
        if pair_id != entry["pair_id"] or pair_id in seen:
            raise ValueError("Task identity does not match selection, or is duplicated")
        seen.add(pair_id)
        source = by_id[task["record_id"]]
        original_path = _inside(stimuli, task["original_file"])
        manual_path = _inside(stimuli, task["manual_file"])
        original, manual = _json(original_path), _json(manual_path)
        if original != source["response_semantic_dom"]:
            raise ValueError(f"{pair_id}: original differs from the frozen source capture")
        if canonical_json_sha256(original) != task["source_semantic_dom_sha256"]:
            raise ValueError(f"{pair_id}: original semantic checksum differs from task provenance")
        if response_sha256(source["response_markdown"]) != task["source_response_sha256"]:
            raise ValueError(f"{pair_id}: source Markdown checksum differs from task provenance")
        original_markdown, manual_markdown = render_semantic_dom(original), render_semantic_dom(manual)
        if original_markdown != source["response_markdown"]:
            raise ValueError(f"{pair_id}: original derivative differs from the frozen source")
        screen = validate_heading_promotions(original, manual, task["planned_heading_promotions"])
        target = task["target"]
        if target.get("occurrence", 1) != 1:
            raise ValueError(f"{pair_id}: development tasks require one unique target")
        segment = resolve_pointer(original, task["answer_segment_pointer"])
        if _normal(target["exact_text"]) not in _normal(segment["text"]):
            raise ValueError(f"{pair_id}: answer evidence does not contain the target")
        variants = {
            "original": {"response_semantic_dom": original, "response_markdown": original_markdown},
            "restructured": {"response_semantic_dom": manual, "response_markdown": manual_markdown},
        }
        matches = unique_target_matches(pair_id, target, variants)
        pair = {
            "pair_id": pair_id, "prompt": source["prompt"], "target": target,
            **variants,
            "metadata": {
                "development_only": True, "final_study_eligible": False,
                "source_record_id": source["record_id"],
                "source_corpus_sha256": selection["baseline_corpus_sha256"],
                "source_semantic_dom_sha256": task["source_semantic_dom_sha256"],
                "manual_semantic_dom_sha256": canonical_json_sha256(manual),
                "task_file_sha256": _sha(task_path),
                "task_question": task["task_question"], "answer_key": task["answer_key"],
                "scoring_rule": task["scoring_rule"],
                "allowed_heading_promotions": task["planned_heading_promotions"],
                "content_equivalence_review": task["content_equivalence_review"],
            },
        }
        pairs.append(pair)
        reports.append({"pair_id": pair_id, "status": screen["status"],
                        "planned_promotions": len(task["planned_heading_promotions"]),
                        "applied_promotions": len(screen["applied_heading_promotions"]),
                        "content_and_other_fields_preserved": True,
                        "original_matches_frozen_capture": True,
                        "target_matches": matches, "manual_review_required": True})
    if not pairs or [p["pair_id"] for p in pairs] != selection["case_ids"]:
        raise ValueError("Selection and task membership/order differ")
    return pairs, {"workspace": "stimulus-pilot-v1", "comparison_schema_version": "0.2.0",
                   "baseline_corpus_sha256": selection["baseline_corpus_sha256"],
                   "pairs_checked": len(reports), "all_technical_checks_passed": True,
                   "ready_for_manual_review": sum(r["status"] == "ready_for_manual_review" for r in reports),
                   "final_study_eligible": False, "condition_deltas_computed": False,
                   "cases": reports}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stimuli", type=Path, default=Path("stimuli/development-v1"))
    parser.add_argument("--corpus", type=Path, default=Path("data/raw/corpus-main-v1-amendment-1.jsonl"))
    parser.add_argument("--check", action="store_true", help="Check drafts without computing condition deltas or requiring edits")
    parser.add_argument("--report", type=Path, help="Save a draft-check report (only with --check)")
    parser.add_argument("--output-dir", type=Path, default=Path("outputs/development-pairs-v1"))
    parser.add_argument("--force", action="store_true", help="Replace derived output files after validation")
    args = parser.parse_args(argv)
    try:
        if args.report and not args.check:
            raise ValueError("--report is only available with --check")
        pairs, report = validate_templates(args.stimuli, args.corpus)
        if args.check:
            if args.report:
                args.report.parent.mkdir(parents=True, exist_ok=True)
                with args.report.open("w" if args.force else "x", encoding="utf-8") as f:
                    f.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0
        incomplete = [r["pair_id"] for r in report["cases"] if r["status"] != "ready_for_manual_review"]
        if incomplete:
            raise ValueError("Manual edits are incomplete for: " + ", ".join(incomplete) + ". Use --check to inspect drafts.")
        analyses = [analyze_pair(pair) for pair in pairs]
        report["condition_deltas_computed"] = True
        outputs = {
            "pairs.jsonl": "".join(json.dumps(pair, ensure_ascii=False) + "\n" for pair in pairs),
            "analysis.jsonl": "".join(json.dumps(a, ensure_ascii=False) + "\n" for a in analyses),
            "validation.json": json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        }
        if not args.force and any((args.output_dir / name).exists() for name in outputs):
            raise ValueError("Output files already exist; use a new directory or --force")
        args.output_dir.mkdir(parents=True, exist_ok=True)
        for name, content in outputs.items():
            with (args.output_dir / name).open("w" if args.force else "x", encoding="utf-8") as f:
                f.write(content)
        print(f"Prepared {len(pairs)} development pairs for manual review in {args.output_dir}")
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
