# -*- coding: utf-8 -*-
"""Tests of the panel: the buttons, the graticules slider, Apply on the flat map, the optional updates."""
import json
import os

import pytest
from qgis.PyQt.QtGui import QColor
from qgis.core import QgsCoordinateReferenceSystem, QgsProject

from ..core.globe import Globe
from ..core.utils import utils
from ..core.utils.geocoder import Geocoder, REQUEST_TIMEOUT_MS
from ..core.utils.utils import crs_from_proj, load_country_centers, load_name_centers
from ..definitions.settings import LOCAL_DATA_DIR
from ..ui import map2globe_dockwidget as dock_module

GEOJSON = os.path.join(LOCAL_DATA_DIR, "ne_50m_admin_0_countries.geojson")


def layer_names():
    group = Globe.find_group()
    return [] if group is None else [node.layer().name() for node in group.findLayers()]


# ---- graticules slider ----

def test_graticules_slider_gives_the_five_intervals(dock):
    steps = []
    for position in range(5):
        dock.sliderGraticules.setValue(position)
        steps.append(dock.graticules_step())
        assert dock.labelGraticulesValue.text() == steps[-1] + "°"
    assert steps == ["2", "5", "10", "20", "30"]


def test_slider_default_is_10_degrees_and_follows_the_checkbox(dock):
    assert dock.graticules_step() == "10"
    dock.checkBoxGraticules.setChecked(False)
    assert not dock.sliderGraticules.isEnabled()
    dock.checkBoxGraticules.setChecked(True)
    assert dock.sliderGraticules.isEnabled()


# ---- buttons ----

def test_support_button_is_visible_but_inactive(dock):
    assert not dock.pushButtonSupport.isEnabled()
    assert dock.pushButtonSupport.text() == "Support Map2Globe"
    assert dock.pushButtonSupport.toolTip()


def test_buttons_follow_the_state_of_the_map(dock):
    # nothing built yet
    assert dock.pushButtonRun.isEnabled()
    assert not dock.pushButtonApplyVisualizations.isEnabled() and not dock.pushButtonFlatMap.isEnabled()
    dock.pushButtonRun.click()  # a globe
    assert Globe.exists_in_map()
    assert not dock.pushButtonRun.isEnabled()
    assert dock.pushButtonApplyVisualizations.isEnabled() and dock.pushButtonFlatMap.isEnabled()
    dock.pushButtonFlatMap.click()  # the flat map: Apply stays available, flat is not
    assert not Globe.exists_in_map()
    assert dock.pushButtonRun.isEnabled()
    assert dock.pushButtonApplyVisualizations.isEnabled() and not dock.pushButtonFlatMap.isEnabled()


# ---- Apply on the flat map ----

def test_apply_works_on_the_flat_map(dock):
    QgsProject.instance().setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
    dock.globe.add_flat_halo(False, QColor("#ffffff"), QColor("#a6cee3"), halo_with_fill=True)
    assert dock.pushButtonApplyVisualizations.isEnabled()
    dock.radioButtonHFill.setChecked(True)  # outline with oceans: one Oceans layer
    dock.pushButtonApplyVisualizations.click()
    assert sorted(layer_names()) == ["Countries", "Oceans"]
    dock.radioButtonHNone.setChecked(True)  # none: no halo, no oceans
    dock.pushButtonApplyVisualizations.click()
    assert layer_names() == ["Countries"]
    assert QgsProject.instance().crs().authid() == "EPSG:4326"  # Apply never turns the flat map into a globe


def test_apply_without_any_layer_changes_nothing(dock):
    dock.pushButtonApplyVisualizations.setEnabled(True)
    dock.pushButtonApplyVisualizations.click()
    assert layer_names() == []


# ---- optional updates ----

def test_updates_checkbox_registers_and_removes_the_repository(dock, monkeypatch):
    calls = []
    monkeypatch.setattr(dock_module.updates, "register_repository", lambda: calls.append("add") or True)
    monkeypatch.setattr(dock_module.updates, "unregister_repository", lambda: calls.append("remove") or True)
    assert not dock.checkBoxUpdates.isChecked()  # off by default
    dock.checkBoxUpdates.setChecked(True)
    dock.checkBoxUpdates.setChecked(False)
    assert calls == ["add", "remove"]


# ---- country centres file ----

def test_country_centres_file_matches_the_geojson():
    with open(os.path.join(LOCAL_DATA_DIR, utils.COUNTRY_CENTERS_FILE), encoding="utf-8") as f:
        stored = json.load(f)
    assert stored["source_sha256"] == utils.source_fingerprint(GEOJSON)
    computed = load_name_centers(GEOJSON, "NAME")
    assert set(stored["centers"]) == set(computed)
    for name, centre in computed.items():
        assert stored["centers"][name] == pytest.approx(centre)


def test_country_centres_are_computed_when_the_file_is_stale(tmp_path):
    stale = tmp_path / "centres.json"
    stale.write_text(json.dumps({"source_sha256": "0", "centers": {"Nowhere": {"lon": 0, "lat": 0}}}))
    centres = load_country_centers(GEOJSON, str(stale))
    assert "Nowhere" not in centres and "France" in centres
    assert "France" in load_country_centers(GEOJSON, str(tmp_path / "missing.json"))


