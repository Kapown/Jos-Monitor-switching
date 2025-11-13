import sys
import subprocess
import json
import os
import shutil

from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QLineEdit, QMessageBox,
    QComboBox, QSystemTrayIcon, QMenu
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QIcon, QAction

# 🔹 Basisdirectory (werkt zowel als .py als als PyInstaller .exe)
BASE_DIR = os.path.dirname(
    os.path.abspath(sys.executable if getattr(sys, 'frozen', False) else __file__)
)

# 🔹 Configbestand in AppData (per gebruiker) met fallback
appdata_base = os.getenv("APPDATA") or BASE_DIR
APPDATA_DIR = os.path.join(appdata_base, "MonitorSwitcher")
os.makedirs(APPDATA_DIR, exist_ok=True)
CONFIG_FILE = os.path.join(APPDATA_DIR, "monitor_config.json")


def resource_path(relative_path: str) -> str:
    """
    Zoekt bestanden, ook als ze in de exe zijn ingebakken door PyInstaller.
    """
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(BASE_DIR, relative_path)


# 🔹 Zoek DisplaySwitch.exe op het systeem
DISPLAY_SWITCH = shutil.which("DisplaySwitch.exe") or r"C:\Windows\System32\DisplaySwitch.exe"


class MonitorSwitcher(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Monitor Switcher")
        self.setFixedSize(650, 360)
        self.setStyleSheet("""
            QWidget {
                background-color: #202535;
                color: #FFFFFF;
                font-family: Segoe UI;
            }
            QLineEdit {
                background-color: #2d3347;
                border: none;
                border-radius: 5px;
                color: white;
                padding: 5px;
            }
            QLabel {
                font-size: 14px;
            }
            QPushButton {
                background-color: #3f4fff;
                color: white;
                border-radius: 8px;
                padding: 10px;
                font-size: 15px;
            }
            QPushButton:hover {
                background-color: #5a6fff;
            }
            QComboBox {
                background-color: #2d3347;
                border-radius: 5px;
                padding: 5px;
                color: white;
            }
            QMenu {
                background-color: #2d3347;
                color: white;
            }
        """)

        # 🔹 Iconen laden
        self.icon_off = QPixmap(resource_path("monitor_off.png"))
        self.icon_on = QPixmap(resource_path("monitor_on.png"))

        if self.icon_off.isNull() or self.icon_on.isNull():
            print("Waarschuwing: monitor_off.png of monitor_on.png niet gevonden.")

        # App icoon
        self.setWindowIcon(QIcon(resource_path("monitor_on.png")))

        # Config laden
        self.config = self.load_config()
        self.last_active = self.config.get("last_active")

        # Beschikbare modi (label, interne waarde)
        self.modes = [
            ("Alleen intern (laptop)", "internal"),
            ("Alleen extern", "external"),
            ("Uitbreiden (extend)", "extend"),
            ("Klonen (duplicate)", "clone"),
        ]

        # Widgets opbouwen
        self.build_ui()
        self.create_tray_icon()

        # UI initialiseren op basis van config
        self.apply_config_to_ui()

    # region UI-opbouw

    def build_ui(self):
        # Titel
        layout = QVBoxLayout()
        title = QLabel("<h2>🖥️ Monitor Switcher</h2>", alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        # Hoofd lay-out: links profiel 1, rechts profiel 2
        hbox = QHBoxLayout()

        # 🔹 Profiel 1
        self.label1 = QLabel()
        self.set_icon(self.label1, active=(self.last_active == 1))

        self.name1 = QLineEdit()
        self.mode1 = QComboBox()
        for label, value in self.modes:
            self.mode1.addItem(label, userData=value)

        self.btn1 = QPushButton()
        self.btn1.clicked.connect(lambda: self.switch_monitor(1))

        # Events voor profiel 1
        self.name1.textChanged.connect(self.update_buttons)
        self.name1.editingFinished.connect(self.save_config)
        self.mode1.currentIndexChanged.connect(self.save_config)

        left = QVBoxLayout()
        left.addWidget(self.label1, alignment=Qt.AlignmentFlag.AlignCenter)
        left.addWidget(self.name1)
        left.addWidget(self.mode1)
        left.addWidget(self.btn1)

        # 🔹 Profiel 2
        self.label2 = QLabel()
        self.set_icon(self.label2, active=(self.last_active == 2))

        self.name2 = QLineEdit()
        self.mode2 = QComboBox()
        for label, value in self.modes:
            self.mode2.addItem(label, userData=value)

        self.btn2 = QPushButton()
        self.btn2.clicked.connect(lambda: self.switch_monitor(2))

        # Events voor profiel 2
        self.name2.textChanged.connect(self.update_buttons)
        self.name2.editingFinished.connect(self.save_config)
        self.mode2.currentIndexChanged.connect(self.save_config)

        right = QVBoxLayout()
        right.addWidget(self.label2, alignment=Qt.AlignmentFlag.AlignCenter)
        right.addWidget(self.name2)
        right.addWidget(self.mode2)
        right.addWidget(self.btn2)

        hbox.addLayout(left)
        hbox.addLayout(right)
        layout.addLayout(hbox)

        self.setLayout(layout)

    def create_tray_icon(self):
        """
        Maakt een tray-icon met contextmenu:
        - Profiel 1 activeren
        - Profiel 2 activeren
        - Venster openen
        - Afsluiten
        """
        self.tray_icon = QSystemTrayIcon(QIcon(resource_path("monitor_on.png")), self)

        menu = QMenu()

        self.tray_action1 = QAction(self)
        self.tray_action1.triggered.connect(lambda: self.switch_monitor(1))

        self.tray_action2 = QAction(self)
        self.tray_action2.triggered.connect(lambda: self.switch_monitor(2))

        menu.addAction(self.tray_action1)
        menu.addAction(self.tray_action2)
        menu.addSeparator()

        show_action = QAction("Venster openen", self)
        show_action.triggered.connect(self.show_window)
        menu.addAction(show_action)

        quit_action = QAction("Afsluiten", self)
        quit_action.triggered.connect(QApplication.instance().quit)
        menu.addAction(quit_action)

        self.tray_icon.setContextMenu(menu)
        self.tray_icon.setToolTip("Monitor Switcher")
        self.tray_icon.show()

        # Tray-actie labels initialiseren
        self.update_tray_actions()

    # endregion

    # region Config laden/opslaan

    def load_config(self):
        data = {}
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except Exception as e:
                print("Kon config niet laden:", e)

        config = {
            "monitor1_name": data.get("monitor1_name", "Werk Monitor"),
            "monitor1_mode": data.get("monitor1_mode", "internal"),
            "monitor2_name": data.get("monitor2_name", "Gaming Monitor"),
            "monitor2_mode": data.get("monitor2_mode", "external"),
            "last_active": data.get("last_active"),
        }
        return config

    def save_config(self):
        # last_active updaten in config-object
        self.config["last_active"] = self.last_active

        data = {
            "monitor1_name": self.name1.text(),
            "monitor1_mode": self.mode1.currentData(),
            "monitor2_name": self.name2.text(),
            "monitor2_mode": self.mode2.currentData(),
            "last_active": self.last_active,
        }
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print("Kon config niet opslaan:", e)

        self.update_tray_actions()

    def apply_config_to_ui(self):
        # Namen
        self.name1.setText(self.config.get("monitor1_name", "Werk Monitor"))
        self.name2.setText(self.config.get("monitor2_name", "Gaming Monitor"))

        # Modus comboboxen
        self.set_mode_combo_from_value(self.mode1, self.config.get("monitor1_mode", "internal"))
        self.set_mode_combo_from_value(self.mode2, self.config.get("monitor2_mode", "external"))

        # Knoppen bijwerken
        self.update_buttons()

        # Iconen op basis van last_active
        self.update_active_icons()

    # endregion

    # region Helpers

    def set_mode_combo_from_value(self, combo: QComboBox, value: str):
        idx = combo.findData(value)
        if idx == -1:
            idx = 0
        combo.setCurrentIndex(idx)

    def set_icon(self, label: QLabel, active: bool):
        if self.icon_on.isNull() or self.icon_off.isNull():
            return
        pix = self.icon_on if active else self.icon_off
        label.setPixmap(
            pix.scaled(120, 120, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        )

    def update_buttons(self):
        self.btn1.setText(f"Activeer {self.name1.text()}")
        self.btn2.setText(f"Activeer {self.name2.text()}")
        self.update_tray_actions()

    def update_tray_actions(self):
        if hasattr(self, "tray_action1"):
            self.tray_action1.setText(f"Activeer {self.name1.text()}")
        if hasattr(self, "tray_action2"):
            self.tray_action2.setText(f"Activeer {self.name2.text()}")

    def update_active_icons(self):
        self.set_icon(self.label1, active=(self.last_active == 1))
        self.set_icon(self.label2, active=(self.last_active == 2))

    def show_window(self):
        self.show()
        self.raise_()
        self.activateWindow()

    def run_display_switch(self, arg: str) -> bool:
        """
        Voert DisplaySwitch.exe uit met het gegeven argument.
        Geeft True terug als het lukt, False bij fout.
        """
        if not os.path.exists(DISPLAY_SWITCH):
            QMessageBox.warning(
                self,
                "Fout",
                f"DisplaySwitch.exe kon niet gevonden worden.\n"
                f"Geprobeerd pad:\n{DISPLAY_SWITCH}"
            )
            return False

        try:
            subprocess.run([DISPLAY_SWITCH, arg], check=True)
            return True
        except subprocess.CalledProcessError as e:
            QMessageBox.warning(
                self,
                "Fout",
                f"DisplaySwitch.exe gaf een foutcode: {e.returncode}"
            )
        except Exception as e:
            QMessageBox.warning(
                self,
                "Fout",
                f"Er ging iets mis bij het uitvoeren van DisplaySwitch.exe:\n{e}"
            )
        return False

    # endregion

    # region Monitor wisselen

    def switch_monitor(self, monitor_number: int):
        # Kies de juiste widgets en mode op basis van monitor_number
        if monitor_number == 1:
            name = self.name1.text()
            mode = self.mode1.currentData()
        else:
            name = self.name2.text()
            mode = self.mode2.currentData()

        # Map de interne mode naar DisplaySwitch argument
        mode_to_arg = {
            "internal": "/internal",
            "external": "/external",
            "extend": "/extend",
            "clone": "/clone",
        }
        arg = mode_to_arg.get(mode, "/internal")

        if not self.run_display_switch(arg):
            return  # foutmelding is al gegeven

        # Succes: last_active bijwerken en iconen aanpassen
        self.last_active = monitor_number
        self.update_active_icons()
        self.save_config()

        QMessageBox.information(self, "Monitor wissel", f"{name} is nu actief!")

    # endregion

    def closeEvent(self, event):
        """
        Optioneel: als je liever wilt dat sluiten naar tray gaat, kun je hier:
        event.ignore(); self.hide();
        gebruiken. Nu sluit de app gewoon.
        """
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MonitorSwitcher()
    window.show()
    sys.exit(app.exec())
