import { yieldInfo, formatAmount } from "./servings.ts";
export function scaledYield(recipe, base, desired, ratio) {
  if (ratio === 1) return yieldText(recipe);
  return base
    ? desired +
        " " +
        (desired === 1
          ? yieldInfo(recipe.yield)
              .label.toLowerCase()
              .replace(/loaves$/, "loaf")
              .replace(/glasses$/, "glass")
              .replace(/(?<!s)s$/, "")
          : yieldInfo(recipe.yield).label.toLowerCase())
    : formatAmount(ratio) + "× batch";
}
export function title(d) {
  return d.candidate.recipe?.title || d.candidate.source.title || "Untitled";
}
export function host(s) {
  try {
    return new URL(s).hostname.replace(/^www\./, "");
  } catch {
    return "";
  }
}
export function prettyTime(v) {
  let m = v?.match(/^(\d+) min$/);
  if (!m || +m[1] < 60) return v;
  let n = Number(m[1]);
  return Math.floor(n / 60) + "h" + (n % 60 ? " " + (n % 60) + "m" : "");
}
export function duration(a) {
  if (!a) return "";
  if (a.total_time)
    return prettyTime(a.total_time) + (a.extra_time ? " + wait" : "");
  return a.cook_time
    ? prettyTime(a.cook_time) + " cook"
    : a.prep_time
      ? prettyTime(a.prep_time) + " prep"
      : "";
}
export function yieldText(a) {
  let v = a?.yield || "";
  return /^\d+$/.test(v) ? v + " servings" : v;
}
export function source(d) {
  let s = d.candidate.source;
  return s.publisher || host(s.original_url) || s.author || "Personal note";
}
export function normal(u) {
  try {
    let x = new URL(u);
    x.hash = "";
    for (let k of [...x.searchParams.keys()])
      if (k.startsWith("utm_")) x.searchParams.delete(k);
    return (
      x.host.replace(/^www\./, "") + x.pathname.replace(/\/$/, "") + x.search
    );
  } catch {
    return "";
  }
}
export function matching(d, docs) {
  let s = d?.candidate.source;
  if (!s) return [];
  let ns = [normal(s.original_url), normal(s.accessed_url)].filter(Boolean);
  return docs.filter(
    (x) =>
      x.id !== d.id &&
      ((d.capture && x.capture === d.capture) ||
        [x.candidate.source.original_url, x.candidate.source.accessed_url].some(
          (t) => ns.includes(normal(t)),
        )),
  );
}
export function snapshotOriginal(url: string) {
  return (
    url?.match(
      /^https?:\/\/web\.archive\.org\/web\/[^/]+\/(https?:\/\/.+)$/i,
    )?.[1] || url
  );
}
export function differences(a, b) {
  function sections(d) {
    let r = d.candidate.recipe,
      s = d.candidate.source;
    return {
      Title: title(d),
      Credit: [s.author, s.publisher, s.original_url]
        .filter(Boolean)
        .join(" · "),
      Yield: r?.yield,
      Prep: r?.prep_time,
      Cook: r?.cook_time,
      Total: r?.total_time,
      Waits: r?.extra_time,
      "Source notes": r?.source_notes,
      Ingredients: lines(r?.ingredients),
      Method: lines(r?.steps),
      Text: d.candidate.reference_or_note,
      Archive: s.archive_url,
    };
  }
  const old = sections(a),
    fresh = sections(b);
  return Object.keys(old)
    .filter((k) => (old[k] || "") !== (fresh[k] || ""))
    .map((k) => ({ field: k, old: old[k], fresh: fresh[k] }));
}
export function groups(s: string) {
  let a: { heading: string | null; items: string[] }[] = [];
  for (let line of s
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean)) {
    if (line.startsWith("# ")) {
      a.push({ heading: line.slice(2), items: [] });
      continue;
    }
    if (!a.length) a.push({ heading: null, items: [] });
    a.at(-1).items.push(line);
  }
  return a.filter((g) => g.items.length);
}
export function lines(gs) {
  return (gs || [])
    .map((g) => (g.heading ? "# " + g.heading + "\n" : "") + g.items.join("\n"))
    .join("\n");
}
export function blank(url = "") {
  return {
    schema_version: 1,
    record_kind: "recipe",
    extraction_status: url ? "unavailable" : "complete",
    source: {
      original_url: url || null,
      title: host(url) || null,
      author: null,
      publisher: null,
      method: url ? "unavailable" : "manual",
    },
    recipe: null,
    reference_or_note: null,
    suggested_tags: [],
    issues: url ? ["Waiting for extraction"] : [],
    extraction: {},
  };
}
