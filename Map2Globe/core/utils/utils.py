# -*- coding: utf-8 -*-


#  Copyright (C) 2026 ANABA MANGA.
#  Copyright (C) 2020-2021 GlobeBuilder contributors.
#
#
#  This file is part of Map2Globe.
#
#  Map2Globe is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, either version 2 of the License, or
#  (at your option) any later version.
#
#  Map2Globe is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.
#
#  You should have received a copy of the GNU General Public License
#  along with Map2Globe.  If not, see <https://www.gnu.org/licenses/>.

import hashlib
import json
import math
import os
import re
import shutil
import tempfile
import time
import uuid

from qgis.core import (Qgis, QgsApplication, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsCsException,
                       QgsGeometry, QgsProject, QgsRectangle, QgsVectorFileWriter, QgsVectorLayer, QgsWkbTypes)

from ...definitions.settings import WGS84
from ...qgis_plugin_tools.tools.i18n import tr


def crs_from_proj(proj_string):
    """CRS for a PROJ string, or None if it is invalid.

    Depending on the QGIS/PROJ setup `createFromProj()` can wrongly identify a custom projection as a standard
    CRS (e.g. an object with authid EPSG:4326 but the orthographic definition, which then behaves as WGS 84
    once assigned to a layer). In that case the CRS is rebuilt from its WKT, which keeps the real definition.
    """
    crs = QgsCoordinateReferenceSystem()
    if not crs.createFromProj(proj_string):
        return None
    if crs.authid():
        clean = QgsCoordinateReferenceSystem()
        if clean.createFromWkt(crs.toWkt()) and clean.isValid() and not clean.authid():
            return clean
    return crs


DATA_FOLDER_NAME = "Map2Globe_data"


def data_dir(project_aware=False):
    """Folder where the plugin keeps the data files of its layers.

    By default it is in the QGIS profile, outside the plugin folder. With `project_aware`, a project that was
    already saved gets its own `Map2Globe_data` folder next to it, so that the project can be moved or shared with
    its data (QGIS stores relative paths). An unsaved project, or a folder that can't be written, falls back to
    the profile.
    """
    if project_aware:
        project_folder = QgsProject.instance().absolutePath()
        if project_folder:
            root = os.path.join(project_folder, DATA_FOLDER_NAME)
            try:
                os.makedirs(root, exist_ok=True)
                if os.access(root, os.W_OK):
                    return root
            except OSError:
                pass
    try:
        root = os.path.join(QgsApplication.qgisSettingsDirPath(), DATA_FOLDER_NAME)
    except Exception:
        root = os.path.join(tempfile.gettempdir(), DATA_FOLDER_NAME)
    os.makedirs(root, exist_ok=True)
    return root


def parse_lon_lat(text):
    """{'lon': .., 'lat': ..} from "longitude, latitude" in decimal degrees. Raises ValueError with a readable
    message if the text is not two finite numbers, or is out of range."""
    parts = [part.strip() for part in re.split(r"[;,]", text) if part.strip()]
    if len(parts) != 2:
        raise ValueError(tr(u"Enter two numbers: longitude, latitude"))
    try:
        lon, lat = float(parts[0]), float(parts[1])
    except ValueError:
        raise ValueError(tr(u"Enter two numbers: longitude, latitude"))
    if not (math.isfinite(lon) and math.isfinite(lat)) or not (-180 <= lon <= 180 and -90 <= lat <= 90):
        raise ValueError(tr(u"Longitude must be between -180 and 180, latitude between -90 and 90"))
    return {'lon': lon, 'lat': lat}


def _no_error(error):
    try:
        return error == QgsVectorFileWriter.WriterError.NoError
    except AttributeError:  # Qt6 / QGIS 4 scoped enum
        return error == QgsVectorFileWriter.WriterError.NoError


