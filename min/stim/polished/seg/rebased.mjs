// rebased.mjs NAME TH: record a rebased (not polished) segment in polished/segments.json from its result.json and thrust TH
import fs from "fs";
const P = new URL("..", import.meta.url).pathname.replace(/\/$/, "");
const ORIG = "/Users/ebenupton/exile/port4/min/stim"; const name = process.argv[2], th = +process.argv[3];
const s = JSON.parse(fs.readFileSync(`${ORIG}/segments.json`, "utf8")).segments.find((x) => x.name === name);
const res = JSON.parse(fs.readFileSync(`${P}/seg/${name}.result.json`, "utf8"));
const origEnd = JSON.parse(fs.readFileSync(`${ORIG}/seg/${name}.end.json`, "utf8"));
const J = JSON.parse(fs.readFileSync(`${P}/segments.json`, "utf8"));
const entry = { name, status: "rebased, not polished", original: { loops: s.end - s.start, thrust_loops: JSON.parse(fs.readFileSync(`${P}/orig_thrust.json`, "utf8"))[name] },
  polished: { loops: res.loops, thrust_loops: th, parent_loops: res.parent_loops }, end_state: { original: { px: origEnd.px, py: origEnd.py, energy: origEnd.energy, pockets_used: origEnd.pockets_used }, polished: res.end } };
J.segments = J.segments.filter((x) => x.name !== name).concat([entry]);
fs.writeFileSync(`${P}/segments.json`, JSON.stringify(J, null, 1)); console.log(JSON.stringify(entry.polished), JSON.stringify(entry.original));
