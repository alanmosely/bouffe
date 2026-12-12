"""Mobile regression test with an isolated server and synthetic data only."""

import json
import os
import secrets
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright


def concurrent_edits(page, phone):
    recipe_url = page.url
    phone.goto(recipe_url.split("/recipe/")[0] + "/plan")
    phone.get_by_role("button", name="Add person").click()
    phone.get_by_label("Name", exact=True).fill("Sam")
    phone.get_by_role("button", name="Save preferences").click()
    phone.locator(".person").wait_for()

    page.locator(".family .summary").click()
    page.get_by_text("Loved it", exact=True).click()
    phone.locator('[aria-label^="Add dinner for"]').first.click()
    phone.get_by_text("Write in a meal", exact=True).click()
    phone.get_by_placeholder("e.g. Leftovers").fill("Picnic")
    phone.get_by_role("button", name="Save dinner").click()
    phone.locator(".dinner").first.wait_for()
    page.get_by_text("Save ratings", exact=True).click()
    expect(page.locator(".family")).to_contain_text("Ratings saved")
    phone.reload()
    expect(phone.locator(".planner")).to_contain_text("Picnic")

    phone.goto(recipe_url)
    phone.locator(".family .summary").click()
    note = phone.locator(".family input")
    note.fill("Extra mint")
    page.locator(".family input").fill("Less mint")
    page.get_by_text("Save ratings", exact=True).click()
    expect(page.locator(".family")).to_contain_text("Ratings saved")
    phone.get_by_text("Save ratings", exact=True).click()
    expect(phone.locator(".family")).to_contain_text("another device")
    expect(note).to_have_value("Extra mint")
    phone.get_by_text("Reload saved ratings").click()
    expect(note).to_have_value("Less mint")
    page.locator(".family .summary").click()


def exercise(page, phone):
    def button(label):
        page.get_by_role("button", name=label, exact=True).first.click()

    def fill(label, value):
        page.get_by_label(label, exact=True).fill(value)

    button("Add recipe")
    button("Manual")
    fill("Title", "Mint tea")
    fill("Servings or yield", "Serves 2")
    fill("Ingredients", "400 ml water\n6 mint leaves")
    fill("Method", "Boil water\nSteep mint")
    button("Save to cookbook")
    page.locator(".hero").wait_for()
    concurrent_edits(page, phone)
    fill("Desired servings", "4")
    expect(page.locator(".ing").first).to_contain_text("800")
    button("Start cooking")
    button("Next step")
    expect(page.locator(".step p")).to_have_text("Steep mint")
    button("Finish")
    button("Add to shopping list")
    page.locator(".dialog .stickyBottom button").click()
    page.locator(".shopping .product").first.wait_for()
    button("Cookbook")
    button("Add recipe")
    fill("Recipe URLs", "https://example.org/recipe")
    button("Create prompt")
    page.locator("#prompt").wait_for()
    button("Paste JSON")
    example = json.loads(Path("examples/recipe.json").read_text(encoding="utf8"))
    example["source"].update(original_url="https://example.org/recipe", method="live")
    fill("Recipe JSON", json.dumps(example))
    button("Review import")
    # Hold the save open so a fast second tap cannot open the old draft.
    def check_saving(route):
        try:
            expect(page.get_by_role("button", name="Edit", exact=True)).to_be_disabled()
        finally:
            route.continue_()

    page.route("**/api/records/*", check_saving, times=1)
    button("Save recipe")
    button("Edit")
    expect(page.get_by_role("button", name="Save to cookbook")).to_be_visible()
    fill("Title", "Lemon fizz")
    button("Save to cookbook")
    expect(page.locator(".hero h1")).to_have_text("Lemon fizz")
    button("Revision history")
    page.locator(".dialog details").first.wait_for()
    page.keyboard.press("Escape")
    button("Cookbook settings")
    page.get_by_text("Back up your library").wait_for()
    page.keyboard.press("Escape")
    page.locator(".toolbar .plain").first.click()
    fill("Search recipes or ingredients", "lemon")
    expect(page.locator(".card")).to_have_count(1)
    page.locator(".filters").click()
    page.locator(".stickyBottom .primary").click()
    button("Ask about results")
    page.get_by_label("Question about results").wait_for()
    page.keyboard.press("Escape")
    for width in [320, 390, 768, 1280]:
        page.set_viewport_size({"width": width, "height": 820})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width


def main():
    with tempfile.TemporaryDirectory() as directory, sync_playwright() as pw:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        env = {
            key: value
            for key, value in os.environ.items()
            if not key.startswith("BOUFFE_")
        }
        password = secrets.token_hex(24)
        env.update(BOUFFE_DATA=directory, BOUFFE_DESKTOP="0", BOUFFE_PASSWORD=password)
        python = os.environ.get("BOUFFE_TEST_PYTHON", sys.executable)
        server = subprocess.Popen(
            [
                python,
                "-m",
                "uvicorn",
                "app:app",
                "--port",
                str(port),
                "--log-level",
                "error",
                "--no-proxy-headers",
            ],
            env=env,
        )
        try:
            for _ in range(100):
                if server.poll() is not None:
                    raise RuntimeError("Test server exited")
                try:
                    with urlopen(url + "/api/health", timeout=1) as r:
                        if r.status == 200:
                            break
                except OSError:
                    time.sleep(0.2)
            else:
                raise RuntimeError("Build frontend before browser tests")
            browser = pw.chromium.launch(
                channel=os.getenv("BOUFFE_TEST_BROWSER"), headless=True
            )
            page = browser.new_page(
                viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True
            )
            page.set_default_timeout(10000)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url)
            page.get_by_placeholder("Pairing code or password").fill(password)
            page.get_by_role("button", name="Connect", exact=True).click()
            page.get_by_role("button", name="Cookbook settings").click()
            page.get_by_role("button", name="Get pairing code").click()
            code = page.locator(".code").inner_text()
            assert code.isdigit() and len(code) == 8
            phone = browser.new_page(viewport={"width": 320, "height": 780})
            phone.goto(url)
            phone.get_by_placeholder("Pairing code or password").fill(code)
            phone.get_by_role("button", name="Connect", exact=True).click()
            phone.get_by_role("button", name="Cookbook settings").wait_for()
            phone.on("pageerror", lambda e: errors.append(str(e)))
            page.keyboard.press("Escape")
            exercise(page, phone)
            assert not errors, errors
            browser.close()
            print("Mobile and desktop checks passed")
        finally:
            server.terminate()
            server.wait(timeout=15)


if __name__ == "__main__":
    main()
