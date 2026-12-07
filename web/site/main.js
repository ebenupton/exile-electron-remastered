// main.js: the page.  The Electron (elkcore.mjs) at 50 fields a second, the picture, the sound, the keyboard, the key
// log's playback and takeover, and the disc kept in the browser (IndexedDB).
import ElkModule from "./elkweb.mjs";
import { loadElk, Session, KeyLog, EK, recNames, traceRecord, logicSum, hex8, CYCLES_PER_FIELD } from "./elkcore.mjs";

const $ = (id) => document.getElementById(id);
const canvas = $("screen"), ctx2 = canvas.getContext("2d");
const off = document.createElement("canvas"); off.width = 1024; off.height = 313; const offc = off.getContext("2d"); const img = offc.createImageData(1024, 313);

// ---- the build
const fetchBytes = async (u) => { const r = await fetch(u); if (!r.ok) throw new Error(`${u}: ${r.status}`); return new Uint8Array(await r.arrayBuffer()); };
const build = await (await fetch("build/build.json")).json();
const images = {}; for (const f of ["GAME.rom", "PF.bin", "SP.bin", "AUX.bin", "LOWIMG", "LOADER.bin"]) if (build.files[f]) images[f] = await fetchBytes(`build/${f}`);
const roms = { os: await fetchBytes("build/os.rom"), basic: await fetchBytes("build/basic.rom"), dfs: await fetchBytes("build/dfs.rom") };
const buildDisc = build.disc ? await fetchBytes("build/exile-min.ssd") : null;
const logsIndex = await (await fetch("logs/index.json").catch(() => null))?.json().catch(() => []) ?? [];

// ---- the disc in the browser: IndexedDB "exile-web", store "discs", key: the build disc's md5
const DBKEY = build.files["exile-min.ssd"]?.md5 || "none";
const idb = () => new Promise((res, rej) => { const q = indexedDB.open("exile-web", 1); q.onupgradeneeded = () => q.result.createObjectStore("discs"); q.onsuccess = () => res(q.result); q.onerror = () => rej(q.error); });
const dbGet = async (k) => { const db = await idb(); return new Promise((res) => { const q = db.transaction("discs").objectStore("discs").get(k); q.onsuccess = () => res(q.result); q.onerror = () => res(undefined); }); };
const dbPut = async (k, v) => { const db = await idb(); return new Promise((res, rej) => { const t = db.transaction("discs", "readwrite"); t.objectStore("discs").put(v, k); t.oncomplete = () => res(); t.onerror = () => rej(t.error); }); };
const dbDel = async (k) => { const db = await idb(); return new Promise((res) => { const t = db.transaction("discs", "readwrite"); t.objectStore("discs").delete(k); t.oncomplete = () => res(); }); };
let stored = await dbGet(DBKEY).catch(() => undefined);
const discInfo = (msg) => { $("discinfo").textContent = msg; };
discInfo(stored ? `Using the disc saved in this browser (${new Date(stored.saved).toLocaleString()}).` : "The build's disc (nothing saved in this browser yet).");

// ---- the machine
const elk = await loadElk(ElkModule, {});
const files = { ...roms, disc: stored?.bytes || buildDisc, images };
const S = new Session(elk, build, files);
window.__exile = { S, elk, build, KeyLog, traceRecord, logicSum, hex8 };   // (for the tests and the console)

// ---- sound
let actx = null, anode = null, muted = false, volume = 0.5;
async function startAudio() {
  if (actx) { if (actx.state !== "running") await actx.resume().catch(() => {}); return; }
  try {
    actx = new AudioContext({ latencyHint: "interactive" }); await actx.audioWorklet.addModule("audio-worklet.js");
    anode = new AudioWorkletNode(actx, "elk-audio", { outputChannelCount: [2] }); anode.connect(actx.destination);
    anode.port.postMessage({ vol: muted ? 0 : volume }); elk.audio_rate(actx.sampleRate); elk.takeAudio();   // (anything made before the rate was set: dropped)
  } catch (e) { console.warn("no sound:", e); actx = null; }
}
function pumpAudio(drop) {
  const s = elk.takeAudio(); if (!anode || drop || !s.length) return;
  const f = new Float32Array(s.length); for (let i = 0; i < s.length; i++) f[i] = s[i] / 32768; anode.port.postMessage(f, [f.buffer]);
}

