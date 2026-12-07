#!/usr/bin/env node

const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "..");
const promptBankPath = path.join(root, "data", "prompt-bank-main-v1.jsonl");
const settingsPath = path.join(root, "data", "session-collection-settings-main-v1.json");
const deviationPath = path.join(root, "data", "raw", "collection-deviations-main-v1.jsonl");
const port = Number.parseInt(process.argv[2] || "8765", 10);
const outputBatch = process.argv[3] || "main-v1";
if (!/^[a-z0-9][a-z0-9-]*$/.test(outputBatch)) {
  throw new Error("Output batch must contain only lowercase letters, numbers, and hyphens.");
}
const outputDir = path.join(root, "data", "raw", "session-captures", outputBatch);
fs.mkdirSync(outputDir, { recursive: true });

const prompts = new Map(
  fs.readFileSync(promptBankPath, "utf8")
    .trim()
    .split("\n")
    .map((line) => JSON.parse(line))
    .map((row) => [row.prompt_id, row])
);
const settings = JSON.parse(fs.readFileSync(settingsPath, "utf8"));

if (settings.status !== "frozen") {
  throw new Error("Main collection settings must be frozen before receiving captures.");
}

const requiredCondition = [
  "surface",
  "selected_model",
  "reasoning_effort",
  "generation_mode",
  "chat_mode",
  "personalization",
];

function readDeviations() {
  if (!fs.existsSync(deviationPath)) return [];
  return fs.readFileSync(deviationPath, "utf8")
    .split("\n")
    .filter(Boolean)
    .map((line) => JSON.parse(line));
}

function nextPrompt() {
  const captured = new Set(
    fs.readdirSync(outputDir)
      .filter((name) => name.endsWith(".json"))
      .map((name) => name.slice(0, -5))
  );
  const excluded = new Set(
    readDeviations()
      .filter((row) => row.disposition === "excluded")
      .map((row) => row.prompt_id)
  );
  return Array.from(prompts.values()).find(
    (row) => row.status === "approved" && !captured.has(row.prompt_id) && !excluded.has(row.prompt_id)
  ) || null;
}

function validate(capture) {
  const row = prompts.get(capture.prompt_id);
  if (!row || row.status !== "approved") throw new Error("Unknown or unapproved prompt_id.");
  if (capture.prompt !== row.prompt) throw new Error("Prompt text does not match the frozen bank.");
  if (capture.capture_version !== "chatgpt-session-semantic-dom-v1") throw new Error("Wrong capture version.");
  if (capture.response_status !== "complete") throw new Error("Response must be complete.");
  if (!capture.response_semantic_dom || capture.response_semantic_dom.version !== capture.capture_version) {
    throw new Error("Missing or mismatched semantic capture.");
  }
  if (!Array.isArray(capture.response_semantic_dom.blocks) || capture.response_semantic_dom.blocks.length === 0) {
    throw new Error("Semantic capture must contain blocks.");
  }
  for (const field of requiredCondition) {
    if (capture[field] !== settings[field]) throw new Error(`${field} differs from frozen settings.`);
  }
}

function validateDeviation(deviation) {
  const row = prompts.get(deviation.prompt_id);
  if (!row || row.status !== "approved") throw new Error("Unknown or unapproved prompt_id.");
  if (deviation.prompt !== row.prompt) throw new Error("Prompt text does not match the frozen bank.");
  if (deviation.deviation_version !== "session-collection-deviation-v2") throw new Error("Wrong deviation version.");
  if (deviation.corpus_version !== settings.corpus_version) throw new Error("Wrong corpus version.");
  for (const field of requiredCondition) {
    if (deviation[field] !== settings[field]) throw new Error(`${field} differs from frozen settings.`);
  }
  if (![1, 2].includes(deviation.attempt_number)) throw new Error("attempt_number must be 1 or 2.");
  if (deviation.attempt_number === 1 && (deviation.trigger !== "initial_collection" || deviation.retry_performed)) {
    throw new Error("Attempt 1 must be an initial collection without a performed retry.");
  }
  if (deviation.attempt_number === 2 && (deviation.trigger !== "protocol_retry" || !deviation.retry_performed)) {
    throw new Error("Attempt 2 must be a protocol retry.");
  }
  if (deviation.replacement_used !== false) throw new Error("A replacement prompt is not allowed.");
  const duplicate = readDeviations().some(
    (existing) => existing.prompt_id === deviation.prompt_id && existing.attempt_number === deviation.attempt_number
  );
  if (duplicate) throw new Error("That prompt attempt is already logged.");
}

const server = http.createServer((request, response) => {
  if (request.method === "GET" && request.url === "/health") {
    response.writeHead(200, { "content-type": "application/json" });
    response.end(JSON.stringify({ ok: true, corpus_version: settings.corpus_version }));
    return;
  }
  if (request.method === "GET" && request.url === "/next") {
    response.writeHead(200, { "content-type": "application/json" });
    response.end(JSON.stringify({ prompt: nextPrompt() }));
    return;
  }
  if (request.method !== "POST" || !["/capture", "/deviation"].includes(request.url)) {
    response.writeHead(404).end();
    return;
  }

  let body = "";
  request.setEncoding("utf8");
  request.on("data", (chunk) => {
    body += chunk;
    if (body.length > 2_000_000) request.destroy();
  });
  request.on("end", () => {
    try {
      const record = JSON.parse(body);
      if (request.url === "/capture") {
        validate(record);
        const target = path.join(outputDir, `${record.prompt_id}.json`);
        fs.writeFileSync(target, `${JSON.stringify(record, null, 2)}\n`, { flag: "wx" });
        response.writeHead(201, { "content-type": "application/json" });
        response.end(JSON.stringify({ saved: record.prompt_id, blocks: record.response_semantic_dom.blocks.length }));
        process.stdout.write(`saved ${record.prompt_id}\n`);
      } else {
        validateDeviation(record);
        fs.appendFileSync(deviationPath, `${JSON.stringify(record)}\n`, "utf8");
        response.writeHead(201, { "content-type": "application/json" });
        response.end(JSON.stringify({ logged: record.prompt_id, attempt_number: record.attempt_number }));
        process.stdout.write(`logged ${record.prompt_id} attempt ${record.attempt_number}\n`);
      }
    } catch (error) {
      response.writeHead(error && error.code === "EEXIST" ? 409 : 400, { "content-type": "application/json" });
      response.end(JSON.stringify({ error: String(error.message || error) }));
    }
  });
});

server.listen(port, "127.0.0.1", () => {
  process.stdout.write(`capture receiver listening on http://127.0.0.1:${port}\n`);
});
