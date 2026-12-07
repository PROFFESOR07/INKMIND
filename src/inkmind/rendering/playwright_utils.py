"""Playwright Chromium lifecycle helpers safe for both sync and async (MCP) callers."""

from __future__ import annotations

import asyncio
import concurrent.futures
import logging
from collections.abc import Callable
from pathlib import Path
from typing import TypeVar

from playwright.sync_api import Browser, Page, Playwright, sync_playwright

from inkmind.exceptions import RenderError

logger = logging.getLogger("inkmind.rendering.playwright")

T = TypeVar("T")


def _find_cached_chromium() -> Path | None:
    """Scan Playwright cache directory for an existing Chromium/headless-shell binary."""
    cache_root = Path.home() / "Library" / "Caches" / "ms-playwright"
    if not cache_root.exists():
        cache_root = Path.home() / ".cache" / "ms-playwright"
    if not cache_root.exists():
        return None

    patterns = [
        "chromium-*/**/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing",
        "chromium-*/**/chrome",
        "chromium_headless_shell-*/**/chrome-headless-shell",
    ]
    for pat in patterns:
        matches = sorted(cache_root.glob(pat), reverse=True)
        for m in matches:
            if m.is_file():
                return m
    return None


def launch_chromium(p: Playwright) -> Browser:
    """Launch headless Chromium using Playwright default, system Chrome, or cached binary."""
    errors: list[str] = []
    try:
        return p.chromium.launch(headless=True)
    except Exception as exc:
        errors.append(f"default: {exc}")

    try:
        return p.chromium.launch(headless=True, channel="chrome")
    except Exception as exc:
        errors.append(f"channel=chrome: {exc}")

    cached = _find_cached_chromium()
    if cached is not None:
        try:
            return p.chromium.launch(headless=True, executable_path=str(cached))
        except Exception as exc:
            errors.append(f"cached ({cached}): {exc}")

    raise RenderError(
        "Playwright could not launch Chromium for PDF/PNG rendering. "
        "Run `playwright install chromium` or ensure Google Chrome is installed. "
        f"Details: {'; '.join(errors)}"
    )


def run_sync_browser_task(fn: Callable[[Playwright], T]) -> T:
    """Execute a `sync_playwright` callback safely even if called inside an asyncio event loop."""

    def _runner() -> T:
        with sync_playwright() as p:
            return fn(p)

    try:
        asyncio.get_running_loop()
        in_loop = True
    except RuntimeError:
        in_loop = False

    if in_loop:
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(_runner).result()
    return _runner()


def wait_for_notebook_ready(page: Page) -> list[dict[str, float | int | bool]]:
    """Wait for fonts, images, and KaTeX rendering, then inspect pages for overflow/broken assets."""
    page.wait_for_function("() => window.__INKMIND_READY__ === true", timeout=15000)
    page.evaluate(
        """async () => {
            if (document.fonts) { await document.fonts.ready; }
            const imgs = Array.from(document.querySelectorAll('img'));
            await Promise.all(imgs.map((img) => {
                if (img.complete) return Promise.resolve();
                return new Promise((res) => { img.onload = res; img.onerror = res; });
            }));
        }"""
    )
    page.wait_for_timeout(120)
    metrics = page.evaluate(
        """() => {
            const pages = Array.from(document.querySelectorAll('.notebook-page'));
            return pages.map((el, idx) => {
                const flow = el.querySelector('.page-content-flow') || el;
                const brokenImgs = Array.from(el.querySelectorAll('img')).filter((i) => !i.complete || i.naturalWidth === 0).length;
                return {
                    page_number: idx + 1,
                    scroll_height: flow.scrollHeight,
                    client_height: flow.clientHeight,
                    overflow: flow.scrollHeight > flow.clientHeight + 8,
                    broken_images: brokenImgs
                };
            });
        }"""
    )
    return list(metrics or [])
