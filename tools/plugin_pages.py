"""The plugin pages, built from a verified catalog snapshot (Astera PE-E part 2).

`astera plugins registry-snapshot --out content/plugins/snapshot.json` verifies the official catalog with the trust root
built into Astera and writes the snapshot; this module turns it into registry-shaped pages for build_pages.py. It never
reads the signed index itself, and says nothing a snapshot does not say: no rating, review or count, and no badge but the
one the catalog gives a plugin it no longer maintains (PE-J). A missing,
empty or expired snapshot builds no page at all.
"""

import datetime
import html
import json
from pathlib import Path

SOCIAL_ALT = {
    "en": "Astera logo with the tagline “Build beyond the stars” on a starry background",
    "ko": "별이 빛나는 배경 위의 Astera 로고와 “Build beyond the stars” 문구",
}

LIST = {
    "en": {
        "id": "plugins",
        "path": "/plugins/",
        "navLabel": "Plugins",
        "section": "Plugins",
        "title": "Astera Plugins from the Verified Catalog",
        "description": "Plugins listed in Astera's signed official catalog, with what each one runs on, what it asks for, and how to install it from Astera.",
        "h1": "Plugins for Astera",
        "lead": "Every plugin here comes from Astera's official catalog, whose index Astera verifies with its built-in keys before installing anything. Install them from Settings, Plugins, Catalog in the app.",
        "read": "Read",
        "version": "version",
        "english": "",
        "verified": "Verified from catalog index {sequence} on {date}, good until {expires}.",
        "stale": "This listing may be out of date: its catalog index was good until {expires}. Check the catalog in Astera before installing.",
    },
    "ko": {
        "id": "plugins-ko",
        "path": "/ko/plugins/",
        "navLabel": "플러그인",
        "section": "플러그인",
        "title": "검증된 카탈로그의 Astera 플러그인",
        "description": "Astera 공식 카탈로그에 서명되어 올라 있는 플러그인입니다. 각 플러그인이 어디서 돌고 무엇을 요청하는지, Astera에서 어떻게 설치하는지 안내합니다.",
        "h1": "Astera 플러그인",
        "lead": "여기 있는 플러그인은 모두 Astera 공식 카탈로그에서 왔습니다. Astera는 설치하기 전에 내장된 키로 그 인덱스를 검증합니다. 앱의 설정 › 플러그인 › 카탈로그에서 설치하세요.",
        "read": "읽기",
        "version": "버전",
        "english": " (영어)",
        "verified": "카탈로그 인덱스 {sequence}번으로 {date}에 검증했습니다. {expires}까지 유효합니다.",
        "stale": "이 목록은 오래된 것일 수 있습니다. 카탈로그 인덱스는 {expires}까지 유효했습니다. 설치하기 전에 Astera에서 카탈로그를 확인하세요.",
    },
}

ALL_PLATFORMS = "Windows, macOS, Linux"


def esc(value):
    return html.escape(str(value), quote=True)


