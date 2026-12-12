# Cookbook and assistant guide

[Project overview and installation](../README.md)

## Using the cookbook

In **Ingredients**, enter a desired count or tap the minus and plus buttons. The checklist recalculates in both the recipe and cooking views. A range starts at the lower value. Tap **Based on** to change the starting count. For an unknown yield or a weight, adjust batches or choose **Set servings** and supply the original count. **Reset** restores the source amounts. Each browser remembers its own choices.

Scaling uses common number, range and fraction patterns in ingredient text. Verify ambiguous lines against the source, especially for package sizes, multiple units and fractional whole items. Instructions, times, temperatures, notes and sections labelled per item keep their original values. The saved cookbook and assistant exports always use source quantities.

- In **Add recipe**, choose **Manual** for a recipe, reference or note. A line beginning with `# ` creates a section.
- For a URL, copy the generated prompt into a browsing-capable assistant. Copy its JSON back or upload the file. Attach a photo or text/HTML capture separately if available. Review the content, source and suggested tags. Save it or keep it in Imports. For a list, queue all links and open each draft to get its prompt.
- The optional [import skill](../skills/import-recipe/SKILL.md), [prompt](../prompts/extract-recipe.md) and [schema](../contracts/recipe-import.v1.schema.json) use one format. A working [example](../examples/recipe.json) is included. Give the model page text if browsing is unavailable. An assistant can look for existing Wayback snapshots. Bouffe stores accepted results locally and does not need a model key.
- Choose **Start cooking** for one step at a time. Ingredient ticks are local to that browser. Favourites and kitchen notes are shared across paired devices.
- Open the menu on a connected screen and select **Get pairing code**. Enter it on another device within ten minutes. Each code works once and the sign-in lasts 30 days. Only share with household editors.
- **Ask AI** copies one recipe and a question. **Download for AI** provides the saved entries and kitchen notes for a chat without server access. Only attach them where you intend to share that data.

## Planning dinners

Open **Plan** at `/plan` to choose a dinner for each day of a Monday–Sunday week. You can bookmark a week with `/plan?week=2026-12-14`. In **Family preferences**, add a name and one liked food per line. All paired editors share this information. The plan and names stay out of single-recipe exports, prompts and the read and import APIs. The full household backup includes them.

Choose **Add dinner**. Search by ingredient, title or tag, or use **Only matches**. The suggestions highlight familiar words in titles and ingredients and favour dinner recipes. They cannot establish whether someone likes the dish or whether it meets any dietary restrictions. **Family staples** and **Write in a meal** let you schedule meals without saving a recipe.

Set portions for each dinner independently. Tap the planned recipe to open it at that size. The pencil changes the plan. If you change the source yield, check the planned portions again. Use **Shop this week** to review and transfer quantities. Write-in meals and serving notes need separate groceries. Review again after changing the plan. Updating the list replaces this week's planned rows, including manual edits to them, and preserves matching checkmarks. Other weeks, extras and separate recipe purchases are independent.

## Family ratings

On a saved recipe, expand **Family ratings** above Ingredients. Choose **Loved it**, **Would eat again** or **Didn’t like it** for each person who tried the dish. Add an optional adaptation, then **Save ratings**. You can change or clear individual ratings. Each person has one current rating per recipe. Renaming the person keeps their ratings. Removing a person also removes their ratings.

When choosing a dinner, select a person and use **Liked before**, or use **Everyone liked it** for the household. Both require a positive rating from each selected person. **Only matches** also admits familiar ingredients. Both filters exclude explicit dislikes. The unfiltered view keeps those recipes available at the end. All paired editors can see the ratings, as can clients with planning credentials that request family details.

## Assistant meal planning

Use the running desktop server locally. On another host set `BOUFFE_URL` to its private HTTPS address. Configure distinct, random tokens on the server and only give the client the access it needs. Leave remote access disabled by leaving the token values empty.

- `BOUFFE_PLAN_TOKEN` permits reading a week, requesting family details and previewing changes.
- `BOUFFE_PLAN_WRITE_TOKEN` also permits applying changes. This token can both preview and apply. Only give it to a trusted client. The digest checks for changes since preview. The client is responsible for getting approval.
- Recipe reads still require separate recipe access. Neither planning token can edit preferences, ratings, recipes or groceries.

Run `python cookbook.py plan 2027-01-06` for the week containing that date. Append `--family` for liked foods, ratings, adaptation notes and a lookup table of rated recipe titles. The HTTP equivalent is `GET /api/v1/plan?week=2027-01-04&family=true` with a Monday date. Remote requests use an Authorization bearer token. Omit the family parameter for the menu alone.

Use the returned Monday and current revision in a private JSON file. Replace the example ID with a saved recipe ID. Each entry replaces one complete dinner. Other dates stay untouched.

