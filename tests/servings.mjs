import { test } from "node:test";
import assert from "node:assert/strict";
import {
  formatAmount,
  ingredientText,
  scaleLine,
  yieldInfo,
  isPerItem,
} from "../src/servings.ts";
test("source note punctuation is tidied only for display", () => {
  const line = "5 - 6 beef short ribs (, 300-400g/10-14oz each (Note 1))";
  assert.equal(
    ingredientText(line, 2),
    "10 - 12 beef short ribs, 300-400g/10-14oz each (Note 1)",
  );
  assert.equal(ingredientText("3 eggs ((optional))", 1), "3 eggs (optional)");
  assert.equal(scaleLine(line, 1), line);
});

test("yield counts, output units and unknowns", () => {
  for (const value of [
    "4",
    "Serves 4",
    "4 servings",
    "4 people",
    "Makes 4",
    "4–6",
    "4 - 6 servings",
    "4 à 6 personnes",
  ])
    assert.equal(yieldInfo(value).base, 4, value);
  for (const value of [
    "7 inches",
    "1 1/4 cups",
    "3 × 16″ or 4 × 12″ pizzas",
    "2 cups (500 ml)",
    "1 pound",
    null,
    undefined,
    "",
  ])
    assert.equal(yieldInfo(value).base, 0, value);
  assert.deepEqual(yieldInfo("About 12 pancakes (3 inches each)"), {
    base: 12,
    label: "Pancakes",
    range: false,
  });
  assert.equal(yieldInfo("4-5 servings").range, true);
  assert.equal(isPerItem("Spinach and egg filling per galette"), true);
  assert.equal(isPerItem("Dressing"), false);
});
test("fractions, ranges, decimals, additional measures and multilingual ingredients", () => {
  const cases = [
    ["½ tsp salt", "1 tsp salt"],
    ["1 1/2 cups flour", "3 cups flour"],
    ["⅔ cup cream", "1⅓ cups cream"],
    ["1½ eggs", "3 eggs"],
    ["1⁄4 cup milk", "½ cup milk"],
    ["0,5 cuillère à café de sucre", "1 cuillère à café de sucre"],
    [
      "1 - 2 tablespoons (8g - 16g) chili powder",
      "2 - 4 tablespoons (16g - 32g) chili powder",
    ],
    ["2 cups (500ml) stock", "4 cups (1000ml) stock"],
    ["Garlic, 1 minced clove", "Garlic, 2 minced cloves"],
    ["Flour, 25 g", "Flour, 50 g"],
    ["2 tsp + 1 tbsp water", "4 tsp + 2 tbsp water"],
    ["1 medium onion", "2 medium onions"],
    [
      "½ a 397g can sweetened condensed milk",
      "1 × 397g can sweetened condensed milk",
    ],
    ["¼ cup (60ml) juice from 1 orange", "½ cup (120ml) juice from 2 oranges"],
    ["1 large egg", "2 large eggs"],
    [
      "4 duck breasts, 4 to 5 ounces (112 to 140g) each",
      "8 duck breasts, 4 to 5 ounces (112 to 140g) each",
    ],
  ];
  for (const [input, expected] of cases) {
    assert.equal(scaleLine(input, 2), expected, input);
    assert.equal(scaleLine(input, 1), input);
  }
  assert.equal(scaleLine("2 eggs", 0.5), "1 egg");
  assert.equal(formatAmount(1 / 3), "⅓");
  assert.notEqual(formatAmount(0.00005), "0");
});
test("keep package sizes, dimensions, notes, percentages, times and temperatures", () => {
  const cases = [
    ["2 × 400g tins of tomatoes", "4 × 400g tins of tomatoes"],
    ["1 can (14 oz.) coconut milk", "2 cans (14 oz.) coconut milk"],
    ["1 (13.5-ounce) can coconut milk", "2 (13.5-ounce) cans coconut milk"],
    ["1 cup gluten free 1-to-1 flour", "2 cups gluten free 1-to-1 flour"],
    ["1 kg / 2 lb salmon (Note 4)", "2 kg / 4 lb salmon (Note 4)"],
    [
      "1-2 avocados, cut into 1/2-inch cubes",
      "2-4 avocados, cut into 1/2-inch cubes",
    ],
    ["1 cup water (120°F-130°F)", "2 cups water (120°F-130°F)"],
    ["1 egg, beaten for 2 minutes", "2 eggs, beaten for 2 minutes"],
    ["1 onion, sliced 2 cm thick", "2 onions, sliced 2 cm thick"],
  ];
  for (const [input, expected] of cases)
    assert.equal(scaleLine(input, 2), expected, input);
  for (const value of [
    "salt to taste",
    "Note 2",
    "100% cocoa",
    "7-inch pan",
    "30 minutes",
    "180°C",
    "pepper",
    "French baguette sliced into ¾ - 1 inch thick slices",
  ])
    assert.equal(scaleLine(value, 2), value);
});
