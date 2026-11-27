(() => {
  const input = document.getElementById("checker-password");
  const reading = document.getElementById("checker-reading");
  const strength = document.getElementById("checker-level-label");
  const feedback = document.getElementById("checker-feedback");
  const clearButton = document.getElementById("checker-clear");
  const revealButton = document.getElementById("checker-reveal");
  const checks = Object.fromEntries(
    Array.from(document.querySelectorAll("#checker-controls [data-check]"),
      (indicator) => [indicator.dataset.check, indicator])
  );

  const commonExamples = /^(?:password|passw0rd|qwerty|letmein|welcome|admin|iloveyou|abc123|123456|changeme)[0-9!@#$%^&*._-]*$/i;
  const predictableRuns = /(?:012345|123456|234567|345678|456789|654321|abcdef|fedcba|qwerty|asdfgh)/i;
  const repeatedPatterns = /(?:(.)\1{3}|(.{2,4})\2)/su;

  function evaluate({ length, blank, common, sequence, repeat }) {
    if (!length) return [0, "Waiting for an example", "Enter a synthetic example to see which checks it meets."];
    if (blank) return [1, "Weak", "Replace spaces with several unrelated words."];
    if (common) return [1, "Weak", "Replace the common phrase. Adding digits or symbols to a familiar password is predictable."];
    if (sequence) return [1, "Weak", "Replace the predictable sequence with unrelated words or a randomly generated password."];
    if (repeat) return [1, "Weak", "Replace repeated blocks with different, unrelated words."];
    if (length < 12) {
      return [1, "Weak", "Make it longer. Aim for at least 16 characters, for example by combining unrelated words."];
    }
    if (length < 16) {
      return [2, "Fair", "Add more length. Try another unrelated word to reach at least 16 characters."];
    }
    return [3, "Strong", "Keep passwords unique to each account. A password manager can generate and remember them."];
  }

  function showCheck(indicator, label, state) {
    indicator.textContent = label;
    indicator.dataset.state = state;
  }

  function updateFeedback() {
    const value = input.value;
    const normalized = value.trim();
    const length = Array.from(value).length;
    const findings = {
      common: commonExamples.test(normalized),
      sequence: predictableRuns.test(normalized),
      repeat: repeatedPatterns.test(normalized),
    };
    const [score, label, advice] = evaluate({ length, blank: !normalized, ...findings });
    reading.dataset.level = String(score);
    if (strength.textContent !== label) {
      strength.textContent = label;
    }
    if (feedback.textContent !== advice) {
      feedback.textContent = advice;
    }
    showCheck(checks.length, length ? `${length} characters` : "Waiting",
      length >= 16 ? "met" : length ? "caution" : "pending");
    for (const [name, detected] of Object.entries(findings)) {
      showCheck(checks[name], !normalized ? "Waiting" : detected ? "Detected" : "Not detected",
        !normalized ? "pending" : detected ? "issue" : "met");
    }
  }

  function reset() {
    input.value = "";
    input.type = "password";
    revealButton.setAttribute("aria-pressed", "false");
    revealButton.setAttribute("aria-label", "Show password");
    revealButton.title = "Show password";
    updateFeedback();
  }

  input.addEventListener("input", updateFeedback);
  revealButton.addEventListener("click", () => {
    const reveal = input.type === "password";
    input.type = reveal ? "text" : "password";
    const label = reveal ? "Hide password" : "Show password";
    revealButton.setAttribute("aria-pressed", String(reveal));
    revealButton.setAttribute("aria-label", label);
    revealButton.title = label;
  });
  clearButton.addEventListener("click", () => {
    reset();
    input.focus();
  });
  window.addEventListener("pagehide", reset);
  window.addEventListener("pageshow", reset);

  reset();
  document.getElementById("checker-controls").hidden = false;
  document.getElementById("checker-unavailable").hidden = true;
})();
