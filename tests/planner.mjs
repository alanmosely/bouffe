import test from "node:test";
import assert from "node:assert/strict";
import { weekOf, plannedItems, replaceWeek, ideas } from "../src/planner.ts";
const dish = (title, items) => ({
  id: "1234567890123456",
  tags: ["Mains"],
  candidate: { recipe: { title, ingredients: [{ items }] } },
});
test("ISO weeks stay on local calendar days across new year and clock changes", () => {
  assert.equal(weekOf("2027-01-03")[0], "2026-12-28");
  assert.equal(weekOf("2026-03-29", 1)[0], "2026-03-30");
  assert.equal(weekOf("2026-10-25")[6], "2026-10-25");
});
test("whole words distinguish title matches from ingredients", () => {
  const options = ideas(
    [
      dish("Pear crumble", ["1 apple"]),
      dish("Spearmint tea", ["water"]),
      dish("Cobbler", ["1 pear"]),
    ],
    [{ name: "A", likes: ["pear"] }],
    "",
  );
  assert.deepEqual(
    options.map((o) => o.hits.map((h) => h.inTitle)),
    [[true], [false], []],
  );
});
test("ratings outrank ingredient matches and a dislike overrides a familiar food", () => {
  const meals = ["One", "Two", "Three", "Four"].map((title, i) => ({
    ...dish(title, ["pear"]),
    id: String(i),
  }));
  const people = [
    {
      name: "Pat",
      likes: ["pear"],
      ratings: {
        0: { reaction: "disliked" },
        2: { reaction: "again" },
        3: { reaction: "loved" },
      },
    },
  ];
  const ranked = ideas(meals, people, "");
  assert.deepEqual(
    ranked.map((r) => r.d.id),
    ["3", "2", "1", "0"],
  );
  assert.deepEqual(
    ranked.map((r) => r.hits.length),
    [0, 0, 1, 0],
  );
  assert.equal(ranked[3].disliked, true);
});
test("fruit in the plural counts, cider vinegar and stock do not", () => {
  const matches = ideas(
    [
      dish("Slaw", ["3 apples"]),
      dish("Dressing", ["1 tbsp apple cider vinegar", "chicken stock"]),
    ],
    [{ name: "A", likes: ["apple", "chicken"] }],
    "",
  );
  assert.deepEqual(
    matches.map((m) => m.hits.length),
    [1, 0],
  );
});
test("refresh a week without losing other groceries or moving checks to another night", () => {
  const monday = "2026-06-01",
    d = dish("Soup", ["400 g potatoes"]);
  const day = (date, n) =>
    plannedItems(
      monday,
      { date, original: 4, target: n, source: "Serves 4" },
      d,
    )[0];
  const a = day(monday, 2),
    b = day("2026-06-02", 2),
    manual = { ...a, id: "manual" },
    other = { ...a, id: "plan_2026-06-08_extra" };
  assert.match(a.text, /200/);
  const previous = [{ ...a, done: true }, b, manual, other];
  const replaced = replaceWeek(monday, previous, [
    day("2026-06-02", 2),
    day(monday, 2),
  ]);
  assert.deepEqual(
    replaced.map((i) => i.done),
    [false, false, false, true],
  );
  assert.deepEqual(replaced.slice(0, 2), [manual, other]);
  assert.equal(replaceWeek(monday, previous, [day(monday, 6)])[2].done, false);
});
