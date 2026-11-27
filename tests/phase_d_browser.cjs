// Run with the existing Playwright package and installed Chromium browser.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const output = process.env.TRISENTRA_BROWSER_ARTIFACT_DIR;
const base = new URL(process.env.TRISENTRA_TEST_BASE_URL || "http://127.0.0.1:5057").origin;
const demoPassphrase = process.env.TRISENTRA_DEMO_PASSPHRASE;
const marker = "Synthetic-Orbit-7c91f-Only";
const samples = [
  ["password123", "Weak"],
  ["Sample123456Moon", "Weak"],
  ["abcdefghijklm", "Weak"],
  ["mintRiverMoon", "Fair"],
  [marker, "Strong"],
];
const repeated = ["3333", "Hello3333World", "aaaa", "abcabcabc", "abababab", "abcdabcd"];
const notRepeated = ["333", "aaa", "aabbcc", "abcXabc", "abcdXabcd"];

async function run() {
  if (!["http:", "https:"].includes(new URL(base).protocol) ||
      !["localhost", "127.0.0.1", "[::1]"].includes(new URL(base).hostname)) {
    throw new Error("Use a loopback URL for the disposable TriSentra test app.");
  }
  if (!demoPassphrase) throw new Error("Set TRISENTRA_DEMO_PASSPHRASE to the disposable demo passphrase.");
  if (output) fs.mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  try {
    const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
    const page = await context.newPage();
    const capture = async (filename) => {
      if (output) await page.screenshot({ path: path.join(output, filename), fullPage: true });
    };
    const requests = [];
    page.on("request", (request) => requests.push(request));
    await page.goto(base);
    await page.getByRole("link", { name: "Password Checker" }).click();
    const input = page.getByLabel("Example password", { exact: true });
    const strength = page.locator("#checker-strength");
    const repeat = page.locator('[data-check="repeat"]');
    await input.waitFor();
    assert.equal(await strength.textContent(), "Strength: Waiting for an example");
    await input.focus();
    await page.keyboard.type(samples[0][0]);
    assert.equal(await strength.textContent(), "Strength: Weak");
    for (const [value, expected] of samples.slice(1)) {
      await input.fill(value);
      assert.equal(await strength.textContent(), "Strength: " + expected);
    }
    await capture("checker.png");
    for (const sample of repeated) {
      await input.fill(sample);
      assert.equal(await repeat.textContent(), "Detected");
      assert.equal(await strength.textContent(), "Strength: Weak");
      assert.equal(await page.locator("#checker-reading").getAttribute("data-level"), "1");
      assert.match(await page.locator("#checker-feedback").textContent(), /Replace repeated blocks/);
    }
    for (const sample of notRepeated) {
      await input.fill(sample);
      assert.equal(await repeat.textContent(), "Not detected");
    }
    await input.focus();
    await page.keyboard.press("Tab");
    assert.equal(await page.evaluate(() => document.activeElement.id), "checker-reveal");
    await page.keyboard.press("Enter");
    assert.equal(await input.getAttribute("type"), "text");
    assert.equal(await page.getByRole("button", { name: "Hide password", exact: true }).getAttribute("aria-pressed"), "true");
    await page.keyboard.press("Enter");
    assert.equal(await input.getAttribute("type"), "password");
    await page.keyboard.press("Tab");
    assert.equal(await page.evaluate(() => document.activeElement.id), "checker-clear");
    await page.keyboard.press("Enter");
    assert.equal(await input.inputValue(), "");
    assert.equal(await strength.textContent(), "Strength: Waiting for an example");
    assert.equal(await repeat.textContent(), "Waiting");
    assert.equal(await page.locator("#checker-reading").getAttribute("data-level"), "0");
    await input.fill(marker);
    await page.getByRole("link", { name: "Awareness Quiz" }).click();
    await page.goBack();
    await input.waitFor();
    assert.equal(await input.inputValue(), "");
    await page.getByRole("button", { name: "Light mode" }).click();
    assert.equal(await page.locator("html").getAttribute("data-theme"), "light");
    await page.setViewportSize({ width: 360, height: 760 });
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await capture("checker-mobile-light.png");
    await page.getByRole("button", { name: "Dark mode" }).click();
    assert.equal(await page.locator("html").getAttribute("data-theme"), "dark");
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.setViewportSize({ width: 1280, height: 900 });
    const storage = await page.evaluate(() => ({
      local: Object.entries(localStorage),
      session: Object.entries(sessionStorage),
    }));
    const captured = [storage, await context.cookies()];
    for (const request of requests) {
      assert.equal(new URL(request.url()).origin, base);
      captured.push([request.url(), request.postData(), await request.allHeaders()]);
    }
    const serialized = JSON.stringify(captured);
    const privacySamples = [...samples.map(([sample]) => sample), "Hello3333World", "abcXabc"];
    assert.ok(privacySamples.every((sample) => !serialized.includes(sample)));
    console.log("PASS: Checker navigation, strength states, keyboard clear, back navigation, themes, mobile width and browser privacy.");

    await page.goto(base + "/login-monitor/login");
    await page.getByLabel("Demo account").selectOption({ label: "demo-analyst" });
    await page.getByLabel("Demo passphrase").fill(demoPassphrase);
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await page.waitForURL(base + "/login-monitor/");
    await capture("application-dashboard.png");
    await page.getByRole("link", { name: "Awareness Quiz" }).click();
    const questions = page.locator("fieldset");
    await questions.first().waitFor();
    assert.equal(await questions.count(), 5);
    await capture("quiz.png");
    for (const [index, choice] of [1, 2, 0, 3, 1].entries()) {
      await questions.nth(index).getByRole("radio").nth(choice).check();
    }
    const redirect = page.waitForResponse((response) =>
      response.request().method() === "POST" && response.url() === base + "/awareness-quiz/");
    await page.getByRole("button", { name: "Submit answers" }).click();
    assert.equal((await redirect).status(), 303);
    await page.getByRole("heading", { name: "Score: 5 out of 5" }).waitFor();
    await capture("quiz-result.png");
    await page.getByRole("link", { name: "Quiz history" }).click();
    await page.getByRole("heading", { name: "Recent attempts" }).waitFor();
    await capture("quiz-history.png");
    console.log("PASS: Browser quiz submission, 303 result, score and history.");

    await page.getByRole("link", { name: "Password Checker" }).click();
    await page.waitForURL(base + "/password-checker/");
    const signOut = page.getByRole("button", { name: "Sign out", exact: true });
    await signOut.waitFor();
    await signOut.click();
    await page.waitForURL(base + "/login-monitor/login");
    await page.goto(base + "/login-monitor/");
    await page.waitForURL(base + "/login-monitor/login");
    await page.getByRole("link", { name: "Password Checker" }).click();
    await page.waitForURL(base + "/password-checker/");
    assert.equal(await signOut.count(), 0);
    console.log("PASS: Checker sign-out clears the session and protects the dashboard.");
  } finally {
    await browser.close();
  }
}

run().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
