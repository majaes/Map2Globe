Map2Globe
=========

**Location and situation maps made easy: switch your QGIS map to a globe and back to a flat map with one click.**

![QGIS Plugin](https://img.shields.io/badge/QGIS-Plugin-589632?logo=qgis&logoColor=white) ![version](https://img.shields.io/badge/version-2.1.5-0f6fb5) ![QGIS 3.44+](https://img.shields.io/badge/QGIS-3.44%20LTR%20%7C%204.x-589632) ![Qt 5 and 6](https://img.shields.io/badge/Qt-5%20%7C%206-41cd52?logo=qt&logoColor=white) ![license](https://img.shields.io/badge/license-GPLv2%2B-e07b39) ![languages](https://img.shields.io/badge/interface-FR%20%2F%20EN-555)

*A plugin created, designed and maintained by [ANABA MANGA](https://anbmng.com).*

Map2Globe is designed first of all to make **location maps and situation maps** (locator maps): it shows where a
country, a region or a place is on the globe. It builds a globe (azimuthal orthographic projection, "the world from space") from the countries of Natural
Earth and turns the map of your QGIS project into that globe. You can switch back to the flat map at any time, the
layers built by the plugin are kept.

*Map2Globe est conçu avant tout pour réaliser des **cartes de situation et de localisation** : il montre où se trouve
un pays, une région ou un lieu sur le globe. Il transforme la carte de votre projet QGIS en globe, et inversement, en
un clic. L'interface est en français et en anglais (bouton FR / EN).*

## Features

* **Switch the map to a globe / to flat**, keeping the plugin's layers and restoring the previous projection and view (a projection made for a small area, such as a UTM zone, cannot show the world: the flat map is then shown in WGS 84).
* Layers: **countries** (Natural Earth, bundled: works offline), **graticules**, **oceans**, **halo** and optional
  **Sentinel-2 cloudless** imagery.
* **Centre the globe** on the current view, a country (searchable list), a layer, coordinates or an address.
* Colours and styles can be changed, then applied with **Apply changes**, on the globe **and on the flat map**.
* **One graticule layer per interval** (2, 5, 10, 20 or 30 degrees): changing the interval and clicking *Apply changes* creates the layer only if the project does not have it yet, and the layers of the other intervals stay active. The graticule layers sit in a *Graticules* sub-folder of the *Globe* group, always below the countries layer.
* The globe's projection is named *Map2Globe - Azimuthal Orthographic* instead of "unknown CRS".
* **French and English** interface (FR / EN toggle at the top of the panel; English by default). The generated layers follow the language.

## Screenshots

The panel on a flat map, before the switch:

![The Map2Globe panel on a flat map](docs/images/panel-flat-map.png)

The globe, and the menu that opens the panel (*Plugins > Map2Globe > Build Globe view*):

![The globe built by Map2Globe and the Plugins menu](docs/images/globe-and-menu.png)

Map2Globe in the QGIS plugin manager:

![Map2Globe in the QGIS plugin manager](docs/images/plugin-manager.png)

## Requirements

QGIS **3.44 (LTR)** or any **QGIS 4.x** (Qt 5 and Qt 6). It was developed and tested on QGIS 4.0.1 and on QGIS 3.44.15. The address search and the Sentinel-2 layer need an Internet
connection; everything else works offline.

### Development and test environment

Map2Globe is a pure PyQGIS plugin (no external Python dependency). It was developed and tested on two QGIS versions:

| Component | QGIS 3.44 LTR | QGIS 4.0 |
|---|---|---|
| QGIS | 3.44.15 | 4.0.1 |
| Qt | 5.15 | 6.8 |
| Python | 3.12 | 3.12 |
| GDAL / PROJ / GEOS | 3.13 / 9.8 / 3.15 | 3.12 / 9.7 / 3.14 |
| OS | Windows 11 | Windows 11 |

The automated tests and the interface were checked on both. Other systems (macOS, Linux) and other QGIS versions
have not been tested.

How it works: the globe is a custom PROJ azimuthal orthographic projection centred on the origin you choose,
registered as a named user CRS (*Map2Globe - ...*). The halo and the oceans are generated layers saved as files;
the graticules are built with the QGIS Processing algorithms. An automated test suite (pytest and pytest-qgis)
covers the globe, the language switch, the geocoder and the plugin metadata.

## Installation

* **From QGIS**: Plugins > Manage and Install Plugins, search for *Map2Globe* (once published in the official plugin
  repository).
* **From a ZIP**: download `Map2Globe-2.1.5.zip` from the [releases](releases) folder, then Plugins > Manage and Install
  Plugins > Install from ZIP.

## Usage

1. Open the panel with the globe button of the Map2Globe toolbar or the *Plugins > Map2Globe* menu.
2. Choose the data sources, the projection and what to centre the globe on.
3. Click **Switch the map to a globe**.
4. Change the colours, the graticule interval or the centre, then click **Apply changes** to update the globe (or the flat map, when the layers are shown flat).
5. Click **Switch the map to flat** to go back to a flat map (the plugin's layers are kept).

To use the globe in a print layout, add the map with the layout's own *Add Map* tool: it shows the map drawn in the
workspace.

## Sharing a project

The layers built by the plugin are saved as files. In a project that has already been saved, they are kept in a
`Map2Globe_data` folder next to the project file: **save the project first, then build the globe**, and copy that folder
together with the project when you move or share it. An unsaved project keeps its files in the QGIS profile.

## Optional updates

In the *Credits* panel, the box **Check for updates published on anbmng.com (optional)** is unticked by default.
Ticking it adds the anbmng.com plugin repository to QGIS (*Plugins > Manage and Install Plugins > Settings*), so that
QGIS itself reports new versions of Map2Globe. The plugin sends no request of its own; a repository you already have
is never overwritten, and unticking the box removes the repository only if the plugin added it.

## Data and licences

* [Natural Earth](https://www.naturalearthdata.com): public domain.
* Address search: [OpenStreetMap Nominatim](https://wiki.openstreetmap.org/wiki/Nominatim) API. The plugin never sends
  more than one request per second, as the usage policy requires.
* Sentinel-2 cloudless by [EOX IT Services GmbH](https://s2maps.eu) (contains modified Copernicus Sentinel data 2017
  and 2018), licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): **non-commercial use
  only**; for commercial use see [cloudless.eox.at](https://cloudless.eox.at).

## Credits and licence

**Map2Globe is an original work by [ANABA MANGA](https://anbmng.com)**: concept, design, interface, features and development. Copyright (C) 2026 ANABA MANGA.

It was inspired by the GlobeBuilder plugin by Gispo Ltd., released under the GPL; the copyright notices of that project are kept in the source files, as the licence requires.

Map2Globe is free software released under the GNU General Public License, version 2 or (at your option) any later
version, see [LICENSE](LICENSE).

## Development

See [docs/development.md](docs/development.md).
