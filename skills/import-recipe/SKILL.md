---
name: import-recipe
description: Extract a recipe or food article for Bouffe from a URL, archived snapshot or supplied text. Produce import JSON or submit a review draft when requested.
---
Read the prompt and schema in the Bouffe checkout at ../../prompts/extract-recipe.md and ../../contracts/recipe-import.v1.schema.json. Alternatively fetch GET /api/v1/prompt?url=... from the configured Bouffe server. Follow that extraction contract. Keep the submitted URL and actual source separate. Never send private tokens to a publisher. If an archive is unavailable, report missing content.

Return the JSON by default. For requested direct submission use only the operator-configured BOUFFE_URL and BOUFFE_IMPORT_TOKEN via a local client. POST the object to /api/v1/imports with Bearer authentication and one Idempotency-Key per candidate, reusing the key for retries. On 422 repair only documented field errors, on conflict stop and report the conflict. Return the review link from the response. If the service cannot be reached, provide the JSON file. Never accept a draft for the reviewer or include secrets in output.
