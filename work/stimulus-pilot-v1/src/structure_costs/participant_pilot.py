"""Assemble the reviewed pilot stimuli and verify them against the frozen corpus."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from .comparison import analyze_pair
from .pair_preservation import resolve_pointer, validate_heading_promotions
from .prepare_pilot import unique_target_matches
from .session_capture import render_semantic_dom

WORK = Path(__file__).resolve().parents[2]
SELECTION = WORK / "stimuli/participant-pilot-v1/selection.json"
CORPUS = WORK / "data/raw/corpus-main-v1-amendment-1.jsonl"
PRACTICE = WORK / "stimuli/development-v1"
SELECTION_SHA256 = "df1154d667b8fc0cb7666eecc0dfeabbf8540d893ddfc830930ff559acc94b99"


def load_inputs():
    raw = SELECTION.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SELECTION_SHA256:
        raise ValueError("Pilot selection changed since questions and scoring rules were pinned")
    selection = json.loads(raw)
    raw = CORPUS.read_bytes()
    if hashlib.sha256(raw).hexdigest() != selection["baseline_corpus_sha256"]:
        raise ValueError("Frozen corpus checksum mismatch")
    records = {r["record_id"]: r for r in map(json.loads, raw.splitlines())}
    dev = {json.loads(p.read_bytes())["record_id"] for p in PRACTICE.glob("*/task.json")}
    tasks = selection["tasks"]
    selected = {t["record_id"] for t in tasks}
    held = set(selection["held_out_record_ids"])
    if (len(records) != 90 or len(tasks) != 12 or len(selected) != len(tasks)
            or len({t["pair_id"] for t in tasks}) != len(tasks) or len(held) != 3
            or (selected | held) - records.keys() or selected & held or (selected | held) & dev):
        raise ValueError("Corpus, pilot, practice or holdout membership mismatch")
    return selection, records


def make_pair(task, source, corpus_hash, review_status):
    pid = task["pair_id"]
    original = source["response_semantic_dom"]
    blocks = original["blocks"]
    parent = task["parent_heading"]
    if blocks[parent].get("level") != 2 or blocks[parent]["type"] != "heading":
        raise ValueError(f"{pid}: expected a level-two parent heading")
    end = next((i for i in range(parent + 1, len(blocks))
                if blocks[i]["type"] == "heading" and blocks[i]["level"] <= 2), len(blocks))
    peers = [i for i in range(parent + 1, end) if blocks[i]["type"] == "paragraph"
             and blocks[i]["segments"] and all(s["type"] == "strong" for s in blocks[i]["segments"])]
    if peers != task["peer_labels"] or len(peers) < 2:
        raise ValueError(f"{pid}: declared peers differ from the standalone bold labels")

    pointer = task["answer_segment_pointer"]
    evidence = resolve_pointer(original, pointer)["text"]
    answer_block = int(pointer.split("/")[2])
    label = task["target_label"]
    if (label not in peers or not label < answer_block < next((p for p in peers if p > label), end)
            or task["exact_text"] not in evidence):
        raise ValueError(f"{pid}: pinned evidence must be beneath its declared peer")
    edited = deepcopy(original)
    edits = [{"path": f"/blocks/{i}", "level": 3} for i in peers]
    for i in peers:
        edited["blocks"][i].update(type="heading", level=3)
    check = validate_heading_promotions(original, edited, edits)
    if not check["all_planned_edits_applied"] or render_semantic_dom(original) != source["response_markdown"]:
        raise ValueError(f"{pid}: source or edit verification failed")
    variants = {"original": {"response_semantic_dom": original, "response_markdown": source["response_markdown"]},
                "restructured": {"response_semantic_dom": edited, "response_markdown": render_semantic_dom(edited)}}
    target = {"target_id": pid + "-target", "exact_text": task["exact_text"], "occurrence": 1}
    matches = unique_target_matches(pid, target, variants)
    pair = {"pair_id": pid, "prompt": source["prompt"], "target": target, **variants,
            "metadata": {"source_record_id": source["record_id"], "source_corpus_sha256": corpus_hash,
                         "allowed_heading_promotions": edits, "review_status": review_status,
                         **{k: task[k] for k in ("task_question", "answer_key", "scoring_rule")}}}
    report = {"pair_id": pid, "domain": task["domain"], "promotions": len(peers),
              "evidence_pointer": pointer, "target_matches": matches,
              "original_matches_corpus": True, "all_other_fields_preserved": True}
    return pair, report


def prepare():
    selection, records = load_inputs()
    review = json.loads((WORK / "workspace.json").read_bytes())["participant_pilot"]
    review_status = review["review_status"]
    if (review_status != "accepted_for_participant_pilot"
            or review["reviewed_selection_sha256"] != SELECTION_SHA256
            or review["accepted_pairs"] != len(selection["tasks"])):
        raise ValueError("Pilot approval must cover every task in the pinned selection")
    pairs, reports = [], []
    for task in selection["tasks"]:
        pair, report = make_pair(task, records[task["record_id"]], selection["baseline_corpus_sha256"], review_status)
        pairs.append(pair)
        reports.append(report)
    report = {"selection_sha256": SELECTION_SHA256, "corpus_sha256": selection["baseline_corpus_sha256"],
              "review_status": review_status, "review_confirmed_on": review["review_confirmed_on"],
              "review_record": review["review_record"], "held_out_record_ids": selection["held_out_record_ids"],
              "cases": reports}
    return pairs, report


def modeled_deltas(pairs):
    """Retain the small descriptive comparison. Full traces can be regenerated with pair_cli."""
    rows = []
    for pair in pairs:
        comparison = analyze_pair(pair)["comparison"]
        rows.append({"pair_id": pair["pair_id"], "target_deltas": comparison["target_deltas"],
                     "whole_response_deltas": comparison["whole_response_deltas"]})
    return {"simulator_version": "0.3.0", "direction": "restructured_minus_original",
            "interpretation": "Synthetic estimates under the default traversal policy.", "cases": rows}
