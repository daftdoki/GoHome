"""Tests for the Jinja2 template rendering."""

from __future__ import annotations

import importlib.metadata
from typing import TYPE_CHECKING

from gohome import create_app
from gohome.design import PALETTES

if TYPE_CHECKING:
    from pathlib import Path

    from flask.testing import FlaskClient


class TestRootTemplate:
    """Verify the root page template renders correctly."""

    def test_site_title_in_heading(self, client: FlaskClient) -> None:
        """The site title appears in the heading."""
        html = client.get("/").get_data(as_text=True)
        assert "<h1>GoHome</h1>" in html

    def test_title_tag_root(self, client: FlaskClient) -> None:
        """The <title> on the root page shows only the site title."""
        html = client.get("/").get_data(as_text=True)
        assert "<title>GoHome</title>" in html

    def test_link_names_rendered(self, client: FlaskClient) -> None:
        """All top-level link names appear in the rendered HTML."""
        html = client.get("/").get_data(as_text=True)
        assert "Google" in html
        assert "Kagi" in html

    def test_category_heading_rendered(self, client: FlaskClient) -> None:
        """Category headings appear in the rendered HTML."""
        html = client.get("/").get_data(as_text=True)
        assert "Streaming" in html

    def test_nested_link_names_rendered(self, client: FlaskClient) -> None:
        """Links inside categories appear on the root page."""
        html = client.get("/").get_data(as_text=True)
        assert "Netflix" in html
        assert "YouTube" in html

    def test_descriptions_rendered(self, client: FlaskClient) -> None:
        """A link's description follows it; a category's sits in its title tab."""
        html = client.get("/").get_data(as_text=True)
        assert '<span class="description">A search engine</span>' in html
        assert '<span class="i description">Video services</span>' in html

    def test_slugs_rendered_with_aliases(self, client: FlaskClient) -> None:
        """Entries with aliases show primary slug and alias slugs."""
        html = client.get("/").get_data(as_text=True)
        assert "google, search" in html

    def test_nested_slugs_rendered(self, client: FlaskClient) -> None:
        """Nested link aliases show primary slug and alias slugs."""
        html = client.get("/").get_data(as_text=True)
        assert "netflix, nf" in html

    def test_no_also_prefix(self, client: FlaskClient) -> None:
        """The 'Also:' prefix is no longer used."""
        html = client.get("/").get_data(as_text=True)
        assert "Also:" not in html

    def test_primary_slug_always_shown(self, client: FlaskClient) -> None:
        """Every entry shows at least its primary slug."""
        html = client.get("/").get_data(as_text=True)
        for slug in ("google", "kagi", "netflix", "youtube", "streaming"):
            assert slug in html

    def test_breadcrumbs_root(self, client: FlaskClient) -> None:
        """The root page shows 'Home' as plain text (no link)."""
        html = client.get("/").get_data(as_text=True)
        assert "<span>Home</span>" in html

    def test_category_nav_in_header(self, client: FlaskClient) -> None:
        """The category nav is inside the header, not in main."""
        html = client.get("/").get_data(as_text=True)
        header_start = html.index("<header>")
        header_end = html.index("</header>")
        main_start = html.index("<main")
        main_end = html.index("</main>")
        cat_nav_pos = html.index('class="category-nav"')
        assert header_start < cat_nav_pos < header_end
        assert not (main_start < cat_nav_pos < main_end)

    def test_masthead_holds_the_site_title(self, client: FlaskClient) -> None:
        """The site title sits in the standard's masthead."""
        html = client.get("/").get_data(as_text=True)
        masthead = html.index('class="masthead"')
        assert masthead < html.index("<h1>GoHome</h1>") < html.index("</header>")

    def test_each_category_is_a_frame_its_title_tab_collapses(
        self, client: FlaskClient
    ) -> None:
        """A category is a frame; its summary is the title tab."""
        html = client.get("/").get_data(as_text=True)
        start = html.index('<section class="frame category" id="streaming"')
        end = html.index("</section>", start)
        frame = html[start:end]
        assert "<details open>" in frame
        assert '<summary class="hd"' in frame
        assert '<h2 id="streaming-h">Streaming</h2>' in frame

    def test_top_level_links_sit_in_a_links_frame(self, client: FlaskClient) -> None:
        """Links outside any category share one frame titled Links."""
        html = client.get("/").get_data(as_text=True)
        start = html.index('data-testid="links"')
        frame = html[start : html.index("</section>", start)]
        assert ">Links</h2>" in frame
        assert 'href="https://google.com"' in frame
        assert "Netflix" not in frame

    def test_gohome_css_loads_after_the_standard(self, client: FlaskClient) -> None:
        """gohome.css follows components.css, so its rules win."""
        html = client.get("/").get_data(as_text=True)
        assert html.index("design/css/components.css") < html.index("gohome.css")

    def test_meta_charset(self, client: FlaskClient) -> None:
        """The template includes a charset meta tag."""
        html = client.get("/").get_data(as_text=True)
        assert '<meta charset="utf-8">' in html

    def test_meta_viewport(self, client: FlaskClient) -> None:
        """The template includes a viewport meta tag."""
        html = client.get("/").get_data(as_text=True)
        assert "viewport" in html

    def test_footer_has_a_picker_button_for_each_palette_and_mode(
        self, client: FlaskClient
    ) -> None:
        """The footer's picker offers every palette the standard ships."""
        html = client.get("/").get_data(as_text=True)
        footer = html[html.index("<footer") :]
        assert "data-picker" in footer
        for palette in PALETTES:
            assert f'data-palette="{palette}"' in footer
            assert f'data-testid="picker-palette-{palette}"' in footer
        for mode in ("system", "dark", "light"):
            assert f'data-testid="picker-mode-{mode}"' in footer

    def test_html_carries_the_configured_default_palette(
        self, client: FlaskClient
    ) -> None:
        """The server writes the default palette on <html> for picker-head.js."""
        html = client.get("/").get_data(as_text=True)
        assert '<html lang="en" data-palette="classy">' in html

    def test_the_standard_loads_before_and_after_the_page(
        self, client: FlaskClient
    ) -> None:
        """picker-head.js comes before the stylesheets; picker.js is deferred."""
        html = client.get("/").get_data(as_text=True)
        order = [
            html.index("design/js/picker-head.js"),
            html.index("design/css/tokens.css"),
            html.index("design/css/pico-theme.css"),
            html.index("design/css/components.css"),
        ]
        assert order == sorted(order)
        assert 'design/js/picker.js" defer' in html


