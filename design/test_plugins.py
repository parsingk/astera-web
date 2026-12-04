"""The plugin pages built from a verified catalog snapshot (PE-E part 2).

The fixture in design/fixtures/plugins/ was written by `astera plugins registry-snapshot` from a scratch catalog signed
with a test key: five plugins, two screenshots.
"""

import copy
import datetime
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import plugin_pages  # noqa: E402

FIXTURE = ROOT / "design" / "fixtures" / "plugins"
TODAY = datetime.date(2026, 12, 10)


def fixture():
    return json.loads((FIXTURE / "snapshot.json").read_text(encoding="utf-8"))


def page_at(pages, path):
    return next(page for page in pages if page["path"] == path)


class PluginPagesTests(unittest.TestCase):
    def test_list_and_detail_pages_come_from_the_snapshot(self):
        snapshot = fixture()
        pages = plugin_pages.plugin_pages(snapshot)
        paths = sorted(page["path"] for page in pages)
        listed = [plugin["id"] for plugin in plugin_pages.listed(snapshot)]
        self.assertEqual(paths, sorted(["/plugins/", "/ko/plugins/"] + [f"/plugins/{plugin_id}/" for plugin_id in listed]))
        english = page_at(pages, "/plugins/")
        self.assertEqual(english["kind"], "collection")
        self.assertEqual(english["translationGroup"], "plugins")
        self.assertEqual(english["footerGroup"], "features")
        self.assertEqual(page_at(pages, "/ko/plugins/")["locale"], "ko")
        for plugin_id in listed:
            self.assertIn(f'href="/plugins/{plugin_id}/"', english["bodyHtml"])
            self.assertIn(f'href="/plugins/{plugin_id}/" hreflang="en"', page_at(pages, "/ko/plugins/")["bodyHtml"])
        detail = page_at(pages, "/plugins/astera-hello-panel/")
        self.assertEqual(detail["kind"], "plugin")
        self.assertEqual(detail["locale"], "en")
        self.assertEqual(detail["lastContentModified"], snapshot["generatedAt"][:10])

    # Found on screen (Task 8): the lead repeated the description below it, a plugin with no description was listed by
    # its name twice, the facts table said "Plugin API" twice, and each screenshot's alt text was read again in its caption
    def test_pages_say_each_thing_once(self):
        snapshot = fixture()
        pages = plugin_pages.plugin_pages(snapshot)
        hello = next(plugin for plugin in snapshot["plugins"] if plugin["id"] == "astera-hello-panel")
        detail = page_at(pages, "/plugins/astera-hello-panel/")
        self.assertNotEqual(detail["lead"], hello["description"])
        self.assertEqual(detail["lead"], f"A Restricted UI plugin by Example Org, version {hello['latest']['version']}.")
        self.assertIn(f'<th scope="row">Plugin API</th><td>{hello["latest"]["apiVersion"]}</td>', detail["bodyHtml"])
        self.assertIn('<figcaption aria-hidden="true">The Hello panel beside a terminal</figcaption>', detail["bodyHtml"])
        bare = next(plugin for plugin in snapshot["plugins"] if plugin["id"] == "astera-linux-only")
        self.assertNotIn("description", bare)
        listing = page_at(pages, "/plugins/")["bodyHtml"]
        self.assertIn(f"<strong>Linux Only</strong><small>Restricted UI, version {bare['latest']['version']}</small>", listing)

    def test_a_plugin_with_every_version_revoked_gets_no_page(self):
        snapshot = fixture()
        hello = next(plugin for plugin in snapshot["plugins"] if plugin["id"] == "astera-hello-panel")
        hello["latest"] = None
        for version in hello["versions"]:
            version["revoked"] = "malware"
        pages = plugin_pages.plugin_pages(snapshot)
        self.assertNotIn("/plugins/astera-hello-panel/", [page["path"] for page in pages])
        self.assertNotIn("astera-hello-panel", page_at(pages, "/plugins/")["bodyHtml"])

    def test_a_scoped_id_keeps_its_scope_in_the_path(self):
        self.assertEqual(plugin_pages.plugin_path("@acme/astera-jira"), "/plugins/@acme/astera-jira/")
        self.assertEqual(plugin_pages.plugin_path("astera-hello-panel"), "/plugins/astera-hello-panel/")
        snapshot = fixture()
        scoped = copy.deepcopy(snapshot["plugins"][0])
        scoped["id"] = "@acme/astera-jira"
        scoped["screenshots"] = []
        snapshot["plugins"].append(scoped)
        self.assertIn("/plugins/@acme/astera-jira/", [page["path"] for page in plugin_pages.plugin_pages(snapshot)])

    def test_index_text_is_escaped_in_the_page_and_in_json_ld(self):
        snapshot = fixture()
        hello = next(plugin for plugin in snapshot["plugins"] if plugin["id"] == "astera-hello-panel")
        hello["description"] = "</script><script>alert(1)</script>"
        hello["name"] = 'Hello "Panel"'
        hello["publisher"]["name"] = "<b>Example</b>"
        detail = page_at(plugin_pages.plugin_pages(snapshot), "/plugins/astera-hello-panel/")
        # The lead is placed as markup by the build, so the page module escapes what it puts in it
        self.assertIn("&lt;b&gt;Example&lt;/b&gt;", detail["lead"])
        self.assertIn("&lt;/script&gt;&lt;script&gt;alert(1)&lt;/script&gt;", detail["bodyHtml"])
        self.assertNotIn("<script>alert", detail["bodyHtml"])
        block = plugin_pages.json_ld_text(detail["jsonLdExtra"])
        self.assertNotIn("</", block)
        app = json.loads(block)[0]
        self.assertEqual(app["description"], "</script><script>alert(1)</script>")
        self.assertEqual(app["name"], 'Hello "Panel"')

    def test_detail_page_says_only_what_the_index_says(self):
        snapshot = fixture()
        hello = next(plugin for plugin in snapshot["plugins"] if plugin["id"] == "astera-hello-panel")
        words = snapshot["words"]["en"]
        body = page_at(plugin_pages.plugin_pages(snapshot), "/plugins/astera-hello-panel/")["bodyHtml"]
        latest = hello["latest"]
        for text in [latest["version"], latest["asteraRange"], "every platform",
                     words["trust"][hello["trustLevel"]]["label"], words["trust"][hello["trustLevel"]]["meaning"],
                     hello["license"], hello["sourceUrl"], hello["docsUrl"], hello["issuesUrl"],
                     f"astera plugins catalog-install --id {hello['id']}", f"Verified from catalog index {snapshot['sequence']}"]:
            self.assertIn(plugin_pages.esc(text), body, text)
        for permission in latest["permissions"]:
            self.assertIn(plugin_pages.esc(words["permissions"][permission]), body)
        for word in ("rating", "review", "download count", "installs"):
            self.assertNotIn(word, body.lower())
        self.assertIn("data-install-steps", body)
        self.assertIn("data-stale-note hidden", body)
        # The revoked version is marked on the changelog, outside the install steps
        demo = next(plugin for plugin in snapshot["plugins"] if plugin["id"] == "astera-revoked-demo")
        page = page_at(plugin_pages.plugin_pages(snapshot), "/plugins/astera-revoked-demo/")["bodyHtml"]
        revoked = next(version for version in demo["versions"] if version.get("revoked"))
        install = page[page.index("data-install-steps"):]
        install = install[: install.index("</section>")]
        self.assertIn(plugin_pages.esc(revoked["revoked"]), page)
        self.assertNotIn(revoked["version"], install)
        # A screenshot has its alt text and size
        self.assertIn('alt="The Hello panel beside a terminal"', body)
        self.assertIn('width="1" height="1"', body)

    def test_load_snapshot_leaves_out_missing_empty_and_expired(self):
        self.assertEqual(plugin_pages.load_snapshot(FIXTURE / "none.json", TODAY), (None, "no plugin snapshot"))
        snapshot, why = plugin_pages.load_snapshot(FIXTURE / "snapshot.json", TODAY)
        self.assertIsNone(why)
        self.assertEqual(snapshot["sequence"], 3)
        late = datetime.date.fromisoformat(fixture()["expires"][:10]) + datetime.timedelta(days=1)
        self.assertEqual(plugin_pages.load_snapshot(FIXTURE / "snapshot.json", late), (None, f"the snapshot expired on {fixture()['expires'][:10]}"))
        empty = Path(self.id().replace(".", "_") + ".json")
        target = ROOT / "design" / "fixtures" / empty.name
        try:
            target.write_text(json.dumps({**fixture(), "plugins": []}), encoding="utf-8")
            self.assertEqual(plugin_pages.load_snapshot(target, TODAY), (None, "the snapshot lists no plugin"))
        finally:
            target.unlink()

    def test_assets_are_the_snapshot_screenshots_at_public_paths(self):
        assets = plugin_pages.plugin_assets(fixture(), FIXTURE)
        self.assertEqual(sorted(assets), ["plugins/astera-hello-panel/1.png", "plugins/astera-hello-panel/2.png"])
        self.assertEqual(assets["plugins/astera-hello-panel/1.png"], (FIXTURE / "screenshots" / "astera-hello-panel" / "1.png").read_bytes())


