import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import http from "node:http";
import test from "node:test";

const PORT = 8773;
const DEBUG_PORT = 9273;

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
    `--user-data-dir=/tmp/seikatsu-alt-chrome-${process.pid}`,
    `--remote-debugging-port=${DEBUG_PORT}`,
    "about:blank",
  ], { stdio: "ignore" });
  try {
    let version;
    for (let i = 0; i < 40; i += 1) {
      try {
        version = await getJson(`http://127.0.0.1:${DEBUG_PORT}/json/version`);
        break;
      } catch {
        await new Promise((resolve) => setTimeout(resolve, 150));
      }
    }
    if (!version) throw new Error("Chrome debugging port did not open");
    const pages = await getJson(`http://127.0.0.1:${DEBUG_PORT}/json/list`);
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

function measureExpression() {
  return `(() => {
    const px = (el) => el ? parseFloat(getComputedStyle(el).fontSize) : null;
    const box = (el) => {
      if (!el) return null;
      const r = el.getBoundingClientRect();
      return { top: r.top, bottom: r.bottom, left: r.left, right: r.right, width: r.width, height: r.height };
    };
    const alt = document.querySelector(".alt-write");
    const yomi = [...(alt ? alt.querySelectorAll(".yomi") : [])];
    const bases = yomi.map((node) => node.querySelector(".base"));
    const romas = yomi.map((node) => node.querySelector(".roma"));
    const kanas = yomi.map((node) => node.querySelector(".kana"));
    const label = alt ? alt.querySelector(".alt-label") : null;
    const sibling = document.querySelector(".meta-row .tag:not(.alt-write)");
    const head = document.querySelector(".headword .yomi .base");
    const example = document.querySelector(".example .ja .yomi .base");
    const form = document.querySelector(".form-line .yomi .base");
    const formWord = document.querySelector(".form-word");
    const card = document.querySelector(".card");
    const meta = document.querySelector(".meta-row");
    const buttons = [...document.querySelectorAll(".status-row button, .card-nav button, .actions button, button")].map((node) => node.textContent.trim()).filter(Boolean);
    return {
      word: document.querySelector(".headword") ? document.querySelector(".headword").innerText.replace(/\\s+/g, "") : "",
      label: label ? label.textContent : "",
      bases: bases.map((node) => node.textContent),
      romas: romas.map((node) => node.textContent),
      kanas: kanas.map((node) => node.textContent),
      font: {
        label: px(label),
        bases: bases.map(px),
        romas: romas.map(px),
        kanas: kanas.map(px),
        sibling: px(sibling),
        head: px(head),
        example: px(example),
        form: px(form),
      },
      box: {
        label: box(label),
        bases: bases.map(box),
        romas: romas.map(box),
        kanas: kanas.map(box),
        alt: box(alt),
        meta: box(meta),
      },
      rects: {
        alt: alt ? alt.getClientRects().length : 0,
        body: alt ? alt.querySelector(".alt-body").getClientRects().length : 0,
      },
      overflow: {
        doc: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        card: card ? card.scrollWidth - card.clientWidth : null,
        meta: meta ? meta.scrollWidth - meta.clientWidth : null,
        alt: alt && meta ? alt.scrollWidth - meta.clientWidth : null,
      },
      formNowrap: formWord ? getComputedStyle(formWord).flexWrap : "",
      formBaseBottoms: formWord ? [...formWord.querySelectorAll(".base, .plain")].map((node) => node.getBoundingClientRect().bottom) : [],
      speakers: {
        word: Boolean(document.querySelector(".headword .speaker[data-say='word']")),
        sentence: Boolean(document.querySelector(".example .speaker")),
        form: document.querySelectorAll(".forms .speaker[data-speak]").length,
      },
      style: alt ? {
        bg: getComputedStyle(alt).backgroundColor,
        radius: getComputedStyle(alt).borderRadius,
        wrap: getComputedStyle(alt).flexWrap,
        inMeta: Boolean(alt.closest(".meta-row")),
        siblingRadius: sibling ? getComputedStyle(sibling).borderRadius : "",
      } : null,
      buttons,
    };
  })()`;
}

function assertGeometry(data, viewport) {
  assert.equal(data.label, "也写");
  assert.deepEqual(data.bases, ["無", "い"]);
  assert.deepEqual(data.romas, ["na", "i"]);
  assert.deepEqual(data.kanas, ["な", ""]);
  assert.ok(data.word.includes("ない"), data.word);
  const same = [data.font.label, ...data.font.bases, ...data.font.romas, ...data.font.kanas];
  for (const size of same) assert.ok(Math.abs(size - 14) < 0.2, `${viewport} alt ${size}`);
  assert.ok(Math.abs(data.font.sibling - 12) < 0.2, `${viewport} tag ${data.font.sibling}`);
  assert.equal(data.style.inMeta, false);
  assert.equal(data.style.wrap, "nowrap");
  assert.equal(data.style.radius, "0px");
  assert.ok(data.style.bg === "rgba(0, 0, 0, 0)" || data.style.bg === "transparent", data.style.bg);
  assert.equal(data.style.siblingRadius, "999px");
  assert.ok(data.font.head > 40, `${viewport} head ${data.font.head}`);
  assert.ok(Math.abs(data.font.example - 22) < 0.2, data.font.example);
  assert.ok(Math.abs(data.font.form - 22) < 0.2, data.font.form);
  const bottoms = [data.box.label.bottom, ...data.box.bases.map((item) => item.bottom)];
  const bottomSpread = Math.max(...bottoms) - Math.min(...bottoms);
  assert.ok(bottomSpread <= 1, `${viewport} baseline ${bottomSpread}`);
  const romaSpread = Math.max(...data.box.romas.map((item) => item.top)) - Math.min(...data.box.romas.map((item) => item.top));
  const kanaSpread = Math.max(...data.box.kanas.map((item) => item.top)) - Math.min(...data.box.kanas.map((item) => item.top));
  const kanaHeight = Math.max(...data.box.kanas.map((item) => item.height)) - Math.min(...data.box.kanas.map((item) => item.height));
  assert.ok(romaSpread <= 1, `${viewport} roma ${romaSpread}`);
  assert.ok(kanaSpread <= 1, `${viewport} kana ${kanaSpread}`);
  assert.ok(kanaHeight <= 1, `${viewport} kana height ${kanaHeight}`);
  assert.ok(data.box.kanas[1].height > 8, data.box.kanas[1].height);
  assert.ok(data.box.romas[0].bottom <= data.box.kanas[0].top + 1);
  assert.ok(data.box.kanas[0].bottom <= data.box.bases[0].top + 1);
  assert.equal(data.rects.alt, 1);
  assert.equal(data.rects.body, 1);
  assert.ok(data.overflow.doc <= 1, data.overflow.doc);
  assert.ok(data.overflow.card <= 1, data.overflow.card);
  assert.ok(data.overflow.meta <= 1, data.overflow.meta);
  assert.ok(data.overflow.alt <= 1, data.overflow.alt);
  assert.equal(data.formNowrap, "nowrap");
  if (data.formBaseBottoms.length > 1) {
    const spread = Math.max(...data.formBaseBottoms) - Math.min(...data.formBaseBottoms);
    assert.ok(spread <= 1, `${viewport} form ${spread}`);
  }
  assert.equal(data.speakers.word, true);
  assert.equal(data.speakers.sentence, true);
  assert.ok(data.speakers.form >= 1);
  assert.ok(data.buttons.includes("认识了"));
  assert.ok(data.buttons.includes("加入生词本"));
  assert.equal(data.buttons.includes("清除标记"), false);
  assert.equal(data.buttons.includes("慢一点"), false);
}

test("ない alternate writing matches the metadata size on desktop and a 390px screen", async () => {
  const staticServer = spawn("python3", ["-m", "http.server", String(PORT), "--bind", "127.0.0.1"], {
    cwd: new URL("../web", import.meta.url),
    stdio: "ignore",
  });
  try {
    await waitForServer();
    await withChrome(async (send) => {
      await send("Page.navigate", { url: `http://127.0.0.1:${PORT}/` });
      await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 900, deviceScaleFactor: 1, mobile: false });
      await send("Runtime.evaluate", {
        expression: `new Promise((resolve) => {
          const tick = () => document.querySelector("#q") && document.querySelector(".forms") ? resolve(true) : setTimeout(tick, 50);
          tick();
        })`,
        awaitPromise: true,
      });
      await send("Runtime.evaluate", {
        expression: `(() => {
          const q = document.querySelector("#q");
          q.value = "ない";
          q.dispatchEvent(new Event("input", { bubbles: true }));
          return true;
        })()`,
      });
      await send("Runtime.evaluate", {
        expression: `new Promise((resolve) => {
          const tick = () => {
            const alt = document.querySelector(".alt-write");
            const head = document.querySelector(".headword");
            if (alt && head && head.innerText.includes("ない")) resolve(true);
            else setTimeout(tick, 50);
          };
          tick();
        })`,
        awaitPromise: true,
      });
      mkdirSync("/opt/cursor/artifacts", { recursive: true });
      const shots = [];
      async function captureCard(file) {
        await send("Runtime.evaluate", {
          expression: `(() => {
            const card = document.querySelector(".card");
            const y = window.scrollY + card.getBoundingClientRect().top - 12;
            window.scrollTo(0, Math.max(0, y));
            return true;
          })()`,
        });
        const shot = await send("Page.captureScreenshot", { format: "png" });
        writeFileSync(file, Buffer.from(shot.data, "base64"));
      }
      for (const viewport of [
        { name: "desktop", width: 1280, height: 1400, mobile: false, file: "/opt/cursor/artifacts/alt-write-desktop-nai.png" },
        { name: "narrow", width: 390, height: 1200, mobile: true, file: "/opt/cursor/artifacts/alt-write-mobile-nai.png" },
        { name: "wrap", width: 280, height: 1200, mobile: true, file: "/opt/cursor/artifacts/alt-write-wrap-nai.png" },
      ]) {
        await send("Emulation.setDeviceMetricsOverride", {
          width: viewport.width,
          height: viewport.height,
          deviceScaleFactor: 1,
          mobile: viewport.mobile,
        });
        await send("Runtime.evaluate", {
          expression: `document.querySelector(".card").scrollIntoView({ block: "start" })`,
        });
        const measured = await send("Runtime.evaluate", { expression: measureExpression(), returnByValue: true });
        if (measured.exceptionDetails) throw new Error(JSON.stringify(measured.exceptionDetails));
        const data = measured.result.value;
        assertGeometry(data, viewport.name);
        if (viewport.name === "desktop") assert.ok(data.font.head >= 80, data.font.head);
        if (viewport.name === "narrow" || viewport.name === "wrap") assert.ok(data.font.head <= 52 && data.font.head >= 47, data.font.head);
        if (viewport.name === "wrap") {
          assert.equal(data.rects.alt, 1);
          assert.ok(data.box.alt.width < viewport.width - 24, data.box.alt.width);
          assert.ok(data.box.alt.height < 70 && data.box.alt.height > 36, data.box.alt.height);
        }
        await captureCard(viewport.file);
        if (viewport.name === "desktop" || viewport.name === "narrow") {
          const crop = await send("Runtime.evaluate", {
            expression: `(() => {
              const alt = document.querySelector(".alt-write");
              alt.scrollIntoView({ block: "center" });
              const r = alt.getBoundingClientRect();
              const pad = 8;
              return { x: Math.max(0, r.x - pad), y: Math.max(0, r.y - pad), width: Math.min(r.width + pad * 2, ${viewport.width} - Math.max(0, r.x - pad)), height: r.height + pad * 2 };
            })()`,
            returnByValue: true,
          });
          const tight = await send("Page.captureScreenshot", { format: "png", clip: { ...crop.result.value, scale: 1 } });
          const tightFile = viewport.name === "desktop"
            ? "/opt/cursor/artifacts/alt-write-after-desktop.png"
            : "/opt/cursor/artifacts/alt-write-after-mobile.png";
          writeFileSync(tightFile, Buffer.from(tight.data, "base64"));
        }
        shots.push({ name: viewport.name, font: data.font, overflow: data.overflow, box: data.box, style: data.style });
      }

      async function openQuery(query, ready) {
        await send("Runtime.evaluate", {
          expression: `(() => {
            const q = document.querySelector("#q");
            q.value = ${JSON.stringify(query)};
            q.dispatchEvent(new Event("input", { bubbles: true }));
            window.scrollTo(0, 0);
            return true;
          })()`,
        });
        const readyCard = await send("Runtime.evaluate", {
          expression: `new Promise((resolve) => {
            const started = Date.now();
            const tick = () => {
              const head = document.querySelector(".headword");
              const gloss = document.querySelector(".gloss");
              const headText = head ? [...head.querySelectorAll(".base, .plain")].map((node) => node.textContent).join("") : "";
              const text = headText + (gloss ? gloss.textContent : "");
              if (head && gloss && ${JSON.stringify(ready)}.every((part) => text.includes(part))) resolve(text);
              else if (Date.now() - started > 4000) resolve("TIMEOUT " + text + " q=" + ((document.querySelector("#q") || {}).value || ""));
              else setTimeout(tick, 40);
            };
            tick();
          })`,
          awaitPromise: true,
          returnByValue: true,
        });
        if (String(readyCard.result.value).startsWith("TIMEOUT")) throw new Error(readyCard.result.value);
      }
      const factsExpression = `(() => {
        const te = [...document.querySelectorAll(".form-item")].find((node) => node.querySelector(".form-label") && node.querySelector(".form-label").textContent === "て形");
        const px = (el) => el ? parseFloat(getComputedStyle(el).fontSize) : null;
        const alt = document.querySelector(".alt-write");
        return {
          gloss: document.querySelector(".gloss") ? document.querySelector(".gloss").textContent : "",
          example: document.querySelector(".example .ja") ? [...document.querySelectorAll(".example .ja .base, .example .ja .plain")].map((node) => node.textContent).join("") : "",
          teUsage: te ? te.querySelector(".form-usage").textContent : "",
          teSample: te ? [...te.querySelectorAll(".form-sample .base, .form-sample .plain")].map((node) => node.textContent).join("") : "",
          teZh: te ? te.querySelector(".form-sample .zh").textContent : "",
          overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
          formBase: px(document.querySelector(".form-line .yomi .base")),
          head: px(document.querySelector(".headword .yomi .base")),
          altBase: alt ? px(alt.querySelector(".base")) : null,
          altLabel: alt ? px(alt.querySelector(".alt-label")) : null,
          buttons: [...document.querySelectorAll("button")].map((node) => node.textContent.trim()),
        };
      })()`;
      async function facts() {
        const measured = await send("Runtime.evaluate", { expression: factsExpression, returnByValue: true });
        if (measured.exceptionDetails) throw new Error(JSON.stringify(measured.exceptionDetails));
        return measured.result.value;
      }
      async function shoot(file, height) {
        await send("Emulation.setDeviceMetricsOverride", { width: 1280, height, deviceScaleFactor: 1, mobile: false });
        await captureCard(file);
      }

      await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 900, deviceScaleFactor: 1, mobile: false });
      await openQuery("ある", ["ある", "有"]);
      let card = await facts();
      assert.equal(card.teZh, "桌上有书，所以能看。");
      assert.ok(card.teSample.includes("机の上に本があって"));
      assert.ok(card.teUsage.includes("东西或事情"));
      assert.ok(card.example.includes("あります"));
      assert.ok(Math.abs(card.formBase - 22) < 0.2, card.formBase);
      assert.ok(card.head >= 80, card.head);
      assert.ok(card.overflow <= 1, card.overflow);
      await shoot("/opt/cursor/artifacts/contrast-desktop-aru.png", 1500);

      await openQuery("いる", ["いる", "人或动物"]);
      card = await facts();
      assert.equal(card.teZh, "猫在房间里，所以放心了。");
      assert.ok(card.teSample.includes("猫が部屋にいて"));
      assert.ok(card.example.includes("います"));
      assert.notEqual(card.teZh, "桌上有书，所以能看。");
      assert.equal(card.altLabel, 14);
      assert.equal(card.altBase, 14);
      assert.ok(card.buttons.includes("认识了") && card.buttons.includes("加入生词本"));
      await shoot("/opt/cursor/artifacts/contrast-desktop-iru.png", 1500);

      await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 900, deviceScaleFactor: 1, mobile: true });
      card = await facts();
      assert.equal(card.teZh, "猫在房间里，所以放心了。");
      assert.ok(card.overflow <= 1, card.overflow);
      assert.ok(card.head >= 47 && card.head <= 52, card.head);
      await captureCard("/opt/cursor/artifacts/contrast-mobile-iru.png");

      await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1100, deviceScaleFactor: 1, mobile: false });
      await openQuery("要る", ["要る", "需要"]);
      card = await facts();
      assert.ok(card.example.includes("パスポートが要ります"));
      assert.equal(card.example.includes("猫"), false);
      assert.ok(card.teSample.includes("要って"));
      assert.equal(card.teZh, "还需要时间，今天完不成。");
      await send("Runtime.evaluate", { expression: `document.querySelector("[data-list='extended']").click()` });
      await openQuery("射る", ["射る", "射"]);
      card = await facts();
      assert.ok(card.example.includes("弓で的を射ます"));
      assert.equal(card.teZh, "射完靶之后把弓放下了。");
      assert.ok(card.teSample.includes("射てから"));
      await openQuery("会う", ["会う", "见面"]);
      card = await facts();
      assert.equal(card.teZh, "见完朋友再回去了。");
      assert.ok(card.teSample.includes("会ってから"));
      await openQuery("合う", ["合う", "合适"]);
      card = await facts();
      assert.equal(card.teZh, "尺码合适了才买的。");
      await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 1100, deviceScaleFactor: 1, mobile: false });
      await openQuery("する", ["する", "做"]);
      card = await facts();
      assert.ok(card.example.includes("宿題をします"));
      assert.ok(card.gloss.includes("做"));
      const polite = await send("Runtime.evaluate", {
        expression: `(() => {
          const say = document.querySelector(".say-line");
          const labels = [...document.querySelectorAll(".form-label")].map((node) => node.textContent);
          const nai = [...document.querySelectorAll(".form-item")].find((node) => (node.querySelector(".form-label") || {}).textContent === "否定");
          return {
            say: say ? say.innerText.replace(/\\s+/g, "") : "",
            sayBase: say ? parseFloat(getComputedStyle(say.querySelector(".base")).fontSize) : 0,
            labels,
            naiZh: nai && nai.querySelector(".zh") ? nai.querySelector(".zh").textContent : "",
            primary: Boolean(document.querySelector(".form-item.is-primary")),
          };
        })()`,
        returnByValue: true,
      });
      const spoken = polite.result.value;
      assert.ok(spoken.say.includes("します"), spoken.say);
      assert.ok(spoken.sayBase > 24 && spoken.sayBase < 40, spoken.sayBase);
      assert.equal(spoken.labels[0], "礼貌 · 开口");
      assert.ok(spoken.labels.includes("原形"));
      assert.equal(spoken.naiZh, "晚上不做作业。");
      assert.equal(spoken.primary, true);
      await shoot("/opt/cursor/artifacts/polite-desktop-suru.png", 1100);
      await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 900, deviceScaleFactor: 1, mobile: true });
      card = await facts();
      assert.ok(card.overflow <= 1, card.overflow);
      await captureCard("/opt/cursor/artifacts/polite-mobile-suru.png");
      await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 900, deviceScaleFactor: 1, mobile: false });
      await openQuery("学生", ["学生", "学生"]);
      card = await facts();
      assert.ok(card.example.includes("学生です"));
      assert.equal(card.example.includes("ます"), false);
      await openQuery("寒い", ["寒い", "冷"]);
      card = await facts();
      assert.ok(card.example.includes("寒いです"));
      assert.equal(card.example.includes("ます"), false);
      shots.push({ contrasts: true });
      writeFileSync("/tmp/alt-write-measure.json", JSON.stringify(shots, null, 2));
    });
  } finally {
    staticServer.kill("SIGKILL");
  }
});
