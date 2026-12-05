# -*- coding: utf-8 -*-
"""Build the prebuilt plugin zip from the files tracked by git, then check that the plugin loads from it.

Run from the repository root with the QGIS Python (needed for the check):

    & "C:\\Program Files\\QGIS 4.0.1\\bin\\python-qgis.bat" dev\\build_zip.py

The zip contains every file of the Map2Globe folder that git tracks or would track (new files included, ignored files not), except tests and hidden/git files, so a
new module can never be forgotten (it once was: "No module named Map2Globe.definitions.language").
After building, the zip is extracted to a temporary folder and the plugin's main module is imported from there
in a fresh interpreter, the way QGIS does it.
"""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN_DIR = "Map2Globe"
# Not shipped: tests, git files, hidden files, development leftovers
EXCLUDED = re.compile(r"(^|/)(test|\.github)(/|$)|(^|/)\.[^/]*$|^Map2Globe/logs/\.gitignore$|^Map2Globe/pylintrc$")
LIBRARY = "Map2Globe/qgis_plugin_tools/"


def version():
    with open(os.path.join(ROOT, PLUGIN_DIR, "metadata.txt"), encoding="utf-8") as f:
        return re.search(r"^version=(\S+)", f.read(), re.M).group(1)


def find_git():
    for candidate in (shutil.which("git"), r"C:\Program Files\Git\cmd\git.exe", r"C:\Program Files\Git\bin\git.exe"):
        if candidate and os.path.exists(candidate):
            return candidate
    return None


def tracked_files():
    git = find_git()
    if git:
        out = subprocess.run([git, "ls-files", "--cached", "--others", "--exclude-standard", PLUGIN_DIR], cwd=ROOT, capture_output=True, text=True, check=True)
        names = [p for p in out.stdout.splitlines() if p]
    else:  # no git available: walk the folder, skipping generated files
        names = []
        for folder, dirs, files in os.walk(os.path.join(ROOT, PLUGIN_DIR)):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", "logs", ".pytest_cache")]
            for f in files:
                if not f.endswith((".pyc", ".log")):
                    names.append(os.path.relpath(os.path.join(folder, f), ROOT).replace(os.sep, "/"))
    names = [p for p in names if not EXCLUDED.search(p)]
    return slim_library(names)


def _imports_of(path, known):
    """The files of `known` that the python file `path` imports (relative imports, at any depth in the file)."""
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    found = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or not node.level:
            continue
        base = os.path.dirname(path)
        for _ in range(node.level - 1):
            base = os.path.dirname(base)
        parts = node.module.split(".") if node.module else []
        targets = [parts] + [parts + [alias.name] for alias in node.names]
        for target in targets:
            stem = "/".join([base] + target) if target else base
            for candidate in (stem + ".py", stem + "/__init__.py"):
                if candidate in known:
                    found.add(candidate)
    return found


def slim_library(names):
    """Keep of the vendored qgis_plugin_tools library only the modules the plugin imports (directly or through each
    other), plus the package files they need and its licence: the rest (tests, docs, widgets, build tools...) is dead
    weight in the zip."""
    known = set(names)
    library = {p for p in names if p.startswith(LIBRARY)}
    needed, queue = set(), [p for p in names if p.endswith(".py") and p not in library]
    while queue:
        for target in _imports_of(queue.pop(), known):
            if target in library and target not in needed:
                needed.add(target)
                queue.append(target)
    for path in list(needed):  # a module needs the __init__.py of its packages
        folder = os.path.dirname(path)
        while folder.startswith(LIBRARY.rstrip("/")):
            init = folder + "/__init__.py"
            if init in known:
                needed.add(init)
            folder = os.path.dirname(folder)
    needed |= {p for p in library if p.endswith("/LICENSE") or p == LIBRARY + "__init__.py"}
    return [p for p in names if p not in library or p in needed]


LISTING_SRC = os.path.join(ROOT, "dev", "listing.json")
RELEASE_NOTE_MAX = 120


