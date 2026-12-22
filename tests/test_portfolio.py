from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlparse

import pytest
from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
SCREENSHOTS = ROOT / "artifacts"


@pytest.fixture(scope="session")
def base_url():
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as playwright:
        instance = playwright.chromium.launch()
        try:
            yield instance
        finally:
            instance.close()


@pytest.mark.parametrize("width", [320, 375, 768, 1280, 1920])
def test_root_portfolio_responsive_and_accessible(browser, base_url, width):
    page = browser.new_page(viewport={"width": width, "height": 900}, reduced_motion="reduce")
    errors = []
    failed = []
    external_requests = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("response", lambda response: failed.append(response.url) if response.status >= 400 else None)

    def intercept(route):
        if route.request.url.startswith(base_url + "/"):
            route.continue_()
        else:
            external_requests.append(route.request.url)
            route.abort()

    page.route("**/*", intercept)
    try:
        response = page.goto(base_url + "/", wait_until="networkidle")
        assert response is not None and response.status == 200
        expect(page.get_by_role("heading", level=1)).to_have_count(1)
        expect(page.get_by_role("heading", level=1)).to_have_text("Denis Stepulenok")
        expect(page.locator("main")).to_have_count(1)
        expect(page.get_by_role("navigation", name="Main navigation")).to_be_visible()
        expect(page.locator("meta[name=description]")).to_have_attribute("content", "Senior Software Engineer in Tallinn, Estonia specialising in Java, Spring Boot, distributed systems, enterprise integration, production reliability, and AI engineering tooling. Experience at Kuehne+Nagel, Bolt (Taxify), and Oracle.")
        expect(page.locator("link[rel=canonical]")).to_have_attribute("href", "https://stden.github.io/")

        image = page.get_by_role("img", name="Portrait of Denis Stepulenok, Senior Software Engineer")
        expect(image).to_be_visible()
        assert image.evaluate("(image) => image.complete && image.naturalWidth > 0")
        expect(page.locator("#experience")).to_contain_text("May 2018 – November 2026")
        expect(page.locator("#education")).to_contain_text("Upper Intermediate (B2)")
        assert page.locator("#projects .project-card").count() == 6

        for selector in ("#expertise", "#experience", "#skills", "#projects", "#education"):
            assert page.locator(selector).count() == 1
        for anchor in page.locator('a[href^="#"]').all():
            fragment = anchor.get_attribute("href")
            assert fragment and page.locator(fragment).count() == 1

        metrics = page.evaluate("""() => ({
            viewport: document.documentElement.clientWidth,
            width: document.documentElement.scrollWidth,
            small: Array.from(document.querySelectorAll('nav a, .hero-actions .button, .nav-contact, .footer .button'))
                .filter(el => el.getBoundingClientRect().height < 44)
                .map(el => el.innerText)
        })""")
        assert metrics["width"] == metrics["viewport"], f"Horizontal overflow at {width}px"
        assert not metrics["small"], f"Undersized controls: {metrics['small']}"

        download = page.get_by_role("link", name="Download Java résumé")
        expect(download).to_have_attribute("href", "https://stden.github.io/CV/assets/pdf/Denis-Stepulenok-Senior-Java-Engineer.pdf")
        expect(page.get_by_role("link", name="Full CV & case studies")).to_have_attribute("href", "https://stden.github.io/CV/")
        assert page.locator('a[href="mailto:super.denis@gmail.com"]').count() >= 1
        for project in ("EntityLocker", "JPA2", "pythorust_tg", "SonarQubeChecker", "FunnyFileManager", "RustShot"):
            assert page.locator(f'a[href="https://github.com/stden/{project}"]').count() == 1

        if width in (375, 1280):
            SCREENSHOTS.mkdir(exist_ok=True)
            page.screenshot(path=str(SCREENSHOTS / f"portfolio-{width}-hero.png"))
            page.screenshot(path=str(SCREENSHOTS / f"portfolio-{width}-full.png"), full_page=True)

        page.keyboard.press("Tab")
        expect(page.get_by_role("link", name="Skip to content")).to_be_focused()
        page.keyboard.press("Enter")
        expect(page.locator("main")).to_be_focused()

        project_nav = page.get_by_role("navigation").get_by_role("link", name="Projects")
        project_nav.click()
        assert urlparse(page.url).fragment == "projects"

        earlier_role = page.locator("details.card").first
        summary = earlier_role.locator("summary")
        summary.focus()
        page.keyboard.press("Enter")
        expect(earlier_role).to_have_attribute("open", "")
        page.keyboard.press("Enter")
        assert earlier_role.get_attribute("open") is None

        tools = page.get_by_role("navigation").get_by_role("link", name="Tools")
        expect(tools).to_have_attribute("href", "tools.html")
        tools_response = page.request.get(base_url + "/tools.html")
        assert tools_response.status == 200
        assert "JSON" in tools_response.text()
        assert not errors
        assert not failed
        assert not external_requests
    finally:
        page.close()
