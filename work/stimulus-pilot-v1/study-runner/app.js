(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const dataset = JSON.parse($("dataset").textContent);
  const participantPilot = dataset.mode === "participant_pilot";
  const pages = [...document.querySelectorAll("main > section")];
  const storageKey = "structure-cost.practice.v1." + dataset.sha256;
  const now = () => new Date().toISOString();
  const clock = () => performance.timeOrigin + performance.now();
  let session;
  let saveAvailable = true;

  if (participantPilot) {
    $("schedule-key").hidden = false;
  } else {
    $("schedule").options[0].remove();
  }
  for (const [i, task] of dataset.tasks.entries()) {
    $("scope").add(new Option("Task " + (i + 1), task.id));
  }
  const current = () => session.trials[session.index];
  const taskFor = trial => dataset.tasks.find(task => task.id === trial.pair_id);
  function persist() {
    if (!saveAvailable) return;
    try { sessionStorage.setItem(storageKey, JSON.stringify(session)); }
    catch {
      saveAvailable = false;
      $("notice").textContent = "This browser cannot save progress in the tab. Keep it open until you download the session.";
    }
  }
  function elapsed(trial) {
    return Math.max(0, Math.round(clock() - trial.clock_start_ms));
  }
  function record(kind, detail = null, block = null) {
    const trial = current();
    trial.events.push({kind, elapsed_ms: elapsed(trial), detail, block});
    persist();
  }
  function renderPassage() {
    const trial = current();
    const task = taskFor(trial);
    const content = BlockRenderer.renderBlocks(task[trial.condition]);
    // The playground adds an editorial note to buttons. Study passages contain captured content only.
    content.querySelectorAll(".captured-control > small").forEach(note => note.remove());
    [...content.children].forEach((node, i) => {
      node.dataset.block = "/blocks/" + i;
      if (task.labels.includes(i)) node.classList.add("peer");
    });
    $("passage").replaceChildren(content);
    $("question").textContent = task.question;
    $("answer").value = trial.draft || "";
    for (const input of $("passage").querySelectorAll("input")) {
      const path = blockOf(input);
      if (input.type === "checkbox" && path in trial.checkboxes) input.checked = trial.checkboxes[path];
      const savedValue = trial.controlValues?.[path];
      if (savedValue === undefined) continue;
      if (input.type === "radio") input.checked = savedValue;
      else input.value = savedValue;
    }
  }
  function show() {
    const stage = session?.stage || "setup";
    if (stage !== "read") $("passage").replaceChildren();
    for (const page of pages) page.hidden = page.id !== stage;
    let status = dataset.sessionLabel;
    if (session) {
      if (["ready", "read", "reflect"].includes(stage)) status = "Task " + (session.index + 1) + " of " + session.trials.length;
      if (stage === "grade") status = "Scoring " + (session.index + 1) + " of " + session.trials.length;
      if (stage === "finish") status = "Completed";
    }
    $("progress").textContent = participantPilot && session ? "Schedule " + session.schedule + " · " + status : status;
    if (stage === "ready" && participantPilot) {
      $("ready").querySelector("h1").textContent = "Schedule " + session.schedule + " · Ready to read?";
      $("change-schedule").hidden = session.index !== 0;
    }
    if (stage === "read") renderPassage();
    if (stage === "reflect") {
      $("strategy").value = current().strategy || "";
      $("effort").value = current().effort || "";
    }
    if (stage === "grade") {
      const trial = current(), task = taskFor(trial);
      $("grade-question").textContent = task.question;
      $("given").textContent = trial.answer || "Couldn’t find it";
      $("key").textContent = task.key;
      $("rule").textContent = task.rule;
      const options = [new Option("Choose a score", ""), new Option("Full credit", "correct"), new Option("No credit", "incorrect")];
      if (task.id === "dev-03-bedroom-rug") options.push(new Option("Both amounts found, qualifier omitted", "qualifier_omitted"));
      $("score").replaceChildren(...options);
      if (trial.outcome === "not_found") {
        $("score").replaceChildren(new Option("Couldn’t find it · no credit", "not_found"));
      }
    }
    if (stage === "finish") {
      const n = session.trials.length;
      const correct = session.trials.filter(t => t.score === "correct").length;
      $("result").textContent = correct + " of " + n + " scored full credit. Download the responses and event log.";
      $("again").hidden = !session.download_requested;
    }
    if (stage !== "setup") {
      $(stage).querySelector("h1").focus();
      window.scrollTo(0, 0);
    }
  }
  function go(stage) {
    session.stage = stage;
    persist();
    show();
  }
  $("setup-form").onsubmit = e => {
    e.preventDefault();
    const schedule = $("schedule").value, scope = $("scope").value;
    const trials = dataset.tasks.flatMap((task, i) => {
      if (scope !== "all" && scope !== task.id) return [];
      const original = (i % 2 === 0) === (schedule === "A");
      return [{pair_id: task.id, condition: original ? "original" : "restructured", events: [], checkboxes: {}}];
    });
    session = {schema_version: "1.0", mode: dataset.mode, session_id: crypto.randomUUID(),
      dataset_sha256: dataset.sha256, schedule, created_at: now(), stage: "ready", index: 0, trials};
    go("ready");
  };
  $("change-schedule").onclick = () => {
    if (session?.stage !== "ready" || session.index !== 0) return;
    $("schedule").value = session.schedule;
    $("scope").value = session.trials.length === 1 ? current().pair_id : "all";
    if (saveAvailable) sessionStorage.removeItem(storageKey);
    session = null;
    show();
    $("schedule").focus();
  };
  $("start").onclick = () => {
    if (session.stage !== "ready") return;
    const trial = current();
    trial.clock_start_ms = clock();
    trial.started_at = now();
    trial.events.push({kind: "start", elapsed_ms: 0, detail: null, block: null});
    go("read");
  };
  function submitAnswer(found) {
    if (session.stage !== "read") return;
    const trial = current();
    trial.duration_ms = elapsed(trial);
    trial.submitted_at = now();
    trial.outcome = found ? "answered" : "not_found";
    trial.answer = found ? $("answer").value.trim() : null;
    trial.events.push({kind: "submit", elapsed_ms: trial.duration_ms, detail: trial.outcome, block: null});
    delete trial.draft;
    go("reflect");
  }
  $("answer").oninput = () => {
    $("answer").setCustomValidity("");
    current().draft = $("answer").value;
    persist();
  };
  $("answer-form").onsubmit = e => {
    e.preventDefault();
    if (!$("answer").value.trim()) {
      $("answer").setCustomValidity("Enter your answer or choose Couldn’t find it.");
      $("answer").reportValidity();
      return;
    }
    submitAnswer(true);
  };
  $("unable").onclick = () => submitAnswer(false);
  const blockOf = target => target.closest?.("[data-block]")?.dataset.block || null;
  const navKeys = new Set(["Tab","ArrowUp","ArrowDown","ArrowLeft","ArrowRight","Home","End","PageUp","PageDown","Enter","Escape"," "]);
  // Browse keys intercepted by assistive technology never reach this listener.
  const browseKeys = new Set(["h", "l", "i", "t", "k", "b", "x", "1", "2", "3", "4", "5", "6"]);
  document.addEventListener("keydown", e => {
    if (session?.stage !== "read") return;
    const key = e.key.toLowerCase();
    if (!navKeys.has(e.key) && !browseKeys.has(key) && !(key === "f" && (e.ctrlKey || e.metaKey))) return;
    if (e.target.closest("textarea,input:not([type=checkbox]),[contenteditable=true]")) return;
    const modifiers = ["ctrlKey","altKey","shiftKey","metaKey"].filter(k => e[k]).map(k => k.slice(0,-3));
    record("browser_key", [...modifiers, e.key === " " ? "Space" : e.key].join("+"), blockOf(e.target));
  });
  $("passage").addEventListener("input", e => {
    if (session?.stage !== "read" || !e.target.matches('input:not([type="checkbox"])')) return;
    const values = current().controlValues ||= {};
    if (e.target.type === "radio") {
      for (const radio of $("passage").querySelectorAll('input[type="radio"]')) {
        if (radio.name === e.target.name) values[blockOf(radio)] = radio.checked;
      }
    } else values[blockOf(e.target)] = e.target.value;
    persist();
  });
  for (const eventName of ["focusin", "click", "change"]) {
    $("passage").addEventListener(eventName, e => {
      if (session?.stage !== "read") return;
      const block = blockOf(e.target);
      if (eventName === "change" && e.target.matches('input[type="checkbox"]')) current().checkboxes[block] = e.target.checked;
      record(eventName, e.target.localName, block);
    });
  }
  document.addEventListener("visibilitychange", () => {
    if (session?.stage === "read") record("visibility", document.visibilityState);
  });
  $("reflection-form").oninput = () => {
    $("strategy").setCustomValidity("");
    current().strategy = $("strategy").value;
    current().effort = $("effort").value ? Number($("effort").value) : null;
    persist();
  };
  $("reflection-form").onsubmit = e => {
    e.preventDefault();
    const trial = current();
    trial.strategy = $("strategy").value.trim();
    if (!trial.strategy) {
      $("strategy").setCustomValidity("Describe what you tried.");
      $("strategy").reportValidity();
      return;
    }
    trial.effort = Number($("effort").value);
    if (session.index + 1 < session.trials.length) {
      session.index++;
      go("ready");
    } else go("handoff");
  };
  $("grade-start").onclick = () => { session.index = 0; go("grade"); };
  $("grade-form").onsubmit = e => {
    e.preventDefault();
    current().score = $("score").value;
    if (session.index + 1 < session.trials.length) {
      session.index++;
      go("grade");
    } else {
      session.completed_at = now();
      go("finish");
    }
  };
  $("download").onclick = () => {
    const {stage, index, download_requested, trials, ...metadata} = session;
    const cleanTrials = trials.map(({clock_start_ms, checkboxes, controlValues, ...trial}) => trial);
    const result = {...metadata, trials: cleanTrials};
    const url = URL.createObjectURL(new Blob([JSON.stringify(result, null, 2) + "\n"], {type:"application/json"}));
    const link = document.createElement("a");
    link.href = url;
    const schedulePart = participantPilot ? "schedule-" + session.schedule + "-" : "";
    link.download = dataset.downloadPrefix + schedulePart + session.session_id + ".json";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
    session.download_requested = true;
    $("again").hidden = false;
    persist();
  };
  $("again").onclick = () => {
    if (saveAvailable) sessionStorage.removeItem(storageKey);
    session = null;
    if (participantPilot) {
      $("setup-form").reset();
      $("schedule-key").open = false;
    }
    show();
    $("setup").querySelector("h1").focus();
  };
  try {
    const saved = sessionStorage.getItem(storageKey);
    if (saved) session = JSON.parse(saved);
  } catch {
    $("notice").textContent = "Saved progress is unavailable. Keep this tab open during the session.";
  }
  if (session?.stage === "read") record("reload", "resumed_reading");
  show();
})();
