// Real Chrome, real microphone capture path: Chrome's fake audio device plays a WAV file as the mic input.
// Flow: entry (e1) -> spoken correction "नहीं दो सौ" (n1) -> spoken yes (y1) -> payment (p1) -> balance question (q1).
// Audio is synthetic text-to-speech, so this proves the pipeline, not accuracy on real voices.
const puppeteer = require("puppeteer-core");
const BASE = process.env.BASE || "http://localhost:3000";
const OUT = process.env.OUT || "/tmp/shots";
const FAKE = __dirname + "/fake/";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const fs = require("fs"); fs.mkdirSync(OUT, { recursive: true });
async function session(file, fn) {
  const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: [
    "--no-sandbox", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
    "--use-file-for-fake-audio-capture=" + FAKE + file, "--autoplay-policy=no-user-gesture-required"] });
  const page = await b.newPage(); page.on("pageerror", (e) => console.log("PAGEERROR", e.message));
  await page.setViewport({ width: 700, height: 900 });
  await page.evaluateOnNewDocument(() => {
    window.__played = 0; const P = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () { this.addEventListener("ended", () => window.__played++); return P.apply(this, arguments); };
  });
  await page.goto(BASE);
  try { return await fn(page); } finally { await b.close(); }
}
const txt = (page, sel) => page.$eval(sel, (e) => e.innerText.replace(/\s+/g, " ").trim());
const waitFor = (page, fn, arg, ms = 40000) => page.waitForFunction(fn, { timeout: ms }, arg);
(async () => {
  // 1. spoken entry
  const id = await session("e1.wav", async (page) => {
    await page.click("#mic");
    await waitFor(page, () => !document.getElementById("draft").classList.contains("hidden"));
    await waitFor(page, () => window.__played > 0);
    console.log("1 HEARD :", await txt(page, "#heard")); console.log("1 DRAFT :", await txt(page, "#draftText"));
    console.log("1 read-back audio played:", await page.evaluate(() => window.__played));
    await page.screenshot({ path: OUT + "/1-entry-readback.png" });
    return page.evaluate(() => state.draftId);
  });
  // 2. spoken correction
  await session("n1.wav", async (page) => {
    await page.evaluate((id) => { state.draftId = id; }, id);
    await page.click("#mic");
    await waitFor(page, () => document.getElementById("draftText").textContent.includes("200"));
    await sleep(300);
    console.log("2 HEARD :", await txt(page, "#heard")); console.log("2 DRAFT :", await txt(page, "#draftText"));
    console.log("2 ledger empty before yes:", (await txt(page, "#ledger tbody")) === "");
    await page.screenshot({ path: OUT + "/2-spoken-correction.png" });
  });
  // 3. spoken yes saves
  await session("y1.wav", async (page) => {
    await page.evaluate((id) => { state.draftId = id; }, id);
    await page.click("#mic");
    await waitFor(page, () => document.getElementById("status").textContent.includes("✔"));
    await waitFor(page, () => window.__played > 0);
    console.log("3 HEARD :", await txt(page, "#heard")); console.log("3 ANSWER:", await txt(page, "#answer"));
    console.log("3 LEDGER:", await txt(page, "#ledger tbody"));
    await page.screenshot({ path: OUT + "/3-saved-after-yes.png" });
  });
  // 4. payment entry then confirm in the same page via the typed-free path: two sessions
  const pid = await session("p1.wav", async (page) => {
    await page.click("#mic"); await waitFor(page, () => !document.getElementById("draft").classList.contains("hidden"));
    console.log("4 HEARD :", await txt(page, "#heard")); console.log("4 DRAFT :", await txt(page, "#draftText"));
    return page.evaluate(() => state.draftId);
  });
  await session("y1.wav", async (page) => {
    await page.evaluate((id) => { state.draftId = id; }, pid); await page.click("#mic");
    await waitFor(page, () => document.getElementById("status").textContent.includes("✔"));
    console.log("4 ANSWER:", await txt(page, "#answer"));
  });
  // 5. spoken balance question
  await session("q1.wav", async (page) => {
    await page.click("#mic");
    await waitFor(page, () => document.getElementById("answer").textContent.length > 0);
    await waitFor(page, () => window.__played > 0);
    console.log("5 HEARD :", await txt(page, "#heard")); console.log("5 ANSWER:", await txt(page, "#answer"));
    await page.screenshot({ path: OUT + "/4-balance-question.png" });
  });
})().catch((e) => { console.log("FAIL", e.message); process.exit(1); });
