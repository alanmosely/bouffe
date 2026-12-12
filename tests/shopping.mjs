import { test } from "node:test";
import assert from "node:assert/strict";
import { grouped, copyList, recipeItems } from "../src/shopping.ts";

function items(...values) {
  return values.map((text, i) => ({ text, done: false, id: "id" + i }));
}
test("compatible measures, count nouns and fractions combine without losing originals", () => {
  const input = items(
    "1 kg flour",
    "500 g flour",
    "2 grams sugar",
    "1 g sugar",
    "½ cup milk",
    "1/2 cup milk",
    "2 apples",
    "1 apple",
    "2 large eggs",
    "1 egg",
    "1 litre milk",
    "200 ml milk",
  );
  const rows = grouped(input);
  assert.deepEqual(
    rows.map((r) => r.label),
    [
      "1500 g flour",
      "3 g sugar",
      "1 cup milk",
      "3 apples",
      "2 large eggs",
      "1 egg",
      "1200 ml milk",
    ],
  );
  assert.deepEqual(rows[0].items, input.slice(0, 2));
  assert.equal(input[0].text, "1 kg flour");
});
test("preserve ranges, conditionals, unlike descriptions and different units", () => {
  const original = [
    "2-4 cups flour",
    "1 egg",
    "2 eggs, beaten",
    "2 x 400 g tins",
    "1½ cups water",
    "½ tsp water",
    "1 cup of milk",
    "2 cups milk",
    "1 can tomato sauce",
    "100 ml cream",
    "1 tbsp cream",
    "salt to taste",
  ];
  assert.deepEqual(
    grouped(items(...original)).map((r) => r.label),
    original,
  );
});
test("copy only pending items grouped by aisle", () => {
  const data = items("3 apples", "2 apples", "2 eggs", "4 eggs", "flour");
  data[0].done = true;
  assert.equal(copyList(data).includes("3 apples"), false);
  assert.match(copyList(data), /2 apples/);
  assert.match(copyList(data), /6 eggs/);
  assert.match(copyList(data), /Cupboard/);
});
test("selected servings carry through without multiplying per-item instructions", () => {
  const dish = {
    id: "sample",
    candidate: {
      recipe: {
        ingredients: [
          { heading: null, items: ["2 eggs", "Sauce:", "100 g flour"] },
          { heading: "Filling per pancake", items: ["30 g cheese"] },
        ],
      },
    },
  };
  const picked = recipeItems(dish, 2, "8 servings");
  assert.deepEqual(
    picked.map((i) => i.text),
    ["4 eggs", "200 g flour", "30 g cheese (Filling per pancake)"],
  );
  assert.equal(new Set(picked.map((i) => i.id)).size, 3);
  assert.ok(
    picked.every((i) => i.portion === "8 servings" && i.recipe === "sample"),
  );
});
