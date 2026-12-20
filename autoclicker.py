import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import threading
import time
import json
import os
from pynput.mouse import Button, Controller as MouseController
from pynput.keyboard import Key, Controller as KeyboardController, KeyCode
from pynput import keyboard as pynput_keyboard
from pynput import mouse as pynput_mouse

# Dépendances optionnelles du module Image Search
try:
    import cv2
    import numpy as np
    import mss
    from PIL import Image, ImageTk, ImageGrab
    IMG_DEPS_OK = True
    IMG_IMPORT_ERROR = ""
except Exception as _e:
    IMG_DEPS_OK = False
    IMG_IMPORT_ERROR = str(_e)

# ============================================================
#  AUTCLICKER PRO — VERSION MACRO RECORDER
# ============================================================

class AutoClicker:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🖱️ AutoClicker Pro")
        self.root.geometry("750x900")
        self.root.resizable(False, False)
        self.root.configure(bg="#1e1e2e")

        # État général
        self.clicking = False
        self.thread = None
        self.mouse = MouseController()
        self.keyboard = KeyboardController()
        self.actions = []  # Mode Multi-actions
        self.hotkey_start = pynput_keyboard.Key.f6
        self.hotkey_stop  = pynput_keyboard.Key.f7
        self.hotkey_add   = pynput_keyboard.Key.f1

        # État Macro Recorder
        self.macro_events = []
        self.recording = False
        self.record_thread = None
        self.record_start_time = 0
        self.mouse_listener = None
        self.keyboard_listener = None

        # État Image Search
        self.img_win = None
        self.img_running = False
        self.img_clicks = 0
        self.img_monitors = []

        self.build_ui()
        self.start_hotkey_listener()

    # --------------------------------------------------------
    #  INTERFACE
    # --------------------------------------------------------
    def build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#1e1e2e")
        style.configure("TLabel", background="#1e1e2e", foreground="#cdd6f4",
                        font=("Segoe UI", 10))
        style.configure("TButton", font=("Segoe UI", 10, "bold"))
        style.configure("Header.TLabel", font=("Segoe UI", 14, "bold"),
                        foreground="#89b4fa")
        style.configure("TLabelframe", background="#1e1e2e", foreground="#89b4fa")
        style.configure("TLabelframe.Label", background="#1e1e2e",
                        foreground="#89b4fa", font=("Segoe UI", 10, "bold"))

        main = ttk.Frame(self.root, padding=15)
        main.pack(fill="both", expand=True)

        # --- Titre ---
        ttk.Label(main, text="🖱️ AutoClicker Pro", style="Header.TLabel").pack(pady=(0,10))

        # --- Paramètres de clic ---
        frame_settings = ttk.LabelFrame(main, text=" Paramètres de clic ", padding=10)
        frame_settings.pack(fill="x", pady=5)

        row1 = ttk.Frame(frame_settings); row1.pack(fill="x", pady=3)
        ttk.Label(row1, text="Vitesse (CPS):").pack(side="left")
        self.cps_var = tk.StringVar(value="10")
        ttk.Entry(row1, textvariable=self.cps_var, width=8).pack(side="left", padx=5)

        ttk.Label(row1, text="Bouton:").pack(side="left", padx=(20,5))
        self.btn_var = tk.StringVar(value="Gauche")
        ttk.Combobox(row1, textvariable=self.btn_var,
                     values=["Aucun","Gauche","Droit","Milieu"], width=10,
                     state="readonly").pack(side="left")

        row2 = ttk.Frame(frame_settings); row2.pack(fill="x", pady=3)
        ttk.Label(row2, text="Type:").pack(side="left")
        self.type_var = tk.StringVar(value="Simple")
        ttk.Combobox(row2, textvariable=self.type_var,
                     values=["Simple","Double"], width=10,
                     state="readonly").pack(side="left", padx=5)

        ttk.Label(row2, text="Mode:").pack(side="left", padx=(20,5))
        self.mode_var = tk.StringVar(value="Position actuelle")
        self.mode_combo = ttk.Combobox(row2, textvariable=self.mode_var,
                     values=["Position actuelle","Multi-actions","Macro Recorder"], width=15,
                     state="readonly")
        self.mode_combo.pack(side="left")
        self.mode_combo.bind("<<ComboboxSelected>>", self.on_mode_change)

        # --- Hotkeys ---
        frame_hot = ttk.LabelFrame(main, text=" Raccourcis clavier ", padding=10)
        frame_hot.pack(fill="x", pady=5)

        hot_row = ttk.Frame(frame_hot); hot_row.pack(fill="x")

        self.led_canvas = tk.Canvas(hot_row, width=20, height=20,
                                     bg="#1e1e2e", highlightthickness=0)
        self.led_canvas.pack(side="left", padx=(0,5))
        self.led_circle = self.led_canvas.create_oval(2, 2, 18, 18,
                                                       fill="#f38ba8", outline="#f38ba8")

        ttk.Label(hot_row, text="▶  Démarrer / Arrêter :  F6",
                  foreground="#a6e3a1").pack(side="left")
        ttk.Label(frame_hot, text="➕ Ajouter un point :  F1",
                  foreground="#89dceb").pack(anchor="w")
        ttk.Label(frame_hot, text="⏹  Quitter l'application :  F7",
                  foreground="#f38ba8").pack(anchor="w")

        # --- Multi-actions (caché si mode Macro) ---
        self.frame_actions = ttk.LabelFrame(main, text=" Actions (mode Multi-actions) ", padding=10)
        self.frame_actions.pack(fill="both", expand=True, pady=5)

        btns = ttk.Frame(self.frame_actions); btns.pack(fill="x", pady=(0,5))
        ttk.Button(btns, text="🖱️ Clic",
                   command=self.add_click_action).pack(side="left", padx=2)
        ttk.Button(btns, text="⌨️ Touche",
                   command=self.add_key_action).pack(side="left", padx=2)
        ttk.Button(btns, text="🔄 Molette",
                   command=self.add_scroll_action).pack(side="left", padx=2)
        ttk.Button(btns, text="🗑️ Supprimer",
                   command=self.del_action).pack(side="left", padx=2)
        ttk.Button(btns, text="✏️ Délai",
                   command=self.edit_delay).pack(side="left", padx=2)
        ttk.Button(btns, text="💾 Sauver",
                   command=self.save_actions).pack(side="right", padx=2)
        ttk.Button(btns, text="📂 Charger",
                   command=self.load_actions).pack(side="right", padx=2)

        cols = ("index", "type", "action", "delay")
        self.tree = ttk.Treeview(self.frame_actions, columns=cols, show="headings", height=6)
        self.tree.heading("index", text="#")
        self.tree.heading("type", text="Type")
        self.tree.heading("action", text="Action")
        self.tree.heading("delay", text="Délai (s)")
        self.tree.column("index", width=40)
        self.tree.column("type", width=80)
        self.tree.column("action", width=250)
        self.tree.column("delay", width=100)
        self.tree.pack(fill="both", expand=True)

        # --- Macro Recorder (caché par défaut) ---
        self.frame_macro = ttk.LabelFrame(main, text=" 🎬 Macro Recorder ", padding=10)
        # Ne pas packer tout de suite

        macro_btns = ttk.Frame(self.frame_macro)
        macro_btns.pack(fill="x", pady=(0,5))

        self.btn_record = ttk.Button(macro_btns, text="🔴 Enregistrer",
                                      command=self.toggle_record)
        self.btn_record.pack(side="left", padx=2)
        ttk.Button(macro_btns, text="🗑️ Effacer",
                   command=self.clear_macro).pack(side="left", padx=2)
        ttk.Button(macro_btns, text="💾 Sauver",
                   command=self.save_macro).pack(side="right", padx=2)
        ttk.Button(macro_btns, text="📂 Charger",
                   command=self.load_macro).pack(side="right", padx=2)

        macro_opts = ttk.Frame(self.frame_macro)
        macro_opts.pack(fill="x", pady=5)

        ttk.Label(macro_opts, text="Vitesse:").pack(side="left")
        self.macro_speed_var = tk.DoubleVar(value=1.0)
        self.macro_speed_slider = ttk.Scale(macro_opts, from_=0.1, to=5.0,
                                             variable=self.macro_speed_var,
                                             orient="horizontal", length=150)
        self.macro_speed_slider.pack(side="left", padx=5)
        self.macro_speed_lbl = ttk.Label(macro_opts, text="1.0x", width=5)
        self.macro_speed_lbl.pack(side="left")
        self.macro_speed_slider.configure(command=lambda v: self.macro_speed_lbl.config(text=f"{float(v):.1f}x"))

        ttk.Label(macro_opts, text="Répétitions:").pack(side="left", padx=(20,5))
        self.macro_repeat_var = tk.IntVar(value=1)
        ttk.Spinbox(macro_opts, from_=1, to=999, textvariable=self.macro_repeat_var,
                    width=5).pack(side="left")

        self.macro_smart_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(macro_opts, text="🎯 Smart Move (téléportation)",
                        variable=self.macro_smart_var).pack(side="left", padx=(20,5))

        cols_macro = ("index", "time", "type", "action")
        self.tree_macro = ttk.Treeview(self.frame_macro, columns=cols_macro, show="headings", height=8)
        self.tree_macro.heading("index", text="#")
        self.tree_macro.heading("time", text="Temps (s)")
        self.tree_macro.heading("type", text="Type")
        self.tree_macro.heading("action", text="Action")
        self.tree_macro.column("index", width=40)
        self.tree_macro.column("time", width=70)
        self.tree_macro.column("type", width=100)
        self.tree_macro.column("action", width=300)
        self.tree_macro.pack(fill="both", expand=True)

        self.macro_status_var = tk.StringVar(value="⏸️ Prêt à enregistrer")
        ttk.Label(self.frame_macro, textvariable=self.macro_status_var,
                  foreground="#f9e2af").pack(pady=(5,0))

        # --- Boutons principaux ---
        frame_ctrl = ttk.Frame(main); frame_ctrl.pack(fill="x", pady=10)
        self.btn_start = ttk.Button(frame_ctrl, text="▶ DÉMARRER  (F6)",
                                    command=self.toggle_clicking)
        self.btn_start.pack(side="left", expand=True, fill="x", padx=5)
        ttk.Button(frame_ctrl, text="❌ QUITTER  (F7)",
                   command=self.quit_app).pack(side="left", expand=True, fill="x", padx=5)

        # --- Statut ---
        self.status_var = tk.StringVar(value="⏸️ En attente...")
        self.status_lbl = tk.Label(main, textvariable=self.status_var,
                                   bg="#1e1e2e", fg="#f9e2af",
                                   font=("Segoe UI", 11, "bold"))
        self.status_lbl.pack()

        # Bouton d'accès à la fenêtre Image Search (placé sans toucher au layout)
        ttk.Button(main, text="🎯 Recherche d'image",
                   command=self.open_image_search).place(relx=1.0, rely=0.0, anchor="ne")
        ttk.Button(main, text="🧩 Workflow",
                   command=self.open_workflow_builder).place(relx=0.0, rely=0.0, anchor="nw")

        # État initial : mode Position actuelle
        self.on_mode_change(None)

    def on_mode_change(self, event):
        mode = self.mode_var.get()
        if mode == "Macro Recorder":
            self.frame_actions.pack_forget()
            self.frame_macro.pack(fill="both", expand=True, pady=5)
        else:
            self.frame_macro.pack_forget()
            self.frame_actions.pack(fill="both", expand=True, pady=5)

    # --------------------------------------------------------
    #  GESTION DES ACTIONS (Multi-actions)
    # --------------------------------------------------------
    def refresh_tree(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        for idx, a in enumerate(self.actions, 1):
            if a["type"] == "click":
                desc = f"Clic {a['data']['button']} à ({a['data']['x']}, {a['data']['y']})"
            elif a["type"] == "key":
                desc = f"Touche: {a['data']['key']}"
            elif a["type"] == "scroll":
                desc = f"Molette: {a['data']['direction']} ({a['data']['amount']}x)"
            else:
                desc = "Inconnu"
            self.tree.insert("", "end", values=(idx, a["type"].upper(), desc, a["delay"]))

    def add_click_action(self):
        x, y = self.mouse.position
        self.actions.append({
            "type": "click",
            "data": {"x": x, "y": y, "button": self.btn_var.get()},
            "delay": 0.5
        })
        self.refresh_tree()
        self.status_var.set(f"✅ Clic ajouté en ({x}, {y})")

    def add_key_action(self):
        win = tk.Toplevel(self.root)
        win.title("Appuie sur une touche")
        win.geometry("350x150")
        win.configure(bg="#1e1e2e")

        ttk.Label(win, text="Appuie sur la touche à enregistrer :",
                  foreground="#cdd6f4", background="#1e1e2e",
                  font=("Segoe UI", 11)).pack(pady=15)

        key_label = ttk.Label(win, text="En attente...",
                              foreground="#f9e2af", background="#1e1e2e",
                              font=("Segoe UI", 14, "bold"))
        key_label.pack(pady=10)

        def on_press(key):
            try:
                if hasattr(key, 'char') and key.char is not None:
                    key_str = key.char
                elif hasattr(key, 'name'):
                    key_str = key.name
                else:
                    key_str = str(key)

                listener.stop()
                win.after(0, lambda: key_label.config(text=f"Touche: {key_str}"))
                win.after(500, lambda: self._save_key_action(key_str, win))
                return False
            except Exception as e:
                print(f"Erreur capture: {e}")
                return True

        listener = pynput_keyboard.Listener(on_press=on_press)
        listener.daemon = True
        listener.start()

    def _save_key_action(self, key_str, win):
        self.actions.append({
            "type": "key",
            "data": {"key": key_str},
            "delay": 0.5
        })
        self.refresh_tree()
        self.status_var.set(f"✅ Touche '{key_str}' ajoutée")
        try:
            win.destroy()
        except:
            pass

    def add_scroll_action(self):
        win = tk.Toplevel(self.root)
        win.title("Molette")
        win.geometry("300x150")
        win.configure(bg="#1e1e2e")
        ttk.Label(win, text="Direction:", foreground="#cdd6f4", background="#1e1e2e").pack(pady=5)
        dir_var = tk.StringVar(value="Haut")
        ttk.Combobox(win, textvariable=dir_var, values=["Haut","Bas"],
                     state="readonly", width=10).pack()
        ttk.Label(win, text="Nombre de crans:", foreground="#cdd6f4", background="#1e1e2e").pack(pady=5)
        amt_var = tk.StringVar(value="3")
        ttk.Entry(win, textvariable=amt_var, width=10).pack()
        def ok():
            try:
                amount = int(amt_var.get())
                self.actions.append({
                    "type": "scroll",
                    "data": {"direction": dir_var.get(), "amount": amount},
                    "delay": 0.5
                })
                self.refresh_tree()
                self.status_var.set(f"✅ Molette {dir_var.get()} x{amount} ajoutée")
                win.destroy()
            except ValueError:
                messagebox.showerror("Erreur", "Nombre invalide")
        ttk.Button(win, text="OK", command=ok).pack(pady=5)

    def del_action(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Info", "Sélectionne une ligne à supprimer.")
            return
        idx = self.tree.index(sel[0])
        self.actions.pop(idx)
        self.refresh_tree()

    def edit_delay(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Info", "Sélectionne une ligne.")
            return
        idx = self.tree.index(sel[0])
        win = tk.Toplevel(self.root)
        win.title("Délai")
        win.geometry("250x100")
        win.configure(bg="#1e1e2e")
        ttk.Label(win, text="Nouveau délai (secondes):",
                  foreground="#cdd6f4", background="#1e1e2e").pack(pady=10)
        var = tk.StringVar(value=str(self.actions[idx]["delay"]))
        e = ttk.Entry(win, textvariable=var, width=10)
        e.pack()
        def ok():
            try:
                self.actions[idx]["delay"] = float(var.get())
                self.refresh_tree()
                win.destroy()
            except ValueError:
                messagebox.showerror("Erreur", "Valeur invalide")
        ttk.Button(win, text="OK", command=ok).pack(pady=5)

    def save_actions(self):
        path = filedialog.asksaveasfilename(
            parent=self.root, title="Sauvegarder les actions", defaultextension=".json",
            initialfile="autoclicker_actions.json",
            filetypes=[("Fichier JSON", "*.json"), ("Tous", "*.*")])
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.actions, f, ensure_ascii=False, indent=2)
        self.status_var.set("💾 Actions sauvegardées")

    def load_actions(self):
        path = filedialog.askopenfilename(
            parent=self.root, title="Charger des actions",
            filetypes=[("Fichier JSON", "*.json"), ("Tous", "*.*")])
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if not (isinstance(data, list) and all(
                    isinstance(a, dict) and a.get("type") in ("click", "key", "scroll")
                    and isinstance(a.get("data"), dict)
                    and isinstance(a.get("delay"), (int, float)) for a in data)):
                raise ValueError("ce n'est pas un fichier d'actions (est-ce une macro ?)")
        except Exception as e:
            messagebox.showerror("Erreur", f"Fichier illisible : {e}")
            return
        self.actions = data
        self.refresh_tree()
        self.status_var.set("📂 Actions chargées")

    # --------------------------------------------------------
    #  MACRO RECORDER
    # --------------------------------------------------------
    def toggle_record(self):
        if self.recording:
            self.stop_recording()
        else:
            self.start_recording()

    def start_recording(self):
        self.macro_events = []
        self.recording = True
        self.record_start_time = time.time()
        self.btn_record.config(text="⏹ Arrêter l'enregistrement")
        self.macro_status_var.set("🔴 ENREGISTREMENT EN COURS...")
        self.status_var.set("🔴 Enregistrement macro...")

        # Listener souris
        def on_move(x, y):
            pass  # On n'enregistre pas les mouvements continus

        def on_click(x, y, button, pressed):
            if not self.recording:
                return False
            btn_name = "Gauche"
            if button == Button.right:
                btn_name = "Droit"
            elif button == Button.middle:
                btn_name = "Milieu"
            self.macro_events.append({
                "type": "mouse_click",
                "time": time.time() - self.record_start_time,
                "data": {
                    "x": x, "y": y,
                    "button": btn_name,
                    "pressed": pressed
                }
            })
            self.root.after(0, self.refresh_macro_tree)
            return None

        def on_scroll(x, y, dx, dy):
            if not self.recording:
                return False
            direction = "Haut" if dy > 0 else "Bas"
            self.macro_events.append({
                "type": "mouse_scroll",
                "time": time.time() - self.record_start_time,
                "data": {
                    "x": x, "y": y,
                    "direction": direction,
                    "amount": abs(dy)
                }
            })
            self.root.after(0, self.refresh_macro_tree)
            return None

        # Listener clavier
        def on_key_press(key):
            if not self.recording:
                return None
            # Ne pas enregistrer F6/F7 pour pouvoir arrêter
            if key in (self.hotkey_start, self.hotkey_stop):
                return None
            try:
                if hasattr(key, 'char') and key.char is not None:
                    key_str = key.char
                elif hasattr(key, 'name'):
                    key_str = key.name
                else:
                    key_str = str(key)
            except:
                key_str = str(key)

            self.macro_events.append({
                "type": "key_press",
                "time": time.time() - self.record_start_time,
                "data": {"key": key_str}
            })
            self.root.after(0, self.refresh_macro_tree)
            return None

        def on_key_release(key):
            if not self.recording:
                return None
            if key in (self.hotkey_start, self.hotkey_stop):
                return None
            try:
                if hasattr(key, 'char') and key.char is not None:
                    key_str = key.char
                elif hasattr(key, 'name'):
                    key_str = key.name
                else:
                    key_str = str(key)
            except:
                key_str = str(key)

            self.macro_events.append({
                "type": "key_release",
                "time": time.time() - self.record_start_time,
                "data": {"key": key_str}
            })
            self.root.after(0, self.refresh_macro_tree)
            return None

        self.mouse_listener = pynput_mouse.Listener(
            on_move=on_move, on_click=on_click, on_scroll=on_scroll)
        self.keyboard_listener = pynput_keyboard.Listener(
            on_press=on_key_press, on_release=on_key_release)

        self.mouse_listener.daemon = True
        self.keyboard_listener.daemon = True
        self.mouse_listener.start()
        self.keyboard_listener.start()

    def stop_recording(self):
        self.recording = False
        try:
            self.mouse_listener.stop()
        except:
            pass
        try:
            self.keyboard_listener.stop()
        except:
            pass
        self.btn_record.config(text="🔴 Enregistrer")
        count = len(self.macro_events)
        self.macro_status_var.set(f"✅ {count} événements enregistrés")
        self.status_var.set(f"✅ Macro prête : {count} événements")

    def clear_macro(self):
        self.macro_events = []
        self.refresh_macro_tree()
        self.macro_status_var.set("⏸️ Macro effacée")

    def refresh_macro_tree(self):
        for i in self.tree_macro.get_children():
            self.tree_macro.delete(i)
        for idx, e in enumerate(self.macro_events, 1):
            t = e["type"]
            if t == "mouse_click":
                d = e["data"]
                state = "Down" if d["pressed"] else "Up"
                desc = f"{d['button']} {state} à ({d['x']}, {d['y']})"
                type_lbl = "CLIC"
            elif t == "mouse_scroll":
                d = e["data"]
                desc = f"{d['direction']} x{d['amount']} à ({d['x']}, {d['y']})"
                type_lbl = "SCROLL"
            elif t == "key_press":
                desc = f"Press: {e['data']['key']}"
                type_lbl = "KEY ↓"
            elif t == "key_release":
                desc = f"Release: {e['data']['key']}"
                type_lbl = "KEY ↑"
            else:
                desc = "?"
                type_lbl = "?"
            self.tree_macro.insert("", "end",
                values=(idx, f"{e['time']:.3f}", type_lbl, desc))

    def save_macro(self):
        if not self.macro_events:
            messagebox.showinfo("Info", "Aucune macro à sauvegarder.")
            return
        path = filedialog.asksaveasfilename(
            parent=self.root, title="Sauvegarder la macro", defaultextension=".json",
            initialfile="autoclicker_macro.json",
            filetypes=[("Fichier JSON", "*.json"), ("Tous", "*.*")])
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.macro_events, f, ensure_ascii=False, indent=2)
        self.status_var.set("💾 Macro sauvegardée")

    def load_macro(self):
        path = filedialog.askopenfilename(
            parent=self.root, title="Charger une macro",
            filetypes=[("Fichier JSON", "*.json"), ("Tous", "*.*")])
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if not (isinstance(data, list) and all(
                    isinstance(ev, dict) and ev.get("type") in (
                        "mouse_click", "mouse_scroll", "key_press", "key_release")
                    and isinstance(ev.get("data"), dict) and "time" in ev for ev in data)):
                raise ValueError("ce n'est pas un fichier de macro (sont-ce des actions ?)")
        except Exception as e:
            messagebox.showerror("Erreur", f"Fichier illisible : {e}")
            return
        self.macro_events = data
        self.refresh_macro_tree()
        self.macro_status_var.set(f"📂 {len(self.macro_events)} événements chargés")
        self.status_var.set("📂 Macro chargée")

    # --------------------------------------------------------
    #  LOGIQUE D'EXÉCUTION
    # --------------------------------------------------------
    def toggle_clicking(self):
        if self.clicking:
            self.clicking = False
            self.status_var.set("⏸️ En attente...")
            self.btn_start.config(text="▶ DÉMARRER  (F6)")
            self.led_canvas.itemconfig(self.led_circle, fill="#f38ba8", outline="#f38ba8")
        else:
            try:
                cps = float(self.cps_var.get())
                if cps <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Erreur", "Vitesse invalide (CPS > 0)")
                return
            self.clicking = True
            self.status_var.set(f"🔥 EN COURS — {cps} CPS")
            self.btn_start.config(text="⏸ ARRÊTER  (F6)")
            self.led_canvas.itemconfig(self.led_circle, fill="#a6e3a1", outline="#a6e3a1")
            self.thread = threading.Thread(target=self.action_loop, daemon=True)
            self.thread.start()

    def action_loop(self):
        cps = float(self.cps_var.get())
        interval = 1.0 / cps
        mode = self.mode_var.get()
        double = self.type_var.get() == "Double"

        if mode == "Position actuelle":
            btn_name = self.btn_var.get()
            if btn_name == "Aucun":
                self.status_var.set("⚠️ Mode Position actuelle nécessite un bouton")
                self.clicking = False
                self.led_canvas.itemconfig(self.led_circle, fill="#f38ba8", outline="#f38ba8")
                return
            btn = {"Gauche": Button.left, "Droit": Button.right,
                   "Milieu": Button.middle}[btn_name]
            while self.clicking:
                self.mouse.click(btn, 2 if double else 1)
                time.sleep(interval)

        elif mode == "Multi-actions":
            if not self.actions:
                self.status_var.set("⚠️ Aucune action définie !")
                self.clicking = False
                self.led_canvas.itemconfig(self.led_circle, fill="#f38ba8", outline="#f38ba8")
                return
            while self.clicking:
                for action in self.actions:
                    if not self.clicking:
                        break
                    self.execute_action(action, double)
                    time.sleep(action["delay"])

        elif mode == "Macro Recorder":
            if not self.macro_events:
                self.status_var.set("⚠️ Aucune macro enregistrée !")
                self.clicking = False
                self.led_canvas.itemconfig(self.led_circle, fill="#f38ba8", outline="#f38ba8")
                return
            speed = self.macro_speed_var.get()
            repeat = self.macro_repeat_var.get()
            smart_move = self.macro_smart_var.get()

            for rep in range(repeat):
                if not self.clicking:
                    break
                prev_time = 0
                for event in self.macro_events:
                    if not self.clicking:
                        break
                    delay = event["time"] - prev_time
                    if delay > 0:
                        time.sleep(delay / speed)
                    self.execute_macro_event(event, smart_move)
                    prev_time = event["time"]

            # Fin des répétitions
            self.clicking = False
            self.status_var.set("✅ Macro terminée")
            self.btn_start.config(text="▶ DÉMARRER  (F6)")
            self.led_canvas.itemconfig(self.led_circle, fill="#f38ba8", outline="#f38ba8")

    def execute_macro_event(self, event, smart_move=False):
        t = event["type"]
        data = event["data"]
        try:
            if t == "mouse_click":
                if smart_move:
                    self.mouse.position = (data["x"], data["y"])
                    time.sleep(0.02)
                btn = {"Gauche": Button.left, "Droit": Button.right,
                       "Milieu": Button.middle}[data["button"]]
                if data["pressed"]:
                    self.mouse.press(btn)
                else:
                    self.mouse.release(btn)
            elif t == "mouse_scroll":
                dy = data["amount"] if data["direction"] == "Haut" else -data["amount"]
                self.mouse.scroll(0, dy)
            elif t == "key_press":
                self.press_key(data["key"])
            elif t == "key_release":
                self.release_key(data["key"])
        except Exception as e:
            print(f"Erreur macro event: {e}")

    def press_key(self, key_str):
        special_keys = {
            "space": Key.space, "enter": Key.enter, "tab": Key.tab,
            "escape": Key.esc, "esc": Key.esc, "backspace": Key.backspace,
            "delete": Key.delete, "up": Key.up, "down": Key.down,
            "left": Key.left, "right": Key.right,
            "ctrl_l": Key.ctrl_l, "ctrl_r": Key.ctrl_r,
            "alt_l": Key.alt_l, "alt_r": Key.alt_r,
            "shift_l": Key.shift_l, "shift_r": Key.shift_r,
            "f1": Key.f1, "f2": Key.f2, "f3": Key.f3, "f4": Key.f4,
            "f5": Key.f5, "f6": Key.f6, "f7": Key.f7, "f8": Key.f8,
            "f9": Key.f9, "f10": Key.f10, "f11": Key.f11, "f12": Key.f12,
            "home": Key.home, "end": Key.end,
            "page_up": Key.page_up, "page_down": Key.page_down,
            "insert": Key.insert, "caps_lock": Key.caps_lock,
            "num_lock": Key.num_lock, "scroll_lock": Key.scroll_lock
        }
        if key_str.lower() in special_keys:
            self.keyboard.press(special_keys[key_str.lower()])
        else:
            self.keyboard.press(key_str)

    def release_key(self, key_str):
        special_keys = {
            "space": Key.space, "enter": Key.enter, "tab": Key.tab,
            "escape": Key.esc, "esc": Key.esc, "backspace": Key.backspace,
            "delete": Key.delete, "up": Key.up, "down": Key.down,
            "left": Key.left, "right": Key.right,
            "ctrl_l": Key.ctrl_l, "ctrl_r": Key.ctrl_r,
            "alt_l": Key.alt_l, "alt_r": Key.alt_r,
            "shift_l": Key.shift_l, "shift_r": Key.shift_r,
            "f1": Key.f1, "f2": Key.f2, "f3": Key.f3, "f4": Key.f4,
            "f5": Key.f5, "f6": Key.f6, "f7": Key.f7, "f8": Key.f8,
            "f9": Key.f9, "f10": Key.f10, "f11": Key.f11, "f12": Key.f12,
            "home": Key.home, "end": Key.end,
            "page_up": Key.page_up, "page_down": Key.page_down,
            "insert": Key.insert, "caps_lock": Key.caps_lock,
            "num_lock": Key.num_lock, "scroll_lock": Key.scroll_lock
        }
        if key_str.lower() in special_keys:
            self.keyboard.release(special_keys[key_str.lower()])
        else:
            self.keyboard.release(key_str)

    def execute_action(self, action, double=False):
        if action["type"] == "click":
            data = action["data"]
            if data["button"] == "Aucun":
                return
            self.mouse.position = (data["x"], data["y"])
            time.sleep(0.05)
            btn = {"Gauche": Button.left, "Droit": Button.right,
                   "Milieu": Button.middle}[data["button"]]
            self.mouse.click(btn, 2 if double else 1)
        elif action["type"] == "key":
            key_str = action["data"]["key"]
            try:
                special_keys = {
                    "space": Key.space, "enter": Key.enter, "tab": Key.tab,
                    "escape": Key.esc, "esc": Key.esc, "backspace": Key.backspace,
                    "delete": Key.delete, "up": Key.up, "down": Key.down,
                    "left": Key.left, "right": Key.right,
                    "ctrl_l": Key.ctrl_l, "ctrl_r": Key.ctrl_r,
                    "alt_l": Key.alt_l, "alt_r": Key.alt_r,
                    "shift_l": Key.shift_l, "shift_r": Key.shift_r,
                    "f1": Key.f1, "f2": Key.f2, "f3": Key.f3, "f4": Key.f4,
                    "f5": Key.f5, "f6": Key.f6, "f7": Key.f7, "f8": Key.f8,
                    "f9": Key.f9, "f10": Key.f10, "f11": Key.f11, "f12": Key.f12,
                    "home": Key.home, "end": Key.end,
                    "page_up": Key.page_up, "page_down": Key.page_down,
                    "insert": Key.insert, "caps_lock": Key.caps_lock,
                    "num_lock": Key.num_lock, "scroll_lock": Key.scroll_lock
                }
                if key_str.lower() in special_keys:
                    self.keyboard.press(special_keys[key_str.lower()])
                    self.keyboard.release(special_keys[key_str.lower()])
                else:
                    self.keyboard.press(key_str)
                    self.keyboard.release(key_str)
            except Exception as e:
                print(f"Erreur touche: {e}")
        elif action["type"] == "scroll":
            data = action["data"]
            dy = data["amount"] if data["direction"] == "Haut" else -data["amount"]
            self.mouse.scroll(0, dy)

    # --------------------------------------------------------
    #  IMAGE SEARCH (fenêtre séparée)
    # --------------------------------------------------------
    IS_BG, IS_TEXT, IS_MUTED = "#1e1e2e", "#cdd6f4", "#a6adc8"
    IS_GREEN, IS_YELLOW, IS_CYAN = "#a6e3a1", "#f9e2af", "#89dceb"
    IS_FIELD, IS_BORDER = "#181825", "#45475a"

    def _img_win_alive(self):
        try:
            return self.img_win is not None and self.img_win.winfo_exists()
        except Exception:
            return False

    def open_image_search(self):
        if not IMG_DEPS_OK:
            messagebox.showerror(
                "Dépendances manquantes",
                "Installe les modules requis :\n\n"
                "pip install opencv-python numpy mss pillow\n\n"
                f"({IMG_IMPORT_ERROR})")
            return
        if self._img_win_alive():
            self.img_win.deiconify()
            self.img_win.lift()
            return

        win = tk.Toplevel(self.root)
        self.img_win = win
        win.title("🎯 Recherche d'image — AutoClicker Pro")
        win.geometry("800x640")
        win.resizable(False, False)
        win.configure(bg=self.IS_BG)
        win.protocol("WM_DELETE_WINDOW", self.close_image_search)

        # Variables
        self.img_path_var = tk.StringVar(value="")
        self.img_conf_var = tk.StringVar(value="0.80")
        self.img_scan_var = tk.StringVar(value="1.00")
        self.img_cool_var = tk.StringVar(value="2.00")
        self.img_gray_var = tk.BooleanVar(value=True)
        self.img_return_var = tk.BooleanVar(value=True)
        self.img_monitor_var = tk.StringVar()
        self.img_region = None  # (left, top, largeur, hauteur) absolu
        self.img_photo = None

        main = ttk.Frame(win, padding=15)
        main.pack(fill="both", expand=True)

        ttk.Label(main, text="🎯 Recherche d'image", style="Header.TLabel").pack(pady=(0, 2))
        ttk.Label(main, text="Capture, colle (Ctrl+V) ou parcours une image cible, "
                  "puis choisis un moniteur ou une zone").pack(pady=(0, 8))

        # --- Image cible ---
        frame_tpl = ttk.LabelFrame(main, text=" Image cible ", padding=10)
        frame_tpl.pack(fill="x", pady=5)

        row = ttk.Frame(frame_tpl); row.pack(fill="x", pady=(0, 6))
        ent = ttk.Entry(row, textvariable=self.img_path_var)
        ent.pack(side="left", fill="x", expand=True, padx=(0, 5))
        ent.bind("<Return>", lambda e: self._img_load_template())
        ent.bind("<FocusOut>", lambda e: self._img_load_template())
        ttk.Button(row, text="✂️ Capturer", command=self.img_snip).pack(side="left", padx=2)
        ttk.Button(row, text="📋 Coller", command=self.img_paste).pack(side="left", padx=2)
        ttk.Button(row, text="📂 Parcourir", command=self.img_browse).pack(side="left", padx=2)

        prev = tk.Frame(frame_tpl, bg=self.IS_FIELD, height=90,
                        highlightthickness=1, highlightbackground=self.IS_BORDER)
        prev.pack(fill="x"); prev.pack_propagate(False)
        self.img_preview_lbl = tk.Label(prev, text="Aucune image", bg=self.IS_FIELD,
                                        fg=self.IS_MUTED, font=("Segoe UI", 10))
        self.img_preview_lbl.pack(side="left", expand=True)
        self.img_size_lbl = tk.Label(prev, text="", bg=self.IS_FIELD, fg=self.IS_CYAN,
                                     font=("Segoe UI", 10, "bold"))
        self.img_size_lbl.pack(side="right", padx=14)

        # --- Paramètres + télémétrie ---
        mid = ttk.Frame(main); mid.pack(fill="x", pady=5)

        frame_par = ttk.LabelFrame(mid, text=" Paramètres de détection ", padding=10)
        frame_par.pack(side="left", fill="both", expand=True, padx=(0, 6))

        r1 = ttk.Frame(frame_par); r1.pack(fill="x", pady=3)
        ttk.Label(r1, text="Moniteur cible :").pack(side="left")
        self.img_monitor_combo = ttk.Combobox(r1, textvariable=self.img_monitor_var,
                                              state="readonly", width=26)
        self.img_monitor_combo.pack(side="left", padx=5)
        self.img_monitor_combo.bind("<<ComboboxSelected>>", lambda e: self._img_reset_region())
        ttk.Button(r1, text="🔄", width=3,
                   command=self._img_refresh_monitors).pack(side="left")
        self._img_refresh_monitors()

        r2 = ttk.Frame(frame_par); r2.pack(fill="x", pady=3)
        ttk.Label(r2, text="Zone de recherche :").pack(side="left")
        self.img_region_lbl = tk.Label(r2, text="Moniteur entier", bg=self.IS_BG,
                                       fg=self.IS_CYAN, font=("Segoe UI", 10, "bold"),
                                       cursor="hand2")
        self.img_region_lbl.pack(side="left", padx=8)
        self.img_region_lbl.bind("<Button-1>", lambda e: self._img_reset_region())
        ttk.Button(r2, text="📐 Définir la zone",
                   command=self.img_set_region).pack(side="right")

        r3 = ttk.Frame(frame_par); r3.pack(fill="x", pady=3)
        for label, var, lo, hi, inc in (("Confiance :", self.img_conf_var, 0.10, 1.00, 0.01),
                                        ("Scan (s) :", self.img_scan_var, 0.05, 60, 0.05),
                                        ("Pause (s) :", self.img_cool_var, 0.0, 600, 0.1)):
            ttk.Label(r3, text=label).pack(side="left")
            ttk.Spinbox(r3, textvariable=var, from_=lo, to=hi, increment=inc, width=6,
                        format="%.2f").pack(side="left", padx=(4, 12))

        ttk.Checkbutton(frame_par, variable=self.img_gray_var,
                        text="Niveaux de gris (3× plus rapide, tolère les variations de couleur)"
                        ).pack(anchor="w", pady=2)
        ttk.Checkbutton(frame_par, variable=self.img_return_var,
                        text="Ramener la souris à sa position d'origine après le clic"
                        ).pack(anchor="w", pady=2)

        frame_tel = ttk.LabelFrame(mid, text=" Télémétrie en direct ", padding=10)
        frame_tel.pack(side="left", fill="y")
        self.img_conf_lbl = tk.Label(frame_tel, text="Dernière confiance : --", bg=self.IS_BG,
                                     fg=self.IS_GREEN, font=("Segoe UI", 10, "bold"),
                                     wraplength=180)
        self.img_conf_lbl.pack(pady=(4, 8))
        self.img_bar = tk.Canvas(frame_tel, width=170, height=16, bg=self.IS_FIELD,
                                 highlightthickness=1, highlightbackground=self.IS_BORDER)
        self.img_bar.pack()
        self.img_bar_fill = self.img_bar.create_rectangle(0, 0, 0, 16,
                                                          fill=self.IS_GREEN, width=0)
        self.img_tele_lbl = tk.Label(frame_tel, text="En attente", bg=self.IS_BG,
                                     fg=self.IS_MUTED, font=("Segoe UI", 9), wraplength=180)
        self.img_tele_lbl.pack(pady=8)
        self.img_clicks_lbl = tk.Label(frame_tel, text="Clics : 0", bg=self.IS_BG,
                                       fg=self.IS_MUTED, font=("Segoe UI", 9))
        self.img_clicks_lbl.pack()

        # --- Bouton principal + statut ---
        self.img_btn_start = ttk.Button(main, text="▶ LANCER LA RECHERCHE  (F6)",
                                        command=self.img_toggle_search)
        self.img_btn_start.pack(fill="x", padx=5, pady=10, ipady=6)
        self.img_status_lbl = tk.Label(main, text="⏸️ En attente...", bg=self.IS_BG,
                                       fg=self.IS_YELLOW, font=("Segoe UI", 11, "bold"))
        self.img_status_lbl.pack()
        ttk.Label(main, text="F6 : lancer / arrêter (quand cette fenêtre est ouverte)",
                  foreground=self.IS_CYAN).pack(pady=(4, 0))

        # Les paramètres sont relus en direct par la recherche en cours
        for v in (self.img_path_var, self.img_conf_var, self.img_scan_var, self.img_cool_var,
                  self.img_gray_var, self.img_return_var, self.img_monitor_var):
            v.trace_add("write", self._img_sync_live)
        self._img_sync_live()

        win.bind("<Control-v>", lambda e: self.img_paste())

    def close_image_search(self):
        self.img_running = False
        try:
            self.img_win.destroy()
        except Exception:
            pass
        self.img_win = None

    # ---- moniteurs / région ----
    def _img_refresh_monitors(self):
        try:
            with mss.mss() as sct:
                mons = sct.monitors
            self.img_monitors = [dict(m) for m in mons]
        except Exception:
            self.img_monitors = []
        names = []
        for i, m in enumerate(self.img_monitors):
            label = "Tous les moniteurs" if i == 0 else f"Moniteur {i}"
            names.append(f"{label} ({m['width']}×{m['height']})")
        self.img_monitor_combo["values"] = names
        if names:
            cur = self.img_monitor_var.get()
            self.img_monitor_var.set(cur if cur in names else names[0])

    def _img_reset_region(self):
        self.img_region = None
        self.img_region_lbl.config(text="Moniteur entier")
        self._img_sync_live()

    def _img_pick_rect(self, callback, owner=None):
        """Overlay plein écran : l'utilisateur trace un rectangle (Échap = annuler).
        callback(rect, crop) : rect = (left, top, w, h) en pixels écran physiques,
        crop = image PIL découpée dans la capture prise AVANT l'overlay.
        callback(None, None) si annulé."""
        import ctypes
        from ctypes import wintypes
        owner = owner or self.img_win
        user32, old_ctx = None, None
        if os.name == "nt":
            try:
                user32 = ctypes.windll.user32
                user32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p
                user32.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
                # Per-monitor v2 : coordonnées physiques, comme mss
                old_ctx = user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
            except Exception:
                old_ctx = None

        def restore_ctx():
            if user32 is not None and old_ctx:
                try:
                    user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(old_ctx))
                except Exception:
                    pass

        # Cache les fenêtres et laisse Windows les redessiner avant la capture
        self.root.withdraw(); owner.withdraw()
        for _ in range(3):
            self.root.update()
            time.sleep(0.2)
        try:
            with mss.mss() as sct:
                mon = dict(sct.monitors[0])
                shot = sct.grab(mon)
            img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        except Exception as e:
            restore_ctx()
            self.root.deiconify(); owner.deiconify()
            messagebox.showerror("Erreur", f"Capture impossible : {e}")
            return callback(None, None)

        L, T, W, H = mon["left"], mon["top"], img.width, img.height
        ov = tk.Toplevel(self.root)
        ov.overrideredirect(True)
        ov.geometry(f"{W}x{H}+{L}+{T}")
        ov.attributes("-topmost", True)
        cv = tk.Canvas(ov, width=W, height=H, highlightthickness=0, bd=0, cursor="crosshair")
        cv.pack()
        ov.update()
        cw, ch = max(1, cv.winfo_width()), max(1, cv.winfo_height())
        sx, sy = W / cw, H / ch   # = 1 si la fenêtre fait bien la taille de l'écran
        photo = ImageTk.PhotoImage(img if (cw, ch) == (W, H) else img.resize((cw, ch)))
        cv.create_image(0, 0, image=photo, anchor="nw")
        cv.create_text(cw // 2, 30, fill="#f9e2af", font=("Segoe UI", 14, "bold"),
                       text="Trace un rectangle — Échap pour annuler")
        state = {"p0": (0, 0), "c0": (0, 0), "rect": None}

        def phys(e):
            # Position réelle du curseur, dans le même repère que mss
            if user32 is not None:
                try:
                    pt = wintypes.POINT()
                    user32.GetCursorPos(ctypes.byref(pt))
                    return pt.x, pt.y
                except Exception:
                    pass
            return L + int(e.x * sx), T + int(e.y * sy)

        def finish(res, crop=None):
            ov.destroy()
            restore_ctx()
            self.root.deiconify(); owner.deiconify()
            owner.update_idletasks()
            callback(res, crop)

        def press(e):
            state["p0"] = phys(e)
            state["c0"] = (e.x, e.y)
            state["rect"] = cv.create_rectangle(e.x, e.y, e.x, e.y,
                                                outline="#f38ba8", width=2)

        def drag(e):
            cv.coords(state["rect"], state["c0"][0], state["c0"][1], e.x, e.y)

        def release(e):
            p1 = phys(e)
            x0, x1 = sorted((state["p0"][0], p1[0]))
            y0, y1 = sorted((state["p0"][1], p1[1]))
            x0, y0 = max(L, x0), max(T, y0)
            x1, y1 = min(L + W, x1), min(T + H, y1)
            if x1 - x0 < 4 or y1 - y0 < 4:
                return finish(None)
            crop = img.crop((x0 - L, y0 - T, x1 - L, y1 - T))
            finish((x0, y0, x1 - x0, y1 - y0), crop)

        cv.bind("<ButtonPress-1>", press)
        cv.bind("<B1-Motion>", drag)
        cv.bind("<ButtonRelease-1>", release)
        ov.bind("<Escape>", lambda e: finish(None))
        ov.focus_force()
        ov._photo = photo  # garder la référence

    def img_set_region(self):
        def done(rect, crop=None):
            if rect:
                self.img_region = rect
                l, t, w, h = rect
                self.img_region_lbl.config(text=f"Zone {w}×{h} en ({l},{t})")
                self._img_sync_live()
        self._img_pick_rect(done)

    # ---- image cible ----
    def _img_save_and_set(self, pil_img, prefix):
        folder = os.path.join("assets", "screenshots")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"{prefix}_{int(time.time() * 1000)}.png")
        pil_img.convert("RGB").save(path)
        self.img_path_var.set(path)
        self._img_load_template()

    def img_snip(self):
        def done(rect, crop=None):
            if not rect or crop is None:
                return
            self._img_save_and_set(crop, "snip")
        self._img_pick_rect(done)

    def img_paste(self):
        try:
            data = ImageGrab.grabclipboard()
        except Exception as e:
            messagebox.showerror("Erreur", f"Presse-papiers illisible : {e}")
            return
        if isinstance(data, Image.Image):
            self._img_save_and_set(data, "paste")
        elif isinstance(data, list) and data and os.path.isfile(data[0]):
            self.img_path_var.set(data[0])
            self._img_load_template()
        else:
            messagebox.showinfo("Info", "Aucune image dans le presse-papiers.")

    def img_browse(self):
        path = filedialog.askopenfilename(
            parent=self.img_win, title="Image cible",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.webp"), ("Tous", "*.*")])
        if path:
            self.img_path_var.set(path)
            self._img_load_template()

    def _img_read_template(self, path):
        data = np.fromfile(path, dtype=np.uint8)
        return cv2.imdecode(data, cv2.IMREAD_COLOR)

    def _img_load_template(self):
        path = self.img_path_var.get().strip()
        if not path or not os.path.isfile(path):
            self.img_preview_lbl.config(image="", text="Aucune image")
            self.img_size_lbl.config(text="")
            self.img_photo = None
            return False
        try:
            im = Image.open(path).convert("RGB")
        except Exception:
            self.img_preview_lbl.config(image="", text="Image illisible")
            self.img_size_lbl.config(text="")
            return False
        self.img_size_lbl.config(text=f"{im.width} × {im.height} px")
        thumb = im.copy(); thumb.thumbnail((380, 76))
        self.img_photo = ImageTk.PhotoImage(thumb)
        self.img_preview_lbl.config(image=self.img_photo, text="")
        return True

    # ---- recherche ----
    img_run_id = 0
    img_live = None

    def _img_sync_live(self, *args):
        """Copie les réglages de l'UI dans un dict lu par le thread de recherche."""
        if not self._img_win_alive():
            return
        live = dict(self.img_live or {})
        try:
            live["path"] = self.img_path_var.get().strip()
            live["gray"] = bool(self.img_gray_var.get())
            live["back"] = bool(self.img_return_var.get())
        except tk.TclError:
            pass
        for key, var, ok in (("conf", self.img_conf_var, lambda x: 0 < x <= 1),
                             ("scan", self.img_scan_var, lambda x: x > 0),
                             ("cool", self.img_cool_var, lambda x: x >= 0)):
            try:
                val = float(var.get().replace(",", "."))
                if ok(val):
                    live[key] = val
            except (ValueError, tk.TclError):
                pass
        try:
            if self.img_region:
                l, t, w, h = self.img_region
                live["region"] = {"left": l, "top": t, "width": w, "height": h}
            else:
                idx = max(0, self.img_monitor_combo.current())
                if idx < len(self.img_monitors):
                    live["region"] = dict(self.img_monitors[idx])
        except Exception:
            pass
        self.img_live = live

    def img_toggle_search(self):
        if not self._img_win_alive():
            return
        if self.img_running:
            self.img_running = False
            return
        if not self._img_load_template():
            messagebox.showerror("Erreur", "Choisis d'abord une image cible valide.")
            return
        try:
            conf = float(self.img_conf_var.get().replace(",", "."))
            scan = float(self.img_scan_var.get().replace(",", "."))
            cool = float(self.img_cool_var.get().replace(",", "."))
            if not (0 < conf <= 1) or scan <= 0 or cool < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Erreur", "Confiance (0-1), Scan (>0) ou Pause (≥0) invalide.")
            return
        try:
            if self._img_read_template(self.img_path_var.get().strip()) is None:
                raise ValueError("décodage impossible")
        except Exception as e:
            messagebox.showerror("Erreur", f"Image cible illisible : {e}")
            return
        self._img_sync_live()
        if not (self.img_live or {}).get("region"):
            messagebox.showerror("Erreur", "Aucun moniteur détecté.")
            return

        self.img_run_id += 1
        rid = self.img_run_id
        self.img_running = True
        self.img_clicks = 0
        self.img_btn_start.config(text="⏸ ARRÊTER LA RECHERCHE  (F6)")
        self.img_status_lbl.config(text="🔥 Recherche en cours...", fg=self.IS_GREEN)
        self.img_thread = threading.Thread(target=self._img_search_loop,
                                           args=(rid,), daemon=True)
        self.img_thread.start()

    def _img_wait(self, seconds, rid):
        end = time.time() + seconds
        while self.img_running and self.img_run_id == rid and time.time() < end:
            time.sleep(0.02)

    def _img_ui(self, fn):
        try:
            self.root.after(0, fn)
        except Exception:
            pass

    def _img_set_telemetry(self, conf, text, ok):
        def upd():
            if not self._img_win_alive():
                return
            color = self.IS_GREEN if ok else self.IS_YELLOW
            self.img_conf_lbl.config(text=f"Dernière confiance : {conf:.2f}", fg=color)
            self.img_bar.itemconfig(self.img_bar_fill, fill=color)
            self.img_bar.coords(self.img_bar_fill, 0, 0, int(170 * max(0, min(1, conf))), 16)
            self.img_tele_lbl.config(text=text)
            self.img_clicks_lbl.config(text=f"Clics : {self.img_clicks}")
        self._img_ui(upd)

    def _img_search_loop(self, rid):
        cache = {"key": None, "tpl": None}
        alive = lambda: self.img_running and self.img_run_id == rid
        try:
            with mss.mss() as sct:
                while alive():
                    p = self.img_live
                    # Recharge l'image si le chemin, le fichier ou le mode ont changé
                    try:
                        mtime = os.path.getmtime(p["path"])
                    except OSError:
                        mtime = None
                    key = (p["path"], p["gray"], mtime)
                    if key != cache["key"]:
                        tpl = None
                        if mtime is not None:
                            try:
                                tpl = self._img_read_template(p["path"])
                            except Exception:
                                tpl = None
                        if tpl is not None and p["gray"]:
                            tpl = cv2.cvtColor(tpl, cv2.COLOR_BGR2GRAY)
                        cache = {"key": key if tpl is not None else None, "tpl": tpl}
                    tpl = cache["tpl"]
                    if tpl is None:
                        self._img_set_telemetry(0, "Image cible invalide", False)
                        self._img_wait(p["scan"], rid)
                        continue
                    th, tw = tpl.shape[:2]
                    region = p["region"]
                    shot = np.array(sct.grab(region))[:, :, :3]
                    if shot.shape[0] < th or shot.shape[1] < tw:
                        self._img_set_telemetry(0, "Image plus grande que la zone", False)
                        self._img_wait(p["scan"], rid)
                        continue
                    hay = cv2.cvtColor(shot, cv2.COLOR_BGR2GRAY) if p["gray"] else shot
                    res = cv2.matchTemplate(hay, tpl, cv2.TM_CCOEFF_NORMED)
                    _, best, _, loc = cv2.minMaxLoc(res)
                    if best >= p["conf"]:
                        cx = region["left"] + loc[0] + tw // 2
                        cy = region["top"] + loc[1] + th // 2
                        orig = self.mouse.position
                        self.mouse.position = (cx, cy)
                        time.sleep(0.05)
                        self.mouse.click(Button.left, 1)
                        if p["back"]:
                            time.sleep(0.05)
                            self.mouse.position = orig
                        self.img_clicks += 1
                        self._img_set_telemetry(best, "Cible trouvée et cliquée ! [" + os.path.basename(p["path"]) + "]", True)
                        self._img_wait(p["cool"], rid)
                    else:
                        self._img_set_telemetry(best, "Recherche… [" + os.path.basename(p["path"]) + "]", False)
                        self._img_wait(p["scan"], rid)
        except Exception as e:
            self._img_ui(lambda: messagebox.showerror("Erreur recherche", str(e)))
        finally:
            if self.img_run_id == rid:
                self.img_running = False

                def reset():
                    if self._img_win_alive():
                        self.img_btn_start.config(text="▶ LANCER LA RECHERCHE  (F6)")
                        self.img_status_lbl.config(text="⏸️ En attente...", fg=self.IS_YELLOW)
                self._img_ui(reset)

    # --------------------------------------------------------
    #  WORKFLOW BUILDER (fenêtre séparée)
    # --------------------------------------------------------
    wf_win = None
    wf_running = False
    wf_steps = None
    wf_edit_idx = None
    WF_GEMINI_MODEL = "gemini-2.5-flash"
    WF_TYPES = [("wait_image", "Attendre une image"),
                ("click_image", "Cliquer sur une image"),
                ("delay", "Délai"),
                ("type_text", "Saisir du texte"),
                ("key", "Appuyer sur une touche"),
                ("ai", "Action IA (Gemini)")]

    def _wf_win_alive(self):
        try:
            return self.wf_win is not None and self.wf_win.winfo_exists()
        except Exception:
            return False

    def _f6_dispatch(self):
        """F6 : cible la fenêtre active (Workflow / Image Search), sinon le clicker normal."""
        try:
            w = self.root.focus_displayof()
            top = w.winfo_toplevel() if w else None
        except Exception:
            top = None
        wf, im = self._wf_win_alive(), self._img_win_alive()
        if wf and top is self.wf_win:
            self.wf_toggle_run()
        elif im and top is self.img_win:
            self.img_toggle_search()
        elif self.wf_running:
            self.wf_toggle_run()
        elif self.img_running:
            self.img_toggle_search()
        elif wf:
            self.wf_toggle_run()
        elif im:
            self.img_toggle_search()
        else:
            self.toggle_clicking()

    def open_workflow_builder(self):
        if not IMG_DEPS_OK:
            messagebox.showerror(
                "Dépendances manquantes",
                "Installe les modules requis :\n\n"
                "pip install opencv-python numpy mss pillow\n\n"
                f"({IMG_IMPORT_ERROR})")
            return
        if self._wf_win_alive():
            self.wf_win.deiconify()
            self.wf_win.lift()
            return
        if self.wf_steps is None:
            self.wf_steps = []
        self.wf_edit_idx = None

        win = tk.Toplevel(self.root)
        self.wf_win = win
        win.title("🧩 Workflow Builder — AutoClicker Pro")
        win.geometry("1020x760")
        win.resizable(False, False)
        win.configure(bg=self.IS_BG)
        win.protocol("WM_DELETE_WINDOW", self.close_workflow_builder)

        self.wf_path_var = tk.StringVar()
        self.wf_timeout_var = tk.StringVar(value="10")
        self.wf_conf_var = tk.StringVar(value="0.80")
        self.wf_return_var = tk.BooleanVar(value=True)
        self.wf_monitor_var = tk.StringVar()
        self.wf_delay_var = tk.StringVar(value="500")
        self.wf_text_var = tk.StringVar()
        self.wf_key_var = tk.StringVar()
        self.wf_ai_var = tk.StringVar()
        self.wf_ai_max_var = tk.StringVar(value="3")
        self.wf_api_var = tk.StringVar()
        self.wf_repeat_var = tk.StringVar(value="1")
        self.wf_type_var = tk.StringVar(value=self.WF_TYPES[0][1])
        self.wf_photo = None

        main = ttk.Frame(win, padding=15)
        main.pack(fill="both", expand=True)
        ttk.Label(main, text="🧩 Workflow Builder", style="Header.TLabel").pack(pady=(0, 8))

        body = ttk.Frame(main); body.pack(fill="both", expand=True)

        # ---------- Playlist ----------
        left = ttk.LabelFrame(body, text=" Playlist du flux ", padding=10)
        left.pack(side="left", fill="both", expand=True, padx=(0, 6))

        top = ttk.Frame(left); top.pack(fill="x", pady=(0, 5))
        ttk.Label(top, text="Double-clic sur une étape pour la modifier").pack(side="left")
        self.wf_count_lbl = tk.Label(top, text="0 étape", bg=self.IS_BG, fg=self.IS_CYAN,
                                     font=("Segoe UI", 10, "bold"))
        self.wf_count_lbl.pack(side="right")

        lf = ttk.Frame(left); lf.pack(fill="both", expand=True)
        sb = ttk.Scrollbar(lf, orient="vertical")
        self.wf_list = tk.Listbox(lf, bg=self.IS_FIELD, fg=self.IS_TEXT, font=("Segoe UI", 10),
                                  selectbackground="#89b4fa", selectforeground="#1e1e2e",
                                  activestyle="none", exportselection=False, relief="flat",
                                  highlightthickness=1, highlightbackground=self.IS_BORDER,
                                  yscrollcommand=sb.set)
        sb.config(command=self.wf_list.yview)
        sb.pack(side="right", fill="y")
        self.wf_list.pack(side="left", fill="both", expand=True)
        self.wf_list.bind("<Double-Button-1>", lambda e: self.wf_edit_selected())

        b1 = ttk.Frame(left); b1.pack(fill="x", pady=(8, 3))
        for text, cmd in (("⬆ Monter", lambda: self.wf_move(-1)),
                          ("⬇ Descendre", lambda: self.wf_move(1)),
                          ("🗑️ Supprimer", self.wf_delete)):
            ttk.Button(b1, text=text, command=cmd).pack(side="left", expand=True,
                                                         fill="x", padx=2)
        b2 = ttk.Frame(left); b2.pack(fill="x", pady=3)
        ttk.Button(b2, text="💾 Sauver le flux", command=self.wf_save).pack(
            side="left", expand=True, fill="x", padx=2)
        ttk.Button(b2, text="📂 Charger un flux", command=self.wf_load).pack(
            side="left", expand=True, fill="x", padx=2)

        b3 = ttk.Frame(left); b3.pack(fill="x", pady=(8, 0))
        ttk.Label(b3, text="Répétitions : ×").pack(side="left")
        ttk.Spinbox(b3, from_=1, to=9999, textvariable=self.wf_repeat_var,
                    width=6).pack(side="left", padx=(2, 8))
        self.wf_btn_run = ttk.Button(b3, text="▶ LANCER LE FLUX  (F6)",
                                     command=self.wf_toggle_run)
        self.wf_btn_run.pack(side="left", expand=True, fill="x", ipady=6)

        # ---------- Éditeur ----------
        right = ttk.LabelFrame(body, text=" Éditeur d'action ", padding=10)
        right.pack(side="left", fill="both", expand=True)

        ttk.Label(right, text="Type d'action :").pack(anchor="w")
        self.wf_type_combo = ttk.Combobox(right, textvariable=self.wf_type_var,
                                          values=[n for _, n in self.WF_TYPES],
                                          state="readonly")
        self.wf_type_combo.pack(fill="x", pady=(2, 8))
        self.wf_type_combo.bind("<<ComboboxSelected>>", lambda e: self._wf_on_type_change())

        self.wf_params = ttk.Frame(right)
        self.wf_params.pack(fill="x")

        # -- image --
        f = ttk.Frame(self.wf_params); self.wf_f_img = f
        for c in range(3):
            f.columnconfigure(c, weight=1)
        ttk.Label(f, text="Image cible (capturer, coller ou parcourir) :").grid(
            row=0, column=0, columnspan=3, sticky="w")
        ent = ttk.Entry(f, textvariable=self.wf_path_var)
        ent.grid(row=1, column=0, columnspan=3, sticky="ew", pady=3)
        ent.bind("<Return>", lambda e: self._wf_load_preview())
        ent.bind("<FocusOut>", lambda e: self._wf_load_preview())
        ttk.Button(f, text="✂️ Capturer", command=self.wf_snip).grid(row=2, column=0, sticky="ew", padx=2)
        ttk.Button(f, text="📋 Coller", command=self.wf_paste).grid(row=2, column=1, sticky="ew", padx=2)
        ttk.Button(f, text="📂 Parcourir", command=self.wf_browse).grid(row=2, column=2, sticky="ew", padx=2)
        prev = tk.Frame(f, bg=self.IS_FIELD, height=64, highlightthickness=1,
                        highlightbackground=self.IS_BORDER)
        prev.grid(row=3, column=0, columnspan=3, sticky="ew", pady=6)
        prev.pack_propagate(False)
        self.wf_prev_lbl = tk.Label(prev, text="Aucune image sélectionnée", bg=self.IS_FIELD,
                                    fg=self.IS_MUTED, font=("Segoe UI", 9))
        self.wf_prev_lbl.pack(expand=True)
        mrow = ttk.Frame(f); mrow.grid(row=4, column=0, columnspan=3, sticky="ew", pady=2)
        ttk.Label(mrow, text="Moniteur cible :").pack(side="left")
        self.wf_monitor_combo = ttk.Combobox(mrow, textvariable=self.wf_monitor_var,
                                             state="readonly", width=24)
        self.wf_monitor_combo.pack(side="left", padx=5)
        ttk.Button(mrow, text="🔄", width=3,
                   command=self._wf_refresh_monitors).pack(side="left")
        trow = ttk.Frame(f); trow.grid(row=5, column=0, columnspan=3, sticky="ew", pady=2)
        ttk.Label(trow, text="Délai max (s) :").pack(side="left")
        ttk.Spinbox(trow, from_=0, to=3600, increment=1, textvariable=self.wf_timeout_var,
                    width=6).pack(side="left", padx=(4, 14))
        ttk.Label(trow, text="Confiance :").pack(side="left")
        ttk.Spinbox(trow, from_=0.10, to=1.00, increment=0.01, format="%.2f",
                    textvariable=self.wf_conf_var, width=6).pack(side="left", padx=4)
        self.wf_ret_chk = ttk.Checkbutton(
            f, variable=self.wf_return_var,
            text="Ramener la souris à sa position d'origine après le clic")
        self.wf_ret_chk.grid(row=6, column=0, columnspan=3, sticky="w", pady=2)
        self._wf_refresh_monitors()

        # -- délai --
        f = ttk.Frame(self.wf_params); self.wf_f_delay = f
        ttk.Label(f, text="Durée (ms) :").pack(side="left")
        ttk.Spinbox(f, from_=0, to=3600000, increment=100, textvariable=self.wf_delay_var,
                    width=10).pack(side="left", padx=6)

        # -- texte --
        f = ttk.Frame(self.wf_params); self.wf_f_text = f
        ttk.Label(f, text="Texte à saisir :").pack(anchor="w")
        ttk.Entry(f, textvariable=self.wf_text_var).pack(fill="x", pady=3)

        # -- touche --
        f = ttk.Frame(self.wf_params); self.wf_f_key = f
        ttk.Label(f, text="Touche ou combinaison (ex : enter, ctrl+c) :").pack(anchor="w")
        kr = ttk.Frame(f); kr.pack(fill="x", pady=3)
        ttk.Entry(kr, textvariable=self.wf_key_var).pack(side="left", fill="x",
                                                          expand=True, padx=(0, 5))
        ttk.Button(kr, text="🎹 Capturer", command=self._wf_capture_key).pack(side="left")

        # -- IA --
        f = ttk.Frame(self.wf_params); self.wf_f_ai = f
        ttk.Label(f, text="Instruction pour l'IA :").pack(anchor="w")
        ttk.Entry(f, textvariable=self.wf_ai_var).pack(fill="x", pady=3)
        ar = ttk.Frame(f); ar.pack(fill="x", pady=2)
        ttk.Label(ar, text="Étapes max :").pack(side="left")
        ttk.Spinbox(ar, from_=1, to=20, textvariable=self.wf_ai_max_var,
                    width=5).pack(side="left", padx=6)
        ttk.Label(f, text="L'IA reçoit une capture du moniteur principal.",
                  foreground=self.IS_MUTED).pack(anchor="w", pady=(4, 0))

        row_add = ttk.Frame(right); row_add.pack(fill="x", pady=(12, 8))
        self.wf_btn_add = ttk.Button(row_add, text="➕ AJOUTER L'ÉTAPE", command=self.wf_add_step)
        self.wf_btn_add.pack(side="left", expand=True, fill="x", ipady=6)
        self.wf_btn_cancel = ttk.Button(row_add, text="✖ ANNULER", command=self.wf_cancel_edit)

        frame_api = ttk.LabelFrame(right, text=" 🔑 Clé API Gemini (actions IA) ", padding=8)
        frame_api.pack(fill="x", side="bottom")
        ttk.Entry(frame_api, textvariable=self.wf_api_var, show="•").pack(fill="x")
        ttk.Label(frame_api, text="Gardée en mémoire uniquement (jamais sauvegardée).",
                  foreground=self.IS_MUTED).pack(anchor="w", pady=(3, 0))

        # ---------- Statut ----------
        self.wf_status_lbl = tk.Label(main, text="⏸️ En attente...", bg=self.IS_BG,
                                      fg=self.IS_YELLOW, font=("Segoe UI", 11, "bold"))
        self.wf_status_lbl.pack(pady=(8, 0))
        ttk.Label(main, text="F6 : lancer / arrêter le flux (quand cette fenêtre est ouverte)",
                  foreground=self.IS_CYAN).pack()

        self._wf_on_type_change()
        self._wf_refresh()

    def close_workflow_builder(self):
        self.wf_running = False
        try:
            self.wf_win.destroy()
        except Exception:
            pass
        self.wf_win = None

    # ---- éditeur ----
    def _wf_cur_type(self):
        i = self.wf_type_combo.current()
        return self.WF_TYPES[i if i >= 0 else 0][0]

    def _wf_on_type_change(self):
        t = self._wf_cur_type()
        for fr in (self.wf_f_img, self.wf_f_delay, self.wf_f_text, self.wf_f_key, self.wf_f_ai):
            fr.pack_forget()
        fr = {"wait_image": self.wf_f_img, "click_image": self.wf_f_img,
              "delay": self.wf_f_delay, "type_text": self.wf_f_text,
              "key": self.wf_f_key, "ai": self.wf_f_ai}[t]
        fr.pack(fill="x")
        if t == "click_image":
            self.wf_ret_chk.grid()
        else:
            self.wf_ret_chk.grid_remove()

    def _wf_refresh_monitors(self):
        try:
            with mss.mss() as sct:
                self.wf_monitors = [dict(m) for m in sct.monitors]
        except Exception:
            self.wf_monitors = []
        names = [f"{'Tous les moniteurs' if i == 0 else f'Moniteur {i}'} ({m['width']}×{m['height']})"
                 for i, m in enumerate(self.wf_monitors)]
        self.wf_monitor_combo["values"] = names
        if names:
            cur = self.wf_monitor_var.get()
            self.wf_monitor_var.set(cur if cur in names else names[0])

    def _wf_load_preview(self):
        path = self.wf_path_var.get().strip()
        if path and os.path.isfile(path):
            try:
                th = Image.open(path).convert("RGB")
                th.thumbnail((260, 56))
                self.wf_photo = ImageTk.PhotoImage(th)
                self.wf_prev_lbl.config(image=self.wf_photo, text="")
                return True
            except Exception:
                pass
        self.wf_photo = None
        self.wf_prev_lbl.config(image="", text="Aucune image sélectionnée")
        return False

    def wf_snip(self):
        def done(rect, crop=None):
            if not rect or crop is None:
                return
            self._wf_save_image(crop, "wf")
        self._img_pick_rect(done, owner=self.wf_win)

    def _wf_save_image(self, pil_img, prefix):
        folder = os.path.join("assets", "screenshots")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"{prefix}_{int(time.time() * 1000)}.png")
        pil_img.convert("RGB").save(path)
        self.wf_path_var.set(path)
        self._wf_load_preview()

    def wf_paste(self):
        try:
            data = ImageGrab.grabclipboard()
        except Exception as e:
            messagebox.showerror("Erreur", f"Presse-papiers illisible : {e}")
            return
        if isinstance(data, Image.Image):
            self._wf_save_image(data, "wfpaste")
        elif isinstance(data, list) and data and os.path.isfile(data[0]):
            self.wf_path_var.set(data[0])
            self._wf_load_preview()
        else:
            messagebox.showinfo("Info", "Aucune image dans le presse-papiers.")

    def wf_browse(self):
        path = filedialog.askopenfilename(
            parent=self.wf_win, title="Image cible",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.webp"), ("Tous", "*.*")])
        if path:
            self.wf_path_var.set(path)
            self._wf_load_preview()

    def _wf_capture_key(self):
        self.wf_key_var.set("… appuie sur une touche")

        def on_press(key):
            try:
                if getattr(key, "char", None):
                    s = key.char
                elif hasattr(key, "name"):
                    s = key.name
                else:
                    s = str(key)
            except Exception:
                s = str(key)
            self.root.after(0, lambda: self.wf_key_var.set(s))
            return False
        lst = pynput_keyboard.Listener(on_press=on_press)
        lst.daemon = True
        lst.start()

    # ---- liste d'étapes ----
    def _wf_locked(self):
        if self.wf_running:
            messagebox.showinfo("Info", "Arrête le flux avant de le modifier.")
            return True
        return False

    def _wf_describe(self, s):
        t = s.get("type")
        short = lambda x: (x[:40] + "…") if len(x) > 40 else x
        if t in ("wait_image", "click_image"):
            mon = s.get("monitor", 0)
            lbl = "Tous" if mon == 0 else f"Moniteur {mon}"
            verb = "Attendre l'image" if t == "wait_image" else "Cliquer sur l'image"
            return f"{verb} {os.path.basename(s.get('path', ''))} [{lbl}]"
        if t == "delay":
            return f"Délai ({s.get('ms', 0)}ms)"
        if t == "type_text":
            return f"Saisir le texte « {short(s.get('text', ''))} »"
        if t == "key":
            return f"Touche [{s.get('key', '')}]"
        if t == "ai":
            return f"Action IA « {short(s.get('instruction', ''))} »"
        return "Étape inconnue"

    def _wf_refresh(self, select=None):
        self.wf_list.delete(0, "end")
        for i, s in enumerate(self.wf_steps, 1):
            self.wf_list.insert("end", f"  {i}.  {self._wf_describe(s)}")
        n = len(self.wf_steps)
        self.wf_count_lbl.config(text=f"{n} étape{'s' if n > 1 else ''}")
        if select is not None and 0 <= select < n:
            self.wf_list.selection_set(select)
            self.wf_list.see(select)

    def _wf_reset_edit(self):
        self.wf_edit_idx = None
        self.wf_btn_add.config(text="➕ AJOUTER L'ÉTAPE")
        self.wf_btn_cancel.pack_forget()

    def wf_cancel_edit(self):
        """Quitte le mode modification sans enregistrer et vide l'éditeur."""
        self._wf_reset_edit()
        self.wf_list.selection_clear(0, "end")
        self.wf_path_var.set("")
        self._wf_load_preview()
        self.wf_text_var.set("")
        self.wf_key_var.set("")
        self.wf_ai_var.set("")
        self.wf_status_lbl.config(text="⏸️ Modification annulée", fg=self.IS_YELLOW)

    def wf_add_step(self):
        if self._wf_locked():
            return
        t = self._wf_cur_type()
        step = {"type": t}
        try:
            if t in ("wait_image", "click_image"):
                path = self.wf_path_var.get().strip()
                if not os.path.isfile(path):
                    raise ValueError("Choisis une image cible valide.")
                timeout = float(self.wf_timeout_var.get().replace(",", "."))
                conf = float(self.wf_conf_var.get().replace(",", "."))
                if timeout < 0 or not (0 < conf <= 1):
                    raise ValueError("Délai max (≥0) ou confiance (0-1) invalide.")
                step.update(path=path, monitor=max(0, self.wf_monitor_combo.current()),
                            timeout=timeout, conf=conf, gray=True,
                            back=bool(self.wf_return_var.get()))
            elif t == "delay":
                ms = int(float(self.wf_delay_var.get().replace(",", ".")))
                if ms < 0:
                    raise ValueError("Durée invalide.")
                step["ms"] = ms
            elif t == "type_text":
                txt = self.wf_text_var.get()
                if not txt:
                    raise ValueError("Saisis un texte.")
                step["text"] = txt
            elif t == "key":
                k = self.wf_key_var.get().strip()
                if not k or k.startswith("…"):
                    raise ValueError("Saisis ou capture une touche.")
                step["key"] = k
            elif t == "ai":
                ins = self.wf_ai_var.get().strip()
                if not ins:
                    raise ValueError("Saisis une instruction pour l'IA.")
                mx = int(self.wf_ai_max_var.get())
                if not (1 <= mx <= 20):
                    raise ValueError("Étapes max : entre 1 et 20.")
                step.update(instruction=ins, max_steps=mx)
        except ValueError as e:
            msg = str(e)
            if msg.startswith("could not convert") or msg.startswith("invalid literal"):
                msg = "Valeur numérique invalide."
            messagebox.showerror("Erreur", msg, parent=self.wf_win)
            return
        if self.wf_edit_idx is not None and self.wf_edit_idx < len(self.wf_steps):
            self.wf_steps[self.wf_edit_idx] = step
            sel = self.wf_edit_idx
            self._wf_reset_edit()
        else:
            self.wf_steps.append(step)
            sel = len(self.wf_steps) - 1
        self._wf_refresh(sel)

    def wf_edit_selected(self):
        if self._wf_locked():
            return
        sel = self.wf_list.curselection()
        if not sel:
            return
        idx = sel[0]
        s = self.wf_steps[idx]
        t = s.get("type")
        keys = [k for k, _ in self.WF_TYPES]
        if t not in keys:
            return
        self.wf_type_combo.current(keys.index(t))
        self._wf_on_type_change()
        if t in ("wait_image", "click_image"):
            self.wf_path_var.set(s.get("path", ""))
            self.wf_timeout_var.set(str(s.get("timeout", 10)))
            self.wf_conf_var.set(f"{s.get('conf', 0.8):.2f}")
            self.wf_return_var.set(bool(s.get("back", True)))
            names = list(self.wf_monitor_combo["values"])
            m = s.get("monitor", 0)
            if names:
                self.wf_monitor_var.set(names[m] if m < len(names) else names[0])
            self._wf_load_preview()
        elif t == "delay":
            self.wf_delay_var.set(str(s.get("ms", 0)))
        elif t == "type_text":
            self.wf_text_var.set(s.get("text", ""))
        elif t == "key":
            self.wf_key_var.set(s.get("key", ""))
        elif t == "ai":
            self.wf_ai_var.set(s.get("instruction", ""))
            self.wf_ai_max_var.set(str(s.get("max_steps", 3)))
        self.wf_edit_idx = idx
        self.wf_btn_add.config(text="💾 ENREGISTRER LA MODIFICATION")
        self.wf_btn_cancel.pack(side="left", padx=(6, 0), ipady=6)

    def wf_move(self, d):
        if self._wf_locked():
            return
        sel = self.wf_list.curselection()
        if not sel:
            return
        i = sel[0]
        j = i + d
        if 0 <= j < len(self.wf_steps):
            self.wf_steps[i], self.wf_steps[j] = self.wf_steps[j], self.wf_steps[i]
            self._wf_reset_edit()
            self._wf_refresh(j)

    def wf_delete(self):
        if self._wf_locked():
            return
        sel = self.wf_list.curselection()
        if not sel:
            messagebox.showinfo("Info", "Sélectionne une étape à supprimer.", parent=self.wf_win)
            return
        self.wf_steps.pop(sel[0])
        self._wf_reset_edit()
        self._wf_refresh(min(sel[0], len(self.wf_steps) - 1))

    def wf_save(self):
        if not self.wf_steps:
            messagebox.showinfo("Info", "Aucun flux à sauvegarder.", parent=self.wf_win)
            return
        path = filedialog.asksaveasfilename(
            parent=self.wf_win, defaultextension=".json",
            initialfile="autoclicker_workflow.json",
            filetypes=[("Flux JSON", "*.json")])
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.wf_steps, f, ensure_ascii=False, indent=2)
        self.wf_status_lbl.config(text="💾 Flux sauvegardé", fg=self.IS_YELLOW)

    def wf_load(self):
        if self._wf_locked():
            return
        path = filedialog.askopenfilename(parent=self.wf_win,
                                          filetypes=[("Flux JSON", "*.json"), ("Tous", "*.*")])
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            keys = {k for k, _ in self.WF_TYPES}
            if not isinstance(data, list) or not all(
                    isinstance(s, dict) and s.get("type") in keys for s in data):
                raise ValueError("format invalide")
        except Exception as e:
            messagebox.showerror("Erreur", f"Flux illisible : {e}", parent=self.wf_win)
            return
        self.wf_steps = data
        self._wf_reset_edit()
        self._wf_refresh()
        self.wf_status_lbl.config(text="📂 Flux chargé", fg=self.IS_YELLOW)

    # ---- exécution ----
    def wf_toggle_run(self):
        if not self._wf_win_alive():
            return
        if self.wf_running:
            self.wf_running = False
            return
        if not self.wf_steps:
            messagebox.showinfo("Info", "Ajoute d'abord des étapes au flux.", parent=self.wf_win)
            return
        try:
            repeat = int(self.wf_repeat_var.get())
            if repeat < 1:
                raise ValueError
        except ValueError:
            messagebox.showerror("Erreur", "Nombre de répétitions invalide.", parent=self.wf_win)
            return
        api_key = self.wf_api_var.get().strip()
        if any(s["type"] == "ai" for s in self.wf_steps) and not api_key:
            messagebox.showerror("Erreur", "Renseigne la clé API Gemini pour les actions IA.",
                                 parent=self.wf_win)
            return
        steps = json.loads(json.dumps(self.wf_steps))
        self.wf_running = True
        self.wf_btn_run.config(text="⏸ ARRÊTER LE FLUX  (F6)")
        self.wf_status_lbl.config(text="🔥 Flux en cours...", fg=self.IS_GREEN)
        threading.Thread(target=self._wf_run_loop, args=(steps, repeat, api_key),
                         daemon=True).start()

    def _wf_ui(self, fn):
        try:
            self.root.after(0, fn)
        except Exception:
            pass

    def _wf_progress(self, i, total, rep, repeat):
        def upd():
            if not self._wf_win_alive():
                return
            self.wf_list.selection_clear(0, "end")
            self.wf_list.selection_set(i)
            self.wf_list.see(i)
            self.wf_status_lbl.config(
                text=f"🔥 Étape {i + 1}/{total} — répétition {rep + 1}/{repeat}",
                fg=self.IS_GREEN)
        self._wf_ui(upd)

    def _wf_sleep(self, sec):
        end = time.time() + sec
        while time.time() < end:
            if not self.wf_running:
                raise InterruptedError
            time.sleep(0.02)
        if not self.wf_running:
            raise InterruptedError

    def _wf_run_loop(self, steps, repeat, api_key):
        msg, color = "✅ Flux terminé", self.IS_GREEN
        try:
            with mss.mss() as sct:
                for rep in range(repeat):
                    for i, st in enumerate(steps):
                        if not self.wf_running:
                            raise InterruptedError
                        self._wf_progress(i, len(steps), rep, repeat)
                        self._wf_exec(st, sct, api_key, i + 1)
        except InterruptedError:
            msg, color = "⏹️ Flux arrêté", self.IS_YELLOW
        except Exception as e:
            msg, color = f"⚠️ {e}", "#f38ba8"
        finally:
            self.wf_running = False

            def reset():
                if self._wf_win_alive():
                    self.wf_btn_run.config(text="▶ LANCER LE FLUX  (F6)")
                    self.wf_status_lbl.config(text=msg, fg=color)
            self._wf_ui(reset)

    def _wf_send_key(self, spec):
        alias = {"ctrl": "ctrl_l", "alt": "alt_l", "shift": "shift_l", "control": "ctrl_l"}
        parts = [p.strip() for p in spec.split("+")] if len(spec) > 1 else [spec]
        parts = [alias.get(p.lower(), p) for p in parts if p]
        for p in parts:
            self.press_key(p)
        for p in reversed(parts):
            self.release_key(p)

    def _wf_find(self, sct, region, tpl, conf, timeout, n):
        th, tw = tpl.shape[:2]
        deadline = time.time() + timeout
        while True:
            shot = np.array(sct.grab(region))[:, :, :3]
            if shot.shape[0] < th or shot.shape[1] < tw:
                raise RuntimeError(f"Étape {n} : l'image est plus grande que la zone.")
            hay = cv2.cvtColor(shot, cv2.COLOR_BGR2GRAY)
            res = cv2.matchTemplate(hay, tpl, cv2.TM_CCOEFF_NORMED)
            _, best, _, loc = cv2.minMaxLoc(res)
            if best >= conf:
                return (region["left"] + loc[0] + tw // 2, region["top"] + loc[1] + th // 2)
            if time.time() >= deadline:
                return None
            self._wf_sleep(0.2)

    def _wf_click_at(self, cx, cy, back):
        orig = self.mouse.position
        self.mouse.position = (cx, cy)
        time.sleep(0.05)
        self.mouse.click(Button.left, 1)
        if back:
            time.sleep(0.05)
            self.mouse.position = orig

    def _wf_exec(self, st, sct, api_key, n):
        t = st["type"]
        if t == "delay":
            self._wf_sleep(st["ms"] / 1000.0)
        elif t == "type_text":
            self.keyboard.type(st["text"])
        elif t == "key":
            self._wf_send_key(st["key"])
        elif t in ("wait_image", "click_image"):
            tpl = self._img_read_template(st["path"])
            if tpl is None:
                raise RuntimeError(f"Étape {n} : image illisible.")
            tpl = cv2.cvtColor(tpl, cv2.COLOR_BGR2GRAY)
            mons = sct.monitors
            region = dict(mons[min(st.get("monitor", 0), len(mons) - 1)])
            pos = self._wf_find(sct, region, tpl, st["conf"], st["timeout"], n)
            if pos is None:
                raise RuntimeError(
                    f"Étape {n} : image introuvable ({os.path.basename(st['path'])}).")
            if t == "click_image":
                self._wf_click_at(pos[0], pos[1], st.get("back", True))
        elif t == "ai":
            self._wf_ai(st["instruction"], st.get("max_steps", 3), api_key, sct, n)

    def _wf_ai(self, instruction, max_steps, api_key, sct, n):
        import base64, io, urllib.request, urllib.error
        mon = dict(sct.monitors[1] if len(sct.monitors) > 1 else sct.monitors[0])
        url = ("https://generativelanguage.googleapis.com/v1beta/models/"
               f"{self.WF_GEMINI_MODEL}:generateContent")
        prompt = (
            "Tu pilotes un ordinateur Windows. Objectif : " + instruction + "\n"
            "Voici une capture d'écran. Réponds UNIQUEMENT par un objet JSON : "
            '{"action": "click" | "type" | "key" | "done", "x": 0-1000, "y": 0-1000, '
            '"text": "...", "key": "...", "reason": "..."}. '
            "x et y sont normalisés de 0 à 1000 par rapport à l'image. "
            'Utilise "done" quand l\'objectif est atteint ou s\'il n\'y a rien à faire. '
            "Une seule action par réponse.")
        for _ in range(max_steps):
            shot = sct.grab(mon)
            img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
            if img.width > 1280:
                img = img.resize((1280, int(img.height * 1280 / img.width)))
            buf = io.BytesIO()
            img.save(buf, "JPEG", quality=80)
            body = json.dumps({
                "contents": [{"parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": "image/jpeg",
                                     "data": base64.b64encode(buf.getvalue()).decode()}}]}],
                "generationConfig": {"responseMimeType": "application/json"}
            }).encode()
            req = urllib.request.Request(url, data=body, headers={
                "Content-Type": "application/json", "x-goog-api-key": api_key})
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = json.loads(r.read().decode())
                txt = data["candidates"][0]["content"]["parts"][0]["text"]
                cmd = json.loads(txt[txt.index("{"):txt.rindex("}") + 1])
            except urllib.error.HTTPError as e:
                raise RuntimeError(f"Étape {n} : erreur Gemini (HTTP {e.code}).")
            except Exception as e:
                raise RuntimeError(f"Étape {n} : réponse Gemini inexploitable ({e}).")
            act = cmd.get("action")
            if act == "click":
                px = mon["left"] + int(float(cmd["x"]) / 1000 * mon["width"])
                py = mon["top"] + int(float(cmd["y"]) / 1000 * mon["height"])
                self._wf_click_at(px, py, False)
            elif act == "type":
                self.keyboard.type(str(cmd.get("text", "")))
            elif act == "key":
                self._wf_send_key(str(cmd.get("key", "")))
            else:
                return
            self._wf_sleep(1.0)

    # --------------------------------------------------------
    #  HOTKEYS GLOBALES
    # --------------------------------------------------------
    def start_hotkey_listener(self):
        def on_press(key):
            if key == self.hotkey_start:
                self.root.after(0, self._f6_dispatch)
            elif key == self.hotkey_stop:
                self.root.after(0, self.quit_app)
            elif key == self.hotkey_add:
                self.root.after(0, self.add_click_action)

        self.listener = pynput_keyboard.Listener(on_press=on_press)
        self.listener.daemon = True
        self.listener.start()

    def quit_app(self):
        self.clicking = False
        self.img_running = False
        self.wf_running = False
        self.recording = False
        try:
            self.listener.stop()
        except:
            pass
        try:
            if self.mouse_listener:
                self.mouse_listener.stop()
        except:
            pass
        try:
            if self.keyboard_listener:
                self.keyboard_listener.stop()
        except:
            pass
        self.root.quit()

    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)
        self.root.mainloop()


if __name__ == "__main__":
    AutoClicker().run()