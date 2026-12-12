"""Live verification of the deployed 00 TICKET site (headless, PC + mobile)."""
import sys
from playwright.sync_api import sync_playwright

URL = "https://ticket-00.vercel.app/"

VIEWS = [
    ("pc", 1440, 900, "downloads/voucher_live_pc.png"),
    ("mobile", 390, 844, "downloads/voucher_live_mobile.png"),
]

ok = True
with sync_playwright() as p:
    browser = p.chromium.launch()
    for name, w, h, shot in VIEWS:
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2)
        page = ctx.new_page()
        errors, warnings, failed = [], [], []
        page.on("console", lambda m: (errors if m.type == "error" else warnings).append(m.text))
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on("requestfailed", lambda r: failed.append(f"{r.url} {r.failure}"))
        resp = page.goto(URL, wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(1200)
        metrics = page.evaluate(
            """() => ({
                doc: document.documentElement.scrollWidth,
                client: document.documentElement.clientWidth,
                bodyDoc: document.body.scrollWidth,
                title: document.title,
                fonts: document.fonts.check('700 16px "Pretendard Variable"'),
                family: getComputedStyle(document.body).fontFamily.split(',')[0],
                h1: (document.querySelector('h1')||{}).innerText || '',
                text: document.body.innerText.slice(0, 200).replace(/\\n/g, ' | '),
                bodyH: document.body.scrollHeight
            })"""
        )
        over = max(metrics["doc"] - metrics["client"], metrics["bodyDoc"] - metrics["client"])
        page.screenshot(path=shot, full_page=False)
        print(f"[{name}] status={resp.status} title={metrics['title']!r}")
        print(f"[{name}] font={metrics['family']} loaded={metrics['fonts']}")
        print(f"[{name}] overflow={over}px (doc={metrics['doc']}, client={metrics['client']})")
        print(f"[{name}] bodyH={metrics['bodyH']} h1={metrics['h1'][:60]!r}")
        print(f"[{name}] console errors={len(errors)} {errors[:5]}")
        print(f"[{name}] failed requests={len(failed)} {failed[:5]}")
        print(f"[{name}] screenshot -> {shot}")
        if over > 0 or errors or failed:
            ok = False
        ctx.close()
    browser.close()

print("RESULT:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
