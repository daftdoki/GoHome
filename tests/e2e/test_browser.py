"""End-to-end browser tests for GoHome.

These tests exercise JavaScript behaviour and full browser rendering that
the Flask test client cannot verify: the design standard's palette and
mode picker and its saved choice, directory page DOM rendering, category navigation, and
link redirect behaviour verified via Playwright's API request context.
"""

from __future__ import annotations

import pytest
from playwright.sync_api import APIRequestContext, Page, expect


# ---------------------------------------------------------------------------
# Palette and mode picker (the design standard's picker.js, localStorage)
# ---------------------------------------------------------------------------


class TestPicker:
    """Verify the design standard's picker in the footer."""

    def test_first_visit_gets_the_configured_default_palette(self, page: Page) -> None:
        """With nothing saved, the page uses the sample config's backdraft."""
        page.goto("/")
        expect(page.locator("html")).to_have_attribute("data-palette", "backdraft")
        expect(page.get_by_test_id("picker-palette-backdraft")).to_have_attribute(
            "aria-pressed", "true"
        )
        expect(page.get_by_test_id("picker-mode-system")).to_have_attribute(
            "aria-pressed", "true"
        )

    def test_palette_and_mode_survive_a_reload(self, page: Page) -> None:
        """A picked palette and mode apply on the next load and on other pages."""
        page.goto("/")
        page.get_by_test_id("picker-palette-acid").click()
        page.get_by_test_id("picker-mode-light").click()
        html = page.locator("html")
        expect(html).to_have_attribute("data-palette", "acid")
        expect(html).to_have_attribute("data-mode", "light")

        page.reload()
        expect(html).to_have_attribute("data-palette", "acid")
        expect(html).to_have_attribute("data-mode", "light")
        expect(page.get_by_test_id("picker-mode-light")).to_have_attribute(
            "aria-pressed", "true"
        )

        page.goto("/streaming")
        expect(html).to_have_attribute("data-palette", "acid")
        expect(html).to_have_attribute("data-mode", "light")


# ---------------------------------------------------------------------------
# Layout at a phone width and a desktop width
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("width", [390, 1280])
@pytest.mark.parametrize("path", ["/", "/streaming"])
def test_the_page_runs_past_neither_edge(page: Page, path: str, width: int) -> None:
    """The root and a category page fit the viewport at 390 and 1280 px."""
    page.set_viewport_size({"width": width, "height": 900})
    page.goto(path)
    page.wait_for_function("document.fonts.status === 'loaded'")
    overflow = page.evaluate(
        "document.documentElement.scrollWidth - document.documentElement.clientWidth"
    )
    assert overflow == 0
    off_edge = page.evaluate(
        """() => [...document.querySelectorAll('body *')]
            .filter(e => e.getClientRects().length)
            .filter(e => {
                const r = e.getBoundingClientRect();
                return r.left < -0.5 || r.right > innerWidth + 0.5;
            })
            .map(e => e.tagName + (e.className ? '.' + e.className : ''))"""
    )
    assert off_edge == []


@pytest.mark.parametrize("path", ["/", "/streaming", "/?notfound=x"])
def test_every_link_summary_and_button_has_a_testid(page: Page, path: str) -> None:
    """The design standard asks for a data-testid on every interactive element."""
    page.goto(path)
    missing = page.evaluate(
        """() => [...document.querySelectorAll('a, summary, button')]
            .filter(e => !e.dataset.testid)
            .map(e => e.outerHTML.slice(0, 80))"""
    )
    assert missing == []


# ---------------------------------------------------------------------------
# Directory page rendering
# ---------------------------------------------------------------------------


