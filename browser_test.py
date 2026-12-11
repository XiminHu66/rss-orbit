"""Run the public demo at a repository subpath in a fresh Chromium context."""
import functools
import os
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root=Path(sys.argv[1]).resolve()
server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(SimpleHTTPRequestHandler,directory=root.parent))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/{root.name}/"
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM"),args=["--no-sandbox"])
    for width, height in ((1920,945),(1280,900),(390,900)):
        page=browser.new_page(viewport={"width":width,"height":height})
        errors=[]
        page.on("pageerror",lambda error: errors.append(str(error)))
        page.on("response",lambda r: errors.append(r.url) if r.status>=400 else None)
        page.goto(url)
        cards = page.locator(".article-card")
        def nav(text):
            if width <= 900:
                page.get_by_role("button",name="打开菜单").click()
            page.locator(".sidebar button").filter(has_text=text).first.click()
        expect(cards).to_have_count(7)
        expect(page.locator(".scrim")).to_be_hidden()
        first_card = cards.first.bounding_box()
        if width > 900:
            sidebar = page.locator(".sidebar").bounding_box()
            workspace = page.locator(".workspace").bounding_box()
            reader = page.locator(".reader-panel").bounding_box()
            assert workspace["y"] == sidebar["y"] == 0
            assert workspace["x"] == sidebar["x"] + sidebar["width"]
            assert workspace["x"] <= first_card["x"] < reader["x"]
            assert first_card["x"] + first_card["width"] <= reader["x"]
            assert reader["x"] + reader["width"] <= width
            expect(page.locator("#headline")).to_be_in_viewport()
        else:
            assert first_card["width"] > width * 0.85
            page.get_by_role("button",name="打开菜单").click()
            expect(page.locator(".scrim")).to_be_visible()
            page.locator(".mobile-close").click()
            expect(page.locator(".scrim")).to_be_hidden()
        nav("今日热点")
        expect(cards).to_have_count(6)
        nav("开源手记")
        expect(cards).to_have_count(2)
        page.reload()
        expect(page.locator("h1")).to_have_text("开源手记")
        cards.first.focus()
        page.keyboard.press("Enter")
        expect(page.locator("#readerArticle")).to_be_visible()
        expect(page.locator("#original")).to_have_attribute("href", "https://go.dev/blog/")
        page.locator("#save").click()
        page.locator("#close").click()
        page.get_by_role("button",name="已收藏",exact=True).click()
        expect(cards).to_have_count(1)
        page.reload()
        page.get_by_role("button",name="已收藏",exact=True).click()
        expect(cards).to_have_count(1)
        page.locator("#search").fill("zzzz")
        expect(page.locator("#empty")).to_be_visible()
        page.locator("#search").fill("")
        nav("全部文章")
        page.locator("#refresh").click()
        expect(page.locator("#status")).to_contain_text("重新载入")
        page.locator("#theme").click()
        expect(page.locator("html")).to_have_attribute("data-theme","dark")
        page.locator("#theme").click()
        if width > 900:
            cards.first.click()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        Path("evidence").mkdir(exist_ok=True)
        page.screenshot(path=f"evidence/demo-{width}.png",full_page=True)
        page.context.close()
    browser.close()
server.shutdown()
