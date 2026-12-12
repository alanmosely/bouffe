# Bouffe

A self-hosted family cookbook for phones, tablets and desktops. Keep recipes, original credits, photos and source captures together. Search by ingredient, scale a recipe at the counter, then turn a week of dinners into a shared shopping list.

**[Cookbook guide](docs/guide.md)** · **[Server setup](#linux-server)** · **[Assistant API](docs/guide.md#assistant-meal-planning)** · **[Architecture](docs/architecture.md)** · **[Contributing](CONTRIBUTING.md)**

## Try it locally

Use Python 3.11–3.13 and Node 24 or 26 with npm. These commands build the web app and create a separate demo library with fictional examples. Run them from the project root.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
npm ci
npm run build
python demo.py .private/demo
BOUFFE_DATA="$PWD/.private/demo" python app.py
```

Open [the local cookbook](http://127.0.0.1:8077). The demo command requires a new directory. To reopen the demo, repeat just the final command with the environment active. To start a personal cookbook, run `python app.py` without the demo setting. The default library lives under `data/`.

### Windows PowerShell

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt
npm ci
npm run build
.venv/Scripts/python demo.py .private/demo
$env:BOUFFE_DATA = (Resolve-Path .private/demo).Path
.venv/Scripts/python app.py
```

Start a new shell to use the default library. [start.ps1](start.ps1) launches it in the background after setup. Pass a private HTTPS address with `-PhoneUrl` to display it in Settings.

## What you can do

- Save a recipe by hand or give a browsing assistant the [extraction prompt](prompts/extract-recipe.md) and review its JSON. The server needs no model key.
- Keep the publisher, author, original link, archive link and earlier versions. Review duplicates before replacing a recipe.
- Adjust portions, tick off ingredients and cook one step at a time. See the [scaling limits](docs/guide.md#using-the-cookbook).
- Record ratings by person, plan dinners, and review the week's ingredients before adding them to Shopping.
- Give a trusted assistant separate access to search, draft imports or meal planning. Use [the guide](docs/guide.md) to set up the appropriate role.

## Privacy

Desktop mode trusts processes on the same computer. Keep it bound to loopback. For shared access use the authenticated server configuration below and a private network. Paired devices share editing rights. Keep credentials, personal recipes, family information, captures, photographs and backups private. Read the [security guide](SECURITY.md) before connecting other devices.

## Linux server

Use Docker with [Compose v2](https://docs.docker.com/reference/cli/docker/compose/up/), OpenSSL and a fresh, private project directory. Use the same directory and project name for future upgrades so Compose finds the cookbook volume.

1. To transfer an existing library, save a full **Export cookbook ZIP** as `bouffe-backup.zip` beside the installer. Run `sh install.sh --check` for an isolated trial restore. The trial can create an empty volume and a network. Check the record and asset counts. Keep a separate copy of the original.
2. Run `sh install.sh` to restore and start, or use `sh install.sh --empty` for a new library with no transfer file. Save the generated password from `.env` in a password manager. You can supply your own private `.env` first. Set distinct credentials for each enabled role. Never commit it.
3. Check `docker compose ps` and `docker compose port bouffe 8077`. The readiness probe at `/api/health` checks the web entry point, storage and database tables. A missing database stops server startup. If startup fails after initialisation, fix the configuration and retry `docker compose up -d --wait` without restoring again.
4. Proxy the loopback service privately. For [Tailscale Serve](https://tailscale.com/docs/reference/tailscale-cli/serve), check `tailscale serve status` first. If port 8443 is free and the local port is 8077, use `tailscale serve --bg --https=8443 http://127.0.0.1:8077`. Set `BOUFFE_PHONE_URL` to the private HTTPS base in `.env` and run `docker compose up -d --wait`. Confirm sign-in, counts, photos, planning and source links before switching devices and assistant clients.

### Verified backups

Run `sh backup.sh` on the host to save a timestamped private ZIP under `backups/`. Pass an absolute directory as the first argument to choose another location. The script uses the running container, restores the new ZIP to temporary storage and checks content and asset hashes before publishing it. Schedule this command using the host scheduler and monitor its exit status, free space and backup age. No files expire automatically. Keep an independent off-host copy. The archive includes notes, family ratings, plans, groceries, pending imports and history. Passwords, tokens and sessions stay on the original host.

### Automatic rotation

On a Linux Docker host with Python 3.11 or later, schedule `python3 /absolute/path/to/tools/nightly.py --docker /private/backup/directory` daily as the Compose operator. Use the same project name as the installer. Each run restores the export in temporary storage and checks the records and asset hashes before replacing that UTC day's recovery point. The default is 30 successful days. Use `--keep N` to change it. Only dated `bouffe-nightly-YYYY-MM-DD.zip` files in the selected directory expire. Keep manual exports and independent off-host backups.

For a native Linux install, [the systemd user units](deploy/) expect the built source under `~/.local/share/bouffe/current`, a sibling `venv` with the runtime dependencies and an initialised sibling `library`. Keep credentials in a mode 600 `~/.config/bouffe/server.env`. Install the three units in `~/.config/systemd/user/`, reload with `systemctl --user daemon-reload` and enable `bouffe.service` and `bouffe-backup.timer` with `systemctl --user enable --now`. Check that the account has lingering enabled for unattended operation. The timer runs at 03:15 server time and catches up after downtime. Run `systemctl --user start bouffe-backup.service` for a trial and inspect its journal. No Docker access is needed in this mode.

The command-line clients can read a private `.private/client.json` object containing `BOUFFE_URL` and the required token variables as strings. Protect this file like a password. Setting a URL, a token or `BOUFFE_DATA` in the environment disables automatic client configuration.

## Upgrades and recovery

Before changing versions, export a full ZIP and keep the previous source release. Verify a restore into a fresh directory using a separate BOUFFE_DATA path or a separate Compose project and volume. Keep your original project name, .env and volume when upgrading. Run `docker compose up -d --build --wait` and verify counts, a photo, notes and an import. To roll back, restore the earlier source and its backup into a new project and check it before switching the private address. Never remove your only data volume.

For one saved item, open **Revision history** and export its ZIP. Each ZIP includes Markdown, a versioned library file, local assets, saved history and checksums. Recipe entries also have Schema.org JSON for interchange. The library file remains the complete record for multiple methods, source notes and missing values.

## Development

Run `python -m unittest discover -s tests`, `npm test`, `npm run check` and `npm run build`. See [Contributing](CONTRIBUTING.md) for the browser and Docker checks and [changes](CHANGELOG.md) for release notes.

## Licence

Bouffe's original code is available under the [MIT licence](LICENSE). Dependencies and bundled fonts have their own [notices](THIRD_PARTY_NOTICES.md). The licence does not cover recipes, text, captures or photographs you add. Only distribute material you have permission to share.
