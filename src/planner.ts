import { recipeItems, type ShoppingItem } from "./shopping.ts";
import { formatAmount, yieldInfo } from "./servings.ts";

export const reactions = {
  loved: "Loved it",
  again: "Would eat again",
  disliked: "Didn’t like it",
} as const;
export type Reaction = keyof typeof reactions;
export type Rating = { reaction: Reaction; note: string };
export type Person = {
  name: string;
  likes: string[];
  ratings?: Record<string, Rating>;
};
export type Meal = {
  date: string;
  recipe?: string;
  note: string;
  original: number;
  target: number;
  batch: number;
  source?: string;
};
export type Plan = { rev: number; people: Person[]; meals: Meal[] };

// Work in calendar days. A local week can contain 167 or 169 hours.
export function iso(d: Date) {
  return [
    d.getFullYear(),
    String(d.getMonth() + 1).padStart(2, "0"),
    String(d.getDate()).padStart(2, "0"),
  ].join("-");
}
export function weekOf(anchor: string, offset = 0) {
  const d = new Date(anchor + "T12:00:00");
  d.setDate(d.getDate() - ((d.getDay() + 6) % 7) + offset * 7);
  return Array.from({ length: 7 }, () => {
    const date = iso(d);
    d.setDate(d.getDate() + 1);
    return date;
  });
}
export function dayName(
  day: string,
  format: Intl.DateTimeFormatOptions = {
    weekday: "long",
    day: "numeric",
    month: "short",
  },
) {
  return new Date(day + "T12:00:00").toLocaleDateString("en-GB", format);
}
export function dish(d) {
  return d?.candidate.recipe?.title || "";
}
function words(text: string) {
  return text
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .toLowerCase()
    .replace(/[^\p{L}\d]+/gu, " ")
    .trim();
}
// Require a complete food name and avoid counting derivatives such as
// apple cider vinegar, chicken stock and peanut oil as the food itself.
function mentions(text: string, term: string) {
  const terms = [term];
  if (
    /(?:^| )(?:apples?|pears?|bananas?|melons?|watermelons?|tacos?|tortillas?|sausages?|galettes?|meatballs?|nuggets?|steaks?|burgers?|hotdogs?|cucumbers?|carrots?|eggs?)$/.test(
      term,
    )
  )
    terms.push(term.endsWith("s") ? term.slice(0, -1) : term + "s");
  return terms.some((t) => {
    const parts = text.split(" " + t + " ");
    return parts
      .slice(1)
      .some(
        (rest) =>
          !/^(?:cider|vinegar|stock|broth|bouillon|flavou?ring|extract|oil|powder|seasoning|juice|sauce)\b/.test(
            rest,
          ),
      );
  });
}
export function ideas(saved: any[], people: Person[], query: string) {
  const likes = people
    .flatMap((p) =>
      p.likes.map((food) => ({ who: p.name, food, term: words(food) })),
    )
    .filter((l) => l.term);
  const terms = words(query).split(" ");
  return saved
    .filter((d) => dish(d))
    .map((d) => {
      const title = " " + words(dish(d)) + " ";
      const lines = d.candidate.recipe.ingredients.flatMap((g) =>
        g.items.map((s) => " " + words(s) + " "),
      );
      const keywords = [title, ...lines, words(d.tags.join(" "))].join(" ");
      const ratings = people.flatMap((p) =>
        p.ratings?.[d.id] ? [{ who: p.name, ...p.ratings[d.id] }] : [],
      );
      const disliked = ratings.some((r) => r.reaction === "disliked");
      const hits = likes.flatMap((l) => {
        if (ratings.some((r) => r.who === l.who)) return [];
        const inTitle = mentions(title, l.term);
        return inTitle || lines.some((line) => mentions(line, l.term))
          ? [{ ...l, inTitle }]
          : [];
      });
      const rank =
        (disliked ? -1000000 : 0) +
        ratings.filter((r) => r.reaction !== "disliked").length * 10000 +
        ratings.filter((r) => r.reaction === "loved").length * 200 +
        new Set(hits.map((h) => h.who)).size * 100 +
        (d.tags.includes("Mains") || d.tags.includes("Soups") ? 4 : 0) +
        (hits.some((h) => h.inTitle) ? 2 : 0) +
        (d.favourite ? 1 : 0);
      return { d, hits, ratings, disliked, rank, keywords };
    })
    .filter((i) => terms.every((t) => i.keywords.includes(t)))
    .sort((a, b) => b.rank - a.rank || dish(a.d).localeCompare(dish(b.d)));
}
export function portions(m: Meal) {
  return m.original
    ? m.target +
        " " +
        (m.target === 1 && yieldInfo(m.source).label === "Servings"
          ? "serving"
          : yieldInfo(m.source).label.toLowerCase())
    : formatAmount(m.batch) + "× batch";
}
// Namespace planned rows so refreshing a week cannot remove single-recipe purchases.
export function weekPrefix(monday: string) {
  return "plan_" + monday + "_";
}
export function plannedItems(monday: string, m: Meal, d): ShoppingItem[] {
  const ratio = m.original ? m.target / m.original : m.batch;
  return recipeItems(
    d,
    ratio,
    dayName(m.date, { weekday: "short", day: "numeric", month: "short" }) +
      " · " +
      portions(m),
  ).map((i) => ({ ...i, id: weekPrefix(monday) + m.date + "_" + i.id }));
}
export function replaceWeek(
  monday: string,
  existing: ShoppingItem[],
  incoming: ShoppingItem[],
) {
  const keep = existing.filter((i) => !i.id.startsWith(weekPrefix(monday)));
  const checked = existing.filter(
    (i) => i.done && i.id.startsWith(weekPrefix(monday)),
  );
  return [
    ...keep,
    ...incoming.map((i) => {
      const j = checked.findIndex(
        (old) =>
          old.recipe === i.recipe &&
          old.text === i.text &&
          old.id.slice(0, -24) === i.id.slice(0, -24),
      );
      if (j === -1) return i;
      checked.splice(j, 1);
      return { ...i, done: true };
    }),
  ];
}
