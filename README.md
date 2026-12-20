# 🖱️ AutoClicker Pro

![Tests](https://github.com/Boswer105/AutoClicker-Pro/actions/workflows/tests.yml/badge.svg)

Suite d'automatisation de bureau en Python / Tkinter : autoclicker, enregistreur de macros, **recherche d'image à l'écran** et **constructeur de workflows**. Interface sombre, entièrement en français.

<img width="749" height="930" alt="image" src="https://github.com/user-attachments/assets/46410d44-4511-41d8-b904-0331d4b5ec1f" />

---

## ✨ Fonctionnalités

### Fenêtre principale — autoclicker
- **Vitesse réglable** (clics par seconde), bouton **gauche / droit / milieu**, clic **simple ou double**.
- **3 modes** :
  - **Position actuelle** : clique là où se trouve la souris.
  - **Multi-actions** : liste d'actions rejouées en boucle (clic à une position, touche, molette), chacune avec son délai. Le raccourci **F1** ajoute un point de clic à la position de la souris.
  - **Macro Recorder** : enregistre souris et clavier, puis les rejoue avec réglage de la **vitesse** (0,1× à 5×), du **nombre de répétitions** et option **Smart Move** (téléportation du curseur).
- **Sauver / Charger** les actions et les macros dans le fichier `.json` de ton choix.

### 🎯 Recherche d'image
Cherche une image cible à l'écran et clique dessus dès qu'elle apparaît.
- Image cible : **capture à l'écran** (Capturer), **coller** depuis le presse-papiers, **parcourir** un fichier ou saisir un chemin, avec aperçu et taille.
- **Moniteur** au choix (ou tous les moniteurs) et **zone de recherche personnalisée**.
- Réglages : **confiance** (0 à 1), **intervalle de scan**, **pause après clic**.
- **Niveaux de gris** (≈ 3× plus rapide, tolère les variations de couleur) et **retour de la souris** à sa position d'origine.
- **Télémétrie en direct** : dernière confiance, barre de progression, nombre de clics.
- Les réglages et l'image sont relus en direct pendant la recherche.

### 🧩 Workflow Builder
Enchaîne des étapes dans une playlist, avec **répétitions ×N**.

| Étape | Description |
|---|---|
| Attendre une image | Attend qu'une image apparaisse (délai max et confiance réglables) |
| Cliquer sur une image | Trouve l'image et clique dessus |
| Délai | Pause en millisecondes |
| Saisir du texte | Tape un texte au clavier |
| Appuyer sur une touche | Touche ou combinaison (`enter`, `ctrl+c`…), avec capture de touche |
| Action IA (Gemini) | Envoie une capture à Gemini, qui décide du clic ou de la touche à effectuer |

- Double-clic pour **modifier** une étape (bouton **Annuler** disponible), **monter / descendre / supprimer**.
- **Sauver / Charger** un flux en `.json`.
- L'étape en cours est surlignée et le statut affiche l'image recherchée avec sa confiance.
- Si une image n'est pas trouvée dans le délai, le flux s'arrête et indique l'étape en cause.

### ⌨️ Raccourcis globaux

| Touche | Action |
|---|---|
| **F6** | Démarrer / arrêter. Cible la fenêtre que tu as utilisée en dernier (principale, Recherche d'image ou Workflow). Si quelque chose tourne déjà, F6 l'arrête. |
| **F1** | Ajouter un point de clic (mode Multi-actions) |
| **F7** | Quitter l'application |

---

## 📦 Dépendances

| Paquet | Rôle |
|---|---|
| **Python 3.9+** (3.10+ recommandé) | Langage |
| **tkinter** | Interface (fourni avec Python, voir ci-dessous) |
| `pynput` | Contrôle souris / clavier et raccourcis globaux |
| `opencv-python-headless` | Recherche d'image (template matching) |
| `numpy` | Traitement d'images |
| `mss` | Capture d'écran multi-moniteurs |
| `pillow` | Images, aperçus, presse-papiers |

> Sans `opencv-python-headless`, `numpy`, `mss` et `pillow`, l'autoclicker et le Macro Recorder fonctionnent, mais **Recherche d'image** et **Workflow Builder** affichent un message demandant de les installer.
> `opencv-python` (version classique) fonctionne aussi. La version *headless* évite des soucis de bibliothèques graphiques sous Linux.

`requirements.txt` :
```text
pynput
opencv-python-headless
numpy
mss
pillow
```

---

## 🪟 Installation sur Windows

1. Installe **Python 3.9+** depuis [python.org](https://www.python.org/downloads/). Coche **« Add Python to PATH »** et laisse **« tcl/tk and IDLE »** activé (c'est tkinter).
2. Dans le dossier du projet, ouvre PowerShell :

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python autoclicker.py
```

Si l'activation est bloquée : `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

**Compiler en `.exe` :**

```powershell
pip install pyinstaller
pyinstaller --onefile --windowed --name AutoClickerPro autoclicker.py
```

L'exécutable est créé dans `dist\AutoClickerPro.exe`. Si les raccourcis clavier ne fonctionnent pas dans l'exe, ajoute :
`--hidden-import pynput.keyboard._win32 --hidden-import pynput.mouse._win32`

Remarques Windows :
- Pour contrôler une fenêtre lancée **en administrateur**, lance l'autoclicker en administrateur aussi.
- Un `.exe` PyInstaller peut être signalé à tort par certains antivirus (faux positif fréquent pour les outils d'automatisation).

---

## 🐧 Installation sur Linux

> ✅ Testé sur **Linux Mint**. Nécessite une session **X11** : `pynput` ne capture pas les touches ni ne contrôle la souris correctement sous **Wayland** (choisis « Xorg / X11 » sur l'écran de connexion si besoin).

**Debian / Ubuntu / Linux Mint :**
```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv python3-tk xclip
```
**Fedora :**
```bash
sudo dnf install python3 python3-pip python3-tkinter xclip
```

**Arch :**
```bash
sudo pacman -S python python-pip tk xclip
```
(`xclip` sert au bouton **Coller** d'une image du presse-papiers.)

Puis :
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 autoclicker.py
```

**Compiler un binaire Linux** (à faire sous Linux, pas de compilation croisée) :

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name AutoClickerPro autoclicker.py
```

Le binaire est créé dans `dist/AutoClickerPro`. Lance-le avec `./dist/AutoClickerPro`. Si les raccourcis ne fonctionnent pas, ajoute :
`--hidden-import pynput.keyboard._xorg --hidden-import pynput.mouse._xorg`

---

## 🤖 Action IA (Gemini) — facultatif

1. Crée une clé API sur [Google AI Studio](https://aistudio.google.com/).
2. Colle-la dans le champ **Clé API Gemini** du Workflow Builder.

La clé reste en mémoire et n'est **jamais** enregistrée dans les flux. À chaque action IA, une **capture de ton écran principal est envoyée à l'API Gemini** : évite d'afficher des informations sensibles. Le modèle utilisé se change dans le code (`WF_GEMINI_MODEL`).

---

## 📁 Fichiers créés

- `assets/screenshots/` : images capturées ou collées (créé à côté du script).
- Les fichiers `.json` d'actions, de macros et de flux sont enregistrés à l'endroit que tu choisis.

## 🗂️ Structure du dépôt

```text
.
├── autoclicker.py          # l'application
├── requirements.txt        # dépendances d'exécution
├── requirements-dev.txt    # + pytest pour les tests
├── pytest.ini
├── tests/                  # tests automatiques (sans écran)
├── .github/workflows/      # intégration continue (GitHub Actions)
├── .gitignore
├── LICENSE
└── README.md
```

## 🧪 Tests

Les tests vérifient la logique sans ouvrir de fenêtre ni contrôler la souris (tkinter et pynput sont simulés) : recherche d'image, étapes du workflow, sauvegarde et chargement des fichiers `.json`.

> Lance ces commandes depuis la racine du projet (le dossier qui contient `autoclicker.py`).

**Windows (PowerShell)** :
```powershell
python -m venv venv
venv\Scripts\python -m pip install -r requirements-dev.txt
venv\Scripts\python -m pytest
```

**Linux** :
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

Résultat attendu : `17 passed`. Les tests tournent aussi automatiquement sur Windows et Linux à chaque `push` via GitHub Actions.

## 📄 Licence

Distribué sous licence **MIT** (voir `LICENSE`).

## ⚠️ Avertissement

Utilise cet outil de façon responsable. L'automatisation peut être interdite par les conditions d'utilisation de certains jeux ou services (risque de bannissement). Tu en es seul responsable.
