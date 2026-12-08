"""Build the standalone three-task practice or twelve-task participant pilot runner."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
PAIRS = WORK / "outputs/development-pairs-v1-r2-reviewed/pairs.jsonl"
RENDERER = WORK.parents[1] / "block-studio/renderer.js"
EXPECTED = "1be7a684f24136d05d0419eb837c8c3c65393b8e866c9c4ed4c219c88482be5c"


def write(path, content):
    with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as f:
        f.write(content)
    Path(f.name).replace(path)


def build(pilot=False):
    artifacts = {}
    if pilot:
        sys.path.insert(0, str(WORK / "src"))
        from structure_costs.participant_pilot import prepare, modeled_deltas
        pairs, validation = prepare()
        raw = "".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs).encode("utf-8")
        artifacts["pairs.jsonl"] = raw.decode()
        for name, data in [("validation", validation), ("modeled-deltas", modeled_deltas(pairs))]:
            artifacts[name + ".json"] = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        out = WORK / "outputs/participant-pilot-v1"
        title, session_label, scope, scope_all = "Pilot reading tasks", "Pilot session", "Reading tasks", "All 12 tasks"
        mode, prefix = "participant_pilot", "participant-pilot-"
    else:
        raw = PAIRS.read_bytes()
        if hashlib.sha256(raw).hexdigest() != EXPECTED:
            raise ValueError("Reviewed pair export changed. Verify the revision before building.")
        pairs = [json.loads(line) for line in raw.splitlines()]
        out = WORK / "outputs/study-runner"
        title, session_label, scope, scope_all = "Reading practice", "Practice session", "Practice tasks", "All three tasks"
        mode, prefix = "development_practice", "practice-"
    tasks = []
    for pair in pairs:
        meta = pair["metadata"]
        tasks.append({
            "id": pair["pair_id"], "question": meta["task_question"],
            "key": meta["answer_key"], "rule": meta["scoring_rule"],
            "labels": [int(edit["path"].split("/")[-1]) for edit in meta["allowed_heading_promotions"]],
            **{c: pair[c]["response_semantic_dom"]["blocks"] for c in ("original", "restructured")},
        })
    dataset = {"sha256": hashlib.sha256(raw).hexdigest(), "tasks": tasks, "mode": mode,
               "sessionLabel": session_label, "downloadPrefix": prefix}
    page = (HERE / "template.html").read_text(encoding="utf-8")
    tokens = {"TITLE": title, "SESSION": session_label, "SCOPE": scope, "ALL": scope_all,
              "REQUIRED": " (required)" if pilot else "",
              "READERS_A": " · Readers 1, 3, 5, …" if pilot else "",
              "READERS_B": " · Readers 2, 4, 6, …" if pilot else "",
              "AGAIN": "New pilot session" if pilot else "New practice session",
              "STYLE": (HERE / "style.css").read_text(), "RENDERER": RENDERER.read_text(),
              "APP": (HERE / "app.js").read_text()}
    for name, value in tokens.items():
        page = page.replace("<!--" + name + "-->", value)
    artifacts["index.html"] = page.replace("<!--DATA-->", json.dumps(dataset, ensure_ascii=False).replace("<", r"\u003c"))
    out.mkdir(parents=True, exist_ok=True)
    for name, content in artifacts.items():
        write(out / name, content)
    print(out / "index.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true", help="Build the twelve approved pairs and participant pilot runner")
    build(parser.parse_args().pilot)