```json
{
  "week": "2027-01-04",
  "rev": 3,
  "changes": [
    {"date":"2027-01-04","recipe":"0123456789abcdef","original":4,"target":3,"note":"Serve sauce separately"},
    {"date":"2027-01-05","note":"Leftovers"},
    {"date":"2027-01-07","remove":true}
  ]
}
```

Use the source count for `original` and the chosen count for `target`. For unknown yields, omit both and use `batch` in half steps from 0.5 to 100. The default is one batch. Removal applies to an existing dinner only.

1. Run `python cookbook.py preview FILE` or POST the JSON to `/api/v1/plan/preview`. Inspect the before and after for each day. A preview makes no changes.
2. Once authorised, run `python cookbook.py apply FILE --confirm DIGEST` using the preview's confirm value, or POST the same JSON plus the `confirm` field to `/api/v1/plan/apply`. If the plan, ratings or affected recipe revisions changed, read and preview again.
3. Check the week in **Plan**. Use **Shop this week** separately to update groceries.

## Cooking and shopping

Use **Add to shopping list** underneath the serving controls. Untick anything you already have, then confirm. The list is shared by the household. Adding the same recipe again updates its quantities. An unchanged line that was already marked as bought keeps its checkmark. A changed quantity needs checking again. The recipe checklist stays independent.

Open **Shopping** on any connected device. Add extras, filter by recipe, edit or remove individual entries, and copy the remaining items by aisle. Matching quantities are combined when the units and descriptions are compatible. Expand a combined line to see each contribution. Aisles are suggestions. Ambiguous lines stay separate. The page checks for changes every five seconds while visible. **Undo** reverses your most recent list edit until another change arrives or you leave the page. The shared list needs a connection. Use **Copy** before leaving home if you expect to be offline.

In the cooking view, **Keep awake** requests a screen wake lock when supported. **Timer** is a visual countdown per recipe. Check the duration before starting. The timer remembers the finish time across a reload. It does not ring or send background notifications. Your phone can revoke a wake lock.

**Revision history** lets editors restore saved recipe text and files. Current kitchen notes, tags and favourite status are preserved. The replaced version remains available for undo. A full cookbook backup also contains the shopping list. Individual recipe exports omit that list.

**Ask AI** includes the current portions and selected method alongside the original recipe. After a search or filter, **Ask about results** copies only matching entries and excludes kitchen notes unless you opt in. Neither action calls an AI service.

## Ask an assistant locally

Point a coding assistant at this project and ask it to use [cookbook.py](../cookbook.py). It opens SQLite in read-only mode with the Python standard library. Ask for recipe links and source attribution. For instance, “Which pressure cooker mains in Bouffe feature chicken? Compare their prep times.”

```sh
python cookbook.py list
python cookbook.py search chicken "pressure cooker"
python cookbook.py search --tag Chicken --tag Mains --max-minutes 40
python cookbook.py search --ingredient courgette --favourite
python cookbook.py show RECIPE_ID
python cookbook.py pending
```

For a remote assistant on a trusted network, set the client environment variables `BOUFFE_URL` and `BOUFFE_READ_TOKEN`. Configure the same randomly generated read token on the server. GET /api/v1/recipes?q=lemon and GET /api/v1/recipes/{id} accept that token as Bearer authentication. Read clients see all saved entries and their notes. Drafts require editor access. A separate optional `BOUFFE_IMPORT_TOKEN` only creates drafts and attaches files to its own new drafts. POST a v1 candidate to /api/v1/imports with a unique Idempotency-Key and use the returned review link. Use multipart field file on POST /api/v1/imports/{id}/assets. Keep tokens out of prompts.

The read API accepts repeated tag and ingredient parameters along with max_minutes and favourite. For example, `/api/v1/recipes?tag=Mains&tag=Chicken&max_minutes=40` requires both tags. Time limits exclude missing totals and known extra waits. Alternative methods use the listed time for the first method. Check the publisher's notes for the full preparation schedule. Search recognises common spelling and ingredient variants. The PC menu shows a QR code for the configured private address. Scan it before entering the pairing code. No password is in the QR code.

## Submit a candidate from an assistant

With the project Python dependencies installed, run `python import_recipe.py path/to/recipe.json` to check a single object against the schema locally. A dash reads standard input. To create a review draft, configure BOUFFE_URL and BOUFFE_IMPORT_TOKEN locally and add `--submit`. The command returns the review link. It never approves the draft. The trusted loopback desktop instance can accept local submissions without a token. Other hosts require HTTPS. The command will not forward credentials through a redirect.

Retrying the same content reuses its idempotency key on the current installation. Use a new `--key` for an intentional second import. Server validation also checks source URLs and alternative cooking methods. Keep your file outside any public checkout. No source downloads occur as part of the command.
