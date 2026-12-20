import py_compile

from conftest import ROOT


def test_le_fichier_compile():
    py_compile.compile(str(ROOT / "autoclicker.py"), doraise=True)