def json_ld_text(value):
    """JSON for a script block with every `<` written as its escape, so no text from the index (`</script>`, `<!--`)
    can change where the block ends; it parses back to the same text."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def load_snapshot(path, now, unofficial=False):
    """The snapshot and None, or None and why the plugin pages are left out (decision 1 and the expiry rule): only a
    snapshot of the official catalog is published (`unofficial` is for the tests' fixture), and only until the exact time
    its index expires (`now` is an aware datetime)."""
    path = Path(path)
    if not path.is_file():
        return None, "no plugin snapshot"
    snapshot = json.loads(path.read_text(encoding="utf-8"))
    if snapshot.get("official") is not True and not unofficial:
        return None, "the snapshot is not of the official catalog"
    if now > datetime.datetime.fromisoformat(snapshot["expires"].replace("Z", "+00:00")):
        return None, f"the snapshot expired on {snapshot['expires']}"
    if not listed(snapshot):
        return None, "the snapshot lists no plugin"
    return snapshot, None


def plugin_path(plugin_id, locale="en"):
    """A plugin's page: its id as it is, a scope kept (`/plugins/@acme/astera-jira/`), which no unscoped id can be."""
    return f"/plugins/{plugin_id}/"


def listed(snapshot):
    """The plugins a page may offer: those with a version the catalog does not revoke, by name, one its catalog says is no
    longer maintained after the others (PE-J)."""
    return sorted((plugin for plugin in snapshot["plugins"] if plugin.get("latest")),
                  key=lambda plugin: (bool(plugin.get("deprecated")), plugin["name"].casefold()))


def _deprecated_words(snapshot, locale):
    """The app's words for a deprecation, as the snapshot carries them (PE-J); empty from a snapshot without them."""
    return snapshot["words"][locale].get("deprecated") or {}


def _date(snapshot):
    return (snapshot.get("generatedAt") or snapshot["takenAt"])[:10]


def _platforms(version):
    platforms = version.get("platforms") or []
    return ", ".join(f"{p['os']}/{p['arch']}" for p in platforms) if platforms else "every platform"


def _operating_systems(version):
    names = {"win32": "Windows", "darwin": "macOS", "linux": "Linux"}
    platforms = version.get("platforms") or []
    if not platforms:
        return ALL_PLATFORMS
    return ", ".join(dict.fromkeys(names.get(p["os"], p["os"]) for p in platforms))


def _verified(snapshot, locale):
    return LIST[locale]["verified"].format(sequence=snapshot["sequence"], date=snapshot["takenAt"][:10], expires=snapshot["expires"][:10])


def _list_body(snapshot, locale):
    text = LIST[locale]
    links = []
    for plugin in listed(snapshot):
        language = ' hreflang="en"' if locale != "en" else ""
        # The catalog's own text is English: marked so on the Korean page, beside the Korean words this page adds
        english = ' lang="en"' if locale != "en" else ""
        summary = (f'<small{english}>{esc(plugin["description"])}</small>' if plugin.get("description")
                   else f"<small>{esc(_kind(snapshot, plugin, locale))}</small>")
        # PE-J: the badge the app shows for a plugin its catalog no longer maintains
        badge = _deprecated_words(snapshot, locale).get("badge") if plugin.get("deprecated") else None
        marked = f'<em class="plugin-badge">{esc(badge)}</em>' if badge else ""
        links.append(f'<a href="{esc(plugin_path(plugin["id"]))}"{language}><span><strong{english}>{esc(plugin["name"])}</strong>{text["english"]}{marked}'
                     f'{summary}</span>'
                     f'<span>{text["read"]} <svg class="icon small"><use href="#i-arrow"/></svg></span></a>')
    return (f'      <nav class="feature-map hub-list" aria-labelledby="plugin-list-title">\n'
            f'        <h2 id="plugin-list-title">{esc(text["navLabel"])}</h2>\n        ' + "\n        ".join(links) + "\n      </nav>\n"
            f'      <p class="guide-small plugin-verified">{esc(_verified(snapshot, locale))}</p>\n'
            f'      <p class="guide-small plugin-stale" data-stale-note hidden>{esc(text["stale"].format(expires=snapshot["expires"][:10]))}</p>')


def _kind(snapshot, plugin, locale):
    """A plugin in a few words when it has no description: its trust level and newest version."""
    label = snapshot["words"][locale]["trust"].get(plugin["trustLevel"], {"label": plugin["trustLevel"]})["label"]
    return f"{label}, {LIST[locale]['version']} {plugin['latest']['version']}"


def _row(label, value):
    return f"<tr><th scope=\"row\">{esc(label)}</th><td>{value}</td></tr>"


def _link(url):
    return f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(url)}</a>'


