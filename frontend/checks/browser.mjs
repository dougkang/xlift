// Run from frontend/. No live backend or league data.
import { build } from "vite";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const dir = mkdtempSync(join(tmpdir(), "xlift-browser-"));
try {
  await build({
    define: { "process.env.NODE_ENV": JSON.stringify("production") },
    build: {
      outDir: dir, emptyOutDir: false,
      lib: { entry: "checks/alignment.tsx", name: "Check", formats: ["iife"], fileName: () => "check.js" },
    },
  });
  const css = ["tokens", "base"].map(name => readFileSync("src/styles/" + name + ".css", "utf8")).join("\n");
  const file = join(dir, "index.html");
  writeFileSync(file, '<!doctype html><meta charset="utf-8"><style>' + css + '</style><body><script src="check.js"></script>');
  for (const width of [390, 1280]) {
    const dom = execFileSync(process.env.CHROME || "google-chrome", [
      "--headless", "--disable-background-networking", "--user-data-dir=" + join(dir, "profile"),
      "--window-size=" + width + ",850", "--virtual-time-budget=3000", "--dump-dom", pathToFileURL(file).href + "#" + width,
    ], { encoding: "utf8", timeout: 30000, maxBuffer: 4000000 });
    const result = dom.match(/<body[^>]*>/)?.[0];
    console.log(width, result);
    if (!result?.includes('data-aligned="yes"')) throw Error("Leaderboard alignment failed at " + width);
  }
} finally {
  rmSync(dir, { recursive: true, force: true });
}
