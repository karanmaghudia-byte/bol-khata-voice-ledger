// Typed fallback in a real Chrome page, no microphone at all: typed entry, typed yes, typed payment, typed yes, typed balance.
const puppeteer = require("puppeteer-core");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox", "--autoplay-policy=no-user-gesture-required"] });
  const p = await b.newPage(); await p.setViewport({ width: 700, height: 1000 }); p.on("pageerror", (e) => console.log("PAGEERROR", e.message));
  await p.goto(process.env.BASE || "http://localhost:3000");
  await p.evaluate(() => { document.getElementById("fallback").open = true; });
  const send = async (t) => { await p.type("#typedText", t); await p.keyboard.press("Enter"); };
  const txt = (s) => p.$eval(s, (e) => e.innerText.replace(/\s+/g, " ").trim());
  const wait = (fn) => p.waitForFunction(fn, { timeout: 30000 });
  await send("शर्मा जी ने डेढ़ सौ रुपये का सामान लिया उधार");
  await wait(() => !document.getElementById("draft").classList.contains("hidden"));
  console.log("typed entry -> draft:", await txt("#draftText"));
  console.log("ledger empty before yes:", (await txt("#ledger tbody")) === "");
  await send("हाँ"); await wait(() => document.getElementById("status").textContent.includes("✔"));
  console.log("typed yes ->", await txt("#answer"), "| ledger:", await txt("#ledger tbody"));
  await send("शर्मा जी ने सौ रुपये दिए"); await wait(() => document.getElementById("draftText").textContent.includes("जमा"));
  console.log("typed payment -> draft:", await txt("#draftText"));
  await send("हाँ"); await wait(() => document.getElementById("answer").textContent.includes("50"));
  console.log("typed yes ->", await txt("#answer"));
  await send("शर्मा जी का कितना बाकी है"); await wait(() => document.getElementById("answer").textContent.includes("बाकी"));
  console.log("typed balance ->", await txt("#answer"));
  await p.screenshot({ path: "/downloads/typed-fallback.png" });
  await b.close();
})().catch((e) => { console.log("FAIL", e.message); process.exit(1); });