def _detail_body(snapshot, plugin):
    words = snapshot["words"]["en"]
    latest = plugin["latest"]
    trust = words["trust"].get(plugin["trustLevel"], {"label": plugin["trustLevel"], "meaning": ""})
    publisher = plugin["publisher"]
    parts = []
    about = [f'        <h2>About {esc(plugin["name"])}</h2>']
    # PE-J: no longer maintained, why, and the plugin that replaces it, linked when it has a page here
    deprecated = plugin.get("deprecated")
    if deprecated:
        said = _deprecated_words(snapshot, "en")
        about.append(f'        <p class="plugin-deprecated"><strong>{esc(said.get("badge", ""))}</strong> {esc(deprecated["reason"])}</p>')
        replacement = deprecated.get("replacement")
        if replacement and "{name}" in said.get("replacement", ""):
            paged = any(other["id"] == replacement["id"] for other in listed(snapshot))
            name = f'<a href="{esc(plugin_path(replacement["id"]))}">{esc(replacement["name"])}</a>' if paged else esc(replacement["name"])
            before, _, after = said["replacement"].partition("{name}")
            about.append(f'        <p class="plugin-deprecated-replacement">{esc(before)}{name}{esc(after)}</p>')
    if plugin.get("description"):
        about.append(f'        <p>{esc(plugin["description"])}</p>')
    for shot in plugin.get("screenshots", []):
        about.append(f'        <figure class="plugin-shot"><img src="{esc(plugin_path(plugin["id"]) + shot["file"].split("/")[-1])}" alt="{esc(shot["alt"])}" '
                     f'width="{int(shot["width"])}" height="{int(shot["height"])}" loading="lazy"><figcaption aria-hidden="true">{esc(shot["alt"])}</figcaption></figure>')
    parts.append('      <section class="guide-section" id="about">\n' + "\n".join(about) + "\n      </section>")

    rows = [
        _row("Version", esc(latest["version"])),
        _row("Runs on", f"Astera {esc(latest['asteraRange'])}, {esc(_platforms(latest))}"),
    ]
    if latest.get("apiVersion"):
        rows.append(_row("Plugin API", esc(latest["apiVersion"])))
    rows.append(_row("Publisher", esc(f"{publisher['name']} ({publisher['id']})" if publisher.get("name") else publisher["id"])))
    if plugin.get("license"):
        rows.append(_row("License", esc(plugin["license"])))
    if plugin.get("sourceUrl"):
        rows.append(_row("Source", _link(plugin["sourceUrl"])))
    if plugin.get("docsUrl"):
        rows.append(_row("Documentation", _link(plugin["docsUrl"])))
    rows.append(_row("Package sha256", f"<code>{esc(latest['sha256'])}</code>"))
    parts.append('      <section class="guide-section" id="facts">\n        <h2>What it is</h2>\n'
                 '        <div class="page-table-wrap" tabindex="0"><table class="page-table plugin-facts"><tbody>'
                 + "".join(rows) + "</tbody></table></div>\n      </section>")

    permissions = latest.get("permissions") or []
    asks = ("\n".join(f'          <li>{esc(words["permissions"].get(p, p))} <code>{esc(p)}</code></li>' for p in permissions)
            if permissions else "          <li>Nothing: it asks Astera for no permission.</li>")
    parts.append('      <section class="guide-section" id="trust">\n'
                 f'        <h2>Trust level: {esc(trust["label"])}</h2>\n'
                 f'        <p>{esc(trust["meaning"])}</p>\n'
                 '        <h3>What it asks Astera for</h3>\n'
                 f'        <ul>\n{asks}\n        </ul>\n      </section>')

    parts.append('      <section class="guide-section plugin-install" id="install" data-install-steps>\n'
                 '        <h2>Install it</h2>\n'
                 f'        <p>In Astera, open <strong>Settings</strong>, <strong>Plugins</strong>, <strong>Catalog</strong>, search for <code>{esc(plugin["id"])}</code>, '
                 'and press <strong>Install</strong>. Astera downloads the package, checks its sha256 against the signed index, and shows what it asks for before anything is installed.</p>\n'
                 f'        <pre class="command-example"><code>astera plugins catalog-install --id {esc(plugin["id"])}</code></pre>\n'
                 # A version for some platforms says so where it is installed (final review m16)
                 + (f'        <p>It runs on {esc(_platforms(latest))} only.</p>\n' if latest.get("platforms") else "")
                 + '      </section>')
    parts.append(f'      <p class="guide-small plugin-stale" data-stale-note hidden>{esc(LIST["en"]["stale"].format(expires=snapshot["expires"][:10]))}</p>')

    changelog = []
    for version in plugin["versions"]:
        # Notes keep their lines (final review m14)
        notes = f' <span class="plugin-notes">{esc(version["releaseNotes"])}</span>' if version.get("releaseNotes") else ""
        where = f" ({esc(_platforms(version))})" if version.get("platforms") else ""
        revoked = f' <span class="plugin-revoked">Revoked: {esc(version["revoked"])}</span>' if version.get("revoked") else ""
        changelog.append(f"          <li><strong>{esc(version['version'])}</strong>{where}{notes}{revoked}</li>")
    parts.append('      <section class="guide-section" id="changelog">\n        <h2>Changelog</h2>\n'
                 '        <ul class="plugin-changelog">\n' + "\n".join(changelog) + "\n        </ul>\n      </section>")

    support = []
    if plugin.get("issuesUrl"):
        support.append(f"        <p>Report a problem: {_link(plugin['issuesUrl'])}</p>")
    # The trust level's meaning is said once, above; trusted code gets its one limit here (final review m15)
    limit = (" A trusted code plugin runs with your rights on your computer; its permissions limit only what it asks Astera for."
             if plugin["trustLevel"] == "trusted" else "")
    support.append(f"        <p>It runs only where Astera runs.{esc(limit)}</p>")
    support.append(f'        <p class="guide-small plugin-verified">{esc(_verified(snapshot, "en"))}</p>')
    parts.append('      <section class="guide-section" id="support">\n        <h2>Support and limits</h2>\n' + "\n".join(support) + "\n      </section>")
    return "\n\n".join(parts)