// ---- the picture: the capture's active area (640 x 256 from its origin), at PAL's shape: 52 us of line are 4:3 with
// 288 lines, so 40 us x 256 lines is 1.154 : 1 (b-em's 640 x 512 is 1.25)
const ASPECT = (40 / 52 * 4) / (256 / 288 * 3);
function fit() {
  const box = $("screenbox"); const W = box.clientWidth - 24, H = Math.max(256, window.innerHeight - 120);
  let k = Math.max(1, Math.floor(Math.min(H / 256, W / (256 * ASPECT)) * 2) / 2);   // (line height in half steps)
  const h = Math.round(256 * k), w = Math.round(h * ASPECT);
  canvas.width = w; canvas.height = h; ctx2.imageSmoothingEnabled = false;
}
window.addEventListener("resize", fit); fit();
function draw() {
  img.data.set(elk.frameView()); offc.putImageData(img, 0, 0, 0, 0, 640, 256);
  ctx2.imageSmoothingEnabled = false; ctx2.drawImage(off, 0, 0, 640, 256, 0, 0, canvas.width, canvas.height);
}

// ---- the keyboard (by KeyboardEvent.code: the keys' places, whatever the layout)
const KEYMAP = { Space: "SPACE", Enter: "RETURN", NumpadEnter: "RETURN", Backspace: "DELETE", Delete: "DELETE", Escape: "ESCAPE",
  ShiftLeft: "SHIFT", ShiftRight: "SHIFT", ControlLeft: "CONTROL", ControlRight: "CONTROL", CapsLock: "FUNC", AltLeft: "FUNC", AltRight: "FUNC",
  ArrowLeft: "LEFT", ArrowRight: "RIGHT", ArrowUp: "UP", ArrowDown: "DOWN", Minus: "MINUS", Semicolon: "SEMICOLON", Quote: "COLON",
  Comma: "COMMA", Period: "FULLSTOP", Slash: "SLASH", Tab: "COPY", End: "COPY", F12: "BREAK", Pause: "BREAK",
  F1: "1", F2: "2", F3: "3", F4: "4", F5: "5", F6: "6", F7: "7", F8: "8", F9: "9", F10: "0" };
for (let c = 65; c <= 90; c++) KEYMAP["Key" + String.fromCharCode(c)] = String.fromCharCode(c);
for (let d = 0; d <= 9; d++) { KEYMAP["Digit" + d] = String(d); KEYMAP["Numpad" + d] = String(d); }
const held = new Map();   // code -> Electron key
function keyEvent(e, down) {
  if (e.target instanceof HTMLInputElement || e.target instanceof HTMLSelectElement) return;
  if (e.metaKey) return;   // (browser shortcuts)
  const k = KEYMAP[e.code]; if (!k) return;
  e.preventDefault(); hideOverlay(); startAudio();
  if (down) {
    if (e.repeat) return;
    if (S.mode === "play" || S.auto) takeover("key " + e.code);
    held.set(e.code, k); elk.key(EK[k], 1);
  } else { if (!held.has(e.code)) return; held.delete(e.code); if (![...held.values()].includes(k)) elk.key(EK[k], 0); }
}
window.addEventListener("keydown", (e) => keyEvent(e, true));
window.addEventListener("keyup", (e) => keyEvent(e, false));
window.addEventListener("blur", () => { for (const k of new Set(held.values())) elk.key(EK[k], 0); held.clear(); });

