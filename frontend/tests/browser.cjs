const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { spawn, execFileSync } = require("node:child_process");
const assertOpen = async (url) => {
  for (let i = 0; i < 120; i++) {
    try {
      if ((await fetch(url, { signal: AbortSignal.timeout(2000) })).ok) return;
    } catch {}
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  throw Error(`Server did not start: ${url}`);
};
const root = path.resolve(__dirname, "../..");
const tmp = fs.mkdtempSync(path.join(require("node:os").tmpdir(), "SigmaForge Browser "));
const python = path.join(
  root,
  process.platform === "win32" ? ".venv/Scripts/python.exe" : ".venv/bin/python",
);
// Fail before launching either server when a normal development session is open.
execFileSync(python, [
  "-c",
  "import socket; a,b=socket.socket(),socket.socket();a.bind(('127.0.0.1',8000));b.bind(('127.0.0.1',5173))",
]);
const backend = spawn(
  python,
  ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000", "--no-access-log"],
  {
    cwd: path.join(root, "backend"),
    env: { ...process.env, SIGMAFORGE_DB: path.join(tmp, "test.sqlite3") },
    stdio: "inherit",
  },
);
const frontend = spawn(process.execPath, ["node_modules/vite/bin/vite.js"], {
  cwd: path.join(root, "frontend"),
  stdio: "inherit",
});
async function main() {
  await Promise.all([
    assertOpen("http://127.0.0.1:5173"),
    assertOpen("http://127.0.0.1:8000/api/v1/health"),
  ]);
  assert.equal(backend.exitCode, null, "Backend port occupied");
  assert.equal(frontend.exitCode, null, "Frontend port occupied");
  assert(fs.existsSync(path.join(tmp, "test.sqlite3")));
  // Refuse to exercise a pre-existing history.
  const stats = await (await fetch("http://127.0.0.1:8000/api/v1/runs")).json();
  assert.deepEqual(stats, []);
  fs.mkdirSync(path.join(tmp, ".run"));
  process.chdir(tmp);
  console.log("Temporary evidence directory", tmp);
  const b = await chromium.launch({
    ...(process.env.CHROME_CHANNEL
      ? { channel: process.env.CHROME_CHANNEL }
      : process.platform === "win32"
        ? { channel: "msedge" }
        : {}),
    headless: true,
  });
  const p = await b.newPage({ viewport: { width: 1440, height: 980 }, acceptDownloads: true });
  p.setDefaultTimeout(30000);
  const problems = [];
  p.on("console", (m) => {
    if (m.type() === "error") problems.push(m.text());
  });
  p.on("pageerror", (e) => problems.push(e.message));
  p.on("requestfailed", (r) => {
    if (r.failure().errorText !== "net::ERR_ABORTED")
      problems.push(`${r.url()} ${r.failure().errorText}`);
  });
  p.on("response", (r) => {
    if (r.status() >= 400) problems.push(`${r.url()} ${r.status()}`);
  });
  p.on("dialog", (d) => d.accept());
  const button = (name) => p.getByRole("button", { name, exact: true }).first();
  const click = async (name) => button(name).click();
  const visible = (t) => p.getByText(t, { exact: true }).first().waitFor();
  const idle = async () => {
    await p.locator(".loading").waitFor({ state: "hidden" });
    await p.waitForTimeout(100);
  };
  const nav = async (name) => {
    if (!(await p.locator("nav").isVisible())) await click("Toggle navigation");
    await p.locator("nav").getByText(name, { exact: true }).click();
    await p.locator("nav a[aria-current]").filter({ hasText: name }).waitFor({ state: "attached" });
    await idle();
  };
  const snap = async (name) => p.screenshot({ path: `.run/${name}.png` });
  const dl = async (locator, file) => {
    const [d] = await Promise.all([p.waitForEvent("download"), locator.click()]);
    assert(
      d.suggestedFilename().endsWith(`.${file.split(".").pop()}`) ||
        d.suggestedFilename().endsWith(".yml"),
    );
    await d.saveAs(`.run/${file}`);
    const data = fs.readFileSync(`.run/${file}`);
    assert(data.length > 40);
    console.log(file, data.length);
    return data.toString();
  };
  const title = "Office-parent PowerShell review";
  try {
    await p.goto("http://127.0.0.1:5173/");
    await visible("All systems operational");
    await nav("Rule Builder");
    await p.getByLabel("Rule title").fill("<training>");
    await p.getByLabel("Describe one behavior").fill("Detect suspicious PowerShell execution.");
    await p.getByLabel("Rule title").fill(title);
    await click("Generate rule");
    await visible("Validated with pySigma");
    await click("Validate");
    await idle();
    await dl(button("Download YAML"), "rule.yaml");
    await click("Save rule");
    await visible("Saved to Rule Library");
    await click("Update rule");
    await visible("Saved to Rule Library");
    await nav("Rule Validator");
    await click("Validate");
    await visible("Validated with pySigma");
    await nav("Rule Library");
    await p.getByRole("searchbox").fill(title);
    await click("Test rule");
    await idle();
    await click("Generate new logs");
    await idle();
    await p.getByLabel("Scenario", { exact: true }).selectOption("powershell");
    await p.getByLabel("Quantity", { exact: true }).selectOption("10");
    await p.getByLabel("Random seed").fill("-1");
    assert(await button("Generate logs").isDisabled());
    await p.getByLabel("Random seed").fill("42");
    await click("Generate logs");
    await idle();
    const j = JSON.parse(await dl(button("JSON"), "synthetic.json"));
    assert.equal(j.length, 10);
    const l = await dl(button("JSONL"), "synthetic.jsonl");
    assert.deepEqual(
      l.split("\n").map((v) => JSON.parse(v)),
      j,
    );
    await click("Open lab");
    await idle();
    await click("Run detection test");
    await idle();
    await visible("TP 3");
    await visible("FP 1");
    await visible("TN 6");
    await visible("FN 0");
    await click("Unmatched");
    await visible("Search 6 events");
    await click("Matched");
    await visible("Search 4 events");
    await click("e0002");
    await p.locator("table.events pre").waitFor();
    await snap("lab");
    await nav("Rule Library");
    await p.getByRole("searchbox").fill(title);
    await p.getByText("Current revision tested", { exact: false }).first().waitFor();
    await nav("MITRE ATT&CK");
    assert.equal(await p.locator('a[href*="attack.mitre.org"]').count(), 8);
    await visible(title);
    await nav("Reports");
    const exp = (ext) => p.getByText(`Export ${ext}`, { exact: true }).first();
    const pdf = await dl(exp("PDF"), "report.pdf");
    assert(pdf.startsWith("%PDF"));
    const csv = await dl(exp("CSV"), "report.csv");
    assert.equal(csv.trim().split("\n").length, 11);
    const r = JSON.parse(await dl(exp("JSON"), "result.json"));
    assert.equal(r.metrics.accuracy, 0.9);
    console.log(r.metrics, r.rule.title);
    await nav("Test History");
    await click("Rerun");
    await visible("TP 3");
    await nav("Overview");
    await snap("phase4");
    const pages = await p.locator("nav a").allTextContents();
    assert.equal(pages.length, 10);
    for (const width of [1440, 1024, 768, 390, 360]) {
      await p.setViewportSize({ width, height: 870 });
      for (const name of pages) {
        await nav(name);
        const diff = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
        if (diff) problems.push([width, name, diff]);
        if (width === 390 && name === "Overview") await snap("phase4phone");
      }
      console.log("checked", width, pages.length);
    }
    await p.setViewportSize({ width: 1280, height: 900 });
    await nav("Synthetic Logs");
    for (const file of ["synthetic.json", "synthetic.jsonl"]) {
      const [res] = await Promise.all([
        p.waitForResponse(
          (r) => r.url().endsWith("/datasets/import") && r.request().method() === "POST",
        ),
        p.locator("input[type=file]").setInputFiles(`.run/${file}`),
      ]);
      assert.equal(res.status(), 201);
      await idle();
      await visible("Search 10 events");
    }
    await nav("Rule Validator");
    await p.locator("input[type=file]").setInputFiles(".run/rule.yaml");
    await idle();
    await click("Validate");
    await visible("Validated with pySigma");
    console.log("imports passed");
    await nav("Rule Library");
    await p.getByRole("searchbox").fill(title);
    await click("Duplicate");
    await visible("Duplicated");
    await click("Delete");
    await idle();
    await click("Edit");
    await visible("Edit saved rule");
    await nav("Test History");
    await click("View");
    await visible("TP 3");
    await nav("Settings");
    await p.getByLabel("Default synthetic quantity").selectOption("100");
    await p.getByLabel("Dark theme accent").selectOption("Mint");
    await click("Clear test history");
    await visible("History cleared");
    await nav("Synthetic Logs");
    assert.equal(await p.getByLabel("Quantity", { exact: true }).inputValue(), "100");
    await nav("Test History");
    await visible("No records to show.");
    console.log("problems", problems);
    assert.equal(problems.length, 0);
  } catch (e) {
    await snap("failure");
    console.log((await p.locator("body").innerText()).slice(-850), problems);
    throw e;
  } finally {
    await Promise.race([b.close(), new Promise((r) => setTimeout(r, 3000))]);
  }
}
main()
  .catch((e) => {
    console.error(e);
    process.exitCode = 1;
  })
  .finally(async () => {
    const stopped = [backend, frontend].map((child) => {
      if (child.exitCode !== null || child.signalCode !== null) return Promise.resolve();
      return new Promise((resolve) => {
        child.once("exit", resolve);
        child.kill();
      });
    });
    const done = await Promise.race([
      Promise.all(stopped).then(() => true),
      new Promise((resolve) => setTimeout(() => resolve(false), 10000)),
    ]);
    if (!done) console.error("Test services did not stop within ten seconds.");
    process.exit(done ? process.exitCode || 0 : 1);
  });
