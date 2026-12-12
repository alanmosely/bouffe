// Work from the source line every time. Keep units and notes in their original language.
const fractions: Record<string, number> = {
  "⅛": 1 / 8,
  "¼": 1 / 4,
  "⅜": 3 / 8,
  "½": 1 / 2,
  "⅝": 5 / 8,
  "¾": 3 / 4,
  "⅞": 7 / 8,
  "⅓": 1 / 3,
  "⅔": 2 / 3,
  "⅙": 1 / 6,
  "⅚": 5 / 6,
  "⅕": 1 / 5,
  "⅖": 2 / 5,
  "⅗": 3 / 5,
  "⅘": 4 / 5,
  "⅐": 1 / 7,
  "⅑": 1 / 9,
  "⅒": 1 / 10,
};
const glyph = "[" + Object.keys(fractions).join("") + "]";
const ratio = "\\d+\\s*[/⁄]\\s*\\d+";
const number =
  "(?:\\d+(?:\\s*(?:and\\s+)?" +
  glyph +
  "|(?:\\s+(?:and\\s+)?|-)" +
  ratio +
  ")|" +
  ratio +
  "|" +
  glyph +
  "|\\d{1,3}(?:,\\d{3})+|\\d+(?:[.,]\\s*\\d+)?|[.,]\\d+)";
const amount = new RegExp(number, "gu");
const prefixAmount = new RegExp("^(" + number + ")(?=\\s|[a-zA-Z])", "u");
export function leadingAmount(line: string) {
  const m = prefixAmount.exec(line);
  if (!m) return null;
  const value = readAmount(m[1]);
  if (!Number.isFinite(value) || value <= 0) return null;
  return { value, rest: line.slice(m[1].length).trim() };
}
const unit =
  /^\s*(?:kg|g|grams?|mg|l|litres?|liters?|ml|cl|oz|(?:fluid\s+)?ounces?|lb[s]?|pounds?|cups?|tablespoons?|teaspoons?|tbsps?|tsp[s]?|tbs|sticks?|pinches|pinch|slices?|eggs?|œufs?|cloves?|strips?|leaves|sprigs?|bunch(?:es)?|drops?|quarts?|pints?|gallons?|cans?)\b/i;
const fixed =
  /^\s*[-–]?\s*(?:(?:inches|inch|cm|mm|minutes?|mins?|hours?|hrs?|seconds?|secs?|days?|degrees?|f|c)\b|°|º|%|["″′']|[×x]\s*\d+\s*(?:inches|inch|cm|mm|"))/i;
const packageWords =
  /\b(?:cans?|tins?|bags?|packs?|packets?|jars?|boxes?|bottles?|cartons?|packages?)\b/i;

function readAmount(raw: string) {
  const text = raw.replace(/\band\b/gi, "").trim();
  const last = text.slice(-1);
  if (fractions[last])
    return Number(text.slice(0, -1).trim()) + fractions[last];
  const frac = text.match(/^(?:(\d+)[\s-]+)?(\d+)\s*[/⁄]\s*(\d+)$/);
  if (frac) return Number(frac[1] || 0) + Number(frac[2]) / Number(frac[3]);
  return Number(
    text
      .replace(/\s/g, "")
      .replace(/,(?=\d{3}\b)/g, "")
      .replace(",", "."),
  );
}

export function formatAmount(n: number) {
  const whole = Math.floor(n + 1e-9);
  const part = n - whole;
  if (Math.abs(part) < 1e-8) return String(whole);
  for (const [symbol, value] of Object.entries(fractions)) {
    if (Math.abs(part - value) < 1e-8) return (whole || "") + symbol;
  }
  // Avoid losing tiny amounts by rounding them to zero.
  return String(Number(n.toPrecision(Math.max(3, String(whole).length + 1))));
}

export function yieldInfo(raw = "") {
  const v = (raw || "").trim();
  const m = v.match(
    /^(?:(?:about|makes|serves|yield|yields|pour|environ)\s*:?\s*)?(\d+)(?:\s*(?:[-–—]|to|à)\s*(\d+))?\s*(.*)$/i,
  );
  const unknown = { base: 0, label: "Servings", range: false };
  if (!m || !Number(m[1])) return unknown;
  const tail = m[3].trim();
  if (
    tail &&
    !/^(?:people|persons?|portions?|servings?|serves|personnes?)\b/i.test(tail)
  ) {
    const count = tail.match(
      /^(?:\d+[- ]inch\s+)?(macarons?|slices?|bars?|cookies?|pièces?|pancakes?|muffins?|pizza pies|pizzas?|biscuits?|rolls?|pieces?|glasses|bowls?|cupcakes?|waffles?|loaves|tacos?|galettes?)\b/i,
    );
    if (!count) return unknown;
    return {
      base: Number(m[1]),
      label: count[1][0].toUpperCase() + count[1].slice(1),
      range: !!m[2],
    };
  }
  return { base: Number(m[1]), label: "Servings", range: !!m[2] };
}

export function isPerItem(heading: string | null) {
  return (
    !!heading &&
    /\b(?:per (?:galette|person|portion|pancake|serving|pizza|item|piece|roll)|par (?:galette|personne|portion))\b/i.test(
      heading,
    )
  );
}

// Adjust a small set of unambiguous English units and count nouns only.
const noun =
  /^(\s+(?:(?:large|small|medium|red|green|sweet|fresh|garlic|minced|bay|ripe|yellow|whole|ground|unsalted|black|white)\s+)*)(teaspoons?|tablespoons?|cups?|ounces?|pounds?|grams?|sprigs?|slices?|cloves?|cans?|eggs?|onions?|carrots?|oranges?|lemons?|limes?|peppers?|potato(?:es)?|lea(?:f|ves)|avocados?|apples?|jars?|sticks?|packets?|bags?|quarts?|gallons?|drops?)\b/i;
