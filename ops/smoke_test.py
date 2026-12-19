"""Browser smoke test: opens every page for every demo role and fails on console or network errors.

Usage (server running):
    pip install playwright && playwright install chromium
    python ops/smoke_test.py                       # http://localhost:8000
    BASE_URL=http://localhost:8000 python ops/smoke_test.py

Optional super-admin pages: set SMOKE_SUPER_EMAIL and SMOKE_SUPER_PASSWORD in the environment.
"""
import os
import sys

from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE_URL", "http://localhost:8000").rstrip("/")
PAGES = {
    "distributor": ["pdcn-dashboard", "pdcn-new-claim", "pdcn-sales-template", "chat", "tenant-profile"],
    "cn_team": ["pdcn-dashboard", "chat", "pdcn-sales-template"],
    "finance": ["pdcn-dashboard", "pdcn-sales-register", "chat"],
    "cfa": ["pdcn-dashboard", "pdcn-credit-note", "chat"],
    "admin": ["tenant-dashboard", "tenant-users", "tenant-logs", "tenant-profile"],
}
SUPER_PAGES = ["admin-dashboard", "admin-tenants", "admin-users", "admin-pricing", "admin-logs"]
IGNORE = ("fonts.googleapis", "fonts.gstatic", "ERR_", "google.com")


def login_script(kind):
    if kind == "demo":
        return """async r=>{const x=await fetch('/api/v1/auth/demo-login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({role:r})});return [x.status,await x.json()]}"""
    return """async c=>{const x=await fetch('/api/v1/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:c[0],password:c[1]})});return [x.status,await x.json()]}"""


def run_role(browser, label, arg, kind, pages):
    ctx = browser.new_context(viewport={"width": 1366, "height": 768})
    pg = ctx.new_page()
    pg.goto(BASE + "/templates/login.html")
    status, data = pg.evaluate(login_script(kind), arg)
    if status != 200:
        return [f"{label}: login failed ({status})"]
    pg.evaluate("d=>{localStorage.setItem('access_token',d.access_token);localStorage.setItem('refresh_token',d.refresh_token||'');localStorage.setItem('user',JSON.stringify(d.user))}", data)
    problems = []
    for name in pages:
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m, e=errs: e.append("console: " + m.text[:140]) if m.type == "error" else None)
        page.on("pageerror", lambda x, e=errs: e.append("script error: " + str(x)[:140]))
        page.on("response", lambda r, e=errs: e.append(f"HTTP {r.status} {r.url.replace(BASE, '')[:80]}") if r.status >= 400 else None)
        page.goto(f"{BASE}/templates/{name}.html")
        page.wait_for_timeout(1500)
        errs = [e for e in errs if not any(i in e for i in IGNORE) and "Failed to load resource" not in e]
        mark = "FAIL" if errs else "ok  "
        print(f"{mark} {label:12s} {name}")
        problems += [f"{label}/{name}: {e}" for e in errs]
        page.close()
    ctx.close()
    return problems


def main():
    problems = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for role, pages in PAGES.items():
            problems += run_role(b, role, role, "demo", pages)
        email, pw = os.environ.get("SMOKE_SUPER_EMAIL"), os.environ.get("SMOKE_SUPER_PASSWORD")
        if email and pw:
            problems += run_role(b, "super_admin", [email, pw], "login", SUPER_PAGES)
        b.close()
    print()
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print("All pages loaded without errors.")


if __name__ == "__main__":
    main()
