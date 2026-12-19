// Local Edge/CDP smoke test. Requires the disposable M19 browser server and Next dev server.
const { spawn } = require("node:child_process");
const fs = require("node:fs/promises");
const os = require("node:os");
const path = require("node:path");
const assert = require("node:assert/strict");
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

async function main() {
  const profile = await fs.mkdtemp(path.join(os.tmpdir(), "m19-edge-"));
  const edge = spawn(process.env.M19_EDGE_PATH || "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    ["--headless=new", "--disable-gpu", "--remote-debugging-port=0", "--user-data-dir=" + profile,
      "--no-first-run", "--no-default-browser-check", "about:blank"], { windowsHide: true, stdio: "ignore" });
  let launchError;
  edge.on("error", error => { launchError = error; });
  const exited = new Promise(resolve => edge.once("exit", resolve));
  let socket;
  try {
    let port;
    for (let i = 0; i < 100; i++) {
      if (launchError) throw launchError;
      try { port = (await fs.readFile(path.join(profile, "DevToolsActivePort"), "utf8")).split("\n")[0]; break; }
      catch { await sleep(100); }
    }
    assert.ok(port, "Edge debugging port did not become available");
    const pages = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    socket = new WebSocket(pages.find(p => p.type === "page").webSocketDebuggerUrl);
    await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
    let id = 0;
    const pending = new Map();
    socket.onmessage = event => {
      const message = JSON.parse(event.data);
      if (!message.id || !pending.has(message.id)) return;
      const { resolve, reject } = pending.get(message.id); pending.delete(message.id);
      message.error ? reject(Error(message.error.message)) : resolve(message.result);
    };
    function send(method, params = {}) {
      return new Promise((resolve, reject) => {
        const next = ++id; pending.set(next, { resolve, reject });
        socket.send(JSON.stringify({ id: next, method, params }));
      });
    }
    async function evaluate(expression) {
      const response = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
      if (response.exceptionDetails) throw Error(response.exceptionDetails.text);
      return response.result.value;
    }
    async function until(expression) {
      for (let i = 0; i < 150; i++) {
        try { if (await evaluate(expression)) return; } catch {}
        await sleep(200);
      }
      throw Error("Timed out: " + expression);
    }
    const origin = process.env.M19_FRONTEND_ORIGIN || "http://localhost:3101";
    await send("Page.enable");
    await send("Page.navigate", { url: origin + "/visual-preview" });
    await until("!!document.querySelector('form button[type=submit]')");
    const login = await evaluate(`fetch('/api/session', {method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({username:'synthetic-browser',password:'synthetic-browser-test'})}).then(r=>r.status)`);
    assert.equal(login, 200);
    await evaluate("document.querySelector('form button[type=submit]').click()");
    await until("document.body.innerText.includes('Responsive layout')");
    for (const [label, width, height, columns] of [
      ["Desktop", 1440, 900, 2], ["Tablet", 768, 1024, 2], ["Mobile", 390, 844, 1]]) {
      await send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false });
      await evaluate(`Array.from(document.querySelectorAll('button')).find(b=>b.textContent===${JSON.stringify(label)}).click()`);
      await until(`document.body.innerText.includes('${columns} columns')`);
      const measure = await evaluate("({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth})");
      assert.ok(measure.scroll <= measure.width + 1, label + " horizontal overflow");
      await evaluate("document.querySelector('section h3').scrollIntoView({block:'start'})");
      if (process.env.M19_SCREENSHOT_DIR) {
        await fs.mkdir(process.env.M19_SCREENSHOT_DIR, { recursive: true });
        const shot = await send("Page.captureScreenshot", { format: "png" });
        await fs.writeFile(path.join(process.env.M19_SCREENSHOT_DIR, label + ".png"), Buffer.from(shot.data, "base64"));
      }
      console.log(label + ": populated preview, " + columns + " columns, no page overflow");
    }
    await send("Page.navigate", { url: origin + "/typography-preview" });
    await until("document.body.innerText.includes('Typography preview')");
    console.log("M18 typography preview route rendered");
    await send("Page.navigate", { url: "http://127.0.0.1:3101/visual-preview" });
    await until("location.hostname === '127.0.0.1' && !!document.querySelector('form button[type=submit]')");
    const ipv4Login = await evaluate(`fetch('/api/session', {method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({username:'synthetic-browser',password:'synthetic-browser-test'})}).then(r=>r.status)`);
    assert.equal(ipv4Login, 200);
    await evaluate("document.querySelector('form button[type=submit]').click()");
    await until("document.body.innerText.includes('Responsive layout')");
    console.log("IPv4 loopback: authenticated preview rendered");
  } finally {
    if (socket) socket.close();
    edge.kill();
    if (edge.exitCode === null && !launchError) await Promise.race([exited, sleep(2000)]);
    await fs.rm(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