def build_listing():
    """The `anbmng_listing.json` embedded in the zip (schema 1, read by anbmng.com when the zip is uploaded): the text of
    the project page (tagline, description, FAQ, data safety, release note of the current version), from
    dev/listing.json and metadata.txt. Stops the build if something is missing or too long."""
    with open(os.path.join(ROOT, PLUGIN_DIR, "metadata.txt"), encoding="utf-8") as f:
        meta = read_metadata(f.read())
    with open(LISTING_SRC, encoding="utf-8") as f:
        src = json.load(f)
    current = meta["version"]
    problems = []
    for lang in ("en", "fr"):
        if not src["tagline"].get(lang) or len(src["tagline"][lang]) > TAGLINE_MAX:
            problems.append("tagline.{} is missing or over {} characters".format(lang, TAGLINE_MAX))
        description = src["description"].get(lang, {})
        if not description.get("intro") or not description.get("features"):
            problems.append("description.{} needs an intro and features".format(lang))
        if not src["faq"].get(lang):
            problems.append("faq.{} is empty".format(lang))
        for item in src["faq"].get(lang, []):
            if not item.get("q") or not item.get("a"):
                problems.append("faq.{} has an empty question or answer".format(lang))
        if not src["dataSafety"].get(lang):
            problems.append("dataSafety.{} is empty".format(lang))
        note = src["releases"].get(current, {}).get(lang, "")
        if not note:
            problems.append("dev/listing.json has no release note for {} ({}): add it before building".format(
                current, lang))
        elif len(note) > RELEASE_NOTE_MAX:
            problems.append("the release note of {} ({}) is over {} characters".format(current, lang, RELEASE_NOTE_MAX))
    if meta.get("description") != src["tagline"].get("en"):
        problems.append("metadata.txt description must equal the English tagline of dev/listing.json")
    if problems:
        raise SystemExit("dev/listing.json is not ready for anbmng.com:" + chr(10) + "  - " + (chr(10) + "  - ").join(problems))
    return {"schema": 1, "name": meta["name"], "version": current, "tagline": src["tagline"],
            "description": src["description"], "faq": src["faq"], "dataSafety": src["dataSafety"],
            "releaseNotes": src["releases"][current]}


def build(path):
    files = tracked_files()
    listing = build_listing()
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(PLUGIN_DIR + "/logs/", "")  # the plugin writes its log file there
        archive.writestr(PLUGIN_DIR + "/anbmng_listing.json", json.dumps(listing, ensure_ascii=False, indent=2))
        for name in files:
            archive.write(os.path.join(ROOT, name), name)
    return files


def check(path):
    """Import the plugin from the extracted zip in a fresh interpreter."""
    with tempfile.TemporaryDirectory() as folder:
        with zipfile.ZipFile(path) as archive:
            assert archive.testzip() is None, "corrupted zip"
            archive.extractall(folder)
        code = (
            "import os, sys\n"
            "os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')\n"
            "sys.path.insert(0, sys.argv[1])\n"
            "from qgis.core import QgsApplication\n"
            "app = QgsApplication([], False); app.initQgis()\n"
            "import Map2Globe\n"
            "from Map2Globe.plugin import Map2Globe as Plugin\n"
            "from Map2Globe.ui.map2globe_dockwidget import Map2GlobeDockWidget\n"
            "print('plugin modules import OK:', Map2Globe.__file__)\n"
        )
        result = subprocess.run([sys.executable, "-c", code, folder], capture_output=True, text=True, cwd=folder)
        if result.returncode != 0:
            raise SystemExit("The plugin does NOT load from the zip:\n" + result.stderr[-2000:])
        print(result.stdout.strip())


# What anbmng.com reads in metadata.txt when the zip is uploaded (www_anbmng_com/inc/apk-manifest.php) and uses to
# fill the project page: title (name), tagline (description, 50 characters at most), description (about), release
# notes (the changelog section of the version), icon, and the characteristics (version, minimum QGIS version...).
REQUIRED_FIELDS = ("name", "version", "description", "about", "author", "email", "qgisminimumversion", "tags",
                   "homepage", "tracker", "repository", "changelog", "icon")
TAGLINE_MAX = 50
CHANGELOG_LINE_MAX = 110  # the release notes stay brief


