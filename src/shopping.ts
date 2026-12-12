import {
  formatAmount,
  leadingAmount,
  ingredientText,
  isPerItem,
} from "./servings.ts";

export type ShoppingItem = {
  id: string;
  text: string;
  done: boolean;
  recipe?: string | null;
  portion?: string;
};
export type ShoppingState = { rev: number; items: ShoppingItem[] };
export type Row = { label: string; items: ShoppingItem[]; aisle: string };

export function itemId() {
  const bytes = crypto.getRandomValues(new Uint8Array(12));
  return [...bytes].map((n) => n.toString(16).padStart(2, "0")).join("");
}

export function recipeItems(d, ratio: number, portion: string): ShoppingItem[] {
  return d.candidate.recipe.ingredients.flatMap((group) =>
    group.items
      .filter((text) => !text.trim().endsWith(":"))
      .map((text) => ({
        id: itemId(),
        done: false,
        recipe: d.id,
        portion: portion.slice(0, 200),
        text: isPerItem(group.heading)
          ? text + " (" + group.heading + ")"
          : ingredientText(text, ratio),
      })),
  );
}

// Only add quantities whose units and remaining ingredient descriptions agree.
const units: Record<string, [string, number]> = {
  kg: ["g", 1000],
  kilogram: ["g", 1000],
  kilograms: ["g", 1000],
  gram: ["g", 1],
  grams: ["g", 1],
  g: ["g", 1],
  ml: ["ml", 1],
  l: ["ml", 1000],
  litre: ["ml", 1000],
  litres: ["ml", 1000],
  liter: ["ml", 1000],
  liters: ["ml", 1000],
  tbsp: ["tbsp", 1],
  tablespoon: ["tbsp", 1],
  tablespoons: ["tbsp", 1],
  tsp: ["tsp", 1],
  teaspoon: ["tsp", 1],
  teaspoons: ["tsp", 1],
  cup: ["cup", 1],
  cups: ["cup", 1],
  oz: ["oz", 1],
  ounce: ["oz", 1],
  ounces: ["oz", 1],
  lb: ["lb", 1],
  lbs: ["lb", 1],
  pound: ["lb", 1],
  pounds: ["lb", 1],
};
const counts =
  /^(?:large |small |medium |red |green |yellow |sweet |garlic )?(?:eggs?|onions?|carrots?|potato(?:es)?|lemons?|limes?|oranges?|peppers?|cloves?|bananas?|apples?|avocados?|tomato(?:es)?)$/i;
function simple(line: string) {
  const amt = leadingAmount(line);
  if (!amt) return;
  const m = amt.rest.match(/^([a-z]+)\.?\s+(.+)$/i);
  let unit = "",
    name = amt.rest.toLowerCase(),
    value = amt.value;
  const measure =
    m && Object.hasOwn(units, m[1].toLowerCase()) && units[m[1].toLowerCase()];
  if (measure) {
    unit = measure[0];
    value *= measure[1];
    name = m[2].toLowerCase();
    if (
      !/^[\p{L} '’-]+$/u.test(name) ||
      /^(?:or|to|and|each|of)\b|\b(?:each|per|or|plus)\b/i.test(name)
    )
      return;
  } else {
    if (!counts.test(name)) return;
    name = name.replace(/toes$/, "to").replace(/s$/, "");
  }
  return { key: unit + "|" + name, unit, name, value };
}
const aisles: [string, RegExp][] = [
  [
    "Cupboard",
    /\b(?:powder|dried|stock|broth|sauce|tins?|cans?|canned|paste|vinegar|oil|flour|sugar|salt|spices?|ground|rice|pasta|coconut milk|peanut butter|paprika|cumin|peppercorns?|black pepper|cornstarch|yeast|honey|mustard|chocolate)\b/i,
  ],
  [
    "Dairy & eggs",
    /\b(?:cheese|milk|eggs?|butter|cream|parmesan|yogh?urt|feta|mozzarella|cheddar)\b/i,
  ],
  [
    "Meat & fish",
    /\b(?:meat|chicken|pork|veal|lamb|beef|fish|cod|salmon|tuna|shrimp|prawns?|bacon|sausages?|ribs?|ham|duck|steak|gammon|turkey)\b/i,
  ],
  [
    "Fruit & veg",
    /\b(?:onions?|carrots?|lemons?|oranges?|limes?|garlic|celery|potato(?:es)?|avocados?|ginger|thyme|coriander|parsley|tomato(?:es)?|peppers?|spinach|kale|basil|lettuce|zucchini|courgettes?|broccoli|cucumber|corn|mushrooms?|cilantro|mango|mint|bananas?|apples?|salad|radishes|spring onions?)\b/i,
  ],
  [
    "Bread & bakery",
    /\b(?:bread|loaf|rolls?|tortillas?|buns?|wraps?|baguette)\b/i,
  ],
];
function aisleFor(text: string) {
  if (/\bcelery ribs?\b/i.test(text)) return "Fruit & veg";
  if (/\bground (?:beef|lamb|turkey|chicken|pork|veal)\b/i.test(text))
    return "Meat & fish";
  if (/\b(?:salted|unsalted) butter\b/i.test(text)) return "Dairy & eggs";
  return aisles.find(([, pattern]) => pattern.test(text))?.[0] || "Other";
}
export function grouped(items: ShoppingItem[]) {
  const rows: Row[] = [];
  const groups = new Map<string, { row: Row; sum: number }>();
  for (const item of items) {
    const part = simple(item.text);
    const key = part && String(item.done) + part.key;
    const existing = key && groups.get(key);
    if (existing) {
      existing.sum += part.value;
      existing.row.items.push(item);
      let name = part.name,
        unit = part.unit;
      if (existing.sum > 1) {
        if (!unit) name += name.endsWith("to") ? "es" : "s";
        if (unit === "cup") unit = "cups";
      }
      existing.row.label = [formatAmount(existing.sum), unit, name]
        .filter(Boolean)
        .join(" ");
    } else {
      const row = {
        label: item.text,
        items: [item],
        aisle: aisleFor(item.text),
      };
      rows.push(row);
      if (key) groups.set(key, { row, sum: part.value });
    }
  }
  return rows;
}
export function listSections(items: ShoppingItem[]) {
  const rows = grouped(items);
  return [...aisles.map((a) => a[0]), "Other"]
    .map((aisle) => ({ aisle, rows: rows.filter((r) => r.aisle === aisle) }))
    .filter((s) => s.rows.length);
}
export function copyList(items: ShoppingItem[]) {
  return listSections(items.filter((i) => !i.done))
    .map((s) => s.aisle + "\n" + s.rows.map((r) => "☐ " + r.label).join("\n"))
    .join("\n\n");
}
