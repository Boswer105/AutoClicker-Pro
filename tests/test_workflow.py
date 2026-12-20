def test_description_des_etapes(app):
    d = app._wf_describe
    assert d({"type": "delay", "ms": 500}) == "Délai (500ms)"
    assert d({"type": "key", "key": "enter"}) == "Touche [enter]"
    assert d({"type": "type_text", "text": "Ready!"}) == "Saisir le texte « Ready! »"
    assert d({"type": "wait_image", "path": "a/b/ok.png", "monitor": 0}) == \
        "Attendre l'image ok.png [Tous]"
    assert d({"type": "click_image", "path": "ok.png", "monitor": 2}) == \
        "Cliquer sur l'image ok.png [Moniteur 2]"
    assert d({"type": "ai", "instruction": "fermer la fenêtre"}) == \
        "Action IA « fermer la fenêtre »"
    assert d({"type": "???"}) == "Étape inconnue"


def test_texte_long_tronque(app):
    texte = app._wf_describe({"type": "type_text", "text": "x" * 100})
    assert "…" in texte and len(texte) < 70


def _enregistre(app):
    calls = []
    app.press_key = lambda k: calls.append(("appui", k))
    app.release_key = lambda k: calls.append(("relache", k))
    return calls


def test_touche_simple(app):
    calls = _enregistre(app)
    app._wf_send_key("enter")
    assert calls == [("appui", "enter"), ("relache", "enter")]


def test_combinaison_ctrl_c(app):
    calls = _enregistre(app)
    app._wf_send_key("ctrl+c")
    assert calls == [("appui", "ctrl_l"), ("appui", "c"),
                     ("relache", "c"), ("relache", "ctrl_l")]
