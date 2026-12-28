"""Run with Python and Playwright Chromium. Stub only the transport boundary."""

import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page = browser.new_page(viewport={"width": 390, "height": 844})
    html = (root / "app/templates/supplier/new_order.html").read_text()
    page.set_content(
        html[
            html.index("<section") : html.index(
                "{% endblock %}", html.index("<section")
            )
        ]
    )
    page.evaluate("""() => {
        window.Tracksy = {fetch: async (url, opts) => {
            const mode = JSON.parse(opts.body).transport_mode;
            if (url === '/orders/') {
                window.booked = mode;
                return {tracking_id: 'test'};
            }
            if (mode === 'sea') throw Error('unavailable');
            const cost = {air: 40, rail: 10, road: 20, multimodal: 30}[mode];
            return {mode, cost_usd: cost, distance_km: 100, estimated_hours: 100 / cost,
                    carbon_kg: mode === 'road' ? 1 : 10};
        }};
    }""")
    page.add_script_tag(path=str(root / "app/static/js/planner.js"))
    page.click("#compare")
    first = page.locator("#alternatives li button").first
    expect(first).to_contain_text("Rail")
    expect(page.locator("#alternatives")).to_contain_text("Some modes")
    page.select_option("#alternatives select", "carbon_kg")
    expect(first).to_contain_text("Road")
    page.select_option("#alternatives select", "estimated_hours")
    expect(first).to_contain_text("Air")
    budget = page.get_by_label("Budget ($)")
    hours = page.get_by_label("Max hours")
    carbon = page.get_by_label("Max kg CO₂")
    budget.fill("20")
    hours.fill("5")
    carbon.fill("1")
    expect(first).to_contain_text("Road")
    expect(page.locator("#book")).to_be_enabled()
    budget.fill("19")
    expect(page.locator("#alternatives li")).to_have_count(0)
    expect(page.locator("#book")).to_be_disabled()
    budget.fill("-1")
    expect(page.locator("#alternatives")).to_contain_text("positive number")
    page.get_by_text("Clear limits").click()
    hours.fill("3")
    expect(page.locator("#book")).to_be_disabled()
    expect(first).to_contain_text("Air")
    first.click()
    expect(page.locator("#summary")).to_contain_text("air")
    page.click("#book")
    assert page.evaluate("window.booked") == "air"
    browser.close()
