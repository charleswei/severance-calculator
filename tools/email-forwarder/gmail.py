"""Gmail web UI helpers for search, thread listing, and forwarding."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeout

GMAIL_BASE = "https://mail.google.com/mail/u/0"
ERRORS_DIR = Path(__file__).resolve().parent / "errors"


@dataclass(frozen=True)
class ThreadRow:
    thread_id: str
    subject: str


def iso_to_gmail_date(d: date) -> str:
    """Gmail search uses YYYY/M/D (no zero-padding required but we use it)."""
    return f"{d.year}/{d.month}/{d.day}"


def build_search_query(
    *,
    after: date | None,
    before: date | None,
    extra_query: str | None,
) -> str:
    parts = ["in:inbox"]
    if after:
        parts.append(f"after:{iso_to_gmail_date(after)}")
    if before:
        parts.append(f"before:{iso_to_gmail_date(before)}")
    if extra_query:
        parts.append(extra_query.strip())
    return " ".join(parts)


def search_url(query: str) -> str:
    encoded = quote(query, safe="")
    return f"{GMAIL_BASE}/#search/{encoded}"


def wait_for_inbox_ready(page: Page, timeout_ms: int = 60_000) -> None:
    """Wait until Gmail main UI is loaded (inbox or search results)."""
    page.wait_for_selector("div[role='main']", timeout=timeout_ms)
    # Thread rows may be absent for empty search; don't block the whole run.
    try:
        page.wait_for_selector(
            "tr.zA, table[role='grid'], div[role='main'] [role='grid']",
            timeout=min(20_000, timeout_ms),
        )
    except PlaywrightTimeout:
        pass


def ensure_logged_in(page: Page, timeout_ms: int = 300_000) -> None:
    """Open Gmail and wait for user to complete login if needed."""
    print("Opening Gmail in the browser window...", flush=True)
    page.goto(GMAIL_BASE, wait_until="domcontentloaded")
    deadline = time.time() + timeout_ms / 1000
    last_status = 0.0
    while time.time() < deadline:
        if "mail.google.com" in page.url and page.locator("div[role='main']").count() > 0:
            print("Gmail loaded.", flush=True)
            wait_for_inbox_ready(page, timeout_ms=30_000)
            return
        now = time.time()
        if now - last_status >= 10:
            if "accounts.google.com" in page.url:
                print(
                    "Sign in to Google in the Chromium window, then leave it open.",
                    flush=True,
                )
            else:
                print(f"Waiting for Gmail... ({page.url[:60]})", flush=True)
            last_status = now
        page.wait_for_timeout(1000)
    raise RuntimeError(
        "Timed out waiting for Gmail login. Complete sign-in in the browser and retry."
    )


def open_search(page: Page, query: str) -> None:
    page.goto(search_url(query), wait_until="domcontentloaded")
    wait_for_inbox_ready(page)


def _thread_id_from_row(row) -> str | None:
    legacy = row.get_attribute("data-legacy-thread-id")
    if legacy:
        return legacy
    thread = row.get_attribute("data-thread-id")
    if thread:
        return thread
    # Fallback: parse from jsaction or id on child
    row_id = row.get_attribute("id")
    if row_id and row_id.startswith(":"):
        return row_id
    return None


def _subject_from_row(row) -> str:
    subject_el = row.locator("span.bog, span.bqe").first
    if subject_el.count():
        return (subject_el.inner_text() or "").strip()
    return "(no subject)"


def collect_visible_threads(page: Page) -> list[ThreadRow]:
    rows = page.locator("tr.zA")
    count = rows.count()
    threads: list[ThreadRow] = []
    seen: set[str] = set()
    for i in range(count):
        row = rows.nth(i)
        tid = _thread_id_from_row(row)
        if not tid or tid in seen:
            continue
        seen.add(tid)
        threads.append(ThreadRow(thread_id=tid, subject=_subject_from_row(row)))
    return threads


def open_thread_by_index(page: Page, index: int) -> ThreadRow:
    rows = page.locator("tr.zA")
    row = rows.nth(index)
    thread = ThreadRow(
        thread_id=_thread_id_from_row(row) or f"index-{index}",
        subject=_subject_from_row(row),
    )
    row.click()
    page.wait_for_selector("div[role='main'] div[role='listitem'], div.nH.if", timeout=15_000)
    return thread


def open_thread_by_id(page: Page, thread_id: str, threads: list[ThreadRow]) -> bool:
    for i, t in enumerate(threads):
        if t.thread_id == thread_id:
            open_thread_by_index(page, i)
            return True
    return False


def _click_forward_fallback(page: Page) -> None:
    forward_btn = page.get_by_role("button", name=re.compile(r"Forward|转发", re.I))
    if forward_btn.count():
        forward_btn.first.click()
        return
    page.locator("[aria-label*='Forward'], [aria-label*='转发']").first.click()


def forward_current_thread(
    page: Page,
    to_address: str,
    *,
    dry_run: bool = False,
) -> None:
    """Open forward compose, fill recipient, and send (unless dry_run)."""
    page.wait_for_timeout(500)

    # Prefer keyboard shortcut when enabled in Gmail settings
    page.keyboard.press("f")
    compose = page.locator("div[role='dialog'] form, div.M9").filter(
        has=page.locator("textarea[name='to'], input[name='to'], div[name='to']")
    )
    try:
        compose.first.wait_for(state="visible", timeout=5_000)
    except PlaywrightTimeout:
        _click_forward_fallback(page)
        compose.first.wait_for(state="visible", timeout=10_000)

    to_field = page.locator(
        "textarea[name='to'], input[name='to'], "
        "div[aria-label*='To'], div[aria-label*='收件人']"
    ).first
    to_field.click()
    to_field.fill(to_address)

    if dry_run:
        print(f"  [dry-run] Would forward to {to_address}")
        # Close compose without sending
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        return

    send_btn = page.get_by_role("button", name=re.compile(r"^Send$|^发送$", re.I))
    if send_btn.count():
        send_btn.first.click()
    else:
        page.locator("[aria-label='Send'], [aria-label='发送']").first.click()

    # Wait for compose to disappear
    page.wait_for_timeout(1500)
    try:
        compose.first.wait_for(state="hidden", timeout=15_000)
    except PlaywrightTimeout:
        pass


def back_to_search(page: Page, search_query: str) -> None:
    page.goto(search_url(search_query), wait_until="domcontentloaded")
    wait_for_inbox_ready(page)


def save_error_screenshot(page: Page, label: str) -> Path:
    ERRORS_DIR.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^\w\-]", "_", label)[:80]
    path = ERRORS_DIR / f"{int(time.time())}_{safe}.png"
    page.screenshot(path=str(path))
    return path
