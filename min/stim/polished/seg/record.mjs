// record.mjs NAME: write NAME's polished result into polished/segments.json (original loops and thrust from orig_thrust.json)
import fs from "fs";
const P = new URL("..", import.meta.url).pathname.replace(/\/$/, "");
const ORIG = "/Users/ebenupton/exile/port4/min/stim"; const name = process.argv[2];
const segs = JSON.parse(fs.readFileSync(`${ORIG}/segments.json`, "utf8")).segments; const s = segs.find((x) => x.name === name);
const th0 = JSON.parse(fs.readFileSync(`${P}/orig_thrust.json`, "utf8"))[name];
const res = JSON.parse(fs.readFileSync(`${P}/seg/${name}.result.json`, "utf8"));
const J = JSON.parse(fs.readFileSync(`${P}/segments.json`, "utf8"));
const origEnd = JSON.parse(fs.readFileSync(`${ORIG}/seg/${name}.end.json`, "utf8"));
const entry = { name, original: { loops: s.end - s.start, thrust_loops: th0 }, polished: { loops: res.loops, thrust_loops: res.th, parent_loops: res.parent_loops },
  saving: { loops: s.end - s.start - res.loops, thrust: th0 - res.th }, end_state: { original: { px: origEnd.px, py: origEnd.py, energy: origEnd.energy, pockets_used: origEnd.pockets_used }, polished: res.end },
  method: "polish.mjs: base by flyTo along the original trajectory from the polished prefix, then local edits on forks" };
J.segments = J.segments.filter((x) => x.name !== name).concat([entry]);
fs.writeFileSync(`${P}/segments.json`, JSON.stringify(J, null, 1));
console.log(name, "orig", entry.original, "polished", entry.polished);