def read_metadata(text):
    """The [general] values of a metadata.txt, read like the plugin repository does (an indented line continues the
    value above it)."""
    values, last, in_general = {}, None, False
    for raw in text.lstrip("﻿").splitlines():
        line = raw.strip()
        if not line or line[0] in "#;":
            continue
        if in_general and last is not None and raw[0] in " \t":
            values[last] += "\n" + line
            continue
        if line.startswith("["):
            in_general, last = line.lower() == "[general]", None
            continue
        if in_general and "=" in line:
            key, value = line.split("=", 1)
            last = key.strip().lower()
            values[last] = value.strip()
    return values


def changelog_section(changelog, current):
    """The part of the changelog for `current`: from its line to the line of the next version."""
    lines = changelog.split("\n")
    start = next((i for i, line in enumerate(lines) if re.match(r"^v?" + re.escape(current) + r"(?![\w.])", line.strip())),
                 None)
    if start is None:
        return None
    section = [lines[start]]
    for line in lines[start + 1:]:
        if re.match(r"^v?\d+(\.\d+)+(?![\w.])", line.strip()):
            break
        section.append(line)
    return "\n".join(section).strip()


def archive_text(path, name):
    with zipfile.ZipFile(path) as archive:
        return archive.read(name).decode("utf-8")


def check_metadata(path):
    """Check, in the zip itself, the metadata anbmng.com fills the project page from, and show what it will read.

    Stops the build (after the zip is written) if something the site needs is missing or too long.
    """
    with zipfile.ZipFile(path) as archive:
        values = read_metadata(archive.read(PLUGIN_DIR + "/metadata.txt").decode("utf-8"))
        names = set(archive.namelist())
    problems = ["missing or empty: " + key for key in REQUIRED_FIELDS if not values.get(key)]
    current = values.get("version", "")
    if len(values.get("description", "")) > TAGLINE_MAX:
        problems.append("description is {} characters: the site uses it as the tagline only up to {}".format(
            len(values["description"]), TAGLINE_MAX))
    if values.get("icon") and PLUGIN_DIR + "/" + values["icon"] not in names:
        problems.append("icon not in the zip: " + values["icon"])
    if re.search(r"</?[a-zA-Z][^>]*>", values.get("about", "")):
        problems.append("about contains HTML tags: plugins.qgis.org shows them as text, write plain text")
    notes = changelog_section(values.get("changelog", ""), current) if current else None
    if notes is None:
        problems.append("the changelog has no entry for version " + current)
    for line in values.get("changelog", "").split("\n"):
        if len(line.strip()) > CHANGELOG_LINE_MAX:
            problems.append("changelog line over {} characters (keep it brief): {}...".format(
                CHANGELOG_LINE_MAX, line.strip()[:50]))
    if problems:
        raise SystemExit("metadata.txt is not ready for anbmng.com:\n  - " + "\n  - ".join(problems))
    listing = json.loads(archive_text(path, PLUGIN_DIR + "/anbmng_listing.json"))
    assert listing["schema"] == 1 and listing["version"] == current, "anbmng_listing.json does not match metadata.txt"
    print("listing for anbmng.com: tagline fr/en, {} FAQ entries fr / {} en, {} data-safety lines, release note {} / {}"
          .format(len(listing["faq"]["fr"]), len(listing["faq"]["en"]), len(listing["dataSafety"]["fr"]),
                  listing["releaseNotes"]["fr"], listing["releaseNotes"]["en"]))
    print("metadata for anbmng.com: {} {} | tagline: {} | QGIS {}-{} | release notes: {}".format(
        values["name"], current, values["description"], values["qgisminimumversion"],
        values.get("qgismaximumversion", "?"), notes.replace("\n", " / ")))


if __name__ == "__main__":
    target_dir = os.path.join(ROOT, "releases")
    os.makedirs(target_dir, exist_ok=True)
    zip_path = os.path.join(target_dir, "Map2Globe-{}.zip".format(version()))
    built = build(zip_path)
    print("built {} ({} files)".format(os.path.relpath(zip_path, ROOT), len(built)))
    check_metadata(zip_path)
    if "--no-check" not in sys.argv:
        check(zip_path)
