"""Exercise the built starter at a project subpath in Chromium."""
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT / "dist", Path(temporary) / "example-tool")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=temporary))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
                # Hold each phase independently. The form is usable before the
                # module starts, while metadata is pending, and during record I/O.
                for phase in ("app.mjs*", "data/status.json", "data/CA.json*"):
                    early = browser.new_page(viewport={"width": 360, "height": 820})
                    held = []
                    early.route("**/" + phase, lambda route: held.append(route))
                    early.goto(f"http://127.0.0.1:{server.server_port}/example-tool/?q=Brandon&id=bank-02717",
                               wait_until="commit")
                    early.wait_for_selector("#query")
                    for _ in range(80):
                        if held:
                            break
                        early.wait_for_timeout(25)
                    assert len(held) == 1, phase
                    early.fill("#query", "Upper Tantallon")
                    assert "Reading records" in early.inner_text("#count"), phase
                    assert early.is_disabled("#export"), phase
                    held[0].continue_()
                    early.wait_for_selector("#recordlist button")
                    assert early.input_value("#query") == "Upper Tantallon", phase
                    assert "upper tantallon" in early.inner_text("#detail h2").lower(), phase
                    assert "q=Upper+Tantallon" in early.url and "id=bank-02717" not in early.url
                    assert early.is_enabled("#export")
                    early.close()
                page = browser.new_page(viewport={"width": 1280, "height": 1000})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}/example-tool/")
                page.wait_for_selector("#recordlist button")
                assert page.locator(".leaflet-container").count() == 1
                assert page.locator("#query").bounding_box()["y"] < 330
                assert not page.is_visible("#province")
                page.click("#refine summary")
                page.locator("#order").select_option(index=1)
                assert page.locator("#recordlist button").count()>0
                page.locator("#query").fill("zzzz-no-such-match")
                page.wait_for_function("document.querySelector('#count').textContent.startsWith('0 matching')")
                page.locator("#clear").click()
                page.locator("#recordlist button").first.wait_for()
                page.locator("#recordlist button").nth(1).click()
                assert "?region=" in page.url and "id=" in page.url
                assert page.locator("#detail h2").inner_text().strip()
                with page.expect_download() as result:
                    page.click("#export")
                assert result.value.suggested_filename.endswith(".csv")
                page.select_option("#province","Ontario")
                assert "province=Ontario" in page.url
                page.reload()
                page.wait_for_selector("#recordlist button")
                assert page.input_value("#province") == "Ontario"
                assert "Ontario" in page.inner_text("#selected-filters")
                page.click("#refine summary")
                page.select_option("#province","Nova Scotia")
                page.locator("#query").fill("Upper Tantallon")
                page.wait_for_function("document.querySelector('#detail h2')?.textContent.toLowerCase().includes('upper tantallon')")
                assert "Contract price as filed" in page.locator("#detail").inner_text()
                page.reload()
                page.wait_for_function("document.querySelector('#detail h2')?.textContent.toLowerCase().includes('upper tantallon')")
                page.screenshot(path=str(screenshots / "desktop.png"))
                page.set_viewport_size({"width":390,"height":844})
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.screenshot(path=str(screenshots / "mobile.png"))
                page.locator('.preview h2 a').click()
                page.wait_for_selector('#bars button')
                page.select_option('#metric','median')
                page.click('#more-filters summary')
                page.check('#exclude')
                page.locator('#bars button').first.click()
                chosen=page.locator('#period').inner_text()
                page.reload()
                page.wait_for_selector('#bars button')
                assert page.locator('#period').inner_text()==chosen
                assert page.locator('#exclude').is_checked()
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                with page.expect_download() as chart:
                    page.click('#download')
                assert chart.value.suggested_filename.endswith('-median.csv')
                page.select_option('#series','sales')
                page.select_option('#metric','left')
                page.locator('#bars button').first.click()
                assert 'no earlier observation' in page.locator('#coverage').inner_text()
                page.select_option('#series','bank')
                page.locator('#files a').first.click()
                page.wait_for_selector('#detail dl')
                assert 'id=bank-' in page.url
                page.goto(f"http://127.0.0.1:{server.server_port}/example-tool/?id=bank-02717#detail")
                page.wait_for_selector('#detail dl')
                assert 'compare/?region=NS&property=02717' in page.locator('#detail a').first.get_attribute('href')
                assert 'compare/' in page.locator('.related a').first.get_attribute('href')
                for key, region, number in [('sale-12455','MB','12455'), ('bank-Tremblay9','ON','16686'),
                                            ('bank-04761','NB','04761'), ('bank-20659','NT','20659'),
                                            ('bank-CLC003','AB',None)]:
                    page.goto(f"http://127.0.0.1:{server.server_port}/example-tool/?id={key}#detail")
                    page.wait_for_selector('#detail dl')
                    if key == 'sale-12455':
                        listing = next(r for r in json.loads((ROOT / 'dist/data/CA.json').read_text()) if r['id'] == key)
                        if listing.get('price', '').isdigit():
                            assert f"${int(listing['price']):,}" in page.inner_text('#detail .value')
                    links = page.locator('#detail a[href^="/federal-property-atlas/"]').evaluate_all('(a)=>a.map(n=>n.getAttribute("href"))')
                    query = 'property='+number if number else 'record='+key
                    expected = [f'/federal-property-atlas/compare/?region={region}&{query}']
                    if number:
                        expected.append(f'/federal-property-atlas/?region={region}&q={number}')
                    assert links == expected, links
                # A long marker name must wrap as words even on narrow screens.
                rows = json.loads((ROOT / "dist/data/CA.json").read_text())
                row = next(r for r in rows if r.get("geo"))
                row["title"] = "Kejimkujik Seaside South West Port Mouton PID 70065214"
                page.route("**/data/CA.json*", lambda route: route.fulfill(json=[row]))
                for width in (320, 1280):
                    page.set_viewport_size({"width": width, "height": 850})
                    page.goto(f"http://127.0.0.1:{server.server_port}/example-tool/?region=CA")
                    page.wait_for_selector("#recordlist button")
                    area = page.locator("#map")
                    area.hover()
                    label = page.locator(".leaflet-tooltip")
                    label.wait_for()
                    box, bounds = label.bounding_box(), area.bounding_box()
                    assert box["width"] > 130 and box["height"] < 120, box
                    assert bounds["x"] <= box["x"] <= bounds["x"] + bounds["width"] - box["width"]
                assert not errors, errors
                page.unroute_all()
                page.set_viewport_size({"width":320,"height":800})
                base=f"http://127.0.0.1:{server.server_port}/example-tool/"
                page.goto(base)
                page.wait_for_selector('#recordlist button')
                assert page.locator('#query').bounding_box()['y']<330
                assert page.locator('#recordlist button').first.bounding_box()['y']<620
                page.fill('#query','sale-12455')
                amount = page.locator('#detail .value strong')
                amount.wait_for()
                assert amount.bounding_box()['y'] < 520
                assert amount.inner_text() in page.locator('#recordlist .row-summary').first.inner_text()
                page.locator('#detail summary').click()
                assert page.locator('#detail table').is_visible()
                page.locator('#detail summary').click()
                page.evaluate('''Object.defineProperty(navigator,'clipboard',{configurable:true,
                    value:{writeText:async s=>{window.copied=s}}})''')
                page.get_by_role('button',name='Copy link').click()
                assert page.evaluate('window.copied') == base+'?region=CA&id=sale-12455#detail'
                page.evaluate('Object.defineProperty(navigator,"clipboard",{value:undefined})')
                page.get_by_role('button',name='Copy link').click()
                assert page.get_by_label('Record link',exact=True).input_value()==base+'?region=CA&id=sale-12455#detail'
                page.get_by_role('button',name='Search again').click()
                assert page.locator('#query').evaluate('el=>el===document.activeElement')
                page.fill('#query','bank-02717')
                page.press('#query','Enter')
                assert page.inner_text('#detail h2')=='Clements Park'
                assert page.locator('#detail').evaluate('el=>el===document.activeElement')
                assert 'Land bank · Land bank' not in page.inner_text('#detail')
                page.get_by_role('button',name='Show on map').click()
                assert page.locator('#map').evaluate('el=>el===document.activeElement')
                page.locator('.familiar-start a').first.click()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert page.locator('#brandon a[href="/federal-property-atlas/compare/?region=MB&property=12455"]').count()
                assert not page.locator('#sable-river a[href^="/federal-property-atlas/"]').count()
                links = page.locator('.open-record').evaluate_all('(a)=>a.map(n=>n.href)')
                assert links
                for url in links:
                    page.goto(url)
                    page.wait_for_selector('#recordlist .active')
                    assert page.locator('#recordlist button').count()==1
                    assert page.locator('#detail h2').inner_text()==page.locator('#recordlist .active strong').inner_text()
                assert not errors,errors
                browser.close()
            print("Browser checks passed: map, filters, record links, CSV and mobile layout")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
