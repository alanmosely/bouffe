import { title, source } from "./recipe.ts";
function fold(text: string) {
  return text.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "");
}
function words(d, search) {
  return fold(
    [
      title(d),
      d.candidate.source.title,
      ...(search[d.id]?.aliases || []),
      d.notes,
      d.tags.join(" "),
      d.candidate.source.author,
      source(d),
      d.candidate.reference_or_note,
      ...(d.candidate.recipe?.ingredients || []).flatMap((g) => g.items),
    ].join(" "),
  );
}
export type SearchInfo = Record<
  string,
  { aliases: string[]; minutes: number | null }
>;
type Criteria = {
  section: string;
  filterTags: string[];
  maxMinutes: number;
  q: string;
  order: string;
};
export function filterRecipes(
  base: any[],
  searchInfo: SearchInfo,
  { section, filterTags, maxMinutes, q, order }: Criteria,
) {
  function minutes(d) {
    return searchInfo[d.id]?.minutes ?? 1e6;
  }
  const terms = fold(q).trim().split(/\s+/);
  return base
    .filter(
      (d) =>
        (section === "All" ||
          d.tags.includes(section) ||
          (section === "Notes" && d.candidate.record_kind !== "recipe")) &&
        filterTags.every((t) => d.tags.includes(t)) &&
        (!maxMinutes ||
          ((searchInfo[d.id]?.minutes ?? Infinity) <= maxMinutes &&
            !(
              d.candidate.recipe?.alternative_methods &&
              d.candidate.recipe.steps
                .slice(1)
                .some((g) => filterTags.includes(g.heading))
            ))) &&
        containsTerms(d, searchInfo, terms),
    )
    .sort((a, b) =>
      order === "A–Z"
        ? title(a).localeCompare(title(b))
        : order === "Newest"
          ? b.updated.localeCompare(a.updated)
          : order === "Quickest"
            ? minutes(a) - minutes(b)
            : (a.rank ?? -1) - (b.rank ?? -1),
    );
}
function containsTerms(d, searchInfo, terms: string[]) {
  const text = words(d, searchInfo);
  return terms.every((t) => text.includes(t));
}
