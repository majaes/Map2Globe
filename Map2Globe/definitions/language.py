# -*- coding: utf-8 -*-
"""Plugin language (French / English) that can be switched while QGIS is running."""

from contextlib import contextmanager

from qgis.PyQt.QtCore import QCoreApplication

from .translations import TRANSLATIONS, DictTranslator
from ..qgis_plugin_tools.tools.settings import get_setting, set_setting

LANGUAGES = ("fr", "en")
SETTING_KEY = "language"

_state = {"code": None}


def default_language(locale):
    """English by default, whatever the QGIS locale: French is only used once chosen with the FR / EN toggle."""
    return "en"


def stored_language(locale):
    """The language chosen with the FR/EN toggle, or English if none was chosen yet."""
    code = get_setting(SETTING_KEY, "", str)
    return code if code in LANGUAGES else default_language(locale)


def current_language():
    return _state["code"] or "en"


def tr(text, *args, context="@default"):
    """The plugin's text in the current language (`args` are used to format it).

    A plain dictionary look-up: no Qt translator is installed for it. A Python QTranslator is application wide, so QGIS
    and every other plugin would send each of their texts to it, and a text that is not valid UTF-8 (the accent of a
    file path in an 8-bit encoding, for instance) raised an error without a trace each time a project was opened.
    """
    return TRANSLATIONS.get(_state["code"], {}).get(text, text).format(*args)


@contextmanager
def ui_translation():
    """Translate the texts of the panel's .ui file: the generated setupUi() / retranslateUi() ask Qt for them, so a
    translator is installed for the time they take, and removed straight after (see tr())."""
    translations = TRANSLATIONS.get(_state["code"])
    if not translations:  # English: the source language
        yield
        return
    translator = DictTranslator(translations)
    QCoreApplication.installTranslator(translator)
    try:
        yield
    finally:
        QCoreApplication.removeTranslator(translator)


def uninstall_language():
    """Forget the language (on plugin unload). No translator stays installed, see tr()."""
    _state["code"] = None


def set_language(code, remember=True):
    """Switch the plugin to `code` ("fr" or "en"); `remember` stores the choice for the next sessions."""
    if code not in LANGUAGES:
        raise ValueError("unknown language: {}".format(code))
    _state["code"] = code
    if remember:
        set_setting(SETTING_KEY, code)


def all_names(msgid):
    """Every name `msgid` can have: English, the current language and all the built-in translations.

    Used to find the plugin's layers and group whatever language they were created in.
    """
    return {msgid, tr(msgid)} | {texts[msgid] for texts in TRANSLATIONS.values() if msgid in texts}


class TrAttr:
    """Class attribute whose value is translated each time it is read (so it follows the language switch)."""

    def __init__(self, msgid):
        self.msgid = msgid

    def __get__(self, obj, owner=None):
        return tr(self.msgid)
