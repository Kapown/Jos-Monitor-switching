import sys
import subprocess
import json
import os
import winreg
import shutil
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QLineEdit, QMessageBox, QCheckBox,
    QSystemTrayIcon, QMenu
)
from PyQt6.QtCore import Qt, QEvent, QTimer
from PyQt6.QtGui import QPixmap, QIcon, QPainter, QFont, QColor

# 🔹 Vind altijd de map waarin de exe of py staat
BASE_DIR = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, 'frozen', False) else __file__))

# 🔹 Configbestand in AppData (per gebruiker)
APPDATA_DIR = os.path.join(os.getenv("APPDATA"), "MonitorSwitcher")
os.makedirs(APPDATA_DIR, exist_ok=True)
CONFIG_FILE = os.path.join(APPDATA_DIR, "monitor_config.json")

# 🔹 Registry-pad voor automatisch starten
RUN_REG_PATH = r"Software\\Microsoft\\Windows\\CurrentVersion\\Run"
APP_RUN_NAME = "MonitorSwitcher"

# 🔹 Standaardpad naar DisplaySwitch.exe
DISPLAY_SWITCH_PATH = r"C:\Windows\System32\DisplaySwitch.exe"


def resource_path(relative_path):
    """Zoekt bestanden, ook als ze in de exe zijn ingebakken door PyInstaller."""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(BASE_DIR, relative_path)


