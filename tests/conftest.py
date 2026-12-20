"""Tests sans écran : tkinter et pynput sont remplacés par des doublons (mocks),
seule la logique (recherche d'image, flux, chargement de fichiers) est testée."""
import importlib.util
import pathlib
import sys
from unittest.mock import MagicMock

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def ac():
    for dep in ("numpy", "cv2", "mss", "PIL"):
        pytest.importorskip(dep)
    for name in ("tkinter", "tkinter.ttk", "tkinter.messagebox", "tkinter.simpledialog",
                 "tkinter.filedialog", "pynput", "pynput.mouse", "pynput.keyboard"):
        sys.modules[name] = MagicMock()
    spec = importlib.util.spec_from_file_location("autoclicker", ROOT / "autoclicker.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["autoclicker"] = mod
    spec.loader.exec_module(mod)
    assert mod.IMG_DEPS_OK, mod.IMG_IMPORT_ERROR
    return mod


@pytest.fixture
def app(ac):
    """Instance de AutoClicker sans fenêtre (le constructeur n'est pas appelé)."""
    a = ac.AutoClicker.__new__(ac.AutoClicker)
    a.root = MagicMock()
    a.status_var = MagicMock()
    a.macro_status_var = MagicMock()
    a.refresh_tree = MagicMock()
    a.refresh_macro_tree = MagicMock()
    a.actions = []
    a.macro_events = []
    a.wf_running = True
    return a
