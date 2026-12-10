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
    for width in (1280,390):
        page=browser.new_page(viewport={"width":width,"height":900})
        errors=[]
        page.on("pageerror",lambda error: errors.append(str(error)))
        page.on("response",lambda r: errors.append(r.url) if r.status>=400 else None)
        page.goto(url)
        expect(page.locator("details")).to_have_count(7)
        page.get_by_role("button",name="今日热点").click()
        expect(page.locator("details")).to_have_count(6)
        page.get_by_role("button",name="开源手记").click()
        expect(page.locator("details")).to_have_count(2)
        page.reload()
        expect(page.locator("h1")).to_have_text("开源手记")
        page.locator("summary").first.focus()
        page.keyboard.press("Enter")
        expect(page.locator("details[open]")).to_have_count(1)
        page.locator("#search").fill("zzzz")
        expect(page.locator("#items")).to_contain_text("没有符合条件")
        page.locator("#search").fill("")
        page.get_by_role("button",name="常看来源").click()
        page.locator("#refresh").click()
        expect(page.locator("#status")).to_contain_text("重新载入")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        Path("evidence").mkdir(exist_ok=True)
        page.screenshot(path=f"evidence/demo-{width}.png",full_page=True)
        page.context.close()
    browser.close()
server.shutdown()
