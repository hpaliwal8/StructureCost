"""Reproduce the paper's descriptive pilot analysis with Python 3.8+.

Run: python3 analyze_pilot.py /path/to/work/stimulus-pilot-v1
Outputs JSON to stdout. Transcript line numbers are one-based.
"""
import argparse
import json
import re
import unicodedata
from pathlib import Path
from statistics import mean, median

READERS = ("A-1", "B-1", "A-2", "B-2")
CONDITIONS = ("original", "restructured")
START = re.compile(r"Start task(?:\s+button)?", re.I)
REFLECTION = re.compile(r"How did you find your answer\?\s+heading\s+level 1", re.I)
HEADING = re.compile(r"\bheading\s+level 3\b", re.I)
NO_NEXT = re.compile(r"\bno next heading at level 3\b", re.I)
# Whole-line window markers avoid matching passages that discuss windows or teams.
OTHER_WINDOW = re.compile(
    r"^(?:(?:logioptionsplus_agent|Start|Search)\s+window|NVDA Speech Viewer|"
    r"Chat \| Chat Room \| Microsoft Teams\s+row\s+\d+\s+column\s+\d+\s+\d+ of \d+)$", re.I
)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def normalized(value):
    text = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(re.findall(r"[^\W_]+", text))


def speech_checks(lines, first, last, label):
    result = {"target_h3": [], "no_next_h3": [], "other_window": []}
    for index in range(first + 1, last):
        line = lines[index].strip()
        if HEADING.search(line) and not NO_NEXT.search(line):
            # Speech Viewer can put the role before or after the name.
            name = re.sub(r"^clickable\s+", "", HEADING.sub("", line).strip(), flags=re.I)
            if normalized(name) == normalized(label):
                result["target_h3"].append(index + 1)
        if NO_NEXT.search(line):
            result["no_next_h3"].append(index + 1)
        if OTHER_WINDOW.fullmatch(line):
            result["other_window"].append(index + 1)
    return result


def reader_differences(trials):
    result = {}
    for reader in sorted({t["reader"] for t in trials}):
        group = [t for t in trials if t["reader"] == reader]
        times = [median(t["duration_ms"] for t in group if t["condition"] == c) for c in CONDITIONS]
        result[reader] = (times[0] - times[1]) / 1000
    return result


def ranks(values):
    return [1 + sum(x < v for x in values) + (values.count(v) - 1) / 2 for v in values]


def rank_correlation(xs, ys):
    a, b = ranks(xs), ranks(ys)
    a = [x - mean(a) for x in a]
    b = [y - mean(b) for y in b]
    return sum(x*y for x, y in zip(a, b)) / (sum(x*x for x in a) * sum(y*y for y in b))**0.5


