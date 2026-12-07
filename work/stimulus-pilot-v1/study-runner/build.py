"""Build a portable practice runner from the reviewed pair export."""
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
PAIRS = WORK / "outputs/development-pairs-v1-r2-reviewed/pairs.jsonl"
RENDERER = WORK.parents[1] / "block-studio/renderer.js"
EXPECTED = "1be7a684f24136d05d0419eb837c8c3c65393b8e866c9c4ed4c219c88482be5c"


def build():
    raw = PAIRS.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECTED:
        raise ValueError("Reviewed pair export changed. Verify the revision before building.")
    tasks = []
    for line in raw.splitlines():
        pair = json.loads(line)
        meta = pair["metadata"]
        tasks.append({
            "id": pair["pair_id"], "question": meta["task_question"],
            "key": meta["answer_key"], "rule": meta["scoring_rule"],
            "labels": [int(edit["path"].split("/")[-1]) for edit in meta["allowed_heading_promotions"]],
            **{c: pair[c]["response_semantic_dom"]["blocks"] for c in ("original", "restructured")},
        })
    dataset = json.dumps({"sha256": EXPECTED, "tasks": tasks}, ensure_ascii=False).replace("<", r"\u003c")
    assets = {"STYLE": HERE / "style.css", "RENDERER": RENDERER, "APP": HERE / "app.js"}
    page = (HERE / "template.html").read_text(encoding="utf-8")
    for name, path in assets.items():
        page = page.replace("<!--" + name + "-->", path.read_text(encoding="utf-8"))
    page = page.replace("<!--DATA-->", dataset)
    output = WORK / "outputs/study-runner/index.html"
    output.parent.mkdir(exist_ok=True)
    with NamedTemporaryFile("w", dir=output.parent, encoding="utf-8", delete=False) as f:
        f.write(page)
    Path(f.name).replace(output)
    print(output)


if __name__ == "__main__":
    build()
