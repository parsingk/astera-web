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
        detail = page_at(plugin_pages.plugin_pages(snapshot), "/plugins/astera-hello-panel/")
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
        for text in [latest["version"], latest["asteraRange"], "every platform", f"Plugin API {latest['apiVersion']}",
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


if __name__ == "__main__":
    unittest.main()
