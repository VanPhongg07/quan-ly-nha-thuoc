"""python -m pip install playwright && python -m playwright install chromium
python tests/held_carts_ui.py
POS_CHROMIUM và POS_BOOTSTRAP_DIST tùy chọn cho môi trường chạy ngoại tuyến.
"""
import os
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

FRONTEND = Path(__file__).resolve().parents[1] / "src" / "frontend"
BOOT = os.getenv("POS_BOOTSTRAP_DIST")


def serve(route):
    url = urlsplit(route.request.url)
    if url.hostname == "quay.test" and url.path in (
        "/index.html", "/pages/ban_hang.html", "/js/held_carts.js",
        "/js/held_carts_ui.js", "/public/products/manifest.json"
    ):
        route.fulfill(path=FRONTEND / url.path[1:])
    elif url.hostname == "cdn.jsdelivr.net" and "/bootstrap@" in url.path:
        if BOOT:
            name = url.path.split("/")[-1]
            route.fulfill(path=Path(BOOT) / name.split(".")[-1] / name)
        else:
            route.continue_()
    else:
        route.abort()


def exercise(browser, path, width):
    context = browser.new_context(viewport={"width": width, "height": 824}, locale="vi-VN")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("**/*", serve)
    page.set_default_timeout(5000)
    page.goto("https://quay.test/" + path)
    el = page.locator

    def click(selector):
        target = el(selector).first
        target.evaluate("e=>e.scrollIntoView({block:'center'})")
        target.click()

    def confirm(selector, yes=True):
        page.once("dialog", lambda d: d.accept() if yes else d.dismiss())
        click(selector)

    def cart():
        return page.evaluate("JSON.parse(localStorage.qlnt_cart)")

    def drafts():
        return page.evaluate("JSON.parse(sessionStorage['qlnt_held_carts.v1'] || '[]')")

    def inventory():
        return page.evaluate("[localStorage.qlnt_batches, localStorage.qlnt_orders]")

    def open_cart():
        click("#headerCartBtn")
        expect(el("#cartModal.show")).to_be_visible()

    def close_cart():
        click("#cartModal .btn-close")
        expect(el("#cartModal")).to_be_hidden()

    add = "#mainProductGrid [data-add]:enabled"
    click(add)
    open_cart()
    click("[data-qty-inc]")
    click("[data-qty-inc]")
    original = cart()
    assert original[0]["so_luong"] == 3
    before = inventory()
    for field in ("#chkName", "#chkNote", "#chkPhone"):
        el(field).fill("0900000000")
    confirm("#holdCart", False)
    assert cart() == original and not drafts()
    confirm("#holdCart")
    expect(el("#heldStatus")).to_contain_text("Đã lưu")
    assert cart() == [] and drafts()[0]["lines"] == original
    for field in ("#chkName", "#chkNote", "#chkPhone"):
        expect(el(field)).to_have_value("")
    assert inventory() == before
    expect(el("#holdCart")).to_be_disabled()
    close_cart()

    # Phục vụ khách khác mà không nhập chung hai giỏ.
    click(add)
    open_cart()
    click("#toggleHeld")
    restore = "#heldList .btn-success"
    remove = "#heldList .btn-outline-danger"
    expect(el(restore)).to_be_disabled()
    click("#btnClearCart")
    click(restore)
    assert cart() == original and drafts() == [] and inventory() == before
    confirm("#holdCart")
    close_cart()

    # Một lô hợp lệ chỉ còn hai, lô đã hết hạn không được tính.
    page.evaluate("""ma => {
        const lots = JSON.parse(localStorage.qlnt_batches);
        const items = lots.filter(b => b.ma === ma);
        items.forEach(b => { b.ton = 0; });
        items[0].ton = 2;
        items[0].hsd = '2099-12-31';
        lots.push({...items[0], id:'expired-test', hsd:'2000-01-01', ton:30});
        localStorage.qlnt_batches = JSON.stringify(lots);
    }""", original[0]["ma"])
    page.reload()
    open_cart()
    before = inventory()
    expect(el("#heldList")).to_contain_text("Có thể lấy 2, thiếu 1")
    assert el("#heldCarts").evaluate("e=>e.scrollWidth <= e.clientWidth + 1")
    click(restore)
    assert cart()[0]["so_luong"] == 2
    assert drafts()[0]["lines"][0]["so_luong"] == 1
    click("#toggleHeld")
    confirm(remove, False)
    assert len(drafts()) == 1
    confirm(remove)
    assert not drafts() and cart()[0]["so_luong"] == 2 and inventory() == before
    confirm("#holdCart")
    close_cart()
    page.evaluate("document.querySelector('#headerLogoutBtn').click()")
    assert not drafts()
    assert not errors, errors
    context.close()
    print(f"PASS {path} {width}px")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("POS_CHROMIUM"))
        try:
            for view in ("index.html", "pages/ban_hang.html"):
                for size in (1366, 375):
                    exercise(browser, view, size)
        finally:
            browser.close()
