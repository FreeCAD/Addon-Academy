#!/usr/bin/env python3
"""Generate the redirect site that replaces the Addon Academy's GitHub Pages site.

The Academy now lives at https://www.freecad.org/dev/academy/. GitHub Pages
cannot send HTTP redirects, so every old URL gets a small HTML page that
redirects in the browser, and downloadable files are kept as real files.

Run from anywhere; it rewrites ``docs/`` at the repository root:

    python3 tools/make_redirects.py
"""

import html
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "Source"
OUTPUT = ROOT / "docs"

NEW_SITE = "https://www.freecad.org"
NEW_HOME = "/dev/academy/"

# Old path under https://freecad.github.io/Addon-Academy -> new path under NEW_SITE.
# Paths ending in "/" were directories with an index.html; the others were
# extensionless pages, served from "<path>.html".
URL_MAP = {
    "/": "/dev/academy/",
    "/Links": "/dev/academy/",
    "/Guides/": "/dev/academy/guides/",
    "/Guides/Creating/": "/dev/academy/guides/create/",
    "/Guides/Code/": "/dev/academy/guides/",
    "/Guides/Code/Commands/": "/dev/academy/guides/commands/",
    "/Guides/Code/Document-Objects/": "/dev/academy/guides/objects/",
    "/Guides/Code/Icons/": "/dev/academy/guides/icons/",
    "/Guides/Code/Logging/": "/dev/academy/guides/log/",
    "/Guides/Code/Manipulators/": "/dev/academy/guides/manipulators/",
    "/Guides/Code/Preferences/": "/dev/academy/guides/preference/",
    "/Guides/Code/Qt/": "/dev/academy/guides/qt/",
    "/Guides/Code/Translations/": "/dev/academy/guides/translate/",
    "/Guides/Code/Workbench/": "/dev/academy/guides/workbenches/",
    "/Guides/Developing/": "/dev/academy/guides/",
    "/Guides/Developing/Debugging/": "/dev/academy/guides/debug/",
    "/Guides/Developing/Local-Install/": "/dev/academy/guides/install/",
    "/Guides/Developing/Security-Scanning/": "/dev/academy/guides/security/",
    "/Guides/Developing/Testing/": "/dev/academy/guides/test/",
    "/Guides/Maintaining/": "/dev/academy/guides/",
    "/Guides/Maintaining/Compatibility/": "/dev/academy/guides/compatibility/",
    "/Guides/Maintaining/Handoff/": "/dev/academy/guides/handoff/",
    "/Guides/Maintaining/Migrations/": "/dev/academy/guides/migrations/",
    "/Guides/Maintaining/Updating/": "/dev/academy/guides/updates/",
    "/Guides/Polish/": "/dev/academy/guides/",
    "/Guides/Polish/Metadata/": "/dev/academy/guides/metadata/",
    "/Guides/Polish/Overview-Page/": "/dev/academy/guides/overview/",
    "/Guides/Publishing/": "/dev/academy/guides/",
    "/Guides/Publishing/Indexed": "/dev/academy/guides/indexed/",
    "/Guides/Publishing/Portable": "/dev/academy/guides/portable/",
    "/Guides/Publishing/Reference": "/dev/academy/guides/reference/",
    "/Topics/": "/dev/academy/topics/",
    "/Topics/Addon-Index/": "/dev/academy/topics/addons-index/",
    "/Topics/Addon-Index/Index/": "/dev/academy/topics/addons-index/",
    "/Topics/Addon-Index/Index/Qualities": "/dev/academy/topics/addons-index/",
    "/Topics/Addon-Index/Removed": "/dev/academy/topics/removed/",
    "/Topics/Dependencies/": "/dev/academy/topics/dependency/",
    "/Topics/Dependencies/Allow-List/": "/dev/academy/topics/dependency/#the-python-allow-list",
    "/Topics/Dependencies/Vendoring/": "/dev/academy/topics/dependency/#vendoring",
    "/Topics/Glossary/": "/dev/academy/topics/glossary/",
    "/Topics/Licensing/": "/dev/academy/topics/license/",
    "/Topics/Structuring/": "/dev/academy/topics/layout/",
    "/Topics/Structuring/Manifest/": "/dev/academy/topics/manifest/",
    "/Topics/Types/": "/dev/academy/topics/types/",
    "/Topics/Types/Machines/": "/dev/academy/topics/machines/",
    "/Topics/Types/Themes/": "/dev/academy/topics/themes/",
    "/Demos/": "/dev/academy/demos/",
    "/Demos/Extend-Toolbar/": "/dev/academy/demos/toolbar-demo/",
    "/Demos/New-Toolbar/": "/dev/academy/demos/toolbar-demo/",
    "/Demos/Macro/": "/dev/academy/demos/macro-demo/",
    "/Demos/Minimal-Workbench/": "/dev/academy/demos/workbench-demo/",
    "/Demos/Parametric-Feature/": "/dev/academy/demos/feature-demo/",
    "/Demos/Preferences-Page/": "/dev/academy/demos/preference-demo/",
}