// ---- control
let paused = false, turbo = false, autoTurbo = false;
const who = $("who");
function takeover(why) {
  if (S.auto) { S.cancelAuto(); autoTurbo = false; }
  if (S.takeover(why)) console.log(`takeover at loop ${S.loop} (${why})`);
  refreshButtons(); showWho();
}
function refreshButtons() {
  $("b-resume").disabled = !S.canResume(); $("b-stop").disabled = !(S.mode === "play" || S.auto);
  $("b-pause").classList.toggle("on", paused); $("b-pause").textContent = paused ? "Paused" : "Pause";
  $("b-turbo").classList.toggle("on", turbo); $("b-mute").textContent = muted ? "Sound off" : "Sound on"; $("b-mute").classList.toggle("on", !muted);
}
function showWho() {
  let cls, txt;
  if (paused) { cls = "paused"; txt = "PAUSED"; }
  else if (S.auto) { cls = "boot"; txt = `STIMULUS: booting (${S.auto.phase})`; }
  else if (S.mode === "play") { const i = S.loop + 1 - S.log.firstHit; cls = "play"; txt = `STIMULUS  ${Math.max(0, i).toLocaleString()} / ${S.log.n.toLocaleString()}`; }
  else if (S.kind) { cls = "live"; txt = "PLAYER" + (S.loop >= 0 ? `  loop ${S.loop.toLocaleString()}` : ""); }
  else { cls = "idle"; txt = "IDLE"; }
  if (who.textContent !== txt) who.textContent = txt; who.className = "who " + cls;
}

// ---- the logs
const logs = [];   // { name, log }
async function addLog(name, bytes, select) {
  let log; try { log = KeyLog.parse(bytes); } catch (e) { $("loginfo").innerHTML = `<span class="warn">${name}: ${e.message}</span>`; return; }
  logs.push({ name, log }); const o = document.createElement("option"); o.value = String(logs.length - 1); o.textContent = `${name} (${log.n.toLocaleString()} loops)`; $("logsel").appendChild(o);
  if (select) { $("logsel").value = o.value; describeLog(); }
}
function pinCheck(log) {
  const want = log.h.build || {}; const bad = []; for (const [f, m] of Object.entries(want)) { const have = build.files[f]?.md5; if (have && have !== m) bad.push(`${f} ${m.slice(0, 8)} (this build ${have.slice(0, 8)})`); else if (!have) bad.push(`${f}: not in this build`); }
  return bad;
}
function describeLog() {
  const L = logs[+$("logsel").value]; if (!L) { $("loginfo").textContent = ""; return; } const h = L.log.h; const bad = pinCheck(L.log);
  const lines = [`${L.log.n.toLocaleString()} loops; start: ${h.start || "boot"}; record 0 at the game's process_keys hit ${L.log.firstHit}`];
  if (h.source) lines.push(`source: ${h.source}`); if (h.note) lines.push(h.note);
  let html = lines.map((s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;")).join("\n");
  if (h.bare) html += `\n<span class="warn">No header: the build it was made on is not recorded.</span>`;
  else if (!h.build) html += `\n<span class="warn">The header names no build.</span>`;
  else if (bad.length) html += `\n<span class="warn">Made on a different build: ${bad.join("; ")}. It will not play the same here.</span>`;
  else html += "\nMade on this build (md5s match).";
  if (h.checks?.length) html += `\n${h.checks.length} state checkpoints (the logic checksum).`;
  $("loginfo").innerHTML = html;
}
$("logsel").addEventListener("change", describeLog);
for (const L of logsIndex) { try { await addLog(L.name, await fetchBytes(`logs/${L.file}`), false); } catch (e) { console.warn(e); } }
if (logs.length) { $("logsel").value = "0"; describeLog(); }
// on load: play the first log automatically, from the disc boot, waiting MENU_WAIT fields (10 s) on the Supervisor's menu so the
// player can take over there (any key) before the stimulus starts
const MENU_WAIT = 500;
if (logs.length && new URLSearchParams(location.search).get("autoplay") !== "0") setTimeout(() => playSelected(), 0);
const loadFile = async (f) => addLog(f.name, new Uint8Array(await f.arrayBuffer()), true);
$("file").addEventListener("change", (e) => { if (e.target.files[0]) loadFile(e.target.files[0]); e.target.value = ""; });
const drop = $("drop");
for (const ev of ["dragenter", "dragover"]) document.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); });
for (const ev of ["dragleave", "drop"]) document.addEventListener(ev, (e) => { e.preventDefault(); if (ev === "drop" || e.target === document.documentElement) drop.classList.remove("over"); });
document.addEventListener("drop", (e) => { const f = e.dataTransfer?.files?.[0]; if (f) loadFile(f); });

