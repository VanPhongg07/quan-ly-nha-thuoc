"""Run from repo root: pip install playwright && python -m playwright install chromium
Then: python tests/pos_ui.py
Optional POS_BOOTSTRAP_DIST points to a local Bootstrap 5.3.3 dist directory.
"""
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
BOOT = os.environ.get("POS_BOOTSTRAP_DIST")


def check_shifts(page, click):
    """Bắt đầu với một đơn 1.220.000đ, giảm 50.000đ, thối lại 30.000đ."""
    el = page.locator
    click("#showHistory")
    el("#findRecord").fill("khong-co-ket-qua")
    click("#showShift")
    expect(el("#shiftCount")).to_have_text("1 hóa đơn trong ca")
    expect(el("#shiftDiscount")).to_have_text("50.000đ")
    expect(el("#shiftNet")).to_have_text("1.170.000đ")
    expect(el("#confirmShift")).to_be_disabled()
    el("#shiftOpening").fill("-1")
    el("#shiftCounted").fill("1270000")
    expect(el("#confirmShift")).to_be_disabled()
    el("#shiftOpening").fill("100000")
    expect(el("#shiftExpected")).to_have_text("1.270.000đ")
    expect(el("#shiftDiff")).to_have_text("Khớp quỹ")
    expect(el("#confirmShift")).to_be_enabled()
    el("#shiftCounted").fill("1271000")
    expect(el("#shiftDiff")).to_have_text("Thừa 1.000đ")
    el("#shiftCounted").fill("1250000")
    expect(el("#shiftDiff")).to_have_text("Thiếu 20.000đ")
    el("#shiftReason").fill("   ")
    expect(el("#confirmShift")).to_be_disabled()
    el("#shiftReason").fill('Đếm lại, thiếu "20k"')
    click("#shiftCount")
    expect(el("#shiftLines li")).to_have_count(1)
    assert el("#shiftPanel").evaluate("d=>d.scrollWidth<=d.clientWidth")
    assert el("#shiftPanel .sales-body").evaluate("d=>d.scrollWidth<=d.clientWidth")
    page.once("dialog", lambda dlg: dlg.dismiss())
    click("#confirmShift")
    expect(el("#shiftChoice option")).to_have_count(1)
    # Lỗi lưu phải giữ nguyên ca mở, cho phép thử lại mà không nhân đôi.
    page.evaluate("""() => {
        window.originalSave = Storage.prototype.setItem;
        Storage.prototype.setItem = () => { throw new Error('quota'); };
    }""")
    page.once("dialog", lambda dlg: dlg.accept())
    click("#confirmShift")
    expect(el("#shiftStatus")).to_contain_text("Chưa chốt ca")
    page.evaluate("() => { Storage.prototype.setItem = window.originalSave; delete window.originalSave; }")
    page.once("dialog", lambda dlg: dlg.accept())
    click("#confirmShift")
    expect(el("#confirmShift")).to_be_hidden()
    expect(el("#shiftChoice option")).to_have_count(2)
    expect(el("#shiftOpening")).not_to_be_editable()
    with TemporaryDirectory() as temp:
        with page.expect_download() as download:
            click("#exportShift")
        report = Path(temp) / "ca.csv"
        download.value.save_as(report)
        csv_text = report.read_text(encoding="utf-8-sig")
        assert '"Chênh lệch","-20000"' in csv_text and 'thiếu ""20k""' in csv_text
        assert '"1200000","30000","1170000"' in csv_text
        assert "An mẫu" not in csv_text and "0900000000" not in csv_text
    page.reload()
    click("#showHistory")
    click("#showShift")
    expect(el("#shiftCount")).to_contain_text("0 hóa đơn")
    expect(el("#confirmShift")).to_be_disabled()
    el("#shiftChoice").select_option("0")
    expect(el("#shiftDiff")).to_have_text("Thiếu 20.000đ")
    click("#dismissShift")
    click("#closeRecords")
    el("#searchInput").fill("p02")
    el("#searchInput").press("Enter")
    click('#filteredProductGrid [data-add="P02"]')
    click("#headerCartBtn")
    click("#posConfirm")
    click("#posBack")
    click("#showHistory")
    click("#showShift")
    expect(el("#shiftCount")).to_contain_text("1 hóa đơn")
    expect(el("#shiftNet")).to_have_text("305.000đ")
    expect(el("#shiftReason")).to_have_value("")
    expect(el("#shiftReason")).to_be_hidden()
    el("#shiftCounted").fill("305000")
    page.once("dialog", lambda dlg: dlg.accept())
    click("#confirmShift")
    expect(el("#shiftChoice option")).to_have_count(3)
    el("#shiftChoice").select_option("0")
    expect(el("#shiftNet")).to_have_text("1.170.000đ")
    click("#dismissShift")
    click("#closeRecords")


