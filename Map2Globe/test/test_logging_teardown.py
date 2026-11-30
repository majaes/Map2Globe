# -*- coding: utf-8 -*-
"""Uninstalling the plugin: its log file must be closed (on Windows an open file blocks the removal of the folder)."""
#  Copyright (C) 2026 ANABA MANGA.
#
#  This file is part of Map2Globe, released under the GNU General Public License, version 2 or (at your option) any
#  later version.
import logging
from logging.handlers import RotatingFileHandler

from ..qgis_plugin_tools.tools.custom_logging import get_log_folder, setup_logger, teardown_logger

NAME = "map2globe_teardown_test"


def test_teardown_closes_the_log_file():
    logger = setup_logger(NAME)
    log_file = get_log_folder() / (NAME + ".log")
    try:
        file_handlers = [h for h in logger.handlers if isinstance(h, RotatingFileHandler)]
        assert file_handlers
        logger.info("a line")
        teardown_logger(NAME)
        assert logging.getLogger(NAME).handlers == []
        assert all(h.stream is None for h in file_handlers)  # closed: the file can be deleted on Windows
        log_file.unlink()
    finally:
        teardown_logger(NAME)
        if log_file.exists():
            log_file.unlink()
