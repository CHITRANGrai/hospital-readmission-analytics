from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto("https://hospital-readmission-analytics.vercel.app/", wait_until="networkidle", timeout=60000)
    page.wait_for_selector("#kpis .value", timeout=60000)
    print("title", page.title())
    print("before", page.locator("#kpis .value").first.inner_text())
    page.select_option("#prior", "prior inpatient")
    page.wait_for_timeout(500)
    print("prior", page.locator("#kpis .value").first.inner_text())
    page.evaluate("() => { state.cross = {field:'age', value:'[80-90)'}; render(); }")
    page.wait_for_timeout(400)
    print("age", page.locator("#kpis .value").first.inner_text(), page.locator("#chip").inner_text(), errors)
    browser.close()