def is_autostart_enabled():
    """Controleer of de applicatie staat ingesteld om met Windows te starten."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_READ) as key:
            value, _ = winreg.QueryValueEx(key, APP_RUN_NAME)
            return bool(value)
    except FileNotFoundError:
        return False
    except OSError:
        return False


def set_autostart(enabled: bool):
    """Schakel automatisch starten met Windows in of uit via de Run registry key.
    Bij inschakelen starten we de app met '--minimized', zodat hij direct in de tray komt.
    """
    exe_path = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
    try:
        if enabled:
            # Zorg dat de sleutel bestaat
            try:
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_SET_VALUE)
            except FileNotFoundError:
                key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_REG_PATH)
            with key:
                # Start commando: "pad\naar\exe" --minimized
                command = f'"{exe_path}" --minimized'
                winreg.SetValueEx(key, APP_RUN_NAME, 0, winreg.REG_SZ, command)
        else:
            # Verwijder de waarde als autostart uit moet
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_SET_VALUE) as key:
                try:
                    winreg.DeleteValue(key, APP_RUN_NAME)
                except FileNotFoundError:
                    pass
    except OSError as e:
        print("Kon autostart niet aanpassen:", e)


class MonitorSwitcher(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Monitor Switcher")
        self.setFixedSize(600, 430)
        self.setStyleSheet("""
            QWidget {
                background-color: #202535;
                color: #FFFFFF;
                font-family: Segoe UI;
            }
            QLineEdit {
                background-color: #2d3347;
                border: none;
                border-radius: 6px;
                color: white;
                padding: 6px 8px;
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
            QCheckBox {
                font-size: 13px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border-radius: 3px;
                border: 1px solid #FFFFFF;
                background-color: #2d3347;
            }
            QCheckBox::indicator:hover {
                border: 1px solid #CCCCCC;
            }
            QCheckBox::indicator:checked {
                background-color: #3f4fff;
            }
            QWidget#MonitorCard {
                background-color: #262b3d;
                border-radius: 16px;
                padding: 12px;
            }
        """)

        # 🔹 Config laden (namen + actieve monitor + notificatie-instelling)
        self.names = self.load_names()
        self.active_monitor = self.names.get("active_monitor", 0)  # 0 = onbekend, 1 of 2 = laatst gekozen monitor
        self.show_notifications = self.names.get("show_notifications", True)
        self.autostart_enabled = is_autostart_enabled()

        # 🔹 Laad afbeeldingen via resource_path
        self.icon_off = QPixmap(resource_path(os.path.join("assets", "monitor_off.png")))
        self.icon_on = QPixmap(resource_path(os.path.join("assets", "monitor_on.png")))

        # Window-icoon
        if not self.icon_on.isNull():
            self.setWindowIcon(QIcon(self.icon_on))

        # Tekstvakken
        self.name1 = QLineEdit(self.names.get("monitor1", "Werk Monitor"))
        self.name2 = QLineEdit(self.names.get("monitor2", "Gaming Monitor"))

        # Labels met icoontjes
        self.label1 = QLabel()
        self.label2 = QLabel()

        # Knoppen
        self.btn1 = QPushButton()
        self.btn2 = QPushButton()
        self.btn1.setToolTip("Schakel naar interne monitor")
        self.btn2.setToolTip("Schakel naar externe monitor")

        self.name1.textChanged.connect(self.update_buttons)
        self.name2.textChanged.connect(self.update_buttons)
        self.btn1.clicked.connect(lambda: self.switch_monitor(1))
        self.btn2.clicked.connect(lambda: self.switch_monitor(2))

        # 🔹 Autostart-schakelaar
        self.autostart_checkbox = QCheckBox("Start automatisch met Windows")
        self.autostart_checkbox.setChecked(self.autostart_enabled)
        self.autostart_checkbox.setToolTip("Start deze app automatisch na het inloggen op Windows")
        self.autostart_checkbox.toggled.connect(self.on_autostart_toggled)

        # 🔹 Meldings-schakelaar (stille modus)
        self.notify_checkbox = QCheckBox("Toon meldingen bij wisselen")
        self.notify_checkbox.setChecked(self.show_notifications)
        self.notify_checkbox.setToolTip("Schakel pop-up meldingen bij het wisselen van monitor in of uit")
        self.notify_checkbox.toggled.connect(self.on_notify_toggled)

        # ---------- Layout ----------
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(16)

        # Header
        header_layout = QHBoxLayout()
        header_icon_label = QLabel()
        if not self.icon_on.isNull():
            header_icon_label.setPixmap(
                self.icon_on.scaled(32, 32, Qt.AspectRatioMode.KeepAspectRatio,
                                    Qt.TransformationMode.SmoothTransformation)
            )
        title_label = QLabel("Monitor Switcher")
        title_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        header_layout.addWidget(header_icon_label)
        header_layout.addSpacing(8)
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        main_layout.addLayout(header_layout)

        # Cards per monitor
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(16)

        card1 = QWidget()
        card1.setObjectName("MonitorCard")
        card1_layout = QVBoxLayout()
        card1_layout.setSpacing(8)
        card1_layout.addWidget(self.label1, alignment=Qt.AlignmentFlag.AlignCenter)
        card1_layout.addWidget(self.name1)
        card1_layout.addWidget(self.btn1)
        card1.setLayout(card1_layout)

        card2 = QWidget()
        card2.setObjectName("MonitorCard")
        card2_layout = QVBoxLayout()
        card2_layout.setSpacing(8)
        card2_layout.addWidget(self.label2, alignment=Qt.AlignmentFlag.AlignCenter)
        card2_layout.addWidget(self.name2)
        card2_layout.addWidget(self.btn2)
        card2.setLayout(card2_layout)

        cards_layout.addWidget(card1)
        cards_layout.addWidget(card2)
        main_layout.addLayout(cards_layout)

        # Checkboxes
        checks_layout = QHBoxLayout()
        checks_layout.addWidget(self.autostart_checkbox)
        checks_layout.addSpacing(20)
        checks_layout.addWidget(self.notify_checkbox)
        checks_layout.addStretch()
        main_layout.addLayout(checks_layout)

        # Statusbalk
        status_layout = QHBoxLayout()
        self.status_label = QLabel()
        self.status_settings_label = QLabel()
        self.status_settings_label.setStyleSheet("color: #A0A4B8; font-size: 12px;")
        status_layout.addWidget(self.status_label)
        status_layout.addStretch()
        status_layout.addWidget(self.status_settings_label)
        main_layout.addLayout(status_layout)

        self.setLayout(main_layout)

        # ---------- System tray ----------
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_menu = QMenu(self)

        self.tray_action_monitor1 = self.tray_menu.addAction("")
        self.tray_action_monitor2 = self.tray_menu.addAction("")
        self.tray_menu.addSeparator()

        open_action = self.tray_menu.addAction("Open app")
        close_action = self.tray_menu.addAction("Close app")

        self.tray_action_monitor1.triggered.connect(lambda: self.switch_monitor(1))
        self.tray_action_monitor2.triggered.connect(lambda: self.switch_monitor(2))
        open_action.triggered.connect(self.show_from_tray)
        close_action.triggered.connect(QApplication.instance().quit)

        self.tray_icon.setContextMenu(self.tray_menu)
        self.tray_icon.activated.connect(self.on_tray_activated)

        self.tray_icon.setIcon(QIcon(self.icon_off))
        self.tray_icon.setVisible(True)

        # Init UI-state
        self.update_buttons()
        self.apply_active_monitor_state()
        self.update_status_labels()

    # ---------- Tray helpers ----------

    def create_tray_icon(self, number: int) -> QIcon:
        size = 16
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor("#3f4fff"))
        painter.setPen(Qt.GlobalColor.white)
        painter.drawEllipse(0, 0, size - 1, size - 1)
        font = QFont("Segoe UI", 10, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, str(number))
        painter.end()
        return QIcon(pixmap)

    def update_tray_icon(self):
        if self.active_monitor in (1, 2):
            icon = self.create_tray_icon(self.active_monitor)
        else:
            icon = QIcon(self.icon_off)
        self.tray_icon.setIcon(icon)

        if self.active_monitor == 1:
            active_name = self.name1.text()
        elif self.active_monitor == 2:
            active_name = self.name2.text()
        else:
            active_name = "Onbekend"
        self.tray_icon.setToolTip(f"Monitor Switcher - Actief: {active_name}")

    def update_tray_actions(self):
        self.tray_action_monitor1.setText(f"Activeer {self.name1.text()}")
        self.tray_action_monitor2.setText(f"Activeer {self.name2.text()}")

    def show_from_tray(self):
        self.show()
        self.setWindowState(
            self.windowState() & ~Qt.WindowState.WindowMinimized | Qt.WindowState.WindowActive
        )
        self.raise_()
        self.activateWindow()

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.show_from_tray()

    # ---------- Window events ----------

    def changeEvent(self, event):
        if event.type() == QEvent.Type.WindowStateChange:
            if self.isMinimized():
                QTimer.singleShot(0, self.hide)
        super().changeEvent(event)

    # ---------- Status ----------

    def update_status_labels(self):
        if self.active_monitor == 1:
            name = self.name1.text()
            self.status_label.setText(f"Actieve monitor: {name} (1)")
        elif self.active_monitor == 2:
            name = self.name2.text()
            self.status_label.setText(f"Actieve monitor: {name} (2)")
        else:
            self.status_label.setText("Actieve monitor: onbekend")

        autostart_text = "aan" if self.autostart_enabled else "uit"
        notify_text = "aan" if self.show_notifications else "uit"
        self.status_settings_label.setText(f"Autostart: {autostart_text}   |   Meldingen: {notify_text}")

    # ---------- UI-state ----------

    def apply_active_monitor_state(self):
        if self.active_monitor == 1:
            self.label1.setPixmap(self.icon_on.scaled(120, 120, Qt.AspectRatioMode.KeepAspectRatio,
                                                      Qt.TransformationMode.SmoothTransformation))
            self.label2.setPixmap(self.icon_off.scaled(120, 120, Qt.AspectRatioMode.KeepAspectRatio,
                                                       Qt.TransformationMode.SmoothTransformation))
        elif self.active_monitor == 2:
            self.label2.setPixmap(self.icon_on.scaled(120, 120, Qt.AspectRatioMode.KeepAspectRatio,
                                                      Qt.TransformationMode.SmoothTransformation))
            self.label1.setPixmap(self.icon_off.scaled(120, 120, Qt.AspectRatioMode.KeepAspectRatio,
                                                       Qt.TransformationMode.SmoothTransformation))
        else:
            self.label1.setPixmap(self.icon_off.scaled(120, 120, Qt.AspectRatioMode.KeepAspectRatio,
                                                       Qt.TransformationMode.SmoothTransformation))
            self.label2.setPixmap(self.icon_off.scaled(120, 120, Qt.AspectRatioMode.KeepAspectRatio,
                                                       Qt.TransformationMode.SmoothTransformation))

        self.update_tray_icon()
        self.update_status_labels()

    # ---------- Logica ----------

    def update_buttons(self):
        self.btn1.setText(f"Activeer {self.name1.text()}")
        self.btn2.setText(f"Activeer {self.name2.text()}")
        self.save_names()
        self.update_tray_actions()
        self.update_tray_icon()
        self.update_status_labels()

    def _find_displayswitch(self) -> str | None:
        """Zoek DisplaySwitch.exe op vaste locatie of via PATH."""
        if os.path.exists(DISPLAY_SWITCH_PATH):
            return DISPLAY_SWITCH_PATH
        # fallback: zoek in PATH
        alt = shutil.which("DisplaySwitch.exe")
        return alt

    def switch_monitor(self, monitor_number):
        try:
            path = self._find_displayswitch()
            if not path:
                QMessageBox.warning(
                    self,
                    "Fout",
                    "DisplaySwitch.exe is niet gevonden.\n"
                    "Controleer of je Windows-installatie compleet is."
                )
                return

            if monitor_number == 1:
                args = [path, "/internal"]
                monitor_name = self.name1.text()
            elif monitor_number == 2:
                args = [path, "/external"]
                monitor_name = self.name2.text()
            else:
                return

            result = subprocess.run(args, capture_output=True, text=True)

            if result.returncode != 0:
                QMessageBox.warning(
                    self,
                    "Fout",
                    f"Windows kon de schermmodus niet wijzigen.\n"
                    f"Foutcode: {result.returncode}"
                )
                return

            if self.show_notifications:
                QMessageBox.information(self, "Monitor Wissel", f"{monitor_name} is nu actief!")

            self.active_monitor = monitor_number
            self.apply_active_monitor_state()
            self.save_names()

        except Exception as e:
            QMessageBox.warning(self, "Fout", f"Er ging iets mis: {e}")

    # ---------- Config ----------

    def load_names(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def save_names(self):
        data = {
            "monitor1": self.name1.text(),
            "monitor2": self.name2.text(),
            "active_monitor": self.active_monitor,
            "show_notifications": self.show_notifications,
        }
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f)
        except Exception as e:
            print("Kon namen niet opslaan:", e)

    def on_autostart_toggled(self, checked):
        try:
            set_autostart(checked)
            self.autostart_enabled = checked
            self.update_status_labels()
        except Exception as e:
            QMessageBox.warning(self, "Fout", f"Kon autostart-instelling niet wijzigen: {e}")
            self.autostart_checkbox.blockSignals(True)
            self.autostart_checkbox.setChecked(not checked)
            self.autostart_checkbox.blockSignals(False)

    def on_notify_toggled(self, checked):
        self.show_notifications = checked
        self.save_names()
        self.update_status_labels()


if __name__ == "__main__":
    app = QApplication(sys.argv)

    start_minimized = "--minimized" in sys.argv

    window = MonitorSwitcher()

    if not start_minimized:
        window.show()

    sys.exit(app.exec())
