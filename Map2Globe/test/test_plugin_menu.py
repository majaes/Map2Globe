# -*- coding: utf-8 -*-
"""The plugin's entry in the QGIS Plugins menu."""
#  Copyright (C) 2026 ANABA MANGA.
#
#  This file is part of Map2Globe, released under the GNU General Public License, version 2 or (at your option) any
#  later version.
from unittest.mock import MagicMock

from qgis.PyQt.QtWidgets import QMainWindow, QMenu, QToolBar

from ..plugin import Map2Globe


def _iface():
    main_window = QMainWindow()
    iface = MagicMock()
    iface.mainWindow.return_value = main_window
    iface.addToolBar.return_value = QToolBar(main_window)
    iface.pluginMenu.return_value = QMenu("Plugins", main_window)
    return iface, main_window


def test_the_entry_is_directly_in_the_plugins_menu_without_a_sub_menu(qgis_app):
    iface, main_window = _iface()
    plugin = Map2Globe(iface)
    plugin.initGui()
    menu = iface.pluginMenu()
    actions = menu.actions()
    assert [a.text() for a in actions] == ["Map2Globe"]
    assert actions[0].menu() is None  # an action, not a sub-menu holding a single entry
    iface.addPluginToMenu.assert_not_called()
    assert actions[0].toolTip()  # the toolbar button keeps a descriptive tooltip
    plugin.unload()
    assert menu.actions() == []
    assert main_window  # keep the window alive until the end of the test