def _software_application(snapshot, plugin):
    latest = plugin["latest"]
    node = {
        "@type": "SoftwareApplication",
        "@id": "https://astera.run" + plugin_path(plugin["id"]) + "#plugin",
        "name": plugin["name"],
        "applicationCategory": "DeveloperApplication",
        "softwareVersion": latest["version"],
        "operatingSystem": _operating_systems(latest),
        "url": "https://astera.run" + plugin_path(plugin["id"]),
        "publisher": {"@type": "Organization", "name": plugin["publisher"].get("name") or plugin["publisher"]["id"]},
    }
    if plugin.get("description"):
        node["description"] = plugin["description"]
    if plugin.get("license"):
        node["license"] = plugin["license"]
    return node


def plugin_pages(snapshot):
    """The list pages (English and Korean) and one English page per plugin a page may offer, registry-shaped."""
    date = _date(snapshot)
    pages = []
    for locale, text in LIST.items():
        page = {
            "id": text["id"], "kind": "collection", "locale": locale, "path": text["path"], "status": "published",
            "translationGroup": "plugins", "navLabel": text["navLabel"], "section": text["section"],
            "title": text["title"], "description": text["description"], "h1": text["h1"], "lead": text["lead"],
            "socialImageAlt": SOCIAL_ALT[locale], "lastContentModified": date, "catalogExpires": snapshot["expires"],
            "bodyHtml": _list_body(snapshot, locale),
        }
        if locale == "en":
            page["footerGroup"] = "features"
        pages.append(page)
    names = [plugin["name"].casefold() for plugin in listed(snapshot)]
    for plugin in listed(snapshot):
        trust = snapshot["words"]["en"]["trust"].get(plugin["trustLevel"], {"label": plugin["trustLevel"]})["label"]
        # Two plugins of one name get titles of their own, which search pages need (final review m17)
        named = plugin["name"] if names.count(plugin["name"].casefold()) == 1 else f"{plugin['name']} ({plugin['id']})"
        publisher = plugin["publisher"].get("name") or plugin["publisher"]["id"]
        # The lead says what kind of plugin it is; the description follows in About (Task 8: it was said twice)
        lead = f"A {trust} plugin by {publisher}, version {plugin['latest']['version']}."
        pages.append({
            "id": f"plugin:{plugin['id']}", "kind": "plugin", "locale": "en", "path": plugin_path(plugin["id"]), "status": "published",
            "translationGroup": f"plugin:{plugin['id']}", "navLabel": plugin["name"], "section": "Plugins",
            "title": f"{named}: Astera Plugin",
            # The version first, so no sentence of the index runs into it (final review m6)
            "description": f"Version {plugin['latest']['version']} of {plugin['name']}, from Astera's verified plugin catalog."
                           + (f" {plugin['description']}" if plugin.get("description") else ""),
            "h1": plugin["name"], "lead": esc(lead),
            "socialImageAlt": SOCIAL_ALT["en"], "lastContentModified": date, "catalogExpires": snapshot["expires"],
            "bodyHtml": _detail_body(snapshot, plugin),
            "jsonLdExtra": [_software_application(snapshot, plugin)],
        })
    return pages


def plugin_assets(snapshot, base):
    """Each screenshot of a plugin with a page, at its public path beside the page, from the folder the snapshot is in."""
    base = Path(base)
    assets = {}
    for plugin in listed(snapshot):
        for shot in plugin.get("screenshots", []):
            public = plugin_path(plugin["id"]).lstrip("/") + shot["file"].split("/")[-1]
            assets[public] = (base / shot["file"]).read_bytes()
    return assets