def persist_layer(layer, file_stem, name=None):
    """Save a temporary (memory) vector layer as a GeoPackage in the plugin data folder, like the countries.

    Returns the layer loaded back from that file, so it is no longer a "temporary scratch layer" and survives
    saving/reopening the QGIS project. If anything goes wrong the original layer is returned unchanged.
    The file is replaced by the next build; if it is still locked (Windows) a new file name is used.
    """
    name = name or layer.name()
    try:
        root = data_dir(project_aware=True)
        path = os.path.join(root, file_stem + ".gpkg")
        try:
            for suffix in ("", "-wal", "-shm"):
                if os.path.exists(path + suffix):
                    os.remove(path + suffix)
        except OSError:
            path = os.path.join(root, "{}_{}.gpkg".format(file_stem, uuid.uuid4().hex[:8]))

        options = QgsVectorFileWriter.SaveVectorOptions()
        options.driverName = "GPKG"
        options.layerName = file_stem
        options.fileEncoding = "UTF-8"
        result = QgsVectorFileWriter.writeAsVectorFormatV3(layer, path, QgsProject.instance().transformContext(),
                                                           options)
        if not _no_error(result[0]):
            return layer
        saved = QgsVectorLayer("{}|layername={}".format(path, file_stem), name, "ogr")
        if not saved.isValid():
            return layer
        # The CRS read back from the file can differ from the one that was written (e.g. matched to another
        # registered user CRS): the geometries were written in the original one, so enforce it.
        saved.setCrs(layer.crs())
        remove_stale_files(root, file_stem, path)
        return saved
    except Exception:  # never let a saving problem prevent the globe from being built
        return layer


def remove_stale_files(root, file_stem, keep_path, max_age_days=14):
    """Delete the leftovers of earlier builds: `<stem>_<8 hex>.gpkg` files that no layer of the project uses and that
    are older than `max_age_days` days (a locked file is replaced by a new one at each build, they pile up)."""
    def normal(path):
        return os.path.normcase(os.path.normpath(path))

    in_use = {normal(layer.source().split("|")[0]) for layer in QgsProject.instance().mapLayers().values()}
    pattern = re.compile(re.escape(file_stem) + r"_[0-9a-f]{8}\.gpkg")
    limit = time.time() - max_age_days * 86400
    try:
        names = os.listdir(root)
    except OSError:
        return
    for name in names:
        path = os.path.join(root, name)
        if not pattern.fullmatch(name) or normal(path) in in_use or normal(path) == normal(keep_path):
            continue
        try:
            if os.path.getmtime(path) < limit:
                for suffix in ("", "-wal", "-shm"):
                    if os.path.exists(path + suffix):
                        os.remove(path + suffix)
        except OSError:
            pass  # still locked: the next build tries again


def local_data_copy(source_path, project_aware=False):
    """Return a copy of a bundled data file stored *outside* the plugin folder.

    Layers read their file for as long as they are in the project. If they read it straight from the
    plugin folder, Windows locks it and QGIS can no longer uninstall/upgrade the plugin ("Failed to
    remove directory"). The copy is refreshed whenever the bundled file changes. If the copy can't be
    made, the original path is returned so the plugin keeps working.
    """
    try:
        root = data_dir(project_aware)
        target = os.path.join(root, os.path.basename(source_path))
        src_stat = os.stat(source_path)
        if (not os.path.exists(target) or os.path.getsize(target) != src_stat.st_size
                or os.path.getmtime(target) < src_stat.st_mtime):
            shutil.copy2(source_path, target)
        return target
    except OSError:
        return source_path


def transform_to_wgs84(geom, crs, qgis_instance):
    transformer = QgsCoordinateTransform(crs, WGS84, qgis_instance)
    return transformer.transform(geom)


