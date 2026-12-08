"""Optional browser regression check. Install playwright and jsonschema in a test environment."""
import argparse
import hashlib
import json
import tempfile
from pathlib import Path

import jsonschema
from playwright.sync_api import sync_playwright

WORK = Path(__file__).resolve().parents[1]
EXPORT = WORK / "outputs/study-runner"
DATA = WORK / "outputs/development-pairs-v1-r2-reviewed/pairs.jsonl"
PAIRS = [json.loads(line) for line in DATA.read_text().splitlines()]


def begin(page, schedule, scope):
    page.goto((EXPORT / "index.html").as_uri())
    page.select_option("#schedule", schedule)
    page.select_option("#scope", scope)
    page.get_by_role("button", name="Continue", exact=True).click()
    page.locator("#start").click()


def accessibility(page, allowed):
    """Compare the exposed passage subtree and check each changed node's role and level."""
    client = page.context.new_cdp_session(page)
    try:
        tree = client.send("Accessibility.getFullAXTree")["nodes"]
        by_id = {node["nodeId"]: node for node in tree}
        article = next(n for n in tree if n["role"]["value"] == "article" and n["name"]["value"] == "Passage")
        root = client.send("DOM.getDocument")["root"]["nodeId"]
        targets = set()
        for i in allowed:
            node = client.send("DOM.querySelector", {"nodeId": root, "selector": f'#passage > [data-block="/blocks/{i}"]'})
            targets.add(client.send("DOM.describeNode", node)["node"]["backendNodeId"])
        changed = []

        def signature(n):
            role = n["role"]["value"]
            name = n.get("name", {}).get("value", "")
            props = {p["name"]: p["value"].get("value") for p in n.get("properties", []) if p["name"] in {"level", "checked", "disabled", "focusable"}}
            if n.get("backendDOMNodeId") in targets:
                changed.append((role, props.pop("level", None)))
                role, name = "peer", ""
            return [role, name, props, [signature(by_id[c]) for c in n.get("childIds", [])]]

        return signature(article), changed
    finally:
        client.detach()


def check_pair(browser, pair, width, index):
    paths = [int(p["path"].split("/")[-1]) for p in pair["metadata"]["allowed_heading_promotions"]]
    captures = {}
    for schedule in ("A", "B"):
        page = browser.new_page(viewport={"width": width, "height": 800}, device_scale_factor=1)
        try:
            begin(page, schedule, pair["pair_id"])
            condition = "original" if (index % 2 == 0) == (schedule == "A") else "restructured"
            assert page.locator("#question").evaluate("n => n === document.activeElement")
            assert page.locator("#passage > *").count() == len(pair[condition]["response_semantic_dom"]["blocks"])
            assert page.locator(".peer").count() == len(paths)
            assert page.locator("#key").inner_text() == ""
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            tree, changed = accessibility(page, paths)
            expected = ("heading", 3) if condition == "restructured" else ("paragraph", None)
            assert changed == [expected] * len(paths), (pair["pair_id"], changed)
            layout = page.locator("#passage > *").evaluate_all("""els => els.map(el => {
              const {x,y,width,height} = el.getBoundingClientRect();
              const s = getComputedStyle(el);
              return [el.textContent,x,y,width,height,s.font,s.lineHeight,s.margin,s.padding,s.letterSpacing];
            })""")
            image = page.locator("#passage").screenshot(animations="disabled")
            captures[condition] = (layout, tree, hashlib.sha256(image).hexdigest())
        finally:
            page.context.close()
    assert captures["original"] == captures["restructured"], (pair["pair_id"], width)
    print(f'{pair["pair_id"]} at {width}px: identical passage pixels and block layout, {len(paths)} verified heading changes')


def practice(browser):
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    begin(page, "B", "all")
    for i, answer in enumerate(["Use a second tray.", None, "$50 to $150"]):
        page.keyboard.press("Tab")
        if i == 0:
            page.locator("#answer").fill(answer)
            page.reload()
            assert page.locator("#answer").input_value() == answer
        if answer:
            if i == 2:
                box = page.locator('#passage input[type="checkbox"]').first
                before = box.is_checked()
                box.click()
                page.reload()
                assert box.is_checked() != before
            page.locator("#answer").fill(answer)
            page.get_by_role("button", name="Submit answer").click()
        else:
            page.locator("#unable").click()
        assert not page.locator("#passage").inner_text()
        page.locator("#strategy").fill("Followed the section labels.")
        page.select_option("#effort", str(i + 1))
        page.get_by_role("button", name="Save and continue").click()
        if i < 2:
            page.locator("#start").click()
    page.locator("#grade-start").click()
    scores = ["correct", "not_found", "qualifier_omitted"]
    for score in scores:
        page.select_option("#score", score)
        page.get_by_role("button", name="Save score").click()
    page.reload()
    with page.expect_download() as download:
        page.locator("#download").click()
    with tempfile.TemporaryDirectory() as tmp:
        result = Path(tmp) / "record.json"
        download.value.save_as(result)
        record = json.loads(result.read_text())
    schema = json.loads((WORK / "schemas/practice-session.schema.json").read_text())
    jsonschema.Draft202012Validator(schema, format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER).validate(record)
    assert record["dataset_sha256"] == hashlib.sha256(DATA.read_bytes()).hexdigest()
    assert [t["pair_id"] for t in record["trials"]] == [p["pair_id"] for p in PAIRS]
    assert [t["condition"] for t in record["trials"]] == ["restructured", "original", "restructured"]
    for i, trial in enumerate(record["trials"]):
        assert trial["score"] == scores[i] and trial["effort"] == i + 1
        times = [e["elapsed_ms"] for e in trial["events"]]
        assert times == sorted(times) and times[0] == 0 and times[-1] == trial["duration_ms"] > 0
        assert any(e["kind"] == "browser_key" for e in trial["events"])
    assert any(e["kind"] == "reload" for e in record["trials"][0]["events"])
    assert record["trials"][1]["answer"] is None
    assert record["trials"][2]["answer"] == "$50 to $150"
    page.locator("#again").click()
    assert page.locator("#setup").is_visible()
    assert not errors, errors
    page.context.close()
    print("Three-task practice, refresh recovery, manual scoring, download, schema validation and new session passed.")