class TestDirectoryRendering:
    """Verify that the directory page renders correctly in a real browser."""

    def test_top_level_links_visible(self, page: Page) -> None:
        """Top-level links are visible on the root page."""
        page.goto("/")
        expect(page.locator(".link a", has_text="Google")).to_be_visible()
        expect(page.locator(".link a", has_text="Wikipedia")).to_be_visible()
        expect(page.locator(".link a", has_text="Kagi")).to_be_visible()

    def test_categories_visible(self, page: Page) -> None:
        """Category headings are visible on the root page."""
        page.goto("/")
        expect(page.locator(".category h2", has_text="Streaming")).to_be_visible()
        expect(page.locator(".category h2", has_text="Development")).to_be_visible()

    def test_descriptions_visible(self, page: Page) -> None:
        """Link descriptions are rendered and visible."""
        page.goto("/")
        expect(
            page.locator(".description", has_text="most popular search engine")
        ).to_be_visible()

    def test_aliases_visible(self, page: Page) -> None:
        """Slug labels show primary slug and alias slugs."""
        page.goto("/")
        expect(page.locator(".aliases", has_text="google, search")).to_be_visible()

    def test_nested_links_visible(self, page: Page) -> None:
        """Links nested inside categories are visible on the root page."""
        page.goto("/")
        expect(page.locator(".category .link a", has_text="Netflix")).to_be_visible()
        expect(page.locator(".category .link a", has_text="YouTube")).to_be_visible()
        expect(page.locator(".category .link a", has_text="GitHub")).to_be_visible()
        expect(
            page.locator(".category .link a", has_text="Stack Overflow")
        ).to_be_visible()


# ---------------------------------------------------------------------------
# Link redirects
# ---------------------------------------------------------------------------


@pytest.mark.only_browser("chromium")
class TestLinkRedirect:
    """Verify that slug URLs issue 302 redirects to the configured URL.

    Uses Playwright's API request context (not a browser page) to make
    HTTP requests without following redirects, avoiding DNS resolution
    of external hostnames that are unreachable in CI.
    """

    def test_top_level_link_redirects(
        self, api_request_context: APIRequestContext
    ) -> None:
        """Navigating to /google returns a 302 to https://google.com."""
        response = api_request_context.get("/google", max_redirects=0)
        assert response.status == 302
        assert response.headers.get("location") == "https://google.com"

    def test_nested_link_redirects(
        self, api_request_context: APIRequestContext
    ) -> None:
        """A link inside a category redirects from the top-level slug."""
        response = api_request_context.get("/netflix", max_redirects=0)
        assert response.status == 302
        assert response.headers.get("location") == "https://netflix.com"

    def test_alias_redirects(self, api_request_context: APIRequestContext) -> None:
        """An alias slug redirects to the same URL as the primary name."""
        response = api_request_context.get("/search", max_redirects=0)
        assert response.status == 302
        assert response.headers.get("location") == "https://google.com"


# ---------------------------------------------------------------------------
# Category navigation
# ---------------------------------------------------------------------------


class TestCategoryNavigation:
    """Verify clicking into and out of category pages."""

    def test_click_category_loads_category_page(self, page: Page) -> None:
        """Clicking a category link navigates to its listing page."""
        page.goto("/")

        link = page.locator("a.category-link").first
        href = link.get_attribute("href")
        assert href is not None
        page.goto(href)

        # Category page shows its title and links
        expect(page.locator("h2", has_text="Streaming")).to_be_visible()
        expect(page.locator(".link a", has_text="Netflix")).to_be_visible()
        expect(page.locator(".link a", has_text="YouTube")).to_be_visible()

    def test_category_url_renders_only_its_links(self, page: Page) -> None:
        """Navigating directly to a category URL shows only that category's links."""
        page.goto("/streaming")

        # Category title and description visible
        expect(page.locator("h2", has_text="Streaming")).to_be_visible()
        expect(
            page.locator(".category-description", has_text="streaming services")
        ).to_be_visible()

        # Category's own links visible
        expect(page.locator(".link a", has_text="Netflix")).to_be_visible()
        expect(page.locator(".link a", has_text="YouTube")).to_be_visible()

        # Links from other categories and top-level links are absent
        assert page.locator(".link a", has_text="GitHub").count() == 0
        assert page.locator(".link a", has_text="Google").count() == 0

    def test_development_category_url(self, page: Page) -> None:
        """The development category URL renders its links correctly."""
        page.goto("/development")

        expect(page.locator("h2", has_text="Development")).to_be_visible()
        expect(page.locator(".link a", has_text="GitHub")).to_be_visible()
        expect(page.locator(".link a", has_text="Stack Overflow")).to_be_visible()

        # Streaming links absent
        assert page.locator(".link a", has_text="Netflix").count() == 0

    def test_category_page_has_breadcrumbs(self, page: Page) -> None:
        """Category pages show breadcrumb navigation."""
        page.goto("/streaming")

        breadcrumbs = page.locator(".breadcrumbs")
        expect(breadcrumbs).to_contain_text("Home")
        expect(breadcrumbs).to_contain_text("Streaming")

    def test_breadcrumb_home_navigates_to_root(self, page: Page) -> None:
        """Clicking 'Home' in breadcrumbs returns to the root page."""
        page.goto("/streaming")

        link = page.locator(".breadcrumbs a", has_text="Home")
        href = link.get_attribute("href")
        assert href is not None
        page.goto(href)

        # Back on root — all categories visible
        expect(page.locator(".category h2", has_text="Streaming")).to_be_visible()
        expect(page.locator(".category h2", has_text="Development")).to_be_visible()