class TestCategoryTemplate:
    """Verify category page template rendering."""

    def test_title_tag_category(self, client: FlaskClient) -> None:
        """The <title> on category pages includes site title and category name."""
        html = client.get("/streaming").get_data(as_text=True)
        assert "<title>GoHome — Streaming</title>" in html

    def test_breadcrumbs_category(self, client: FlaskClient) -> None:
        """Category pages show Home (link) > CategoryName (plain text)."""
        html = client.get("/streaming").get_data(as_text=True)
        assert '<a href="/" data-testid="breadcrumb-1">Home</a>' in html
        assert "<span>Streaming</span>" in html

    def test_category_links_rendered(self, client: FlaskClient) -> None:
        """Only the category's links appear on its page."""
        html = client.get("/streaming").get_data(as_text=True)
        assert "Netflix" in html
        assert "YouTube" in html

    def test_category_description_rendered(self, client: FlaskClient) -> None:
        """The category description appears on the category page."""
        html = client.get("/streaming").get_data(as_text=True)
        assert "Video services" in html


class TestVersionFooter:
    """Verify the version footer renders on all pages."""

    def test_version_on_root_page(self, client: FlaskClient) -> None:
        """The version string appears on the root page."""
        html = client.get("/").get_data(as_text=True)
        version = importlib.metadata.version("gohome")
        assert f"GoHome Version {version}" in html

    def test_version_on_category_page(self, client: FlaskClient) -> None:
        """The version string appears on category pages."""
        html = client.get("/streaming").get_data(as_text=True)
        version = importlib.metadata.version("gohome")
        assert f"GoHome Version {version}" in html

    def test_version_matches_package_metadata(self, client: FlaskClient) -> None:
        """The rendered version matches importlib.metadata."""
        html = client.get("/").get_data(as_text=True)
        version = importlib.metadata.version("gohome")
        assert version in html

    def test_github_link_rendered(self, client: FlaskClient) -> None:
        """The GitHub repo link is rendered as a clickable anchor."""
        html = client.get("/").get_data(as_text=True)
        assert '<a href="https://github.com/daftdoki/GoHome"' in html


class TestTopAnchor:
    """Verify the back-to-top anchor cannot collide with category ids."""

    def test_body_anchor_renamed(self, client: FlaskClient) -> None:
        """The body anchor is gohome-top and back-to-top links target it."""
        html = client.get("/").get_data(as_text=True)
        assert 'id="gohome-top"' in html
        assert 'id="top"' not in html
        assert 'href="#gohome-top"' in html

    def test_category_named_top(self, tmp_path: Path) -> None:
        """A category named Top keeps id="top" and gohome-top stays unique."""
        (tmp_path / "directory.yml").write_text(
            "directory:\n"
            "  - name: Top\n"
            "    entries:\n"
            "      - name: A\n"
            "        url: https://a.example\n",
            encoding="utf-8",
        )
        app = create_app(str(tmp_path))
        html = app.test_client().get("/").get_data(as_text=True)
        assert html.count('id="gohome-top"') == 1
        assert html.count('id="top"') == 1


class TestCategoryNav:
    """Verify the category nav only renders when categories exist."""

    def test_nav_present_with_categories(self, client: FlaskClient) -> None:
        """The sample directory has categories, so the nav renders."""
        html = client.get("/").get_data(as_text=True)
        assert 'class="category-nav"' in html
        assert 'aria-label="Category navigation"' in html

    def test_nav_absent_without_categories(self, tmp_path: Path) -> None:
        """A links-only directory renders no category nav."""
        (tmp_path / "directory.yml").write_text(
            "directory:\n  - name: A\n    url: https://a.example\n",
            encoding="utf-8",
        )
        app = create_app(str(tmp_path))
        html = app.test_client().get("/").get_data(as_text=True)
        assert "category-nav" not in html
        assert "Category navigation" not in html
