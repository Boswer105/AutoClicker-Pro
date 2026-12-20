import numpy as np
import pytest
from PIL import Image


class FakeSct:
    """Imite mss : grab() renvoie toujours la même image BGRA."""
    def __init__(self, screen):
        self.screen = screen

    def grab(self, region):
        return self.screen


@pytest.fixture
def screen():
    rng = np.random.default_rng(0)
    return rng.integers(0, 255, (120, 200, 4), dtype=np.uint8)


REGION = {"left": 10, "top": 20, "width": 200, "height": 120}


def _gray(ac, bgr):
    return ac.cv2.cvtColor(bgr, ac.cv2.COLOR_BGR2GRAY)


def test_lecture_de_l_image_cible(ac, app, tmp_path):
    path = tmp_path / "cible.png"
    Image.new("RGB", (30, 20), (200, 10, 10)).save(path)
    tpl = app._img_read_template(str(path))
    assert tpl.shape == (20, 30, 3)


def test_lecture_chemin_avec_accents(ac, app, tmp_path):
    dossier = tmp_path / "été"
    dossier.mkdir()
    path = dossier / "cible é.png"
    Image.new("RGB", (10, 10), (0, 255, 0)).save(path)
    assert app._img_read_template(str(path)) is not None


def test_image_trouvee_au_bon_endroit(ac, app, screen):
    tpl = _gray(ac, screen[40:60, 70:100, :3].copy())  # 30x20 px
    pos = app._wf_find(FakeSct(screen), REGION, tpl, 0.9, 0, 1)
    # centre = left + x + largeur/2, top + y + hauteur/2
    assert pos == (10 + 70 + 15, 20 + 40 + 10)


def test_image_absente(ac, app, screen):
    rng = np.random.default_rng(42)
    autre = _gray(ac, rng.integers(0, 255, (20, 30, 3), dtype=np.uint8))
    assert app._wf_find(FakeSct(screen), REGION, autre, 0.95, 0, 1) is None


def test_image_plus_grande_que_la_zone(ac, app, screen):
    trop_grande = np.zeros((130, 210), dtype=np.uint8)
    with pytest.raises(RuntimeError):
        app._wf_find(FakeSct(screen), REGION, trop_grande, 0.8, 0, 3)
