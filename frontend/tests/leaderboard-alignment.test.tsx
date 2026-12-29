import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { Leaderboard } from "../src/player-analysis/Leaderboard";
import board from "./fixtures/leaderboard.json";

it.each([1, 10, 23, 150])("centers segments and net ticks on their own labels for %i players", (count) => {
  const entries = Array.from({ length: count }, (_, i) => ({
    ...board.entries[i % board.entries.length],
    player_id: i + 1,
    name: `Long player name with multiple surnames ${i}`,
  })).reverse();
  render(<Leaderboard categories={board.categories} entries={entries} />);
  const rows = screen.getAllByTestId("leaderboard-row");
  let top = parseFloat(rows[0].parentElement!.style.paddingTop);
  const centers = new Map<string, number>();
  for (const row of rows) {
    const height = parseFloat(row.style.height);
    centers.set(row.querySelector(".name-col")!.textContent!, top + height / 2);
    top += height;
  }
  const marks = screen.getByTestId("leaderboard-bars").querySelectorAll("rect title, line title");
  const seen = new Set<string>();
  for (const title of marks) {
    const mark = title.parentElement!;
    const name = title.textContent!.split(" · ")[0];
    const attr = (key: string) => Number(mark.getAttribute(key));
    const y = mark.tagName === "rect" ? attr("y") + attr("height") / 2 : (attr("y1") + attr("y2")) / 2;
    expect(Math.abs(y - centers.get(name)!), title.textContent!).toBeLessThanOrEqual(0.5);
    seen.add(name + mark.tagName);
  }
  expect(seen.size).toBe(count * 2);
});
