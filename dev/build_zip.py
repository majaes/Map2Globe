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


def build(path):
    files = tracked_files()
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(PLUGIN_DIR + "/logs/", "")  # the plugin writes its log file there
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


if __name__ == "__main__":
    target_dir = os.path.join(ROOT, "releases")
    os.makedirs(target_dir, exist_ok=True)
    zip_path = os.path.join(target_dir, "Map2Globe-{}.zip".format(version()))
    built = build(zip_path)
    print("built {} ({} files)".format(os.path.relpath(zip_path, ROOT), len(built)))
    if "--no-check" not in sys.argv:
        check(zip_path)