def analyze(study):
    inputs = study / "outputs/participant-pilot-v1"
    tasks = read_json(study / "stimuli/participant-pilot-v1/selection.json")["tasks"]
    items = [task["pair_id"] for task in tasks]
    pairs = {p["pair_id"]: p for p in map(json.loads, (inputs / "pairs.jsonl").read_text().splitlines())}
    model = {c["pair_id"]: c["target_deltas"] for c in read_json(inputs / "modeled-deltas.json")["cases"]}
    if len(items) != 12 or set(items) != pairs.keys() or set(items) != model.keys():
        raise ValueError("Passage IDs differ between the selection, pairs, and model.")
    trials, sessions, dataset_hashes = [], set(), set()
    for reader in READERS:
        session = read_json(inputs / f"pilot-{reader}.json")
        sessions.add(session["session_id"])
        dataset_hashes.add(session["dataset_sha256"])
        lines = (inputs / f"pilot-{reader}.txt").read_text(encoding="utf-8").splitlines()
        starts = [i for i, line in enumerate(lines) if START.fullmatch(line.strip())]
        ends = [i for i, line in enumerate(lines) if REFLECTION.search(line)]
        if (session["mode"] != "participant_pilot" or session["schedule"] != reader[0]
                or [t["pair_id"] for t in session["trials"]] != items
                or len(starts) != len(items) or len(ends) != len(items)):
            raise ValueError(f"Incomplete or unexpected session for {reader}")
        for j, (trial, task, start, end) in enumerate(zip(session["trials"], tasks, starts, ends)):
            condition = CONDITIONS[(j + int(reader.startswith("B"))) % 2]
            if not (start < end < (starts[j+1] if j+1 < len(starts) else len(lines))):
                raise ValueError(f"Overlapping or misordered speech spans: {reader}, {items[j]}")
            if not any(normalized(task["task_question"]) in normalized(line)
                       for line in lines[start + 1:end]):
                raise ValueError(f"Question missing from speech span: {reader}, {items[j]}")
            if (trial["condition"] != condition or trial["duration_ms"] <= 0
                    or trial["effort"] not in range(1, 6) or not trial["score"]):
                raise ValueError(f"Unexpected assignment or outcome: {reader}, {items[j]}")
            blocks = pairs[items[j]]["original"]["response_semantic_dom"]["blocks"]
            label = "".join(seg["text"] for seg in blocks[task["target_label"]]["segments"])
            trials.append(dict(trial, reader=reader, speech=speech_checks(lines, start, end, label)))
    if len(sessions) != len(READERS) or len(dataset_hashes) != 1:
        raise ValueError("Expected four distinct session IDs and one common dataset.")

    groups = {c: [t for t in trials if t["condition"] == c] for c in CONDITIONS}
    outcomes = {}
    for c, group in groups.items():
        outcomes[c] = {
            "attempts": len(group),
            "correct": sum(t["score"] == "correct" for t in group),
            "effort_1_through_5": [sum(t["effort"] == i for t in group) for i in range(1, 6)],
            "target_h3_trials": sum(bool(t["speech"]["target_h3"]) for t in group),
            "no_next_h3_trials": sum(bool(t["speech"]["no_next_h3"]) for t in group),
        }
    item_results = []
    for item in items:
        medians = [median(t["duration_ms"] for t in groups[c] if t["pair_id"] == item) / 1000
                   for c in CONDITIONS]
        item_results.append({
            "item": item, "original_s": medians[0], "edited_s": medians[1],
            "seconds_saved": medians[0] - medians[1], "actions_saved": -model[item]["best_of_modeled_strategies"],
        })
    samples = {
        "all": trials,
        "correct_only": [t for t in trials if t["score"] == "correct"],
        "exclude_window_flags": [t for t in trials if not t["speech"]["other_window"]],
    }
    effects = {}
    for key, sample in samples.items():
        effects[key] = {"n": len(sample), "by_reader_s": reader_differences(sample)}
        effects[key]["median_s"] = median(effects[key]["by_reader_s"].values())
    omit_items = {i: median(reader_differences([t for t in trials if t["pair_id"] != i]).values()) for i in items}
    effects_all = effects["all"]["by_reader_s"]
    omit_readers = {r: median(v for k, v in effects_all.items() if k != r) for r in READERS}
    return {
        "balanced_mean_seconds": {key: mean(item[key] for item in item_results)
                                  for key in ("original_s", "edited_s", "seconds_saved")},
        "conditions": outcomes, "reader_effects": effects, "omit_one_reader_s": omit_readers,
        "omit_one_task_s": omit_items, "tasks": item_results,
        "spearman_actions_saved_vs_seconds_saved": rank_correlation(
            [v["actions_saved"] for v in item_results], [v["seconds_saved"] for v in item_results]),
        "speech_line_numbers": [
            {"reader": t["reader"], "item": t["pair_id"], "condition": t["condition"], **t["speech"]} for t in trials
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path, help="Path to work/stimulus-pilot-v1 in the repository.")
    print(json.dumps(analyze(parser.parse_args().study), indent=2))
