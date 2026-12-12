# Contributing to Bouffe

Use the setup and test commands in README.md. Keep the service local while developing. Run `python demo.py .private/demo` in the project virtual environment to create a separate sample library in a new directory. Set BOUFFE_DATA to its absolute path and use `python -m uvicorn app:app --port 8078 --no-proxy-headers` to serve it alongside the main library. The examples use fictional web addresses.

## Adding another import method

1. Convert one source at a time into the v1 [candidate format](contracts/recipe-import.v1.schema.json). See [examples](examples/recipe.json) and [demo.py](demo.py). Include original credit, links, archive information, times, methods and publisher notes. Preserve the language of the source. Leave gaps visible.
2. Use the schema from GET /api/v1/schema. For assistants that cannot fetch it, the **Create prompt** action includes it inline. No credentials belong in a prompt.
3. Send an authenticated POST to /api/v1/imports with a unique Idempotency-Key. Reuse the key only for retries with the same content. Attach a photo and text capture in separate requests. Return the review link. Editors decide whether to accept or merge each draft.
4. Test complete, partial, unavailable, archived, malformed and duplicate results. Include fractions, accented text, alternative methods, interrupted uploads and missing times. Add regression tests for changes to the schema or API.

## Local checks

Use the synthetic examples throughout. With the virtual environment active and dependencies installed, run these from the project root.

```sh
python -m unittest discover -s tests
npm test
npm run check
npm run build
python -m playwright install chromium
python tests/browser.py
```

The browser check starts a temporary server on a free loopback port with an empty database. It exercises manual and assistant imports, editing, serving sizes, cooking, shopping and filtering. To use an existing Chrome installation, set `BOUFFE_TEST_BROWSER=chrome`.

With Docker Compose v2, OpenSSL and a POSIX shell installed, run `python tools/check_deployment.py`. The check builds the source archive and tests the actual installer and backup script in a new temporary project using demo data. It removes only that project's test volumes and image. If necessary set `BOUFFE_TEST_SHELL` to a shell executable or `BOUFFE_TEST_SUBNET` to a free test network. [Continuous integration](.github/workflows/checks.yml) runs these checks without deployment credentials.

## Privacy and updates

Run `git config core.hooksPath .githooks` to enable the pre-commit check. Run `python tools/privacy.py --staged` manually after staging. It reads the Git index, so an unstaged change cannot hide a staged secret. CI runs the same check. The ZIP builder checks the files it packages. Both require a reviewed public file list and reject known private paths, credential patterns and private addresses.

Add household names, hostnames or source URLs to the ignored file `.private/privacy-terms.txt`, one literal per line. These case-insensitive checks run only where that file exists. Review `git diff --cached` and your Git author email before publishing. No pattern check identifies every possible disclosure.

For an existing desktop library outside this checkout, put the absolute path of its directory on one line in the ignored file `.bouffe-data`. Stop the server and back up the library before moving it. Keep the database and assets together. The server, maintenance commands and offline reader use `BOUFFE_DATA` first, then this file, then the default `data/` directory. An invalid pointer stops startup. Docker uses its own volume.

Dependabot proposes weekly npm, Python, Docker and workflow updates. Review major upgrades individually. Keep direct package versions exact, commit the npm lockfile and update third-party notices when licences or versions change.

## Release checks

1. Update the version in package.json and package-lock.json together. Update CHANGELOG.md and review dependency notices.
2. Add new public files to the sorted [source manifest](tools/source-files.txt). Run `python tools/release.py`. This writes a versioned ZIP and a SHA-256 file under `release/`. The tool only reads files listed in the manifest. The deployment bundle for a household must be kept separate.
3. Inspect the ZIP contents, run the checks above from a clean copy, and review the licence and [privacy guidance](SECURITY.md). Never attach real household data, device screenshots, logs or keys to an issue.

When proposing a change, explain what a household member can do differently and which checks you ran. For a data change include migration and rollback steps. For a UI change check both a small phone and a desktop, using a fictional library.
