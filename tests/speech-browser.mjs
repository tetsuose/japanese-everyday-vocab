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

test("speakers are slow, a second click cancels, and one mark advances once", async () => {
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
          const tick = () => document.querySelector(".headword .speaker[data-say='word']") && document.querySelector(".forms .speaker") ? resolve(true) : setTimeout(tick, 50);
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
      await click(".headword .speaker[data-say='word']");
      await new Promise((resolve) => setTimeout(resolve, 40));
      await click(".example .speaker[data-say='sentence']");
      await new Promise((resolve) => setTimeout(resolve, 90));
      await click(".forms .form-item:nth-child(2) .speaker");
      await new Promise((resolve) => setTimeout(resolve, 80));

      const logged = await send("Runtime.evaluate", {
        expression: "JSON.stringify(window.__log)",
        returnByValue: true,
      });
      const events = JSON.parse(logged.result.value);
      const spoken = events.filter((event) => event.type === "speak");
      const near = (value, expected) => Math.abs(value - expected) < 0.02;
      assert.ok(spoken.length >= 3, JSON.stringify(spoken));
      assert.ok(spoken.every((event) => near(event.rate, 0.6)), JSON.stringify(spoken));
      assert.equal(spoken[0].text, "する");
      assert.equal(spoken[0].lang, "ja-JP");
      assert.ok(spoken[1].text.startsWith("夜、"));
      assert.equal(spoken[2].text, "します");
      const cancels = events.filter((event) => event.type === "cancel" && event.t < spoken[1].t);
      assert.ok(cancels.length >= 1);

      const marked = await send("Runtime.evaluate", {
        expression: `(() => {
          localStorage.setItem("seikatsu-jp-quiz-v1", "{\\"events\\":[]}");
          const prior = JSON.parse(localStorage.getItem("seikatsu-jp-progress-v1") || "{}");
          prior.j1578850 = "later";
          localStorage.setItem("seikatsu-jp-progress-v1", JSON.stringify(prior));
          const quizBefore = localStorage.getItem("seikatsu-jp-quiz-v1");
          const id = document.querySelector(".headword .speaker").dataset.word;
          const labels = [...document.querySelectorAll(".form-label")].map((node) => node.textContent);
          document.querySelector("[data-set='known']").click();
          document.querySelector("[data-set='known']").click();
          const progress = JSON.parse(localStorage.getItem("seikatsu-jp-progress-v1"));
          const next = document.querySelector(".headword .speaker").dataset.word;
          return {
            id,
            next,
            marked: progress[id],
            nextStatus: progress[next] || "",
            later: progress.j1578850,
            quizSame: localStorage.getItem("seikatsu-jp-quiz-v1") === quizBefore,
            buttons: [...document.querySelectorAll(".status-row button")].map((button) => button.textContent),
            labels,
          };
        })()`,
        returnByValue: true,
      });
      const result = marked.result.value;
      assert.equal(result.id, "j1157170");
      assert.notEqual(result.next, result.id);
      assert.equal(result.marked, "known");
      assert.equal(result.nextStatus, "");
      assert.equal(result.later, "later");
      assert.equal(result.quizSame, true);
      assert.deepEqual(result.buttons, ["认识了", "加入生词本"]);
      assert.deepEqual(result.labels, ["原形", "礼貌", "否定", "过去", "て形"]);
    });
  } finally {
    staticServer.kill("SIGKILL");
  }
});