// checkpoints: the log's logic checksums at loops, against this run's
let checkOk = 0, checkBad = 0, firstBad = -1, checkMap = null;
// fields per loop: the field count at each of the last 64 loops (and since the loop count last restarted)
const fplHist = []; let fplFirst = null;
const fplNote = (L) => { const f = elk.fields(); if (L <= 0 || !fplFirst || L < fplFirst.loop) fplFirst = { loop: L, f }; fplHist.push({ loop: L, f }); if (fplHist.length > 65) fplHist.shift(); };
const fplText = () => {
  if (fplHist.length < 2) return "fields/loop: -";
  const a = fplHist[0], b = fplHist[fplHist.length - 1]; const recent = (b.f - a.f) / Math.max(1, b.loop - a.loop);
  const all = fplFirst && b.loop > fplFirst.loop ? (b.f - fplFirst.f) / (b.loop - fplFirst.loop) : recent;
  return `fields/loop: ${recent.toFixed(2)} (last ${b.loop - a.loop} loops), ${all.toFixed(2)} since loop ${fplFirst.loop}`;
};
S.onLoop = (L) => {
  fplNote(L);
  if (!checkMap || !S.log) return; const i = L - S.log.firstHit; const want = checkMap.get(i); if (want === undefined) return;
  const got = hex8(logicSum(traceRecord(elk, S.S))); if (got === want) checkOk++; else { checkBad++; if (firstBad < 0) firstBad = i; }
};
function playSelected() {
  const L = logs[+$("logsel").value]; if (!L) return; const log = L.log; let start = $("startsel").value; if (start === "auto") start = log.h.start || "boot";
  checkOk = checkBad = 0; firstBad = -1; checkMap = new Map((log.h.checks || []).map((c) => [c.loop, c.logic]));
  S.ended = false; S.log = null; S.mode = "play";
  if (start === "ld_go") S.startHarness(log.h.banks || build.harness.banks); else { if (!build.disc) { alert("This build has no disc: use the harness start"); return; } S.autoBoot(MENU_WAIT); }
  S.play(log); paused = false; hideOverlay(); startAudio(); refreshButtons();
}
$("b-play").onclick = playSelected;
$("b-resume").onclick = () => { S.resume(); refreshButtons(); showWho(); };
$("b-stop").onclick = () => takeover("button");
$("b-boot").onclick = () => { S.log = null; S.mode = "live"; S.ended = false; checkMap = null; S.bootDisc(); paused = false; hideOverlay(); startAudio(); refreshButtons(); canvas.focus(); };
$("b-break").onclick = () => { elk.key(EK.BREAK, 1); for (let k = 0; k < 200; k++) elk.run(32, 0); elk.key(EK.BREAK, 0); canvas.focus(); };
$("b-pause").onclick = () => { paused = !paused; refreshButtons(); };
$("b-turbo").onclick = () => { turbo = !turbo; refreshButtons(); };
$("b-mute").onclick = () => { muted = !muted; anode?.port.postMessage({ vol: muted ? 0 : volume }); refreshButtons(); };
$("vol").oninput = (e) => { volume = e.target.value / 100; anode?.port.postMessage({ vol: muted ? 0 : volume }); };
$("b-dl").onclick = () => { const b = S.kind === "disc" ? elk.readFile("/disc.ssd") : files.disc; const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([b])); a.download = "exile-min.ssd"; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); };
$("b-discreset").onclick = async () => { if (!confirm("Forget the disc saved in this browser (its saved positions)? The build's disc is used from the next boot.")) return; await dbDel(DBKEY); stored = undefined; files.disc = buildDisc; discInfo("Reset: the build's disc from the next boot."); };
const overlay = $("overlay"); const hideOverlay = () => overlay.classList.add("hidden");
overlay.onclick = () => { hideOverlay(); startAudio(); canvas.focus(); if (!S.kind) $("b-boot").onclick(); };

