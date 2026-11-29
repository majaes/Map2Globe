# -*- coding: utf-8 -*-
"""Make Map2Globe/resources/data/country_centers_50m.json: the centre of every country of the bundled Natural Earth file.

The panel reads this file when it opens (a few milliseconds) instead of computing the centres from the geometries
(more than a second). Run it again whenever ne_50m_admin_0_countries.geojson changes, with the QGIS Python:

    & "C:\\Program Files\\QGIS 4.0.1\\bin\\python-qgis.bat" dev\\build_country_centers.py

A test checks that the file matches the geojson, and the plugin recomputes the centres if it does not.
"""
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("QGIS_CUSTOM_CONFIG_PATH", tempfile.mkdtemp(prefix="map2globe_centers_"))

from qgis.core import QgsApplication  # noqa: E402

app = QgsApplication([], False)
app.initQgis()

from Map2Globe.core.utils.utils import COUNTRY_CENTERS_FILE, load_name_centers, source_fingerprint  # noqa: E402

data_dir = os.path.join(ROOT, "Map2Globe", "resources", "data")
source = os.path.join(data_dir, "ne_50m_admin_0_countries.geojson")
centers = load_name_centers(source, "NAME")
target = os.path.join(data_dir, COUNTRY_CENTERS_FILE)
with open(target, "w", encoding="utf-8") as f:
    json.dump({"source": os.path.basename(source), "source_sha256": source_fingerprint(source),
               "centers": dict(sorted(centers.items()))}, f, ensure_ascii=False, indent=0, sort_keys=False)
print("wrote {} ({} countries)".format(os.path.relpath(target, ROOT), len(centers)))
app.exitQgis()