def exercise(browser, width):
    context = browser.new_context(viewport={"width": width, "height": 820}, locale="vi-VN")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(6000)
    page.route("https://pos.test/", lambda route: route.fulfill(
        path=ROOT / "index.html", content_type="text/html; charset=utf-8"))
    if BOOT:
        def bootstrap(route):
            filename = route.request.url.split("/")[-1]
            route.fulfill(path=Path(BOOT) / filename.split(".")[-1] / filename)
        page.route("https://cdn.jsdelivr.net/npm/bootstrap@*/dist/**", bootstrap)
    page.goto("https://pos.test/")
    el = page.locator

    def click(selector):
        target = el(selector).first
        target.evaluate("e=>e.scrollIntoView({block:'center'})")
        target.click()

    def total(expected):
        assert int(re.sub(r"\D", "", el("#posTotal").inner_text())) == expected

    search = el("#searchInput")
    search.fill("hong sam")
    expect(el("#productSuggestions option").first).to_have_attribute("value", re.compile("Hồng Sâm"))
    search.press("Enter")
    expect(el('#filteredProductGrid [data-ma="P01"]')).to_have_count(1)
    search.fill("khong-co-san-pham-987")
    search.press("Enter")
    expect(el("#filteredProductGrid article")).to_have_count(0)
    search.fill("p02")
    search.press("Enter")
    expect(el("#filteredProductGrid article")).to_have_count(1)
    click("#headerCartBtn")
    expect(el("#posConfirm")).to_be_disabled()
    click("#posClose")
    click("#showCustomers")
    el("#customerName").fill("Khách mẫu")
    el("#customerPhone").fill("0900000000")
    click("#saveCustomer")
    expect(el(".sale-record")).to_have_count(1)
    el("#customerName").fill("Trùng")
    el("#customerPhone").fill("0900000000")
    click("#saveCustomer")
    expect(el("#customerError")).to_contain_text("đã có")
    click('.sale-record button:text("Sửa")')
    el("#customerName").fill("An mẫu")
    click("#saveCustomer")
    expect(el(".sale-record")).to_contain_text("An mẫu")
    click("#closeRecords")
    click('#filteredProductGrid [data-add="P02"]')
    click("#headerCartBtn")
    el("#buyer").select_option(index=1)
    el("#coupon").fill("sai")
    expect(el("#posConfirm")).to_be_disabled()
    el("#coupon").fill("giam10")
    total(274500)
    el("#cash").fill("270000")
    expect(el("#posConfirm")).to_be_disabled()
    expect(el("#posNote")).to_contain_text("4.500")
    el("#cash").fill("300000")
    expect(el("#saleSummary")).to_contain_text("25.500")
    el("#posLines input").fill("4")
    total(1170000)
    expect(el("#posConfirm")).to_be_disabled()
    el("#cash").fill("1200000")
    expect(el("#saleSummary")).to_contain_text("30.000")
    assert el("#posCart").evaluate("d=>d.scrollWidth<=d.clientWidth")
    click("#posConfirm")
    expect(el("#saleSummary")).to_contain_text("117 điểm · Bạc")
    expect(el("#cartCount")).to_have_text("0")
    click("#posBack")
    page.reload()
    click("#showHistory")
    el("#findRecord").fill("an mau")
    expect(el(".sale-record")).to_have_count(1)
    click(".sale-record button")
    total(1170000)
    with TemporaryDirectory() as temp:
        with page.expect_download() as download:
            click("#posPdf")
        path = Path(temp) / "test.pdf"
        download.value.save_as(path)
        data = path.read_bytes()
        assert data.startswith(b"%PDF-1.4") and data.rstrip().endswith(b"%%EOF")
        assert b"/Count 1 " in data
        assert data[int(data.split(b"startxref\n")[-1].splitlines()[0]):].startswith(b"xref")
    click("#posBack")
    click("#closeRecords")
    click("#showCustomers")
    expect(el(".sale-record")).to_contain_text("Bạc · 117 điểm")
    page.once("dialog", lambda dlg: dlg.accept())
    click('.sale-record button:text("Xóa")')
    expect(el(".sale-record")).to_have_count(0)
    click("#closeRecords")
    check_shifts(page, click)
    page.evaluate("document.querySelector('#headerLogoutBtn').click()")
    page.reload()
    click("#showHistory")
    expect(el(".sale-record")).to_have_count(0)
    click("#showShift")
    expect(el("#shiftChoice option")).to_have_count(1)
    expect(el("#shiftCount")).to_contain_text("0 hóa đơn")
    assert not errors, errors
    context.close()
    print(f"PASS: {width}px — search, customer, discount, cash, loyalty, history, PDF, shift closing, CSV, logout")


if __name__ == "__main__":
    with sync_playwright() as pw:
        chromium = pw.chromium.launch(executable_path=os.getenv("POS_CHROMIUM"))
        try:
            for viewport in (1366, 375):
                exercise(chromium, viewport)
        finally:
            chromium.close()
