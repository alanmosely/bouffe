# Architecture

The server runs one FastAPI process, serves the built Svelte client from `dist/` and keeps a household database and assets in one data directory. The command-line tools use localhost or the configured private address. Updates check a revision or the original field values in a SQLite transaction.

## Server

| File | Responsibility |
| --- | --- |
| [app.py](../app.py) | Assemble the HTTP app, readiness probe, frontend routes and local tool entry points |
| [storage.py](../bouffe/storage.py) | Open one SQLite connection per operation, initialise tables and store hashed assets |
| [access.py](../bouffe/access.py) | Pairing, editor sessions, request checks and API roles |
| [contract.py](../bouffe/contract.py) | Shared import schema and candidate validation |
| [recipes.py](../bouffe/recipes.py) | Recipe queries, draft review, attachments and revisions |
| [planning.py](../bouffe/planning.py) | Preferences, ratings, dinners and assistant previews |
| [shopping.py](../bouffe/shopping.py) | Grocery list and revision checks against the meal plan |
| [archive.py](../bouffe/archive.py) | Portable ZIPs, Markdown, Schema.org and restore |
| [manage.py](../manage.py) | Deployment checks, verified backups and first start |

Pass a new `Store` to `create_app` to isolate a database and pairing state. The standard entry point reads `BOUFFE_DATA` at import. Set it before starting a test process. Pairing codes are in memory, so use a single server worker. The client stores some cooking state in the browser.

## Frontend

[App.svelte](../src/App.svelte) owns routing, API calls, shared selections and dialog state. The recipe header, editor, cooking view, ingredient list and catalogue render independently. Keep pure calculations in TypeScript so Node can exercise them without mounting a browser.

- [recipe.ts](../src/recipe.ts) formats entries, compares revisions and recognises duplicate URLs.
- [library.ts](../src/library.ts) combines search terms, tags, course, time and sort order.
- [servings.ts](../src/servings.ts) parses amounts conservatively. Recipes retain their source text.
- [planner.ts](../src/planner.ts) ranks suggestions and replaces one week's groceries.
- [shopping.ts](../src/shopping.ts) merges compatible amounts and groups by aisle.

## Data boundaries

An assistant import creates a draft. An editor reviews and saves it. A recipe revision retains previous source text and files. Serving changes are a view preference. Dinner quantities are saved separately. A weekly grocery update requires a separate review.

The planner stores people and meals together. The editor sends a PATCH to `/api/planner` with the original and desired dinner for one date, preferences for one named person or changed ratings for one recipe. The server checks those values against the latest plan inside a write transaction. A conflict rejects the whole request. Profiles retain new ratings during preference edits. Removing a person also checks their ratings. Names identify people, so reload after a rename. Weekly groceries check the reviewed dinners, recipe revisions and shopping list revision.

Every accepted planner edit still increments the shared revision. Whole-plan PUT and assistant previews use that revision. The assistant confirmation digest binds the proposed changes to the preview and affected recipe revisions. The caller is responsible for user approval.

A full export includes the planner and shopping documents. Per-entry exports exclude both. Authentication secrets and sessions do not travel with the cookbook. For migrations, test a restore in an empty volume before changing the active installation.