def pilot_session(browser, schedule):
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto((EXPORT / "index.html").as_uri())
    choice = page.get_by_role("combobox", name="Assigned schedule (required)")
    assert choice.input_value() == ""
    page.get_by_role("button", name="Continue", exact=True).click()
    assert choice.evaluate("el => el.validity.valueMissing && document.activeElement === el")
    page.locator("#schedule-key summary").click()
    assert "Schedule B" in page.locator("#schedule-key li").nth(1).inner_text()
    # A facilitator can correct the initial selection before any timed trial.
    choice.select_option("B" if schedule == "A" else "A")
    page.select_option("#scope", PAIRS[1]["pair_id"])
    page.get_by_role("button", name="Continue", exact=True).click()
    page.reload()
    page.get_by_role("button", name="Change schedule").click()
    assert choice.evaluate("el => document.activeElement === el")
    assert page.input_value("#scope") == PAIRS[1]["pair_id"]
    choice.select_option(schedule)
    page.select_option("#scope", "all")
    page.get_by_role("button", name="Continue", exact=True).click()
    ready = page.get_by_role("heading", name=f"Schedule {schedule} · Ready to read?")
    assert ready.evaluate("el => el === document.activeElement")
    page.click("#start")
    for i, pair in enumerate(PAIRS):
        assert page.locator("#progress").inner_text() == f"Schedule {schedule} · Task {i + 1} of 12"
        assert page.locator("#schedule-key").is_hidden()
        assert page.locator("#change-schedule").is_hidden()
        assert page.locator("#question").inner_text() == pair["metadata"]["task_question"]
        if pair["pair_id"] == "pilot-09-used-monitor":
            prices = page.locator('#passage input[type="text"]')
            assert [x.input_value() for x in prices.all()] == ["800", "550"]
            prices.first.fill("900")
            page.reload()
            assert prices.first.input_value() == "900"
        if pair["pair_id"] == "pilot-08-home-wifi":
            radios = page.locator('#passage input[type="radio"]')
            radios.nth(1).check()
            page.reload()
            assert radios.nth(1).is_checked()
        if i == 1:
            page.locator("#unable").click()
        else:
            page.fill("#answer", pair["metadata"]["answer_key"])
            if i == 0:
                page.reload()
                assert page.input_value("#answer") == pair["metadata"]["answer_key"]
            page.get_by_role("button", name="Submit answer").click()
        page.fill("#strategy", "Automated rehearsal")
        page.select_option("#effort", "3")
        page.get_by_role("button", name="Save and continue").click()
        if i + 1 < len(PAIRS):
            page.click("#start")
    page.click("#grade-start")
    for i, pair in enumerate(PAIRS):
        assert page.locator("#key").inner_text() == pair["metadata"]["answer_key"]
        page.select_option("#score", "not_found" if i == 1 else "correct")
        page.get_by_role("button", name="Save score").click()
    with page.expect_download() as download:
        page.click("#download")
    assert page.locator("#progress").inner_text() == f"Schedule {schedule} · Completed"
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "export.json"
        download.value.save_as(dest)
        record = json.loads(dest.read_text())
    schema = json.loads((WORK / "schemas/practice-session.schema.json").read_text())
    jsonschema.validate(record, schema, format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER)
    assert record["mode"] == "participant_pilot" and record["schedule"] == schedule
    assert record["dataset_sha256"] == hashlib.sha256(DATA.read_bytes()).hexdigest()
    assert download.value.suggested_filename == f"participant-pilot-schedule-{schedule}-{record['session_id']}.json"
    trials = record["trials"]
    assert [t["pair_id"] for t in trials] == [p["pair_id"] for p in PAIRS]
    assert len(set(t["pair_id"] for t in trials)) == 12
    conditions = [t["condition"] for t in trials]
    assert conditions.count("original") == conditions.count("restructured") == 6
    for i, trial in enumerate(trials):
        assert (trial["condition"] == "original") == ((i % 2 == 0) == (schedule == "A"))
        assert trial["score"] == ("not_found" if i == 1 else "correct")
        assert trial["events"][0]["kind"] == "start" and trial["events"][-1]["kind"] == "submit"
    page.click("#again")
    assert choice.input_value() == "" and page.input_value("#scope") == "all"
    assert not page.locator("#schedule-key").evaluate("el => el.open")
    assert not errors, errors
    page.context.close()
    print(f"Pilot {schedule}: 12 tasks, balanced assignment, recovery, scoring and export passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--chrome", help="Path to a Chromium executable (defaults to Playwright Chromium)")
    parser.add_argument("--pilot", action="store_true", help="Check both full pilot schedules and each passage pair")
    args = parser.parse_args()
    if args.pilot:
        EXPORT = WORK / "outputs/participant-pilot-v1"
        DATA = EXPORT / "pairs.jsonl"
        PAIRS = [json.loads(line) for line in DATA.read_text().splitlines()]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chrome)
        for width in (1080, 390):
            for index, pair in enumerate(PAIRS):
                check_pair(browser, pair, width, index)
        if args.pilot:
            for schedule in ("A", "B"):
                pilot_session(browser, schedule)
        else:
            practice(browser)
        print("Verified in Chromium", browser.version)
        browser.close()
