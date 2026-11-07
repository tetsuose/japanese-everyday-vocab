import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import http from "node:http";
import test from "node:test";

const PORT = 8761;

function waitForServer() {
  return new Promise((resolve, reject) => {
    const started = Date.now();
    const tick = () => {
      const req = http.get(`http://127.0.0.1:${PORT}/`, (res) => {
        res.resume();
        if (res.statusCode === 200) resolve();
        else if (Date.now() - started > 8000) reject(new Error(`status ${res.statusCode}`));
        else setTimeout(tick, 150);
      });
      req.on("error", () => {
        if (Date.now() - started > 8000) reject(new Error("server did not start"));
        else setTimeout(tick, 150);
      });
    };
    tick();
  });
}

function getJson(url) {
  return new Promise((resolve, reject) => {
    http.get(url, (res) => {
      let data = "";
      res.on("data", (chunk) => { data += chunk; });
      res.on("end", () => {
        try { resolve(JSON.parse(data)); } catch (error) { reject(error); }
      });
    }).on("error", reject);
  });
}

async function withChrome(run) {
  const chrome = spawn("/usr/bin/google-chrome-stable", [
    "--headless=new",
    "--disable-gpu",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--no-first-run",
    `--user-data-dir=/tmp/seikatsu-speech-chrome-${process.pid}`,
    "--remote-debugging-port=9224",
    "about:blank",
  ], { stdio: "ignore" });
  try {
    let version;
    for (let i = 0; i < 40; i += 1) {
      try {
        version = await getJson("http://127.0.0.1:9224/json/version");
        break;
      } catch {
        await new Promise((resolve) => setTimeout(resolve, 150));
      }
    }
    if (!version) throw new Error("Chrome debugging port did not open");
    const pages = await getJson("http://127.0.0.1:9224/json/list");
    const page = pages.find((item) => item.type === "page");
    const ws = new WebSocket(page.webSocketDebuggerUrl);
    await new Promise((resolve, reject) => {
      ws.addEventListener("open", resolve);
      ws.addEventListener("error", reject);
    });
    let id = 0;
    const pending = new Map();
    ws.addEventListener("message", (event) => {
      const message = JSON.parse(event.data);
      if (message.id && pending.has(message.id)) {
        pending.get(message.id)(message);
        pending.delete(message.id);
      }
    });
    const send = (method, params = {}) => new Promise((resolve, reject) => {
      const messageId = ++id;
      const timer = setTimeout(() => reject(new Error(`timeout ${method}`)), 15000);
      pending.set(messageId, (message) => {
        clearTimeout(timer);
        if (message.error) reject(new Error(JSON.stringify(message.error)));
        else resolve(message.result);
      });
      ws.send(JSON.stringify({ id: messageId, method, params }));
    });
    await send("Page.enable");
    await send("Runtime.enable");
    try {
      await run(send);
    } finally {
      ws.close();
    }
  } finally {
    chrome.kill("SIGKILL");
  }
}

test("study buttons request a slower continuous utterance and can replace it", async () => {
  const staticServer = spawn("python3", ["-m", "http.server", String(PORT), "--bind", "127.0.0.1"], {
    cwd: new URL("../web", import.meta.url),
    stdio: "ignore",
  });
  try {
    await waitForServer();
    await withChrome(async (send) => {
      await send("Page.navigate", { url: `http://127.0.0.1:${PORT}/` });
      await send("Runtime.evaluate", {
        expression: `new Promise((resolve) => {
          const tick = () => document.querySelector("[data-say='word-slow']") ? resolve(true) : setTimeout(tick, 50);
          tick();
        })`,
        awaitPromise: true,
      });
      const installed = await send("Runtime.evaluate", {
        expression: `(() => {
          window.__log = [];
          let speaking = false;
          let pending = false;
          const synth = window.speechSynthesis;
          try {
            Object.defineProperty(synth, "speaking", { configurable: true, get: () => speaking });
            Object.defineProperty(synth, "pending", { configurable: true, get: () => pending });
          } catch (error) {
            return { ok: false, error: String(error) };
          }
          let generation = 0;
          synth.cancel = () => {
            generation += 1;
            window.__log.push({ type: "cancel", t: performance.now() });
            speaking = false;
            pending = false;
          };
          synth.speak = (utterance) => {
            const mine = generation;
            const started = performance.now();
            const ms = 1000 / utterance.rate;
            window.__log.push({
              type: "speak",
              text: utterance.text,
              rate: utterance.rate,
              lang: utterance.lang,
              voice: utterance.voice && utterance.voice.name,
              t: started,
            });
            pending = false;
            speaking = true;
            if (utterance.onstart) utterance.onstart();
            setTimeout(() => {
              if (mine !== generation) return;
              speaking = false;
              window.__log.push({ type: "end", text: utterance.text, rate: utterance.rate, duration: ms });
              if (utterance.onend) utterance.onend();
            }, ms);
          };
          return { ok: true };
        })()`,
        returnByValue: true,
      });
      assert.equal(installed.result.value.ok, true, installed.result.value.error);

      const click = async (selector) => {
        await send("Runtime.evaluate", {
          expression: `document.querySelector(${JSON.stringify(selector)}).click()`,
        });
      };
      await click("[data-say='word']");
      await new Promise((resolve) => setTimeout(resolve, 80));
      await click("[data-say='word-slow']");
      await new Promise((resolve) => setTimeout(resolve, 120));
      await click("[data-say='sentence']");
      await new Promise((resolve) => setTimeout(resolve, 1100));
      await click("[data-say='sentence-slow']");
      await new Promise((resolve) => setTimeout(resolve, 1800));

      const logged = await send("Runtime.evaluate", {
        expression: "JSON.stringify(window.__log)",
        returnByValue: true,
      });
      const events = JSON.parse(logged.result.value);
      const spoken = events.filter((event) => event.type === "speak");
      const near = (value, expected) => Math.abs(value - expected) < 0.02;
      const word = spoken.find((event) => near(event.rate, 1) && event.text === "する");
      const slow = spoken.find((event) => near(event.rate, 0.6) && event.text === "する");
      assert.ok(word, JSON.stringify(spoken));
      assert.ok(slow, JSON.stringify(spoken));
      assert.equal(slow.lang, "ja-JP");
      const cancelsBeforeSlow = events.filter((event) => event.type === "cancel" && event.t < slow.t);
      assert.ok(cancelsBeforeSlow.length >= 1);

      const sentence = spoken.find((event) => event.text.startsWith("夜、") && near(event.rate, 1));
      const sentenceSlow = spoken.find((event) => event.text.startsWith("夜、") && near(event.rate, 0.6));
      assert.ok(sentence && sentenceSlow);
      assert.equal(sentence.text, sentenceSlow.text);
      assert.equal(sentence.text.includes("する"), true);
      const ends = events.filter((event) => event.type === "end" && event.text === sentence.text);
      const normalEnd = ends.find((event) => near(event.rate, 1));
      const slowEnd = ends.find((event) => near(event.rate, 0.6));
      assert.ok(normalEnd && slowEnd, JSON.stringify(ends));
      assert.ok(slowEnd.duration >= normalEnd.duration * 1.5, `${slowEnd.duration} vs ${normalEnd.duration}`);
    });
  } finally {
    staticServer.kill("SIGKILL");
  }
});