function agree(s: string, n: number) {
  return s.replace(noun, (_, space, name) => {
    const word = name.toLowerCase();
    const singular =
      word === "leaves"
        ? "leaf"
        : word === "potatoes"
          ? "potato"
          : word.replace(/s$/, "");
    const result =
      n <= 1 + 1e-9
        ? singular
        : singular === "leaf"
          ? "leaves"
          : singular === "potato"
            ? "potatoes"
            : singular + "s";
    return (
      space +
      (name[0] === name[0].toUpperCase()
        ? result[0].toUpperCase() + result.slice(1)
        : result)
    );
  });
}

// Tidy artefacts of the source website's separate quantity and note fields
// only at display time. Keep the underlying recipe and its original wording.
export function ingredientText(line: string, factor: number) {
  return scaleLine(line, factor)
    .replace(/\s+\(,\s*([^()]+(?:\([^()]*\)[^()]*)*)\)$/u, ", $1")
    .replace(/\(\(([^()]+)\)\)$/u, "($1)");
}

export function scaleLine(line: string, factor: number) {
  if (factor === 1 || !Number.isFinite(factor) || factor <= 0) return line;
  const text = line
    .replace(/^(Juice (?:of|from) )half a /i, "$1½ ")
    .replace(/\bfour slices\b/i, "4 slices")
    .replace(/\bone of each\b/i, "1 of each");
  let scaled = false;
  let skipRange = false;
  let consumed = 0,
    output = "";
  text.replace(amount, (raw, i) => {
    const before = text.slice(0, i);
    const after = text.slice(i + raw.length);
    const range =
      /\d|[¼½¾⅐-⅞]/.test(before) && /(?:[-–—]|\bto|\bou|\bà)\s*$/i.test(before);
    const skip = skipRange && range;
    skipRange = false;
    if (
      skip ||
      /[\p{L}\d]$/u.test(before) ||
      /-to-$/i.test(before) ||
      /\b(?:notes?|step|no\.?|item|#)\s*$/i.test(before)
    )
      return raw;
    const endRange = after.match(/^\s*(?:[-–—]|to|ou|à)\s*[\d.,¼½¾⅐-⅞/⁄]+/i);
    const end = endRange ? after.slice(endRange[0].length) : after;
    const dimensions =
      (fixed.test(end) && !/^\s+c\./.test(end)) ||
      /^\s*[-–]?\s*(?:g|oz|lb|grams?|ounces?|pounds?)\b[^,()]{0,10}\beach\b/i.test(
        end,
      );
    const packageSize =
      scaled &&
      ((packageWords.test(before.split(/[,;]/).at(-1)!) && unit.test(after)) ||
        (/(?:×|\bx|a)\s*$/i.test(before) && unit.test(after)) ||
        /^\s*[-–]?\s*(?:oz|ounce|lb|g|ml)s?\.?\s*\)?\s*(?:can|tin|piece|pack|bag|jar|carton|box)\b/i.test(
          after,
        ));
    if (
      dimensions ||
      packageSize ||
      /^\s*-to-\d/i.test(after) ||
      /^\s*(?:to|-)\s*\d+\s*[- ]?(?:inch|cm|mm|°)/i.test(after)
    ) {
      skipRange = !!endRange;
      return raw;
    }
    if (range && !scaled && !unit.test(after)) return raw;
    const leading =
      !before.trim() ||
      /(?:^about|^approximately|^roughly|^around|^approx\.?|^~|:|,|\b(?:of|from|plus|or|ou|soit|with|use|is)|\+)\s*$/i.test(
        before,
      );
    const equivalent =
      unit.test(after) || (endRange && unit.test(end)) || (scaled && range);
    if (!leading && !equivalent) return raw;
    if (
      scaled &&
      !range &&
      /\d\s+$/.test(before) &&
      /^\s*(?:ounce|oz|lb|pound|gram|g)\b/i.test(after)
    )
      return raw;
    if (
      scaled &&
      /(?:about|~)?\s*\d+\s+to\s+/.test(before) &&
      /^\s*(?:ounces?|g)\b[^,]*each/i.test(after)
    )
      return raw;
    if (scaled && /^\s*(?:ounces?|g|lb)\b[^,]{0,26}\beach\b/i.test(end)) {
      skipRange = !!endRange;
      return raw;
    }
    if (
      scaled &&
      /(?:\d|\b(?:cup|teaspoon|tablespoon)s?)\s+$/.test(before) &&
      /^\s*[-–](?:ounce|lb|gram)/i.test(after)
    )
      return raw;
    if (/^\s*(?:[a-z]+)?\s*%\b/i.test(after)) return raw;
    const value = readAmount(raw);
    if (!Number.isFinite(value) || value <= 0) return raw;
    scaled = true;
    const result = value * factor;
    const display = /^\s*(?:kg|g|grams?|ml|mg|oz|ounces?)\b/i.test(after)
      ? String(Number(result.toPrecision(4)))
      : formatAmount(result);
    output += text.slice(consumed, i) + display;
    consumed = i + raw.length;
    const words = after.match(noun)?.[0];
    if (words) {
      output += agree(words, result);
      consumed += words.length;
    }
    return raw;
  });
  return (output + text.slice(consumed))
    .replace(
      /^([\d¼½¾⅐-⅞.]+) a (\d+(?:\.\d+)?\s*(?:g|ml|oz)) can\b/i,
      (_, count, size) =>
        count + " × " + size + " can" + (readAmount(count) > 1 ? "s" : ""),
    )
    .replace(
      /^(\d+) (\([^)]+\)) can\b/i,
      (_, count, size) =>
        count + " " + size + (count === "1" ? " can" : " cans"),
    );
}
