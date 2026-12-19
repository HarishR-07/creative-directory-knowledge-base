// Run after `npm run build`. Starts and stops only its own local test processes.
const { spawn, spawnSync } = require("node:child_process");
const fs = require("node:fs/promises");
const os = require("node:os");
const path = require("node:path");
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const frontend = path.resolve(__dirname, "..");
const backend = path.resolve(frontend, "../backend");
async function main() {
  const children = [];
  const directory = await fs.mkdtemp(path.join(os.tmpdir(), "m19-verify-"));
  const env = { ...process.env, BACKEND_API_URL: "http://127.0.0.1:8101", M19_BROWSER_DATABASE_DIR: directory };
  function start(executable, args, cwd) {
    const child = spawn(executable, args, { cwd, env, windowsHide: true, stdio: "inherit" });
    children.push(child);
    return child;
  }
  async function ready(url) {
    for (let i = 0; i < 150; i++) {
      try { if ((await fetch(url)).ok) return; } catch {}
      await sleep(200);
    }
    throw Error("Server did not start: " + url);
  }
  try {
    start(path.join(backend, ".venv/Scripts/python.exe"), ["-B", "tests/visual_browser_server.py"], backend);
    await ready("http://127.0.0.1:8101/health");
    start(process.execPath, ["node_modules/next/dist/bin/next", "start", "--hostname", "127.0.0.1", "--port", "3101"], frontend);
    await ready("http://127.0.0.1:3101/visual-preview");
    const rejected = await fetch("http://127.0.0.1:3101/api/session", { method: "POST",
      headers: { Origin: "https://untrusted.example", "Content-Type": "application/json" }, body: "{}" });
    if (rejected.status !== 403) throw Error("Cross-origin login was not rejected");
    const otherLoopback = await fetch("http://127.0.0.1:3101/api/session", { method: "POST",
      headers: { Origin: "http://localhost:3101", "Content-Type": "application/json" }, body: "{}" });
    if (otherLoopback.status !== 403) throw Error("Different loopback origin was not rejected");
    const browser = start(process.execPath, ["tests/visual-preview.browser.cjs"], frontend);
    const code = await new Promise(resolve => browser.once("exit", resolve));
    if (code !== 0) throw Error("Browser verification failed: " + code);
  } finally {
    for (const child of children.reverse()) {
      if (child.exitCode !== null || !child.pid) continue;
      if (process.platform === "win32") spawnSync("taskkill", ["/PID", String(child.pid), "/T", "/F"], { windowsHide: true });
      else child.kill();
    }
    await fs.rm(directory, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