# ---- geocoder ----

def test_geocoder_skips_unusable_results_and_keeps_the_others():
    features = [
        {"properties": {"display_name": "Paris, Ile-de-France, France"}, "geometry": {"coordinates": [2.35, 48.85]}},
        {"properties": {}, "geometry": {"coordinates": [1, 2]}},
        {"properties": {"display_name": "Lyon, France"}, "geometry": {}},
        {"properties": {"display_name": "Nice, France"}, "geometry": {"coordinates": ["x", "y"]}},
        {"properties": {"display_name": "Brest, Bretagne, France"}, "geometry": {"coordinates": ["-4.48", "48.39"]}},
    ]
    result = Geocoder.parse_features(features)
    assert len(result) == 2 and [-4.48, 48.39] in result.values() and [2.35, 48.85] in result.values()


def test_geocoder_has_a_timeout():
    geocoder = Geocoder(lambda results: None)
    assert geocoder.network_access_manager.transferTimeout() == REQUEST_TIMEOUT_MS


def test_the_typed_address_is_not_logged(monkeypatch):
    messages = []
    monkeypatch.setattr("Map2Globe.core.utils.geocoder.LOGGER.debug", lambda *a, **k: messages.append(a))
    geocoder = Geocoder(lambda results: None)
    geocoder.network_access_manager.get = lambda request: None
    geocoder._do_request("12 secret street", 3)
    assert messages and not any("secret" in str(m) for m in messages)


# ---- globe CRS detection ----

def test_only_the_plugins_own_projections_count_as_a_globe():
    own = QgsCoordinateReferenceSystem()
    own.createFromProj("+proj=laea +lat_0=10 +lon_0=20 +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs +type=crs")
    assert own.authid() == "" and not Globe.is_globe_crs(own)
    ortho = crs_from_proj("+proj=ortho +lat_0=10 +lon_0=20 +x_0=0 +y_0=0 +a=6370997 +b=6370997 +units=m +no_defs +type=crs")
    assert ortho.authid() == "" and Globe.is_globe_crs(ortho)  # an unnamed globe CRS made by an older version
    assert not Globe.is_globe_crs(QgsCoordinateReferenceSystem("EPSG:4326"))
    assert not Globe.is_globe_crs(QgsCoordinateReferenceSystem())


# ---- the current view can't be located (empty map in a UTM zone, zoomed far out) ----

def test_map_centre_is_none_outside_the_projection_area(qgis_iface, qgis_canvas, qgis_new_project):
    from qgis.core import QgsRectangle
    from ..core.utils.utils import get_map_center_coordinates
    QgsProject.instance().setCrs(QgsCoordinateReferenceSystem("EPSG:32632"))
    qgis_iface.mapCanvas = lambda: qgis_canvas
    qgis_canvas.setExtent(QgsRectangle(64770910 - 3e7, -16513433 - 2e7, 64770910 + 3e7, -16513433 + 2e7))
    assert get_map_center_coordinates(qgis_iface, QgsProject.instance()) is None
    qgis_canvas.setExtent(QgsRectangle(500000, 500000, 700000, 700000))  # a view in Cameroon
    assert get_map_center_coordinates(qgis_iface, QgsProject.instance()) == {'lon': 10.0, 'lat': 5.0}


def test_the_globe_is_still_built_when_the_current_view_can_not_be_located(dock, qgis_canvas):
    from qgis.core import QgsRectangle
    QgsProject.instance().setCrs(QgsCoordinateReferenceSystem("EPSG:32632"))
    qgis_canvas.setExtent(QgsRectangle(64770910 - 3e7, -16513433 - 2e7, 64770910 + 3e7, -16513433 + 2e7))
    assert dock.radioButtonCenter.isChecked()
    dock.pushButtonRun.click()
    assert Globe.exists_in_map()
    assert dock.globe.origin == {'lat': 42.5, 'lon': 0.5}  # the default point


def test_a_layer_outside_its_projection_area_builds_nothing(dock):
    from qgis.core import QgsFeature, QgsGeometry, QgsPointXY, QgsVectorLayer
    layer = QgsVectorLayer("Point?crs=EPSG:32632", "far", "memory")
    feature = QgsFeature()
    feature.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(64770910, -16513433)))
    layer.dataProvider().addFeatures([feature])
    layer.updateExtents()
    QgsProject.instance().addMapLayer(layer)
    dock.mMapLayerComboBox.setLayer(layer)
    dock.radioButtonLayer.setChecked(True)
    dock.pushButtonRun.click()  # a message, no exception, no globe
    assert not Globe.has_plugin_layers()


def test_the_panel_texts_follow_the_language_without_a_global_translator(dock):
    """The texts of the .ui file are translated although no translator stays installed."""
    from ..definitions.translations import FR
    english = dock.checkBoxGraticules.text()
    assert english in FR, english
    dock.on_language_selected("fr")
    assert dock.checkBoxGraticules.text() == FR[english]
    dock.on_language_selected("en")
    assert dock.checkBoxGraticules.text() == english
