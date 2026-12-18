from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parents[1] / "docs" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1400, "height": 900})
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto("http://127.0.0.1:8773/index.html", wait_until="networkidle")
    page.wait_for_selector("#kpis .value", timeout=60000)
    before = page.locator("#kpis .value").first.inner_text()
    page.screenshot(path=str(OUT / "executive.png"), full_page=True)
    page.select_option("#prior", "prior inpatient")
    page.wait_for_timeout(500)
    print("before", before, "prior", page.locator("#kpis .value").first.inner_text(), errors)
    page.goto("http://127.0.0.1:8773/drill.html", wait_until="networkidle")
    page.wait_for_selector("#genderChart", timeout=60000)
    page.screenshot(path=str(OUT / "drill.png"), full_page=True)
    page.goto("http://127.0.0.1:8773/details.html", wait_until="networkidle")
    page.wait_for_selector("#rows tr", timeout=60000)
    page.screenshot(path=str(OUT / "details.png"), full_page=False)
    browser.close()