def get_map_center_coordinates(iface, qgis_instance, frmt="{:.0f}"):
    """Longitude/latitude of the centre of the map view, or None if it can't be found.

    The centre can lie outside the area of the project's projection (an empty map zoomed far out in a UTM zone, for
    instance): the conversion then fails, which is not an error of the user.
    """
    center_point = iface.mapCanvas().extent().center()
    try:
        center_point = transform_to_wgs84(center_point, qgis_instance.crs(), qgis_instance)
        center = {'lon': float(frmt.format(center_point.x())), 'lat': float(frmt.format(center_point.y()))}
    except (QgsCsException, ValueError, OverflowError):
        return None
    if not (math.isfinite(center['lon']) and math.isfinite(center['lat'])
            and -180 <= center['lon'] <= 180 and -90 <= center['lat'] <= 90):
        return None
    return center


def get_geometries_center(geometries, crs, project, decimals=4):
    """Longitude/latitude (WGS84) of the centre of some geometries given in `crs`, or None.

    The centre of the bounding box is used. Geometries that wrap around the antimeridian
    (e.g. USA, Russia, Fiji: bounding box wider than 180 degrees) would otherwise get a centre
    on the wrong side of the world, so the largest part is used instead.
    """
    geometries = [g for g in geometries if g is not None and not g.isEmpty()]
    if not geometries:
        return None

    transform = QgsCoordinateTransform(crs, WGS84, project) if crs != WGS84 else None
    rect = QgsRectangle()
    rect.setNull()
    parts = []
    for geom in geometries:
        geom = QgsGeometry(geom)  # copy: never alter the layer's own geometry
        if transform is not None:
            geom.transform(transform)
        rect.combineExtentWith(geom.boundingBox())
        parts.extend(geom.asGeometryCollection())

    if rect.width() > 180 and parts:
        polygons = [p for p in parts if QgsWkbTypes.geometryType(p.wkbType()) == Qgis.GeometryType.Polygon]
        biggest = max(polygons, key=lambda p: p.area()) if polygons else max(parts, key=lambda p: p.length())
        rect = biggest.boundingBox()

    center = rect.center()
    return {'lon': round(center.x(), decimals), 'lat': round(max(-90.0, min(90.0, center.y())), decimals)}


COUNTRY_CENTERS_FILE = "country_centers_50m.json"


def source_fingerprint(path):
    """SHA-256 of a text file that does not depend on the line endings (a checkout on Windows and one on Linux do not
    give the same bytes) nor on the trailing whitespace. The value is prefixed ("sha256:"): a bare hexadecimal string
    in the data file is taken for a secret by the secret scanner of the plugin repository."""
    with open(path, "rb") as f:
        content = f.read().replace(b"\r\n", b"\n").rstrip()
    return "sha256:" + hashlib.sha256(content).hexdigest()


def load_country_centers(geojson_path, json_path=None):
    """{name: {'lon':.., 'lat':..}} of the bundled countries.

    They are read from a precomputed file (made by dev/build_country_centers.py), which takes a few milliseconds,
    instead of being computed from the geometries at every start (more than a second). If the file is missing, or was
    made for another version of the countries file, they are computed.
    """
    json_path = json_path or os.path.join(os.path.dirname(geojson_path), COUNTRY_CENTERS_FILE)
    try:
        with open(json_path, encoding="utf-8") as f:
            data = json.load(f)
        if data.get("source_sha256") == source_fingerprint(geojson_path) and data.get("centers"):
            return data["centers"]
    except (OSError, ValueError, AttributeError):
        pass
    return load_name_centers(geojson_path, 'NAME')


def load_name_centers(path, field='NAME'):
    """{name: {'lon':.., 'lat':..}} for every feature of the vector file `path`, from its `field` column.

    The layer is only used temporarily (never added to the project) and released at once, so the
    file isn't kept open.
    """
    layer = QgsVectorLayer(path, "names", "ogr")
    if not layer.isValid() or layer.fields().indexFromName(field) < 0:
        return {}
    centers = {}
    for feature in layer.getFeatures():
        name = feature[field]
        center = get_geometries_center([feature.geometry()], layer.crs(), QgsProject.instance())
        if name and center is not None:
            centers[str(name)] = center
    del layer
    return centers
