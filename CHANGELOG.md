# Changelog

## 2.1.0 - 2026-11-29

* New **Support Map2Globe** button at the bottom of the panel. It is inactive for now: it will open the donation page once
  one is set up. It sends nothing and contacts no server.

## 2.0.0 - 2026-11-29

* **Works on QGIS 3.44 LTR (Qt 5) and QGIS 4.x (Qt 6)**; tested on QGIS 3.44.15 and QGIS 4.0.1.
* **English by default**, whatever the language of QGIS; French is chosen with the FR / EN toggle.
* **New logo** (plugin list, catalogue and toolbar) and the authorship credits (ANABA MANGA) first in the Credits panel.
* **Redesigned panel**: data sources, centring and visualisation in tidy rows; the main button first; options greyed
  out when they do not apply; the *Switch the map to a globe* button is disabled while a globe is shown.
* **Apply changes works on the flat map too** (colours, graticules, halo and oceans); it is enabled as soon as the
  project has layers built by the plugin.
* **Flat map**: the Halo and Oceans discs (deformed outside the globe's projection) are replaced by a halo and oceans
  covering the whole world.
* **Graticules**: the interval is chosen with a **slider** (2, 5, 10, 20, 30 degrees, 10 by default), placed in the
  *Visualisation* section. There is **one layer per interval**: *Apply changes* creates the layer of an interval only
  if the project does not have it yet, and the layers of the other intervals **stay active**. They sit in a
  **Graticules sub-folder** of the Globe group, always kept below the Countries layer.
* The countries option was removed: the countries are always part of the globe, at 50m.
* **Optional update check** (unticked by default, Credits panel): adds the anbmng.com plugin repository to QGIS.
* Fixes: the halo and the oceans were drawn partly after a change of centre; a Python warning raised at load opened the
  QGIS message log; the globe could stay off-centre when the canvas was resized.

## 1.0.0 - 2026-11-24

First release of **Map2Globe**, an original plugin by ANABA MANGA, made first of all for **location and situation maps**. It was inspired by the GlobeBuilder plugin by Gispo Ltd. (GPL), rebuilt
and extended for QGIS 4.

* **Switch the map to a globe** (azimuthal orthographic projection) and **switch it back to flat** with one click. The
  plugin's layers are kept, the globe-shaped *Halo* and *Oceans* layers are hidden on the flat map. The projection and
  view the map had before the globe are restored.
* **Layers**: countries (Natural Earth 50m / 110m, bundled so it works offline), graticules, oceans, halo and optional
  Sentinel-2 cloudless imagery. They are saved as files (not temporary layers), their legend colours match the map and
  the Pays/Countries layer is renamed to the language in use.
* **Centre the globe** on the current view, a country (searchable list), a layer, coordinates or an address
  (OpenStreetMap Nominatim geocoding, limited to one request per second).
* **Apply changes** updates the existing globe; it is only enabled while the map shows a globe.
* The globe's projection is named *Map2Globe - <projection>* instead of "unknown CRS" (one entry, updated in place).
* **French / English** interface with a FR / EN toggle, remembered between sessions; the generated layers follow the
  language.
* Credits panel with the data licences (Natural Earth, OpenStreetMap Nominatim, Sentinel-2 cloudless CC BY-NC-SA 4.0).
* Tested on QGIS 4.0.1 (Qt 6).
