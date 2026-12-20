import json
from unittest.mock import MagicMock

ACTIONS = [{"type": "click", "data": {"x": 1, "y": 2}, "delay": 0.5}]
MACRO = [{"type": "mouse_click", "data": {"x": 1, "y": 2}, "time": 0.1}]


def _choisir(monkeypatch, ac, fonction, chemin):
    # tkinter est un mock : on remplace directement les fonctions utilisées
    setattr(ac.filedialog, fonction, lambda **kw: str(chemin))
    erreur = MagicMock()
    ac.messagebox.showerror = erreur
    return erreur


def test_charger_actions_valides(ac, app, monkeypatch, tmp_path):
    f = tmp_path / "a.json"
    f.write_text(json.dumps(ACTIONS), encoding="utf-8")
    erreur = _choisir(monkeypatch, ac, "askopenfilename", f)
    app.load_actions()
    assert app.actions == ACTIONS and not erreur.called


def test_charger_une_macro_dans_les_actions_est_refuse(ac, app, monkeypatch, tmp_path):
    f = tmp_path / "m.json"
    f.write_text(json.dumps(MACRO), encoding="utf-8")
    erreur = _choisir(monkeypatch, ac, "askopenfilename", f)
    app.load_actions()
    assert app.actions == [] and erreur.called


def test_charger_macro_valide(ac, app, monkeypatch, tmp_path):
    f = tmp_path / "m.json"
    f.write_text(json.dumps(MACRO), encoding="utf-8")
    erreur = _choisir(monkeypatch, ac, "askopenfilename", f)
    app.load_macro()
    assert app.macro_events == MACRO and not erreur.called


def test_charger_actions_dans_la_macro_est_refuse(ac, app, monkeypatch, tmp_path):
    f = tmp_path / "a.json"
    f.write_text(json.dumps(ACTIONS), encoding="utf-8")
    erreur = _choisir(monkeypatch, ac, "askopenfilename", f)
    app.load_macro()
    assert app.macro_events == [] and erreur.called


def test_fichier_json_casse(ac, app, monkeypatch, tmp_path):
    f = tmp_path / "x.json"
    f.write_text("{pas du json", encoding="utf-8")
    erreur = _choisir(monkeypatch, ac, "askopenfilename", f)
    app.load_actions()
    assert erreur.called


def test_annuler_le_dialogue_ne_change_rien(ac, app, monkeypatch):
    ac.filedialog.askopenfilename = lambda **kw: ""
    app.actions = list(ACTIONS)
    app.load_actions()
    assert app.actions == ACTIONS


def test_sauvegarde_puis_rechargement(ac, app, monkeypatch, tmp_path):
    f = tmp_path / "s.json"
    _choisir(monkeypatch, ac, "asksaveasfilename", f)
    app.actions = list(ACTIONS)
    app.save_actions()
    assert json.loads(f.read_text(encoding="utf-8")) == ACTIONS
