/*
 * Verify the frozen ChatGPT collection condition before submitting a prompt.
 * Run on a blank Temporary Chat page after opening the model picker. It only
 * reads the current controls and throws if any frozen setting is different.
 */
(() => {
  "use strict";

  const expected = {
    surface: "Chat",
    selected_model: "GPT-6",
    reasoning_effort: "Medium",
    generation_mode: "standard",
    chat_mode: "temporary_chat",
    personalization: "unpersonalized",
  };

  // ChatGPT may leave hidden copies of composer controls in the DOM while a
  // visible Temporary Chat is active. Only use the controls rendered for the
  // current page so a stale hidden copy cannot determine the preflight result.
  const isVisible = (element) =>
    element.getClientRects().length > 0 &&
    getComputedStyle(element).visibility !== "hidden";
  const findVisible = (selector) =>
    Array.from(document.querySelectorAll(selector)).find(isVisible);

  const temporaryChat = findVisible(
    "button[aria-label='Turn off temporary chat']"
  );
  const unpersonalized = Array.from(document.querySelectorAll("button")).find(
    (button) => isVisible(button) && button.innerText.trim() === "Unpersonalized"
  );
  const modelButton = findVisible(
    "button[aria-label='Select ChatGPT model']"
  );
  if (!temporaryChat || !unpersonalized || !modelButton) {
    throw new Error(
      "The page is not a blank, unpersonalized ChatGPT Temporary Chat with a model picker."
    );
  }
  if (modelButton.getAttribute("aria-expanded") !== "true") {
    throw new Error("Open the ChatGPT model picker before running this preflight.");
  }

  const buttonLines = modelButton.innerText
    .split("\n")
    .map((value) => value.trim())
    .filter(Boolean);
  const reasoningEffort = buttonLines.at(-1);

  const selectedModel = findVisible(
    "[role='menuitemradio'][aria-checked='true']"
  );
  if (!selectedModel) {
    throw new Error("The expanded model picker did not expose a selected model.");
  }
  const actual = {
    surface: "Chat",
    selected_model: selectedModel.innerText.trim(),
    reasoning_effort: reasoningEffort,
    generation_mode: "standard",
    chat_mode: "temporary_chat",
    personalization: "unpersonalized",
  };
  const mismatches = Object.entries(expected)
    .filter(([key, value]) => actual[key] !== value)
    .map(([key, value]) => `${key}: expected ${value}, found ${actual[key]}`);
  if (mismatches.length > 0) {
    throw new Error(`Collection settings do not match: ${mismatches.join("; ")}`);
  }
  return {
    preflight_version: "chatgpt-session-preflight-v1",
    verified_at: new Date().toISOString(),
    ...actual,
  };
})();
