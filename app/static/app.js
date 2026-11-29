// Bol Khata front end: record with the mic, send to the offline recogniser, read back, confirm by voice.
if (location.search.includes("demo")) document.body.classList.add("demo");
const $ = (id) => document.getElementById(id);
const state = { draftId: null, busy: false };

function setStatus(t) { $("status").textContent = t; }
function setStep(n, done) { [1, 2, 3].forEach((i) => { const el = $("step" + i); el.classList.toggle("on", i === n && !done); el.classList.toggle("done", done || i < n); }); }
function show(id, on) { $(id).classList.toggle("hidden", !on); }

// ---------- speaking out loud ----------
// First choice: the built-in offline Hindi voice (server, no key), so every device speaks the same way.
// Second choice: the device's own Hindi voice. Last resort: the text stays on screen and the status says so.
let currentAudio = null;
async function speak(text) {
  if (!$("speak").checked || !text) return;
  try {
    const r = await fetch("/api/tts", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) });
    if (r.ok) {
      const url = URL.createObjectURL(await r.blob());
      if (currentAudio) currentAudio.pause();
      currentAudio = new Audio(url);
      await new Promise((resolve, reject) => { currentAudio.onended = resolve; currentAudio.onerror = reject; currentAudio.play().catch(reject); });
      URL.revokeObjectURL(url);
      return;
    }
  } catch (e) { /* fall through to the device voice */ }
  await new Promise((resolve) => {
    if (!("speechSynthesis" in window)) { setStatus("आवाज़ उपलब्ध नहीं: ऊपर लिखा पढ़िए। (No voice output on this device.)"); return resolve(); }
    try {
      speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text); u.lang = "hi-IN";
      const v = speechSynthesis.getVoices().find((x) => x.lang && x.lang.toLowerCase().startsWith("hi"));
      if (v) u.voice = v;
      u.onend = resolve; u.onerror = resolve;
      setTimeout(resolve, 2500 + text.length * 120);
      speechSynthesis.speak(u);
    } catch (e) { resolve(); }
  });
}

// ---------- recording with simple silence detection ----------
function floatTo16kWav(chunks, inRate) {
  let len = 0; chunks.forEach((c) => (len += c.length));
  const data = new Float32Array(len); let o = 0;
  chunks.forEach((c) => { data.set(c, o); o += c.length; });
  const ratio = inRate / 16000, outLen = Math.floor(data.length / ratio);
  const buf = new ArrayBuffer(44 + outLen * 2), v = new DataView(buf);
  const w = (p, s) => { for (let i = 0; i < s.length; i++) v.setUint8(p + i, s.charCodeAt(i)); };
  w(0, "RIFF"); v.setUint32(4, 36 + outLen * 2, true); w(8, "WAVEfmt "); v.setUint32(16, 16, true);
  v.setUint16(20, 1, true); v.setUint16(22, 1, true); v.setUint32(24, 16000, true); v.setUint32(28, 32000, true);
  v.setUint16(32, 2, true); v.setUint16(34, 16, true); w(36, "data"); v.setUint32(40, outLen * 2, true);
  for (let i = 0; i < outLen; i++) {
    const a = Math.floor(i * ratio), b = Math.max(a + 1, Math.floor((i + 1) * ratio));
    let s = 0; for (let j = a; j < b && j < data.length; j++) s += data[j];
    const x = Math.max(-1, Math.min(1, s / (b - a)));
    v.setInt16(44 + i * 2, x < 0 ? x * 0x8000 : x * 0x7fff, true);
  }
  return new Blob([buf], { type: "audio/wav" });
}

async function recordUtterance() {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    throw new Error("Microphone needs https or localhost. Open http://localhost:3000, or use the typed fallback below.");
  }
  const stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } });
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  await ctx.resume();
  const src = ctx.createMediaStreamSource(stream);
  const proc = ctx.createScriptProcessor(4096, 1, 1);
  const chunks = []; let noise = 0.004, started = false, lastVoice = 0, t0 = performance.now(), n = 0;
  return new Promise((resolve) => {
    const finish = () => {
      proc.disconnect(); src.disconnect(); stream.getTracks().forEach((t) => t.stop()); ctx.close();
      $("levelbar").style.width = "0";
      resolve(started ? floatTo16kWav(chunks, ctx.sampleRate) : null);
    };
    proc.onaudioprocess = (e) => {
      const x = new Float32Array(e.inputBuffer.getChannelData(0)); // copy
      let s = 0; for (let i = 0; i < x.length; i++) s += x[i] * x[i];
      const rms = Math.sqrt(s / x.length), now = performance.now();
      $("levelbar").style.width = Math.min(100, rms * 600) + "%";
      if (n++ < 3) noise = Math.max(noise, rms); // calibrate on the first ~250 ms
      const loud = rms > Math.max(0.012, noise * 2.5);
      if (loud) { if (!started) { started = true; chunks.push(...[]); } lastVoice = now; }
      if (started) chunks.push(x);
      else if (chunks.length < 4) chunks.push(x); // keep a little lead-in
      if (started && now - lastVoice > 1100) finish();
      else if (!started && now - t0 > 7000) finish();
      else if (now - t0 > 12000) finish();
    };
    src.connect(proc); proc.connect(ctx.destination);
  });
}