// ---- the build's own check
{ const f = build.files; $("buildinfo").textContent = `build ${build.made.slice(0, 16).replace("T", " ")}\nGAME.rom ${f["GAME.rom"]?.md5.slice(0, 8)}  disc ${f["exile-min.ssd"]?.md5.slice(0, 8) ?? "none"}\nMOS 1.00, ACP 1770 DFS in slot ${build.machine.fs_slot}, sideways RAM ${build.machine.ram_slots}`; }

// ---- the loop: 50 fields a second of emulated time against the clock
let last = performance.now(), acc = 0, fieldsRun = 0, statT = last, statF = 0, busy = 0, lastDiskCheck = 0;
function stepField() { S.runField(); fieldsRun++; }
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(now - last, 250); last = now; let n = 0; const t0 = performance.now();
  if (!paused && S.kind) {
    if (turbo || autoTurbo) { while (performance.now() - t0 < 14) { stepField(); n++; if (autoTurbo && (!S.auto || S.auto.phase === "menu")) { autoTurbo = false; break; } } acc = 0; }
    else { acc += dt; while (acc >= 20 && n < 6) { stepField(); acc -= 20; n++; } if (acc > 100) acc = 0; }
    if (n) { draw(); pumpAudio(turbo || autoTurbo); }
  }
  busy += performance.now() - t0;
  if (now - lastDiskCheck > 1000) { lastDiskCheck = now; if (S.kind === "disc" && S.diskChanged()) { const b = elk.readFile("/disc.ssd").slice(); files.disc = b; dbPut(DBKEY, { bytes: b, saved: Date.now() }).then(() => discInfo(`Disc saved in this browser at ${new Date().toLocaleTimeString()}.`)).catch((e) => discInfo("Could not save the disc: " + e)); } }
  statF += n;
  if (now - statT >= 1000) {
    const secs = (now - statT) / 1000; const fps = statF / secs;
    let t = `${fps.toFixed(1)} fields/s (${(fps * 2).toFixed(0)}% of real time), main thread ${(100 * busy / (now - statT)).toFixed(0)}% busy`;
    t += `\nfield ${elk.fields().toLocaleString()}  loop ${S.loop}  game bank ${S.gmb}`;
    t += `\n${fplText()}`; const fe = document.getElementById("fpl"); if (fe) fe.textContent = fplText().replace(/ \(.*$/, "");
    if (checkMap?.size) t += `\ncheckpoints: ${checkOk} match` + (checkBad ? `, ${checkBad} differ (first at loop ${firstBad})` : "");
    if (S.log && S.mode === "live" && !S.ended) t += `\nsince takeover (loop ${S.tookAt}): ${S.divergedAt >= 0 ? `diverged at loop ${S.divergedAt}` : "still in step with the log"}`;
    if (S.ended) t += "\nthe log has ended: the player has control";
    $("stats").textContent = t; window.__exile.stats = { fps, busy: busy / (now - statT), fields: elk.fields(), loop: S.loop, checkOk, checkBad, firstBad };
    statT = now; statF = 0; busy = 0; refreshButtons();
  }
  showWho();
}
refreshButtons(); requestAnimationFrame(frame);
canvas.addEventListener("click", () => { canvas.focus(); startAudio(); });