# Downloadable files, kept as real files at their old paths: curl, wget and
# download links do not follow a browser redirect. Paths are under Source/.
KEPT_FILES = [
    "Demos/Minimal-Workbench/MinimalWorkbench.zip",
    "Demos/New-Toolbar/Calvinball.zip",
    "Demos/Parametric-Feature/ParametricFeature.zip",
    "Demos/Preferences-Page/Transmogrifier.zip",
    "Guides/Code/Translations/run_translation_cycle.py",
    "Guides/Code/Translations/update_translation.sh",
    "Topics/Structuring/Manifest/Examples/Toolbar.xml",
    "Topics/Structuring/Manifest/Examples/Workbench.xml",
]

REDIRECT_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>The Addon Academy has moved</title>
<link rel="canonical" href="{url}">
<meta http-equiv="refresh" content="0; url={url}">
<script>
    (function () {{
        var target = {url_js};
        if (target.indexOf("#") < 0) target += window.location.hash;
        window.location.replace(target);
    }})();
</script>
</head>
<body>
<p>The FreeCAD Addon Academy has moved to <a href="{url}">{url}</a>.</p>
</body>
</html>
"""

NOT_FOUND_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>The Addon Academy has moved</title>
<script>
    (function () {{
        var site = {site_js};
        var home = {home_js};
        var map = {map_js};
        // Path below /Addon-Academy, without "index.html", ".html" or a trailing slash.
        var path = window.location.pathname
            .replace(/^\\/Addon-Academy/i, "")
            .replace(/\\/index\\.html$/i, "")
            .replace(/\\.html$/i, "")
            .replace(/\\/+$/, "")
            .toLowerCase();
        var parts = path.split("/");
        var target = home;
        for (var n = parts.length; n > 0; n--) {{
            var prefix = parts.slice(0, n).join("/");
            if (Object.prototype.hasOwnProperty.call(map, prefix)) {{
                target = map[prefix];
                break;
            }}
        }}
        if (target.indexOf("#") < 0) target += window.location.hash;
        window.location.replace(site + target);
    }})();
</script>
<noscript><meta http-equiv="refresh" content="0; url={home_url}"></noscript>
</head>
<body>
<p>The FreeCAD Addon Academy has moved to <a href="{home_url}">{home_url}</a>.</p>
</body>
</html>
"""


def redirect_file(old_path: str) -> Path:
    """The file in OUTPUT that GitHub Pages serves for an old path."""
    relative = old_path.lstrip("/")
    if old_path.endswith("/"):
        return OUTPUT / relative / "index.html"
    return OUTPUT / f"{relative}.html"


def lookup_key(old_path: str) -> str:
    """The form of an old path that the 404 page's script matches against."""
    return old_path.rstrip("/").lower()


def write_redirect(old_path: str, new_path: str) -> None:
    url = NEW_SITE + new_path
    page = REDIRECT_PAGE.format(url=html.escape(url), url_js=json.dumps(url))
    target = redirect_file(old_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page, encoding="utf-8", newline="\n")


def write_not_found() -> None:
    lookup = {lookup_key(old): new for old, new in URL_MAP.items()}
    page = NOT_FOUND_PAGE.format(
        site_js=json.dumps(NEW_SITE),
        home_js=json.dumps(NEW_HOME),
        map_js=json.dumps(lookup, indent=4).replace("\n", "\n        "),
        home_url=html.escape(NEW_SITE + NEW_HOME),
    )
    (OUTPUT / "404.html").write_text(page, encoding="utf-8", newline="\n")


def copy_kept_files() -> None:
    for relative in KEPT_FILES:
        source = SOURCE / relative
        target = OUTPUT / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def main() -> None:
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    OUTPUT.mkdir()
    for old_path, new_path in URL_MAP.items():
        write_redirect(old_path, new_path)
    write_not_found()
    copy_kept_files()
    # Serve the files as they are, without a Jekyll build.
    (OUTPUT / ".nojekyll").touch()
    print(f"Wrote {len(URL_MAP)} redirect pages and {len(KEPT_FILES)} kept files to {OUTPUT}")


if __name__ == "__main__":
    main()