class PluginBuildTests(unittest.TestCase):
    """The site's own build with and without a snapshot, in a copy of the repository."""

    def copy_site(self, snapshot=None):
        import shutil
        import tempfile
        target = Path(tempfile.mkdtemp(prefix="astera-web-")) / "site"
        self.addCleanup(shutil.rmtree, target.parent, True)
        shutil.copytree(ROOT, target, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        if snapshot is not None:
            shutil.copytree(FIXTURE / "screenshots", target / "content" / "plugins" / "screenshots")
            (target / "content" / "plugins" / "snapshot.json").write_text(json.dumps(snapshot), encoding="utf-8")
        return target

    def build(self, site, today=TODAY):
        import contextlib
        import io
        import build_pages
        import validate_seo
        saved = (build_pages.ROOT, build_pages.REGISTRY, build_pages.PLUGIN_SNAPSHOT, validate_seo.ROOT, sys.argv)
        build_pages.ROOT, build_pages.REGISTRY, build_pages.PLUGIN_SNAPSHOT = site, site / "content" / "pages.json", site / "content" / "plugins" / "snapshot.json"
        validate_seo.ROOT, sys.argv = site, ["build_pages.py"]
        errors = io.StringIO()
        try:
            with contextlib.redirect_stderr(errors):
                build_pages.main(today=today)
            problems = validate_seo.check()[0]
        finally:
            build_pages.ROOT, build_pages.REGISTRY, build_pages.PLUGIN_SNAPSHOT, validate_seo.ROOT, sys.argv = saved
        return problems, errors.getvalue()

    def test_without_a_snapshot_the_site_is_unchanged(self):
        import build_pages
        for name, content in build_pages.outputs(build_pages.load_registry()).items():
            with self.subTest(file=name):
                self.assertEqual((ROOT / name).read_text(encoding="utf-8"), content)

    def test_with_the_fixture_snapshot_the_built_site_validates(self):
        snapshot = fixture()
        site = self.copy_site(snapshot)
        problems, _ = self.build(site)
        self.assertEqual(problems, [])
        sitemap = (site / "sitemap.xml").read_text(encoding="utf-8")
        for plugin in [{"id": None}] + plugin_pages.listed(snapshot):
            path = "/plugins/" if plugin["id"] is None else plugin_pages.plugin_path(plugin["id"])
            self.assertIn(f"<loc>https://astera.run{path}</loc>", sitemap)
        self.assertIn("<loc>https://astera.run/ko/plugins/</loc>", sitemap)
        self.assertIn('href="/plugins/"', (site / "features" / "index.html").read_text(encoding="utf-8"))
        self.assertIn('href="/ko/plugins/"', (site / "ko" / "features" / "index.html").read_text(encoding="utf-8"))
        self.assertEqual((site / "plugins" / "astera-hello-panel" / "1.png").read_bytes(), (FIXTURE / "screenshots" / "astera-hello-panel" / "1.png").read_bytes())
        detail = (site / "plugins" / "astera-hello-panel" / "index.html").read_text(encoding="utf-8")
        self.assertIn(f'data-catalog-expires="{snapshot["expires"]}"', detail)
        self.assertIn('/plugins.js?v=', detail)
        self.assertIn('"@type":"SoftwareApplication"', detail)
        # The list page has no breadcrumb parent, and a detail page's breadcrumb names the list page
        self.assertIn('<a href="/plugins/" data-theme-link>Plugins</a>', detail)

    def test_an_expired_snapshot_adds_nothing_and_says_why(self):
        snapshot = fixture()
        site = self.copy_site(snapshot)
        before = (site / "sitemap.xml").read_text(encoding="utf-8")
        # Pages built while it was good are taken away once it expired
        self.assertEqual(self.build(site)[0], [])
        self.assertTrue((site / "plugins" / "astera-hello-panel" / "index.html").is_file())
        late = datetime.date.fromisoformat(snapshot["expires"][:10]) + datetime.timedelta(days=1)
        problems, errors = self.build(site, today=late)
        self.assertEqual(problems, [])
        self.assertFalse((site / "plugins").exists())
        self.assertEqual((site / "sitemap.xml").read_text(encoding="utf-8"), before)
        self.assertNotIn("/plugins/", (site / "features" / "index.html").read_text(encoding="utf-8"))
        self.assertIn(f"plugin pages left out: the snapshot expired on {snapshot['expires'][:10]}", errors)


class SnapshotCheckTests(unittest.TestCase):
    """tools/check_plugins_snapshot.py, run before a push: the snapshot is the index the catalog serves now."""

    def test_check_passes_on_the_same_index_and_fails_on_another(self):
        import check_plugins_snapshot
        snapshot = fixture()
        index = (FIXTURE / "index.json").read_bytes()
        self.assertEqual(check_plugins_snapshot.compare(snapshot, index), [])
        changed = index.replace(b'"Greets you in a panel"', b'"Greets you in a panel!"')
        problems = check_plugins_snapshot.compare(snapshot, changed)
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0].startswith("the live index is not the one the snapshot was taken from (sha256 "))
        newer = json.loads(index)
        newer["sequence"] = 4
        problems = check_plugins_snapshot.compare(snapshot, json.dumps(newer).encode("utf-8"))
        self.assertIn("the live index is number 4, the snapshot number 3", problems)
        self.assertEqual(len(problems), 2)
        # main reads the snapshot's own source through fetch, and exits 1 on a problem
        self.assertEqual(check_plugins_snapshot.main(["--snapshot", str(FIXTURE / "snapshot.json")], fetch=lambda source: index), 0)
        self.assertEqual(check_plugins_snapshot.main(["--snapshot", str(FIXTURE / "snapshot.json")], fetch=lambda source: changed), 1)

    def test_check_without_a_snapshot_says_so(self):
        import contextlib
        import io
        import check_plugins_snapshot
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = check_plugins_snapshot.main(["--snapshot", str(FIXTURE / "none.json")], fetch=lambda source: b"")
        self.assertEqual(code, 0)
        self.assertIn("no plugin snapshot", out.getvalue())


if __name__ == "__main__":
    unittest.main()
