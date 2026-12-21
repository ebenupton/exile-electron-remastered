// spshot.mjs -- SPR=1 node harness/spshot.mjs FIELDS FILE.ppm: the emulated Electron's picture after FIELDS fields of the driver
import { ELK } from "./elk.mjs";
const C = await ELK.create({}); await C.cmd(`fields ${+(process.argv[2] || 400)}`); await C.cmd(`screen ${process.argv[3]}`); C.close(); process.exit(0);
