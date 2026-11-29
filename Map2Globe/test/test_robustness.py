# -*- coding: utf-8 -*-
"""Tests of the robustness fixes: coordinates, signals, plugin unload, project data files."""
import os
import time

import pytest
from qgis.PyQt.QtCore import QObject
from qgis.core import QgsProject, QgsSettings, QgsVectorLayer

from ..core import halo as halo_module
from ..core.globe import Globe
from ..core.halo import Halo
from ..core.utils import utils
from ..core.utils.utils import data_dir, parse_lon_lat, persist_layer, remove_stale_files
from ..definitions.projections import Projections


# ---- coordinates typed by the user ----

def test_parse_lon_lat_accepts_two_numbers():
    assert parse_lon_lat("0.5, 42.5") == {'lon': 0.5, 'lat': 42.5}
    assert parse_lon_lat("-180;90") == {'lon': -180.0, 'lat': 90.0}
    assert parse_lon_lat("  12 ,-3  ") == {'lon': 12.0, 'lat': -3.0}


@pytest.mark.parametrize("text", ["", "12", "1, 2, 3", "a, b", "nan, 5", "inf, 5", "5, nan", "181, 0", "0, 91", "0, -90.5"])
def test_parse_lon_lat_refuses_wrong_input(text):
    with pytest.raises(ValueError):
        parse_lon_lat(text)


# ---- Globe group ----

def test_reading_the_group_never_adds_one(globe):
    root = QgsProject.instance().layerTreeRoot()
    root.addGroup("Globe")
    root.addGroup("Globe")
    for _ in range(3):
        globe.group
    assert sum(1 for child in root.children() if child.name() == "Globe") == 2
    assert globe.group is not None


def test_the_group_is_created_when_there_is_none(globe):
    assert Globe.find_group() is None
    assert globe.group.name() == "Globe"
    assert len(QgsProject.instance().layerTreeRoot().children()) == 1


# ---- QGIS main window signals ----

def test_main_window_gets_its_signals_back_when_the_halo_fails(qgis_iface, monkeypatch):
    window = QObject()
    qgis_iface.mainWindow = lambda: window

    def boom(_proj):
        raise RuntimeError("no projection")

    monkeypatch.setattr(halo_module, "crs_from_proj", boom)
    halo = Halo(qgis_iface, {'lat': 0.0, 'lon': 0.0}, Projections.AZIMUTHAL_ORTHOGRAPHIC)
    with pytest.raises(RuntimeError):
        halo.create_halo_layer(False, None)
    assert not window.signalsBlocked()


# ---- data files next to a saved project ----

def test_data_folder_is_next_to_a_saved_project(qgis_new_project, tmp_path):
    assert os.path.basename(data_dir(project_aware=True)) == "Map2Globe_data"
    assert not str(data_dir(project_aware=True)).startswith(str(tmp_path))  # unsaved: the profile
    QgsProject.instance().setFileName(str(tmp_path / "carte.qgz"))
    folder = data_dir(project_aware=True)
    assert os.path.normpath(folder) == os.path.normpath(str(tmp_path / "Map2Globe_data"))
    assert os.path.isdir(folder)
    assert not data_dir().startswith(str(tmp_path))  # the default stays the profile


def test_persisted_layer_goes_in_the_project_folder(qgis_new_project, tmp_path):
    QgsProject.instance().setFileName(str(tmp_path / "carte.qgz"))
    layer = QgsVectorLayer("Polygon?crs=EPSG:4326", "x", "memory")
    saved = persist_layer(layer, "oceans", "Oceans")
    assert os.path.normpath(saved.source().split("|")[0]).startswith(os.path.normpath(str(tmp_path)))


def test_stale_data_files_are_removed_but_not_the_used_or_recent_ones(qgis_new_project, tmp_path):
    old = time.time() - 40 * 86400
    names = ["oceans_aaaaaaaa.gpkg", "oceans_bbbbbbbb.gpkg", "oceans_cccccccc.gpkg", "oceans_flat.gpkg",
             "halo_dddddddd.gpkg"]
    for name in names:
        (tmp_path / name).write_bytes(b"x")
    for name in ("oceans_aaaaaaaa.gpkg", "oceans_bbbbbbbb.gpkg", "oceans_flat.gpkg", "halo_dddddddd.gpkg"):
        os.utime(tmp_path / name, (old, old))
    # one old file is still used by a layer of the project: it stays
    used = QgsVectorLayer(str(tmp_path / "oceans_bbbbbbbb.gpkg"), "used", "ogr")  # (invalid, but keeps its source)
    QgsProject.instance().addMapLayer(used, False)
    remove_stale_files(str(tmp_path), "oceans", str(tmp_path / "oceans.gpkg"))
    left = set(os.listdir(tmp_path))
    assert "oceans_aaaaaaaa.gpkg" not in left      # old, unused: removed
    assert "oceans_bbbbbbbb.gpkg" in left          # old but used by the project
    assert "oceans_cccccccc.gpkg" in left          # recent
    assert "oceans_flat.gpkg" in left              # not a leftover (no random suffix)
    assert "halo_dddddddd.gpkg" in left            # another stem


# ---- plugin panel: wrong centre, unload ----

@pytest.fixture
def dock(qgis_iface, qgis_canvas, qgis_new_project):
    from ..ui.map2globe_dockwidget import Map2GlobeDockWidget
    from .conftest import ensure_user_crs_database
    ensure_user_crs_database()
    qgis_iface.mapCanvas = lambda: qgis_canvas
    widget = Map2GlobeDockWidget(qgis_iface)
    yield widget
    widget.cleanup()
    widget.deleteLater()


@pytest.mark.parametrize("text", ["12", "nan, 4", "500, 4", "abc"])
def test_wrong_coordinates_build_nothing(dock, text):
    dock.radioButtonCoordinates.setChecked(True)
    dock.lineEditLonLat.setText(text)
    dock.pushButtonRun.click()
    assert Globe.find_group() is None
    assert not Globe.has_plugin_layers()


def test_cleanup_disconnects_the_panel_from_the_project(dock):
    project = QgsProject.instance()
    before = project.receivers(project.crsChanged)
    assert before >= 2
    dock.cleanup()
    assert project.receivers(project.crsChanged) <= before - 2
    dock.cleanup()  # harmless the second time