function browserRecognise() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  return new Promise((resolve, reject) => {
    if (!SR) return reject(new Error("This browser has no built-in speech recognition. Use the offline engine."));
    const r = new SR(); r.lang = "hi-IN"; r.interimResults = false; r.maxAlternatives = 1;
    r.onresult = (e) => resolve(e.results[0][0].transcript);
    r.onerror = (e) => reject(new Error("Browser speech error: " + e.error));
    r.onnomatch = () => resolve(""); r.onend = () => resolve("");
    r.start();
  });
}

async function listen() {
  const eng = $("engine").value;
  $("mic").classList.add("live");
  try {
    if (eng === "browser") return await browserRecognise();
    const wav = await recordUtterance();
    if (!wav) return "";
    setStatus("समझ रहा हूँ… (working)");
    const r = await fetch("/api/stt?lang=" + (eng === "server-en" ? "en" : "hi"), { method: "POST", body: wav, headers: { "Content-Type": "audio/wav" } });
    const j = await r.json();
    if (!r.ok) throw new Error(j.error || "speech error");
    return j.text;
  } finally { $("mic").classList.remove("live"); }
}

// ---------- the conversation ----------
async function post(url, body) {
  const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  return { status: r.status, json: await r.json() };
}

function showDraft(d) {
  state.draftId = d.draft_id; setStep(2);
  $("draftText").textContent = d.readback;
  show("draft", true); show("answer", false);
}

async function handleEntry(text) {
  $("heard").textContent = text ? "सुना: " + text : "";
  if (!text) { setStatus("कुछ सुनाई नहीं दिया। फिर से माइक दबाइए। (Heard nothing, try again.)"); return; }
  const { json } = await post("/api/parse", { text });
  if (json.draft_id) {
    showDraft(json);
    setStatus("सुनिए और बताइए: हाँ या नहीं");
    await speak(json.readback);
    return confirmByVoice();
  }
  if (json.balance) { show("draft", false); $("answer").textContent = json.say; show("answer", true); setStatus("बाकी बताया गया।"); return speak(json.say); }
  setStatus(json.ask || "फिर से बोलिए।"); show("draft", false);
  await speak(json.ask || "");
}

async function confirmByVoice() {
  try {
    setStep(3); setStatus("हाँ या नहीं बोलिए… (listening)");
    const text = await listen();
    $("heard").textContent = text ? "सुना: " + text : "";
    if (!text) { setStatus("जवाब नहीं सुना। नीचे बटन दबाइए या माइक दबाकर बोलिए।"); return; }
    await handleReply(text);
  } catch (e) { setStatus(e.message); }
}

async function handleReply(text) {
  const { status, json } = await post(`/api/draft/${state.draftId}/reply`, { text });
  if (status === 404) { setStatus("यह एंट्री पहले ही सेव हो चुकी है।"); show("draft", false); return; }
  if (json.saved) { state.draftId = null; show("draft", false); $("answer").textContent = json.say; show("answer", true); setStatus("सेव हो गया ✔"); setStep(3, true); refreshLedger(); return speak(json.say); }
  if (json.draft_id && json.readback && !json.unclear) { showDraft(json); setStatus("बदल दिया। फिर से सुनिए।"); await speak(json.readback); return confirmByVoice(); }
  if (json.discarded) { state.draftId = null; show("draft", false); setStatus(json.say); return speak(json.say); }
  setStatus(json.say); await speak(json.say); return confirmByVoice();
}

async function onMic() {
  if (state.busy) return; state.busy = true;
  try {
    if (state.draftId) { await confirmByVoice(); return; }
    show("answer", false); setStep(1);
    setStatus("बोलिए… (listening)");
    const text = await listen();
    await handleEntry(text);
  } catch (e) { setStatus(e.message); } finally { state.busy = false; }
}

async function refreshLedger() {
  const j = await (await fetch("/api/ledger")).json();
  const tb = $("ledger").querySelector("tbody"); tb.innerHTML = "";
  j.customers.forEach((c) => {
    const tr = document.createElement("tr"), a = document.createElement("td"), b = document.createElement("td");
    const av = document.createElement("span"); av.className = "av"; av.textContent = [...c.name][0] || "?";
    a.append(av, document.createTextNode(c.name)); b.textContent = c.balance; tr.append(a, b); tb.appendChild(tr);
  });
  $("emptyNote").classList.toggle("hidden", j.customers.length > 0);
  $("recent").innerHTML = "";
  j.recent.forEach((r) => { const li = document.createElement("li"); li.className = r.kind === "credit" ? "credit" : "pay"; li.textContent = `${r.name}: ${r.kind === "credit" ? "उधार" : "जमा"} ₹${r.amount}`; $("recent").appendChild(li); });
}

$("mic").addEventListener("click", onMic);
$("yes").addEventListener("click", () => state.draftId && handleReply("हाँ"));
$("no").addEventListener("click", async () => { if (!state.draftId) return; await post(`/api/draft/${state.draftId}/discard`, {}); state.draftId = null; show("draft", false); setStatus("रद्द किया। फिर से बोलिए।"); });
$("typed").addEventListener("submit", async (e) => { e.preventDefault(); const t = $("typedText").value; $("typedText").value = ""; state.draftId ? await handleReply(t) : await handleEntry(t); });
if ("speechSynthesis" in window) speechSynthesis.getVoices();
refreshLedger();
