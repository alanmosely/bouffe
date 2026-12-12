import assert from "node:assert/strict";
import test from "node:test";
import { filterRecipes } from "../src/library.ts";
import {
  groups,
  lines,
  matching,
  normal,
  snapshotOriginal,
  scaledYield,
  differences,
} from "../src/recipe.ts";

const item = (id, title, url) => ({
  id,
  notes: "",
  tags: ["Mains"],
  candidate: {
    record_kind: "recipe",
    recipe: { title, ingredients: [] },
    source: { original_url: url },
  },
});
test("editor sections round trip with headings and accented text", () => {
  const text = "2 eggs\n# Crème\n200 ml milk";
  assert.equal(lines(groups(text)), text);
  assert.deepEqual(groups("\n# Empty\n# Filling\nLemon\n"), [
    { heading: "Filling", items: ["Lemon"] },
  ]);
  assert.equal(scaledYield({ yield: "Serves 4" }, 4, 1, 0.25), "1 serving");
});
test("matching keeps source identity without tracking and never matches two blank URLs", () => {
  const url = "https://www.example.org/meal/?utm_campaign=test#card";
  const first = item("a", "One", url),
    second = item("b", "Two", "https://example.org/meal");
  assert.deepEqual(matching(first, [first, second]), [second]);
  assert.deepEqual(
    matching(item("c", "Three", null), [item("d", "Four", null)]),
    [],
  );
  assert.equal(
    normal(
      snapshotOriginal(
        "https://web.archive.org/web/20241231/https://example.org/meal",
      ),
    ),
    normal(url),
  );
  assert.ok(differences(first, second).some((d) => d.field === "Title"));
});
test("ingredient aliases and titles combine with exact tags and time filters", () => {
  const a = item("a", "Crème soup", null),
    b = item("b", "Brunch", null);
  const opts = {
    q: "creme zucchini",
    section: "All",
    filterTags: ["Mains"],
    maxMinutes: 30,
    order: "Quickest",
  };
  const info = { a: { aliases: ["zucchini"], minutes: 25 } };
  assert.deepEqual(filterRecipes([b, a], info, opts), [a]);
  assert.deepEqual(
    filterRecipes([b, a], info, { ...opts, maxMinutes: 10 }),
    [],
  );
  assert.deepEqual(
    filterRecipes([b, a], info, { ...opts, filterTags: ["Main"] }),
    [],
  );
  assert.deepEqual(
    filterRecipes([b, a], info, { ...opts, q: "", maxMinutes: 0 }),
    [a, b],
  );
});
