// node-env.mjs: the session in node, on the site's own files (site/elkweb.mjs, site/build/), for the tests.
import fs from "fs";
import { loadElk, Session } from "../site/elkcore.mjs";
export const SITE = new URL("../site/", import.meta.url).pathname;
export async function nodeSession() {
  const factory = (await import(`${SITE}elkweb.mjs`)).default;
  const elk = await loadElk(factory, { locateFile: (f) => SITE + f });
  const build = JSON.parse(fs.readFileSync(`${SITE}build/build.json`, "utf8"));
  const rd = (f) => new Uint8Array(fs.readFileSync(`${SITE}build/${f}`));
  const images = {}; for (const f of ["GAME.rom", "PF.bin", "SP.bin", "AUX.bin", "LOWIMG", "LOADER.bin"]) if (build.files[f]) images[f] = rd(f);
  return new Session(elk, build, { os: rd("os.rom"), basic: rd("basic.rom"), dfs: rd("dfs.rom"), disc: build.disc ? rd("exile-min.ssd") : null, images });
}