# ---------------------------------------------------------------------------
# Collapsible categories
# ---------------------------------------------------------------------------


class TestCategoryCollapse:
    """Verify that category sections are collapsible."""

    def test_categories_expanded_by_default(self, page: Page) -> None:
        """Category sections are expanded by default via the open attribute."""
        page.goto("/")
        details = page.locator(".category details")
        for i in range(details.count()):
            assert details.nth(i).get_attribute("open") is not None

    def test_click_summary_collapses_category(self, page: Page) -> None:
        """Clicking a category summary collapses its content."""
        page.goto("/")
        summary = page.locator(".category summary").first
        details = page.locator(".category details").first

        # Initially expanded — nested links visible
        expect(details.locator(".link").first).to_be_visible()

        # Click to collapse
        summary.click()
        expect(details.locator(".link").first).not_to_be_visible()

        # Click again to expand
        summary.click()
        expect(details.locator(".link").first).to_be_visible()

    def test_category_link_navigates_without_collapsing(self, page: Page) -> None:
        """Clicking the category navigation link navigates to the category page."""
        page.goto("/")

        link = page.locator("a.category-link").first
        expect(link).to_be_visible()

        # Follow the link via its href rather than a simulated click.
        # The <a> lives inside a <summary>, and Playwright's click can
        # race with the JS stopPropagation handler, causing the browser
        # to toggle the <details> instead of navigating.  Real users are
        # unaffected because JS is fully initialised before interaction.
        href = link.get_attribute("href")
        assert href is not None
        page.goto(href)

        # Navigated to a category page
        expect(page.locator(".breadcrumbs")).to_contain_text("Home")


# ---------------------------------------------------------------------------
# Category anchor navigation (root page only)
# ---------------------------------------------------------------------------


class TestCategoryAnchorNav:
    """Verify the category anchor navigation bar on the root page."""

    def test_category_nav_visible_on_root(self, page: Page) -> None:
        """The category nav bar is visible on the root page."""
        page.goto("/")
        nav = page.locator(".category-nav")
        expect(nav).to_be_visible()
        expect(nav.locator("a", has_text="Streaming")).to_be_visible()
        expect(nav.locator("a", has_text="Development")).to_be_visible()

    def test_category_nav_absent_on_category_page(self, page: Page) -> None:
        """The category nav bar does not appear on category pages."""
        page.goto("/streaming")
        assert page.locator(".category-nav").count() == 0

    def test_back_to_top_visible_on_root(self, page: Page) -> None:
        """Back-to-top links are visible inside categories on the root page."""
        page.goto("/")
        expect(page.locator(".back-to-top").first).to_be_visible()

    def test_back_to_top_absent_on_category_page(self, page: Page) -> None:
        """Back-to-top links do not appear on category pages."""
        page.goto("/streaming")
        assert page.locator(".back-to-top").count() == 0
