// main.js: the page.  Boots a disc on the Electron (elkplayer.mjs on elkweb.wasm) at real time, 50 fields a second.
//   demo (the default): disc/playback.ssd, the automatic playthrough.  The disc boots through the title and the menu as the plain disc
//     does, and starts the game by itself (an OS timer types "0"); a key before that disarms it (no playback).  The disc's own reader (web/playback/reader.6502, in two sideways RAM
//     banks) replays the recorded keys; the emulated keyboard is empty unless you press keys.  The reader sees a key down and
//     hands the game over within about two game loops; from then on the keyboard drives.  The bar shows the reader's mode byte.
//   play (?play): disc/exile-electron.ssd, fin40's ordinary disc.
// Sound starts at the first click or key (browsers allow audio only after a gesture); a click does not take over.
import ElkModule from "./elkweb.mjs";
import { loadElk, EK, CAUSES, ACTIVE_W, ACTIVE_H, FRAME_W } from "./elkplayer.mjs";

const PLAY = new URLSearchParams(location.search).has("play");
document.getElementById(PLAY ? "m-play" : "m-demo").classList.add("on");
const statusEl = document.getElementById("status"), detailEl = document.getElementById("detail"), soundEl = document.getElementById("sound");
const BAR = 32;
const canvas = document.getElementById("screen"), ctx = canvas.getContext("2d");
const off = document.createElement("canvas"); off.width = ACTIVE_W; off.height = ACTIVE_H; const offc = off.getContext("2d"); const img = offc.createImageData(ACTIVE_W, ACTIVE_H);

const fetchBytes = async (u) => { const r = await fetch(u); if (!r.ok) throw new Error(`${u}: ${r.status}`); return new Uint8Array(await r.arrayBuffer()); };
const files = { os: await fetchBytes("roms/os.rom"), basic: await fetchBytes("roms/basic.rom"), dfs: await fetchBytes("roms/dfs.rom"),
  disc: await fetchBytes(PLAY ? "disc/exile-electron.ssd" : "disc/playback.ssd") };
const elk = await loadElk(ElkModule, {});
elk.bootDisc(files);

// ---- the indicator: the reader's mode byte (0 playing; 1, 2 handing over; 3 handed over) and its cause
let shown = "";
function indicator() {
  let cls, text, detail;
  if (PLAY) { cls = "you"; text = "you have control"; detail = "fin40's disc (exile-electron.ssd)"; }
  else {
    const d = elk.demoState();
    if (d.state === "loading") { cls = ""; text = "loading"; detail = "booting"; }
    else if (d.state === "armed") { cls = "demo"; text = "playthrough"; detail = "the game will start by itself and play: press any key to have the menu and the game yourself"; }
    else if (d.state === "declined") { cls = "you"; text = "you have control"; detail = "a key was pressed before the game started: no playback"; }
    else if (d.state === "demo") { cls = "demo"; text = "playthrough"; detail = "the recorded playthrough: press any key to take control"; }
    else { cls = "you"; text = "you have control"; detail = `taken over: ${CAUSES[d.cause] || "cause " + d.cause}`; }
  }
  const k = cls + text + detail; if (k === shown) return; shown = k;
  statusEl.className = cls; statusEl.textContent = text; detailEl.textContent = detail;
}
window.__exile = { elk, play: PLAY, reader: () => elk.readerState(), demo: () => elk.demoState(), audio: () => (actx ? actx.state : "none") };

// ---- sound: an AudioWorklet fed with the speaker's samples (a ScriptProcessor where there is no worklet); made on load,
// suspended until a gesture in most browsers; every click or key resumes it
let actx = null, anode = null, audioStarting = null, sp = null, audioEnergy = 0, audioSamples = 0;
const spq = []; let spOff = 0, spQueued = 0, spLast = 0;
function makeScriptProcessor(a) {
  const n = a.createScriptProcessor(1024, 0, 2), max = a.sampleRate * 0.2, target = a.sampleRate * 0.06;
  n.onaudioprocess = (ev) => {
    const L = ev.outputBuffer.getChannelData(0), R = ev.outputBuffer.getChannelData(1); let i = 0;
    while (spQueued > max && spq.length > 1) { const x = spq.shift(); spQueued -= x.length - spOff; spOff = 0; if (spQueued <= target) break; }
    while (i < L.length && spq.length) { const b = spq[0], k = Math.min(L.length - i, b.length - spOff);
      for (let j = 0; j < k; j++) L[i + j] = b[spOff + j] * 0.5; i += k; spOff += k; spQueued -= k; spLast = L[i - 1];
      if (spOff >= b.length) { spq.shift(); spOff = 0; } }
    for (; i < L.length; i++) { spLast *= 0.995; L[i] = spLast; }
    R.set(L);
  };
  n.connect(a.destination); return n;
}
function startAudio() {
  if (actx) { if (actx.state !== "running") actx.resume().catch(() => {}); return; }   // (called in the gesture itself: Safari needs that)
  if (audioStarting) { audioStarting.then(() => { if (actx && actx.state !== "running") actx.resume().catch(() => {}); }); return; }
  let a; try { a = new (window.AudioContext || window.webkitAudioContext)({ latencyHint: "interactive" }); } catch (e) { console.warn("no sound:", e); return; }
  a.resume().catch(() => {});
  audioStarting = (async () => {
    try {
      if (a.audioWorklet) { await a.audioWorklet.addModule("audio-worklet.js");
        const n = new AudioWorkletNode(a, "elk-audio", { outputChannelCount: [2] }); n.connect(a.destination); n.port.postMessage({ vol: 0.5 }); anode = n; }
      else sp = makeScriptProcessor(a);
    } catch (e) { console.warn("worklet failed, using a ScriptProcessor:", e); sp = makeScriptProcessor(a); }
    elk.audio_rate(a.sampleRate); elk.takeAudio(); actx = a;
  })();
}
function pumpAudio() {
  const s = elk.takeAudio(); soundEl.textContent = actx && actx.state === "running" ? "" : "click or press a key for sound";
  if (!actx || actx.state !== "running" || !s.length) return;
  const f = new Float32Array(s.length); for (let i = 0; i < s.length; i++) { f[i] = s[i] / 32768; audioEnergy += Math.abs(f[i]); } audioSamples += s.length;
  if (anode) anode.port.postMessage(f, [f.buffer]); else if (sp) { spq.push(f); spQueued += f.length; }
}
window.__exile.audioPath = () => (anode ? "worklet" : sp ? "scriptprocessor" : "none");
window.__exile.audioEnergy = () => audioEnergy; window.__exile.audioSamples = () => audioSamples;
startAudio();

