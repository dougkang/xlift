import { flushSync } from "react-dom";
import { createRoot } from "react-dom/client";
import { Leaderboard } from "../src/player-analysis/Leaderboard";
import board from "../tests/fixtures/leaderboard.json";

const center = (el: Element) => {
  const box = el.getBoundingClientRect();
  return box.top + box.height / 2;
};

const entries = Array.from({ length: 23 }, (_, i) => ({
  ...board.entries[i % board.entries.length],
  player_id: i + 1,
  name: `Player ${i} with a long surname`,
})).reverse();

document.body.style.width = location.hash.slice(1) + "px";
const container = document.createElement("div");
document.body.append(container);
const root = createRoot(container);
flushSync(() => root.render(<Leaderboard categories={board.categories} entries={entries} />));

// Wait for ResizeObserver to replace the provisional SVG with one at the actual width.
function measure() {
  const svg = container.querySelector("svg");
  if (!svg || Math.abs(svg.width.baseVal.value - svg.parentElement!.clientWidth) > 1) {
    setTimeout(measure, 50);
    return;
  }
  const names = Array.from(container.querySelectorAll(".name-col"));
  const positions = new Map(names.map(el => [el.textContent, center(el)]));
  const matched = new Set<string>();
  let worst = 0;
  for (const mark of svg.querySelectorAll("rect")) {
    const name = mark.querySelector("title")?.textContent?.split(" · ")[0];
    if (!name || !positions.has(name)) continue;
    matched.add(name);
    worst = Math.max(worst, Math.abs(center(mark) - positions.get(name)!));
  }
  document.body.dataset.errorPx = String(worst);
  if (matched.size === entries.length && worst <= 2) document.body.dataset.aligned = "yes";
}
measure();
