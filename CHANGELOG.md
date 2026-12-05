# Changelog

## 2.1.9 - 2026-12-05

* **Description on plugins.qgis.org**: the long description (`about`) was written with HTML tags, which the plugin
  repository shows as text (`<b>`, `<br>`...). It is now plain text, one line per item, which reads well on
  plugins.qgis.org, in the QGIS plugin manager and on anbmng.com.
* The obsolete `supportsQt6` flag of `metadata.txt` is removed (the repository now reads `qgisMaximumVersion=4.99`).

## 2.1.8 - 2026-11-30

* **Error when opening a project** (*UnicodeDecodeError: 'utf-8' codec can't decode byte 0xe9 ... unexpected end of
  data*, with no stack trace): with the interface in French, the plugin installed a Python translator for the whole of
  QGIS. QGIS sent it every text it translates, and a text with an 8-bit accent (the path of a layer, for instance) is
  not valid UTF-8, so the conversion failed each time a project was opened. The plugin's texts now come from a plain
  dictionary, and the translator for the panel's `.ui` file is installed only while the panel is built or retranslated.
  Nothing changes in what is displayed.

## 2.1.7 - 2026-11-30

* **Uninstalling the plugin failed on Windows** ("Failed to remove the directory ... plugins/Map2Globe"): the plugin's
  log file stayed open after the plugin was unloaded, so QGIS could not delete the folder (it removed everything
  else). The log handlers are now closed when the plugin is unloaded. If you already got this error, close QGIS,
  delete the remaining `Map2Globe` folder of your profile's `python/plugins` folder, then install the new version.

## 2.1.6 - 2026-11-30

* **Menu**: Map2Globe is now directly in the *Plugins* menu (*Plugins > Map2Globe*). It used to open a "Map2Globe"
  sub-menu that held a single entry, which looked like a menu with options. The toolbar button keeps its
  "Build Globe view" tooltip.

## 2.1.5 - 2026-11-29

* Code only, nothing changes for users: the Qt 6 compatibility check of plugins.qgis.org reported 17 enumerations
  written in the short Qt 5 form (`Qgis.Info`, `QNetworkReply.NoError`...). They are now fully qualified
  (`Qgis.MessageLevel.Info`, `QNetworkReply.NetworkError.NoError`...), which works on QGIS 3.44 and 4.

## 2.1.4 - 2026-11-29

* Packaging only, nothing changes for users: the fingerprint stored in the country centres file is prefixed
  (`sha256:`) because the secret scanner of plugins.qgis.org took the bare hexadecimal string for a secret and blocked
  version 2.1.3.

## 2.1.3 - 2026-11-29

* **"Switch the map to a globe" did nothing** in an empty map in a projection that does not cover the view (for
  instance a UTM zone, zoomed far out): converting the centre of the view failed with *Point outside of projection
  domain* and the button silently did nothing (the QGIS message log only showed "Error transforming the extent"). The
  globe is now built around a default point and a message says how to choose another centre. A layer whose centre
  cannot be converted gives a clear message instead of an error.

## 2.1.2 - 2026-11-29

* **Switching to the flat map in a small-area projection**: when the project was in a UTM zone (or a national grid,
  etc.) before the globe, restoring it drew the world's countries as huge triangles. The flat map is now shown in
  WGS 84 when the previous projection cannot show the whole world (a message tells which one was replaced); a
  projection that suits the world (WGS 84, Web Mercator, Robinson, Equal Earth...) is still restored, with its view.

## 2.1.1 - 2026-11-29

Fixes after a full audit of the code.

* **Clean unload**: disabling or reloading the plugin now removes the panel, the toolbar and the panel's connections to the
  project (an old panel could keep answering to the project's signals).
* **Wrong centre refused**: coordinates must be two finite numbers (longitude -180..180, latitude -90..90); a single
  number or `nan` used to raise an error. When the centre can't be read, nothing is built or changed (the globe used to
  be built around the previous centre without saying so).
* The QGIS main window can no longer be left with blocked signals if the halo creation fails.
* A project with several *Globe* groups no longer gets a new group at each access.
* **Data files next to a saved project**: in a saved project the layers' files are kept in a `Map2Globe_data` folder
  beside it, so the project can be moved or shared with that folder. An unsaved project still uses the QGIS profile.
* Leftover data files of earlier builds (older than 14 days and used by no layer) are removed.
* **Faster panel**: the centres of the countries are read from a precomputed file (a few milliseconds) instead of being
  computed at each opening (more than a second).
* **Geocoder**: a 15 second timeout, unusable results are skipped instead of raising an error, and the typed address is
  no longer written to the QGIS message log.
* A custom CRS of your own (another projection, without a code) is no longer mistaken for the globe's projection.
* The halo and oceans disc is centred exactly on the origin of its projection.
* **Lighter zip**: 36 files instead of 60 (the unused parts of the bundled library, development files and tools are no
  longer shipped).
* Continuous integration now runs the tests on QGIS 3.44 LTR and on the latest QGIS.
* 35 new tests (panel, buttons, Apply on the flat map, slider, geocoder, data files, unload): 99 in all.
* Clean-up: unused imports and constants removed, a parameter name fixed.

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