// ---- the picture: the active area (640 x 256) in PAL's shape (52 us of line by 288 lines is 4:3), as large as the window allows
const ASPECT = (40 / 52 * 4) / (256 / 288 * 3);
function fit() {
  const W = window.innerWidth, H = window.innerHeight - BAR; let h = H, w = h * ASPECT; if (w > W) { w = W; h = w / ASPECT; }
  const dpr = window.devicePixelRatio || 1;
  canvas.style.width = `${w}px`; canvas.style.height = `${h}px`; canvas.style.left = `${(W - w) / 2}px`; canvas.style.top = `${BAR + (H - h) / 2}px`;
  canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); ctx.imageSmoothingEnabled = false;
}
window.addEventListener("resize", fit); fit();
function draw() {
  const fr = elk.frameView(), d = img.data;
  for (let y = 0; y < ACTIVE_H; y++) d.set(fr.subarray(y * FRAME_W * 4, y * FRAME_W * 4 + ACTIVE_W * 4), y * ACTIVE_W * 4);
  offc.putImageData(img, 0, 0); ctx.imageSmoothingEnabled = false; ctx.drawImage(off, 0, 0, canvas.width, canvas.height);
}

// ---- the keyboard (by place: KeyboardEvent.code).  Keys go to the emulated keyboard as they are; in the demo the reader sees
// them and hands over; during the title and the menu a key disarms the demo (no playback).  (Keys pressed while the playback image is
// still loading, before it is armed, are not passed on, so a key cannot upset the boot.)
const KEYMAP = { Space: "SPACE", Enter: "RETURN", NumpadEnter: "RETURN", Backspace: "DELETE", Delete: "DELETE", Escape: "ESCAPE",
  ShiftLeft: "SHIFT", ShiftRight: "SHIFT", ControlLeft: "CONTROL", ControlRight: "CONTROL", CapsLock: "FUNC", AltLeft: "FUNC", AltRight: "FUNC",
  ArrowLeft: "LEFT", ArrowRight: "RIGHT", ArrowUp: "UP", ArrowDown: "DOWN", Minus: "MINUS", Semicolon: "SEMICOLON", Quote: "COLON",
  Comma: "COMMA", Period: "FULLSTOP", Slash: "SLASH", Tab: "COPY", End: "COPY", F12: "BREAK", Pause: "BREAK",
  F1: "1", F2: "2", F3: "3", F4: "4", F5: "5", F6: "6", F7: "7", F8: "8", F9: "9", F10: "0" };
for (let c = 65; c <= 90; c++) KEYMAP["Key" + String.fromCharCode(c)] = String.fromCharCode(c);
for (let d = 0; d <= 9; d++) { KEYMAP["Digit" + d] = String(d); KEYMAP["Numpad" + d] = String(d); }
const held = new Map(), downAt = new Map(), lateUp = new Set();
// (a key stays down for at least 4 fields, so a quick tap, keydown and keyup in one browser frame, is still seen by the machine)
function release(k) { if (elk.fields() - (downAt.get(k) ?? -99) >= 4) elk.key(EK[k], 0); else lateUp.add(k); }
function releaseLate() { for (const k of lateUp) if (![...held.values()].includes(k) && elk.fields() - downAt.get(k) >= 4) { elk.key(EK[k], 0); lateUp.delete(k); } }
function keyEvent(e, down) {
  if (e.metaKey) return;   // (the browser's shortcuts)
  startAudio();
  const k = KEYMAP[e.code]; if (!k) return;
  e.preventDefault();
  if (!PLAY && down && elk.demoState().state === "loading") return;
  if (down) { if (e.repeat || held.has(e.code)) return; held.set(e.code, k); downAt.set(k, elk.fields()); elk.key(EK[k], 1); }
  else { if (!held.has(e.code)) return; held.delete(e.code); if (![...held.values()].includes(k)) release(k); }
}
window.addEventListener("keydown", (e) => keyEvent(e, true));
window.addEventListener("keyup", (e) => keyEvent(e, false));
window.addEventListener("blur", () => { for (const k of new Set(held.values())) elk.key(EK[k], 0); held.clear(); });
for (const ev of ["pointerdown", "click", "touchend"]) window.addEventListener(ev, () => { startAudio(); canvas.focus(); });

// ---- 50 fields a second against the clock
let last = performance.now(), acc = 0;
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(now - last, 250); last = now; let n = 0;
  acc += dt; while (acc >= 20 && n < 6) { elk.runField(); acc -= 20; n++; } if (acc > 100) acc = 0;
  if (n) { releaseLate(); draw(); pumpAudio(); indicator(); }
}
requestAnimationFrame(frame);
canvas.focus();
