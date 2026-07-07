import sys
import time
import json
import os
import winsound
import win32gui
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, 
    QHBoxLayout, QLabel, QPushButton, QStackedWidget, 
    QSlider, QCheckBox, QFrame, QButtonGroup, QTabWidget,
    QMessageBox, QGridLayout, QLineEdit, QScrollArea, QSpinBox, 
    QDoubleSpinBox, QRadioButton, QComboBox, QFileDialog, QColorDialog
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QKeySequence

from engine import MacroEngine

BG_COLOR = "#0A0A0C"
PANEL_COLOR = "#141419"
TEXT_MAIN = "#FAFAFA"
TEXT_MUTED = "#8A8A93"


def _is_game_window_focused(custom_window_name: str = "") -> bool:
    """Zwraca True jesli okno gry jest aktualnie w focusie."""
    try:
        hwnd = win32gui.GetForegroundWindow()
        title = win32gui.GetWindowText(hwnd).lower()
        if custom_window_name and custom_window_name.strip():
            if custom_window_name.lower().strip() in title:
                return True
        for kw in ("minecraft", "lunar", "badlion", "pvplegacy", "mineplex", "hypixel"):
            if kw in title:
                return True
    except Exception:
        pass
    return False


class BindButton(QPushButton):
    def __init__(self, default_key, action_name, conflict_checker, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setProperty("class", "ActionBtn")
        self.action_name = action_name
        self.conflict_checker = conflict_checker
        self.current_key = default_key
        self.setText(f"[ {default_key} ]")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.is_binding = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_new_key(self, name):
        if self.conflict_checker(self, name):
            self.current_key = name
            self.setText(f"[ {name} ]")
        else: 
            self.setText(f"[ {self.current_key} ]")

    def mousePressEvent(self, event):
        if self.is_binding:
            btn = event.button()
            name = "Unknown"
            
            if btn == Qt.MouseButton.LeftButton: 
                name = "LButton"
            elif btn == Qt.MouseButton.RightButton: 
                name = "RButton"
            elif btn == Qt.MouseButton.MiddleButton: 
                name = "MButton"
            elif btn == Qt.MouseButton.BackButton: 
                name = "Mouse4"
            elif btn == Qt.MouseButton.ForwardButton: 
                name = "Mouse5"
                
            self.set_new_key(name)
            self.is_binding = False
            self.clearFocus()
        else:
            if event.button() == Qt.MouseButton.LeftButton:
                self.is_binding = True
                self.setText("[ Wciśnij klawisz... ]")
                self.setFocus()
            super().mousePressEvent(event)

    def keyPressEvent(self, event):
        if self.is_binding:
            key = event.key()
            if key in (Qt.Key.Key_Escape, Qt.Key.Key_Backspace, Qt.Key.Key_Delete): 
                self.set_new_key("None")
            else: 
                self.set_new_key(QKeySequence(key).toString())
                
            self.is_binding = False
            self.clearFocus()
        else: 
            super().keyPressEvent(event)


class CommandRow(QWidget):
    def __init__(self, delete_callback):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.cb_active = QCheckBox()
        self.cb_active.setChecked(True)
        
        self.in_cmd = QLineEdit()
        self.in_cmd.setPlaceholderText("np. /schowek")
        
        self.spin_time = QDoubleSpinBox()
        self.spin_time.setRange(0.1, 60.0)
        self.spin_time.setSingleStep(0.5)
        self.spin_time.setValue(1.0)
        
        self.btn_del = QPushButton("✕")
        self.btn_del.setProperty("class", "SmallBtn")
        self.btn_del.clicked.connect(lambda: delete_callback(self))
        
        layout.addWidget(self.cb_active)
        layout.addWidget(self.in_cmd)
        layout.addWidget(QLabel("Minut:"))
        layout.addWidget(self.spin_time)
        layout.addWidget(self.btn_del)


class ChatMacroRow(QWidget):
    def __init__(self, delete_callback, conflict_checker):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.btn_bind = BindButton("None", "Szybki Czat", conflict_checker)
        
        self.in_cmd = QLineEdit()
        self.in_cmd.setPlaceholderText("np. /schowek")
        
        self.btn_del = QPushButton("✕")
        self.btn_del.setProperty("class", "SmallBtn")
        self.btn_del.clicked.connect(lambda: delete_callback(self))
        
        layout.addWidget(self.btn_bind)
        layout.addWidget(self.in_cmd)
        layout.addWidget(self.btn_del)


class KeriheriGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.engine = MacroEngine()
        self.all_bind_buttons = []
        self.macro_enabled = False
        self.cmd_rows = []
        self.chat_macro_rows = []
        self.session_start = time.time()
        self.current_accent_color = "#E84118"
        
        self.init_window()
        self.init_ui()
        self.start_timers()
        self.load_config("config.json")

    def check_bind_conflict(self, btn_instance, new_key):
        if new_key == "None": 
            return True
            
        for btn in self.all_bind_buttons:
            if btn != btn_instance and btn.current_key.lower() == new_key.lower():
                QMessageBox.warning(self, "Konflikt!", f"Klawisz [ {new_key} ] jest zajęty przez:\n\n'{btn.action_name}'")
                return False
                
        return True

    def create_bind_btn(self, default_key, action_name):
        btn = BindButton(default_key, action_name, self.check_bind_conflict)
        self.all_bind_buttons.append(btn)
        return btn

    def init_window(self):
        self.setWindowTitle("KERIHERI CLICKER")
        self.resize(950, 650)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)

    def get_stylesheet(self):
        return f"""
            #CentralWidget {{ background-color: {BG_COLOR}; }}
            QWidget {{ color: {TEXT_MAIN}; font-family: 'Segoe UI', Arial; font-size: 13px; }}
            #Sidebar {{ background-color: {PANEL_COLOR}; border-right: 1px solid #1E1E24; }}
            
            QPushButton.MenuButton {{ 
                background-color: transparent; 
                text-align: left; 
                padding-left: 20px; 
                font-weight: bold; 
                font-size: 14px; 
                color: {TEXT_MUTED}; 
                border-left: 3px solid transparent; 
                min-height: 45px; 
            }}
            QPushButton.MenuButton:hover {{ background-color: #1A1A21; color: {TEXT_MAIN}; }}
            QPushButton.MenuButton:checked {{ 
                background-color: #1A1A21; 
                color: {self.current_accent_color}; 
                border-left: 3px solid {self.current_accent_color}; 
            }}
            
            QFrame.Card {{ background-color: {PANEL_COLOR}; border-radius: 8px; border: 1px solid #1E1E24; }}
            
            QScrollArea {{ border: none; background-color: transparent; }}
            QScrollArea > QWidget > QWidget {{ background-color: transparent; }}

            QScrollBar:vertical {{ background: #0A0A0C; width: 10px; border-radius: 5px; }}
            QScrollBar::handle:vertical {{ background: #2A2A35; min-height: 30px; border-radius: 5px; }}
            QScrollBar::handle:vertical:hover {{ background: {self.current_accent_color}; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}

            QScrollBar:horizontal {{ background: #0A0A0C; height: 10px; border-radius: 5px; }}
            QScrollBar::handle:horizontal {{ background: #2A2A35; min-width: 30px; border-radius: 5px; }}
            QScrollBar::handle:horizontal:hover {{ background: {self.current_accent_color}; }}
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0px; }}
            QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: none; }}

            QSlider::groove:horizontal {{ background: #1E1E24; height: 6px; border-radius: 3px; }}
            QSlider::handle:horizontal {{ background: {self.current_accent_color}; width: 14px; margin: -4px 0; border-radius: 7px; }}
            QSlider::handle:horizontal:hover {{ background: {TEXT_MAIN}; }}
            
            QCheckBox::indicator {{ width: 18px; height: 18px; background-color: #1E1E24; border-radius: 4px; border: 1px solid #2A2A35; }}
            QCheckBox::indicator:checked {{ background-color: {self.current_accent_color}; border: 1px solid {self.current_accent_color}; }}
            
            QPushButton.ActionBtn {{ background-color: #1E1E24; border-radius: 4px; font-weight: bold; color: {TEXT_MAIN}; border: 1px solid #2A2A35; padding: 4px 8px; }}
            QPushButton.ActionBtn:hover {{ background-color: #2A2A35; }}
            
            QPushButton.SmallBtn {{ background-color: #1E1E24; border-radius: 4px; font-weight: bold; color: {TEXT_MAIN}; border: 1px solid #2A2A35; width: 25px; height: 25px; }}
            QPushButton.SmallBtn:hover {{ background-color: {self.current_accent_color}; }}
            
            QLineEdit, QComboBox {{ background-color: #1E1E24; border: 1px solid #2A2A35; border-radius: 4px; padding: 4px; color: {TEXT_MAIN}; }}
            QLineEdit:focus, QComboBox:focus {{ border: 1px solid {self.current_accent_color}; }}
            
            QComboBox QAbstractItemView {{ background-color: #1E1E24; color: {TEXT_MAIN}; selection-background-color: {self.current_accent_color}; border: 1px solid #2A2A35; outline: none; }}
            
            QSpinBox, QDoubleSpinBox {{ background-color: #1E1E24; border: 1px solid #2A2A35; border-radius: 4px; color: {TEXT_MAIN}; padding-right: 15px; min-height: 24px; }}
            QSpinBox::up-button, QDoubleSpinBox::up-button {{ subcontrol-origin: border; subcontrol-position: top right; width: 16px; border-left: 1px solid #2A2A35; border-bottom: 1px solid #2A2A35; border-top-right-radius: 3px; }}
            QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover {{ background-color: #2A2A35; }}
            QSpinBox::down-button, QDoubleSpinBox::down-button {{ subcontrol-origin: border; subcontrol-position: bottom right; width: 16px; border-left: 1px solid #2A2A35; border-bottom-right-radius: 3px; }}
            QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {{ background-color: #2A2A35; }}
            
            QTabWidget::pane {{ border: 1px solid #1E1E24; border-radius: 4px; background: {PANEL_COLOR}; top: -1px; }}
            QTabBar::tab {{ background: {BG_COLOR}; color: {TEXT_MUTED}; padding: 8px 20px; border: 1px solid #1E1E24; border-top-left-radius: 4px; border-top-right-radius: 4px; margin-right: 2px; }}
            QTabBar::tab:selected {{ background: {PANEL_COLOR}; color: {self.current_accent_color}; border-bottom-color: {PANEL_COLOR}; font-weight: bold; }}
            
            QToolTip {{ background-color: #1A1A21; color: {TEXT_MAIN}; border: 1px solid {self.current_accent_color}; padding: 5px; border-radius: 4px; }}
        """

    def update_dynamic_colors(self):
        self.setStyleSheet(self.get_stylesheet())
        self.lbl_logo.setStyleSheet(f"color: {self.current_accent_color}; font-size: 24px; font-weight: 900; padding-left: 20px; margin-bottom: 20px;")
        self.btn_close.setStyleSheet(f"QPushButton {{ background: transparent; border: none; font-weight: bold; }} QPushButton:hover {{ background: {self.current_accent_color}; color: white; }}")
        
        if self.macro_enabled:
            self.lbl_status.setStyleSheet(f"color: {self.current_accent_color}; font-size: 16px; font-weight: bold; padding-left: 20px;")

    def init_ui(self):
        central_widget = QWidget()
        central_widget.setObjectName("CentralWidget")
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.title_bar = QFrame()
        self.title_bar.setFixedHeight(40)
        self.title_bar.setStyleSheet(f"background-color: {BG_COLOR};")
        
        title_layout = QHBoxLayout(self.title_bar)
        title_layout.setContentsMargins(15, 0, 10, 0)
        
        lbl_title = QLabel("KERIHERI CLICKER v8.1")
        lbl_title.setStyleSheet(f"color: {TEXT_MUTED}; font-weight: bold; font-size: 12px;")
        title_layout.addWidget(lbl_title)
        title_layout.addStretch()
        
        btn_min = QPushButton("—")
        btn_min.setFixedSize(40, 30)
        btn_min.setStyleSheet("QPushButton { background: transparent; border: none; font-weight: bold; } QPushButton:hover { background: #1E1E24; }")
        btn_min.clicked.connect(self.showMinimized)
        
        self.btn_close = QPushButton("✕")
        self.btn_close.setFixedSize(40, 30)
        self.btn_close.clicked.connect(self.close_app)
        
        title_layout.addWidget(btn_min)
        title_layout.addWidget(self.btn_close)
        main_layout.addWidget(self.title_bar)

        content_layout = QHBoxLayout()
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        main_layout.addLayout(content_layout)

        self.sidebar = QFrame()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setFixedWidth(200)
        
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(0, 20, 0, 20)
        
        self.lbl_logo = QLabel("KERIHERI")
        sidebar_layout.addWidget(self.lbl_logo)

        self.menu_group = QButtonGroup(self)
        self.stacked_widget = QStackedWidget()
        menus = ["CLICKER", "LEGIT", "AUTOMATION", "KOPANIE", "CZAT", "BINDS", "CONFIG", "INFO"] 
        
        for idx, text in enumerate(menus):
            btn = QPushButton(text)
            btn.setCheckable(True)
            btn.setFixedHeight(45)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setProperty("class", "MenuButton")
            self.menu_group.addButton(btn, idx)
            sidebar_layout.addWidget(btn)
            btn.clicked.connect(lambda checked, i=idx: self.stacked_widget.setCurrentIndex(i))
            
            page = QFrame()
            page_layout = QVBoxLayout(page)
            page_layout.setContentsMargins(30, 30, 30, 30)
            
            lbl_page_title = QLabel(text)
            lbl_page_title.setStyleSheet("font-size: 24px; font-weight: bold;")
            page_layout.addWidget(lbl_page_title)
            
            if text == "CLICKER": 
                self.setup_clicker_tab(page_layout)
            elif text == "LEGIT": 
                self.setup_legit_tab(page_layout)
            elif text == "AUTOMATION": 
                self.setup_auto_tab(page_layout)
            elif text == "KOPANIE": 
                self.setup_mining_tab(page_layout)
            elif text == "CZAT": 
                self.setup_chat_tab(page_layout)
            elif text == "BINDS": 
                self.setup_binds_tab(page_layout)
            elif text == "CONFIG": 
                self.setup_config_tab(page_layout)
            elif text == "INFO": 
                self.setup_info_tab(page_layout)
            
            self.stacked_widget.addWidget(page)

        self.menu_group.button(0).setChecked(True)
        sidebar_layout.addStretch()
        
        self.lbl_status = QLabel("STATUS: [ OFF ]")
        self.lbl_status.setStyleSheet("color: #555; font-size: 16px; font-weight: bold; padding-left: 20px;")
        sidebar_layout.addWidget(self.lbl_status)
        sidebar_layout.addSpacing(15)
        
        self.lbl_nickname = QLabel("User: Niezalogowany")
        self.lbl_nickname.setStyleSheet(f"color: {TEXT_MAIN}; font-weight: bold; font-size: 14px; padding-left: 20px;")
        sidebar_layout.addWidget(self.lbl_nickname)
        
        self.lbl_session = QLabel("Sesja: 00:00:00")
        self.lbl_session.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px; padding-left: 20px; padding-bottom: 5px;")
        sidebar_layout.addWidget(self.lbl_session)
        
        content_layout.addWidget(self.sidebar)
        content_layout.addWidget(self.stacked_widget)
        
        self.update_dynamic_colors()

    def force_legit_toggles(self, is_legit):
        if is_legit: 
            self.cb_lpm_en.setChecked(False)
        
    def force_blatant_toggles(self, is_blatant):
        if is_blatant: 
            self.cb_legit_en.setChecked(False)

    def toggle_topmost(self, checked):
        if checked:
            self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        else:
            self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowStaysOnTopHint)
        self.show()

    def choose_color(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.current_accent_color = color.name()
            self.update_dynamic_colors()

    def setup_clicker_tab(self, layout):
        tabs = QTabWidget()
        
        tab_lpm = QWidget()
        lpm_layout = QVBoxLayout(tab_lpm)
        lpm_layout.setContentsMargins(20, 20, 20, 20)
        
        lpm_top_layout = QHBoxLayout()
        self.cb_lpm_en = QCheckBox("Aktywuj Blatant LPM")
        self.cb_lpm_en.setToolTip("Klasyczny, szybki clicker bez wahań CPS. Jeśli go włączysz, tryb Legit zostanie zdezaktywowany.")
        lpm_top_layout.addWidget(self.cb_lpm_en)
        self.cb_lpm_en.toggled.connect(self.force_blatant_toggles)
        
        self.cb_track_inv = QCheckBox("Śledzenie Ekwipunku (E)")
        self.cb_track_inv.setToolTip("Makro automatycznie przestaje klikać, gdy otworzysz ekwipunek pod 'E'.")
        self.cb_track_inv.setChecked(True)
        lpm_top_layout.addSpacing(20)
        lpm_top_layout.addWidget(self.cb_track_inv)
        lpm_top_layout.addStretch()
        
        self.combo_lpm_mode = QComboBox()
        self.combo_lpm_mode.addItems(["Tryb: Trzymaj (Hold)", "Tryb: Ciągły (Toggle)"])
        lpm_top_layout.addWidget(self.combo_lpm_mode)
        lpm_layout.addLayout(lpm_top_layout)
        
        lpm_cps_layout = QHBoxLayout()
        self.lbl_lpm_cps = QLabel("CPS: 15.0")
        self.slider_lpm_cps = QSlider(Qt.Orientation.Horizontal)
        # ZMIANA: Max CPS zwiększone do 100.0
        self.slider_lpm_cps.setRange(10, 1000)
        self.slider_lpm_cps.setValue(150)
        self.slider_lpm_cps.valueChanged.connect(lambda v: self.lbl_lpm_cps.setText(f"CPS: {v/10:.1f}"))
        lpm_cps_layout.addWidget(QLabel("Speed"))
        lpm_cps_layout.addWidget(self.slider_lpm_cps)
        lpm_cps_layout.addWidget(self.lbl_lpm_cps)
        lpm_layout.addLayout(lpm_cps_layout)
        
        garda_layout = QHBoxLayout()
        self.cb_auto_garda = QCheckBox("Auto-Garda")
        self.cb_auto_garda.setToolTip("Automatycznie wykonuje Block-Hit chroniący przed obrażeniami.")
        garda_layout.addWidget(self.cb_auto_garda)
        garda_layout.addWidget(QLabel("Interwał (ms):"))
        
        self.spin_garda_int = QSpinBox()
        self.spin_garda_int.setRange(100, 1000)
        self.spin_garda_int.setSingleStep(50)
        self.spin_garda_int.setValue(500)
        garda_layout.addWidget(self.spin_garda_int)
        garda_layout.addSpacing(15)
        
        self.cb_lpm_wtap = QCheckBox("W-Tap")
        self.cb_lpm_wtap.setToolTip("Automatycznie zwalnia klawisz W, by resetować odrzut.")
        garda_layout.addWidget(self.cb_lpm_wtap)
        garda_layout.addWidget(QLabel("Interwał (ms):"))
        
        self.spin_lpm_wtap = QSpinBox()
        self.spin_lpm_wtap.setRange(100, 1000)
        self.spin_lpm_wtap.setSingleStep(50)
        self.spin_lpm_wtap.setValue(500)
        garda_layout.addWidget(self.spin_lpm_wtap)
        garda_layout.addStretch()
        lpm_layout.addLayout(garda_layout)
        
        slts_drop = QHBoxLayout()
        self.cb_dp_active = QCheckBox("Włącz Drop Protect (Globalny)")
        self.cb_dp_active.setToolTip("Blokuje wyrzucenie przedmiotu (Drop Key) z wybranych poniżej slotów.")
        slts_drop.addWidget(self.cb_dp_active)
        slts_drop.addSpacing(15)
        slts_drop.addWidget(QLabel("Blokuj Sloty:"))
        
        self.dp_slots_cb = []
        for i in range(1, 10):
            cb = QCheckBox(str(i))
            self.dp_slots_cb.append(cb)
            slts_drop.addWidget(cb)
        slts_drop.addStretch()
        lpm_layout.addLayout(slts_drop)
        
        lpm_slots_layout = QHBoxLayout()
        lpm_slots_layout.addWidget(QLabel("Aktywne Sloty LPM:"))
        
        self.lpm_slots_cb = []
        for i in range(1, 10):
            cb = QCheckBox(str(i))
            cb.setChecked(True)
            self.lpm_slots_cb.append(cb)
            lpm_slots_layout.addWidget(cb)
        lpm_slots_layout.addStretch()
        lpm_layout.addLayout(lpm_slots_layout)
        lpm_layout.addStretch()

        tab_ppm = QWidget()
        ppm_layout = QVBoxLayout(tab_ppm)
        ppm_layout.setContentsMargins(20, 20, 20, 20)
        
        ppm_header = QHBoxLayout()
        self.cb_ppm_en = QCheckBox("Aktywuj PPM")
        ppm_header.addWidget(self.cb_ppm_en)
        
        self.combo_ppm_mode = QComboBox()
        self.combo_ppm_mode.addItems(["Tryb: Trzymaj (Hold)", "Tryb: Ciągły (Toggle)"])
        ppm_header.addSpacing(20)
        ppm_header.addWidget(self.combo_ppm_mode)
        ppm_header.addStretch()
        
        self.btn_ppm_bind = self.create_bind_btn("F", "Aktywacja PPM")
        self.btn_ppm_bind.setToolTip("Fizyczny przycisk aktywujący Auto-PPM. Może być klawiszem z klawiatury lub myszy.")
        self.btn_ppm_bind.setFixedSize(120, 25)
        ppm_header.addWidget(self.btn_ppm_bind)
        ppm_layout.addLayout(ppm_header)
        
        ppm_cps_layout = QHBoxLayout()
        self.lbl_ppm_cps = QLabel("CPS: 30")
        self.slider_ppm_cps = QSlider(Qt.Orientation.Horizontal)
        self.slider_ppm_cps.setRange(10, 100)
        self.slider_ppm_cps.setValue(30)
        self.slider_ppm_cps.valueChanged.connect(lambda v: self.lbl_ppm_cps.setText(f"CPS: {v}"))
        ppm_cps_layout.addWidget(QLabel("Speed"))
        ppm_cps_layout.addWidget(self.slider_ppm_cps)
        ppm_cps_layout.addWidget(self.lbl_ppm_cps)
        ppm_layout.addLayout(ppm_cps_layout)
        
        ppm_slots_layout = QHBoxLayout()
        ppm_slots_layout.addWidget(QLabel("Sloty:"))
        
        self.ppm_slots_cb = []
        for i in range(1, 10):
            cb = QCheckBox(str(i))
            cb.setChecked(True)
            self.ppm_slots_cb.append(cb)
            ppm_slots_layout.addWidget(cb)
        ppm_slots_layout.addStretch()
        ppm_layout.addSpacing(10)
        ppm_layout.addLayout(ppm_slots_layout)
        ppm_layout.addStretch()

        tabs.addTab(tab_lpm, " Lewy Przycisk (LPM) ")
        tabs.addTab(tab_ppm, " Prawy Przycisk (PPM) ")
        layout.addWidget(tabs)
        layout.addStretch()

    def setup_legit_tab(self, layout):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setProperty("class", "Card")
        
        content = QWidget()
        cl = QVBoxLayout(content)
        cl.setContentsMargins(20, 20, 20, 20)
        
        h1 = QHBoxLayout()
        self.cb_legit_en = QCheckBox("Aktywuj LEGIT LPM")
        self.cb_legit_en.setToolTip("Zaawansowany algorytm Gaussa naśladujący ludzkie klikanie. Bezpieczny dla antycheatów.")
        h1.addWidget(self.cb_legit_en)
        self.cb_legit_en.toggled.connect(self.force_legit_toggles)
        
        self.combo_legit_mode = QComboBox()
        self.combo_legit_mode.addItems(["Tryb: Trzymaj (Hold)", "Tryb: Ciągły (Toggle)"])
        h1.addStretch()
        h1.addWidget(self.combo_legit_mode)
        cl.addLayout(h1)
        
        h2 = QHBoxLayout()
        self.lbl_legit_cps = QLabel("Target CPS: 10.0")
        self.sld_legit_cps = QSlider(Qt.Orientation.Horizontal)
        self.sld_legit_cps.setRange(50, 200)
        self.sld_legit_cps.setValue(100)
        self.sld_legit_cps.valueChanged.connect(lambda v: self.lbl_legit_cps.setText(f"Target CPS: {v/10:.1f}"))
        h2.addWidget(QLabel("Szybkość:"))
        h2.addWidget(self.sld_legit_cps)
        h2.addWidget(self.lbl_legit_cps)
        cl.addLayout(h2)

        h3 = QHBoxLayout()
        self.lbl_legit_var = QLabel("Humanizacja: 30%")
        self.sld_legit_var = QSlider(Qt.Orientation.Horizontal)
        self.sld_legit_var.setRange(0, 100)
        self.sld_legit_var.setValue(30)
        self.sld_legit_var.valueChanged.connect(lambda v: self.lbl_legit_var.setText(f"Humanizacja: {v}%"))
        h3.addWidget(QLabel("Wariancja:"))
        h3.addWidget(self.sld_legit_var)
        h3.addWidget(self.lbl_legit_var)
        cl.addLayout(h3)
        
        cl.addSpacing(10)
        
        h_jitter = QHBoxLayout()
        self.cb_jitter = QCheckBox("Zwykły Jitter (Ruch Myszy)")
        self.cb_jitter.setToolTip("Ostre wibracje celownika symulujące silne napinanie mięśni ramienia.")
        h_jitter.addWidget(self.cb_jitter)
        self.lbl_jitter_str = QLabel("Siła: 2 px")
        self.sld_jitter = QSlider(Qt.Orientation.Horizontal)
        self.sld_jitter.setRange(1, 10)
        self.sld_jitter.setValue(2)
        self.sld_jitter.valueChanged.connect(lambda v: self.lbl_jitter_str.setText(f"Siła: {v} px"))
        h_jitter.addWidget(self.sld_jitter)
        h_jitter.addWidget(self.lbl_jitter_str)
        cl.addLayout(h_jitter)
        
        h_smooth = QHBoxLayout()
        self.cb_jitter_smooth = QCheckBox("Smooth Jitter (Płynne drgania)")
        self.cb_jitter_smooth.setToolTip("Algorytm krzywych, łagodnie pływający celownik dla naturalniejszego wyglądu nagrań.")
        h_smooth.addWidget(self.cb_jitter_smooth)
        self.lbl_jitter_smooth_str = QLabel("Siła: 2 px")
        self.sld_jitter_smooth = QSlider(Qt.Orientation.Horizontal)
        self.sld_jitter_smooth.setRange(1, 10)
        self.sld_jitter_smooth.setValue(2)
        self.sld_jitter_smooth.valueChanged.connect(lambda v: self.lbl_jitter_smooth_str.setText(f"Siła: {v} px"))
        h_smooth.addWidget(self.sld_jitter_smooth)
        h_smooth.addWidget(self.lbl_jitter_smooth_str)
        cl.addLayout(h_smooth)
        
        cl.addSpacing(10)
        
        h_fatigue = QHBoxLayout()
        self.cb_legit_fatigue = QCheckBox("In-Combat Fatigue (Spadek CPS i wzrost wariancji po 2 sekundach walki)")
        h_fatigue.addWidget(self.cb_legit_fatigue)
        h_fatigue.addStretch()
        cl.addLayout(h_fatigue)
        
        h_esports = QHBoxLayout()
        self.cb_legit_esports = QCheckBox("E-Sports Profiling (Nadpisuje ręczne suwaki CPS/Wariancji)")
        h_esports.addWidget(self.cb_legit_esports)
        self.combo_esports_profile = QComboBox()
        self.combo_esports_profile.addItems(["Butterfly (14 CPS)", "Jitter-Click (12 CPS)", "Claw-Grip (9 CPS)"])
        h_esports.addWidget(self.combo_esports_profile)
        h_esports.addStretch()
        cl.addLayout(h_esports)

        cl.addSpacing(10)
        
        garda_layout = QHBoxLayout()
        self.cb_legit_garda = QCheckBox("Auto-Garda (Block-Hit)")
        garda_layout.addWidget(self.cb_legit_garda)
        garda_layout.addWidget(QLabel("Interwał (ms):"))
        
        self.spin_legit_garda = QSpinBox()
        self.spin_legit_garda.setRange(100, 1000)
        self.spin_legit_garda.setSingleStep(50)
        self.spin_legit_garda.setValue(500)
        garda_layout.addWidget(self.spin_legit_garda)
        
        garda_layout.addSpacing(15)
        
        self.cb_legit_wtap = QCheckBox("W-Tap")
        garda_layout.addWidget(self.cb_legit_wtap)
        garda_layout.addWidget(QLabel("Interwał (ms):"))
        
        self.spin_legit_wtap = QSpinBox()
        self.spin_legit_wtap.setRange(100, 1000)
        self.spin_legit_wtap.setSingleStep(50)
        self.spin_legit_wtap.setValue(500)
        garda_layout.addWidget(self.spin_legit_wtap)
        garda_layout.addStretch()
        cl.addLayout(garda_layout)

        slot_lay = QHBoxLayout()
        slot_lay.addWidget(QLabel("Aktywne Sloty:"))
        self.legit_slots_cb = []
        for i in range(1, 10):
            cb = QCheckBox(str(i))
            cb.setChecked(True)
            self.legit_slots_cb.append(cb)
            slot_lay.addWidget(cb)
        slot_lay.addStretch()
        cl.addLayout(slot_lay)
        
        info = QLabel("Ten tryb automatycznie zastępuje klasyczny LPM. Opiera się na rozkładzie normalnym i płynnej interpolacji wektorowej.")
        info.setStyleSheet(f"color: {TEXT_MUTED};")
        info.setWordWrap(True)
        cl.addWidget(info)
        
        cl.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll)

    def update_vescape_time(self):
        v = self.combo_vescape_pick.currentIndex()
        t_map = {0: 150, 1: 250, 2: 350, 3: 650, 4: 450, 5: 800, 6: 1550}
        self.sp_vescape_ms.setValue(t_map.get(v, 400))

    def setup_auto_tab(self, layout):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setProperty("class", "Card")
        
        content = QWidget()
        cl = QVBoxLayout(content)
        cl.setContentsMargins(20, 20, 20, 20)

        def add_auto_row(label, bind_name, slot_val, ms_val, extra=None):
            h = QHBoxLayout()
            h.addWidget(QLabel(label))
            
            btn = self.create_bind_btn("None", bind_name)
            h.addWidget(btn)
            
            spin_slot = QSpinBox()
            spin_slot.setRange(1, 9)
            spin_slot.setValue(slot_val)
            h.addWidget(QLabel("Slot:"))
            h.addWidget(spin_slot)
            
            spin_ms = QSpinBox()
            spin_ms.setRange(10, 2000)
            spin_ms.setSingleStep(10)
            spin_ms.setValue(ms_val)
            h.addWidget(QLabel("Opóźnienie (ms):"))
            h.addWidget(spin_ms)
            
            spin_extra = None
            if extra:
                h.addWidget(QLabel(extra[0]))
                spin_extra = QSpinBox()
                spin_extra.setRange(100, 30000)
                spin_extra.setSingleStep(100)
                spin_extra.setValue(extra[1])
                h.addWidget(spin_extra)
                
            h.addStretch()
            cl.addLayout(h)
            return btn, spin_slot, spin_ms, spin_extra

        # ZMIANA: Rozdzielenie perły i śnieżki
        self.btn_a_pearl, self.sp_a_pearl_slot, self.sp_a_pearl_ms, _ = add_auto_row("Auto-Perła:", "Auto Pearl", 2, 50)
        self.btn_a_snowball, self.sp_a_snowball_slot, self.sp_a_snowball_ms, _ = add_auto_row("Auto-Śnieżka:", "Auto Snowball", 3, 50)
        self.btn_a_rod, self.sp_a_rod_slot, self.sp_a_rod_ms, _ = add_auto_row("Auto-Wędka:", "Auto Rod", 4, 150)
        self.btn_a_water, self.sp_a_water_slot, self.sp_a_water_ms, self.sp_a_water_look = add_auto_row("Auto-Woda (Pod siebie):", "Auto Water", 5, 50, ("Wektor kamery:", 2000))
        self.btn_a_punch, self.sp_a_punch_slot, self.sp_a_punch_ms, _ = add_auto_row("Auto-Punch (Łuk w siebie):", "Auto Punch", 6, 350)
        
        cl.addSpacing(15)
        
        h_armor = QHBoxLayout()
        h_armor.addWidget(QLabel("Auto-Zbroja (Szybkie ubieranie z EQ):"))
        self.btn_a_armor = self.create_bind_btn("None", "Auto Armor")
        self.btn_a_armor.setToolTip("Szybkie wciśnięcie PPM 4 razy na hotbarze, żeby ubrać pancerz.")
        h_armor.addWidget(self.btn_a_armor)
        h_armor.addStretch()
        cl.addLayout(h_armor)

        h_req = QHBoxLayout()
        h_req.addWidget(QLabel("Auto-Dołączanie (Re-Queue):"))
        self.btn_a_requeue = self.create_bind_btn("None", "Auto Requeue")
        h_req.addWidget(self.btn_a_requeue)
        h_req.addWidget(QLabel("Komenda:"))
        self.in_requeue_cmd = QLineEdit()
        self.in_requeue_cmd.setText("/play solo_normal")
        h_req.addWidget(self.in_requeue_cmd)
        h_req.addStretch()
        cl.addLayout(h_req)

        cl.addSpacing(15)

        h_eat = QHBoxLayout()
        h_eat.addWidget(QLabel("Jedzenie w biegu (Glitch-Eat):"))
        self.btn_a_eat = self.create_bind_btn("None", "Auto Eat")
        h_eat.addWidget(self.btn_a_eat)
        
        h_eat.addWidget(QLabel("Slot:"))
        self.sp_eat_slot = QSpinBox()
        self.sp_eat_slot.setRange(1, 9)
        self.sp_eat_slot.setValue(9)
        h_eat.addWidget(self.sp_eat_slot)
        
        h_eat.addWidget(QLabel("Wait 1:"))
        self.sp_eat_v1 = QSpinBox()
        self.sp_eat_v1.setRange(1, 1000)
        self.sp_eat_v1.setValue(20)
        h_eat.addWidget(self.sp_eat_v1)
        
        h_eat.addWidget(QLabel("Wait 2:"))
        self.sp_eat_v2 = QSpinBox()
        self.sp_eat_v2.setRange(1, 1000)
        self.sp_eat_v2.setValue(150)
        h_eat.addWidget(self.sp_eat_v2)
        
        h_eat.addWidget(QLabel("Wait 3:"))
        self.sp_eat_time = QSpinBox()
        self.sp_eat_time.setRange(100, 10000)
        self.sp_eat_time.setValue(2500)
        h_eat.addWidget(self.sp_eat_time)
        
        h_eat.addStretch()
        cl.addLayout(h_eat)
        cl.addSpacing(15)
        
        hv = QHBoxLayout()
        hv.addWidget(QLabel("V-Escape (Ucieczka do góry):"))
        self.btn_a_vescape = self.create_bind_btn("None", "V-Escape Toggle")
        hv.addWidget(self.btn_a_vescape)
        
        hv.addWidget(QLabel("Slot Kilofa:"))
        self.sp_vescape_pick = QSpinBox()
        self.sp_vescape_pick.setRange(1,9)
        self.sp_vescape_pick.setValue(1)
        hv.addWidget(self.sp_vescape_pick)
        
        hv.addWidget(QLabel("Slot Bloków:"))
        self.sp_vescape_block = QSpinBox()
        self.sp_vescape_block.setRange(1,9)
        self.sp_vescape_block.setValue(2)
        hv.addWidget(self.sp_vescape_block)
        
        self.combo_vescape_pick = QComboBox()
        self.combo_vescape_pick.addItems([
            "Diamentowy Wydajność V", 
            "Diamentowy Wydajność IV", 
            "Diamentowy Wydajność III", 
            "Diamentowy Zwykły", 
            "Żelazny Wydajność III", 
            "Żelazny Zwykły", 
            "Kamienny"
        ])
        self.combo_vescape_pick.currentIndexChanged.connect(self.update_vescape_time)
        hv.addWidget(self.combo_vescape_pick)
        
        hv.addWidget(QLabel("Czas (ms):"))
        self.sp_vescape_ms = QSpinBox()
        self.sp_vescape_ms.setRange(50, 5000)
        self.sp_vescape_ms.setValue(150)
        hv.addWidget(self.sp_vescape_ms)
        hv.addStretch()
        cl.addLayout(hv)
        cl.addSpacing(15)

        h_lag = QHBoxLayout()
        h_lag.addWidget(QLabel("Lag Switch (Wymaga uruchomienia jako Admin):"))
        self.btn_a_lag = self.create_bind_btn("None", "Lag Switch")
        h_lag.addWidget(self.btn_a_lag)
        h_lag.addWidget(QLabel("Czas blokady (s):"))
        
        self.sp_a_lag_sec = QSpinBox()
        self.sp_a_lag_sec.setRange(1, 10)
        self.sp_a_lag_sec.setValue(3)
        h_lag.addWidget(self.sp_a_lag_sec)
        h_lag.addStretch()
        cl.addLayout(h_lag)

        info = QLabel("Pamiętaj, że Auto-Woda używa wektorów relatywnych. Powrót nie zawsze jest w 100% perfekcyjny ze względu na limit 90 stopni PITCH w Minecraft.")
        info.setStyleSheet(f"color: {TEXT_MUTED}; margin-top: 10px;")
        info.setWordWrap(True)
        cl.addWidget(info)
        cl.addStretch()
        
        scroll.setWidget(content)
        layout.addWidget(scroll)

    def setup_mining_tab(self, layout):
        tabs = QTabWidget()
        
        tab_533 = QWidget()
        l_533 = QVBoxLayout(tab_533)
        l_533.setContentsMargins(20, 20, 20, 20)
        
        h1 = QHBoxLayout()
        h1.addWidget(QLabel("Bind (ON/OFF):"))
        self.btn_533_bind = self.create_bind_btn("None", "Aktywacja AFK 5/3/3")
        h1.addWidget(self.btn_533_bind)
        h1.addStretch()
        
        h1.addWidget(QLabel("Slot Kilofa:"))
        self.spin_pickaxe_slot = QSpinBox()
        self.spin_pickaxe_slot.setRange(1, 9)
        self.spin_pickaxe_slot.setValue(1)
        h1.addWidget(self.spin_pickaxe_slot)
        h1.addSpacing(10)
        
        h1.addWidget(QLabel("Slot Jedzenia:"))
        self.spin_food_slot = QSpinBox()
        self.spin_food_slot.setRange(1, 9)
        self.spin_food_slot.setValue(9)
        h1.addWidget(self.spin_food_slot)
        
        h1.addWidget(QLabel("Co ile min:"))
        self.spin_food_time = QDoubleSpinBox()
        self.spin_food_time.setRange(0, 60)
        self.spin_food_time.setSingleStep(0.5)
        self.spin_food_time.setValue(5.0)
        h1.addWidget(self.spin_food_time)
        l_533.addLayout(h1)

        self.cb_mining_sneak = QCheckBox("Kucaj (Sneak) podczas kopania 5/3/3 i 6/3/3")
        l_533.addWidget(self.cb_mining_sneak)

        l_533.addSpacing(10)
        cmd_header = QHBoxLayout()
        cmd_header.addWidget(QLabel("Cykliczne Komendy:"))
        
        cmd_header.addSpacing(15)
        cmd_header.addWidget(QLabel("Szybkość pisania (ms):"))
        self.spin_cmd_delay = QSpinBox()
        self.spin_cmd_delay.setRange(1, 1000)
        self.spin_cmd_delay.setValue(40)
        self.spin_cmd_delay.setToolTip("Odstęp czasowy przy wpisywaniu komend. Mniejszy = szybsze pisanie.")
        cmd_header.addWidget(self.spin_cmd_delay)
        
        cmd_header.addStretch()
        btn_add_cmd = QPushButton("+ Dodaj")
        btn_add_cmd.setProperty("class", "ActionBtn")
        btn_add_cmd.clicked.connect(self.add_cmd_row)
        cmd_header.addWidget(btn_add_cmd)
        l_533.addLayout(cmd_header)

        self.cmd_scroll = QScrollArea()
        self.cmd_scroll.setWidgetResizable(True)
        self.cmd_container = QWidget()
        self.cmd_container.setObjectName("CmdContainer")
        self.cmd_layout = QVBoxLayout(self.cmd_container)
        self.cmd_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.cmd_scroll.setWidget(self.cmd_container)
        l_533.addWidget(self.cmd_scroll)
        
        tab_633 = QWidget()
        l_633 = QVBoxLayout(tab_633)
        l_633.setContentsMargins(20, 20, 20, 20)
        
        h2 = QHBoxLayout()
        h2.addWidget(QLabel("Bind (ON/OFF):"))
        self.btn_633_bind = self.create_bind_btn("None", "Aktywacja AFK 6/3/3")
        h2.addWidget(self.btn_633_bind)
        h2.addStretch()
        l_633.addLayout(h2)
        
        mode_box = QHBoxLayout()
        self.rb_up = QRadioButton("Patrząc do góry (Wymiary np. 8x3)")
        self.rb_up.setChecked(True)
        self.rb_fwd = QRadioButton("Patrząc przed siebie (Długość np. 15x1)")
        mode_box.addWidget(self.rb_up)
        mode_box.addWidget(self.rb_fwd)
        mode_box.addStretch()
        l_633.addLayout(mode_box)
        
        dim_box = QHBoxLayout()
        dim_box.addWidget(QLabel("Szerokość/Długość:"))
        self.spin_w = QSpinBox()
        self.spin_w.setRange(1, 50)
        self.spin_w.setValue(8)
        dim_box.addWidget(self.spin_w)
        
        dim_box.addWidget(QLabel("Głębokość (Tylko dla trybu Góry):"))
        self.spin_d = QSpinBox()
        self.spin_d.setRange(1, 50)
        self.spin_d.setValue(3)
        dim_box.addWidget(self.spin_d)
        dim_box.addStretch()
        l_633.addLayout(dim_box)
        
        info = QLabel("Sloty broni, jedzenie i komendy są współdzielone z zakładką 5/3/3.")
        info.setStyleSheet(f"color: {TEXT_MUTED};")
        info.setWordWrap(True)
        l_633.addWidget(info)
        l_633.addStretch()

        tab_leaves = QWidget()
        l_leaves = QVBoxLayout(tab_leaves)
        l_leaves.setContentsMargins(20, 20, 20, 20)
        
        h3 = QHBoxLayout()
        h3.addWidget(QLabel("Bind (ON/OFF):"))
        self.btn_leaves_bind = self.create_bind_btn("None", "Aktywacja Liści")
        h3.addWidget(self.btn_leaves_bind)
        h3.addStretch()
        l_leaves.addLayout(h3)
        
        h4 = QHBoxLayout()
        h4.addWidget(QLabel("Slot Liści:"))
        self.spin_leaves_slot = QSpinBox()
        self.spin_leaves_slot.setRange(1, 9)
        self.spin_leaves_slot.setValue(2)
        h4.addWidget(self.spin_leaves_slot)
        h4.addSpacing(10)
        
        h4.addWidget(QLabel("Slot Nożyc:"))
        self.spin_shears_slot = QSpinBox()
        self.spin_shears_slot.setRange(1, 9)
        self.spin_shears_slot.setValue(1)
        h4.addWidget(self.spin_shears_slot)
        h4.addSpacing(10)
        
        h4.addWidget(QLabel("Komenda /repair co (minut):"))
        self.spin_leaves_repair = QDoubleSpinBox()
        self.spin_leaves_repair.setRange(0, 60)
        self.spin_leaves_repair.setSingleStep(0.5)
        self.spin_leaves_repair.setValue(5.0)
        h4.addWidget(self.spin_leaves_repair)
        h4.addStretch()
        l_leaves.addLayout(h4)
        
        info_leaves = QLabel("Tryb kopania liści na bieżąco stawia liście i zamienia slot na nożyce, by je zniszczyć.")
        info_leaves.setStyleSheet(f"color: {TEXT_MUTED};")
        info_leaves.setWordWrap(True)
        l_leaves.addWidget(info_leaves)
        l_leaves.addStretch()

        tabs.addTab(tab_533, " Kopanie 5/3/3 ")
        tabs.addTab(tab_633, " Kopanie 6/3/3 ")
        tabs.addTab(tab_leaves, " Kopanie Liści ")
        layout.addWidget(tabs)
        layout.addStretch()

    def add_cmd_row(self):
        row = CommandRow(self.remove_cmd_row)
        self.cmd_rows.append(row)
        self.cmd_layout.addWidget(row)

    def remove_cmd_row(self, row):
        self.cmd_rows.remove(row)
        self.cmd_layout.removeWidget(row)
        row.deleteLater()

    def setup_chat_tab(self, layout):
        card = QFrame()
        card.setProperty("class", "Card")
        l = QVBoxLayout(card)
        l.setContentsMargins(20, 20, 20, 20)
        
        # NOWOŚĆ: Ustawienia prędkości pisania dla czatu
        speed_layout = QHBoxLayout()
        speed_layout.addWidget(QLabel("Prędkość wpisywania komend (ms):"))
        self.spin_chat_speed = QSpinBox()
        self.spin_chat_speed.setRange(10, 1000)
        self.spin_chat_speed.setValue(50)
        self.spin_chat_speed.setToolTip("Odstęp czasowy w milisekundach pomiędzy każdą wciskaną literą przez makro na czacie.")
        speed_layout.addWidget(self.spin_chat_speed)
        speed_layout.addStretch()
        l.addLayout(speed_layout)
        l.addSpacing(15)

        cmd_header = QHBoxLayout()
        cmd_header.addWidget(QLabel("Skróty Klawiszowe Czatu (W trakcie gry wciśnij klawisz, by makro wpisało komendę):"))
        cmd_header.addStretch()
        
        btn_add_cmd = QPushButton("+ Dodaj Skrót")
        btn_add_cmd.setProperty("class", "ActionBtn")
        btn_add_cmd.clicked.connect(self.add_chat_macro_row)
        cmd_header.addWidget(btn_add_cmd)
        l.addLayout(cmd_header)

        self.chat_scroll = QScrollArea()
        self.chat_scroll.setWidgetResizable(True)
        self.chat_container = QWidget()
        self.chat_container.setObjectName("CmdContainer")
        
        self.chat_macro_layout = QVBoxLayout(self.chat_container)
        self.chat_macro_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        self.chat_scroll.setWidget(self.chat_container)
        l.addWidget(self.chat_scroll)
        layout.addWidget(card)

    def add_chat_macro_row(self):
        row = ChatMacroRow(self.remove_chat_macro_row, self.check_bind_conflict)
        self.all_bind_buttons.append(row.btn_bind)
        self.chat_macro_rows.append(row)
        self.chat_macro_layout.addWidget(row)

    def remove_chat_macro_row(self, row):
        if row.btn_bind in self.all_bind_buttons: 
            self.all_bind_buttons.remove(row.btn_bind)
        self.chat_macro_rows.remove(row)
        self.chat_macro_layout.removeWidget(row)
        row.deleteLater()

    def setup_binds_tab(self, layout):
        card = QFrame()
        card.setProperty("class", "Card")
        l = QVBoxLayout(card)
        l.setContentsMargins(20, 20, 20, 20)
        
        grid = QGridLayout()
        grid.setVerticalSpacing(15)
        grid.setHorizontalSpacing(30)
        
        self.slot_btns = []
        for i in range(1, 10):
            grid.addWidget(QLabel(f"Aktywacja Slotu {i}:"), i-1, 0)
            btn = self.create_bind_btn(str(i), f"Aktywacja Slot {i}")
            self.slot_btns.append(btn)
            grid.addWidget(btn, i-1, 1)

        sys_labels = [
            "Ekwipunek:", 
            "Czat:", 
            "Komenda:", 
            "Wyrzucanie (Naciśnij):", 
            "Minecraft Drop Key (Oszukany):", 
            "Kucanie (Sneak):"
        ]
        sys_defaults = ["E", "T", "/", "Q", "[", "Shift"]
        sys_actions = [
            "Ekwipunek w grze", 
            "Otwarcie czatu", 
            "Wpisanie komendy", 
            "Wyrzucenie przedmiotu", 
            "Klawisz wyrzucania MC", 
            "Kucanie"
        ]
        
        self.sys_btns = {}
        for i in range(len(sys_labels)):
            grid.addWidget(QLabel(sys_labels[i]), i, 2)
            btn = self.create_bind_btn(sys_defaults[i], sys_actions[i])
            self.sys_btns[sys_actions[i]] = btn
            grid.addWidget(btn, i, 3)
            
        info = QLabel("UWAGA: Aby Drop Protect działał poprawnie, w opcjach Minecrafta przypisz 'Wyrzucanie' do mało używanego klawisza (np. `[`). Ten sam znak wpisz powyżej w polu 'Minecraft Drop Key'. W pole 'Wyrzucanie (Naciśnij)' wpisz klawisz fizyczny (np. 'Q'), którym będziesz wyrzucać itemy na co dzień.")
        info.setStyleSheet(f"color: {TEXT_MUTED}; margin-top: 10px;")
        info.setWordWrap(True)
        
        l.addLayout(grid)
        l.addWidget(info)
        l.addStretch()
        layout.addWidget(card)

    def setup_config_tab(self, layout):
        card = QFrame()
        card.setProperty("class", "Card")
        l = QVBoxLayout(card)
        l.setContentsMargins(20, 20, 20, 20)
        
        cfg_top_layout = QHBoxLayout()
        cfg_top_layout.addWidget(QLabel("Globalny Włącznik/Wyłącznik Makra:"))
        self.btn_global_bind = self.create_bind_btn("F4", "Globalny Włącznik")
        cfg_top_layout.addWidget(self.btn_global_bind)
        cfg_top_layout.addStretch()
        
        self.cb_topmost = QCheckBox("Zawsze na wierzchu (TopMost)")
        self.cb_topmost.toggled.connect(self.toggle_topmost)
        cfg_top_layout.addWidget(self.cb_topmost)
        
        l.addLayout(cfg_top_layout)
        l.addSpacing(15)

        h_ghost = QHBoxLayout()
        h_ghost.addWidget(QLabel("Boss Key (Całkowite ukrycie GUI okna):"))
        self.btn_hide_bind = self.create_bind_btn("Insert", "Ukryj GUI")
        h_ghost.addWidget(self.btn_hide_bind)
        h_ghost.addStretch()
        l.addLayout(h_ghost)
        
        h_panic = QHBoxLayout()
        h_panic.addWidget(QLabel("Self-Destruct (Natychmiastowe zabicie procesu):"))
        self.btn_panic_bind = self.create_bind_btn("Delete", "Self-Destruct")
        self.btn_panic_bind.setToolTip("Natychmiast zamyka cały program i wyrzuca twardy reset klawiszy by odblokować ruch gracza.")
        h_panic.addWidget(self.btn_panic_bind)
        h_panic.addStretch()
        l.addLayout(h_panic)
        l.addSpacing(15)
        
        h_color = QHBoxLayout()
        h_color.addWidget(QLabel("Główny Kolor Interfejsu (Motyw GUI):"))
        self.btn_color_picker = QPushButton("Wybierz Kolor...")
        self.btn_color_picker.setProperty("class", "ActionBtn")
        self.btn_color_picker.clicked.connect(self.choose_color)
        h_color.addWidget(self.btn_color_picker)
        h_color.addStretch()
        l.addLayout(h_color)
        l.addSpacing(15)

        nick_layout = QHBoxLayout()
        lbl_nick = QLabel("Nazwa Gracza w MC:")
        self.input_nick = QLineEdit()
        self.input_nick.setPlaceholderText("Wpisz swój nick...")
        self.input_nick.textChanged.connect(self.update_nickname_display)
        nick_layout.addWidget(lbl_nick)
        nick_layout.addWidget(self.input_nick)
        l.addLayout(nick_layout)
        l.addSpacing(10)
        
        win_layout = QHBoxLayout()
        lbl_win = QLabel("Niestandardowa Nazwa Okna Gry (np. BlazingPack.pl):")
        self.input_window = QLineEdit()
        self.input_window.setPlaceholderText("Zostaw puste dla domyślnego")
        win_layout.addWidget(lbl_win)
        win_layout.addWidget(self.input_window)
        l.addLayout(win_layout)
        l.addSpacing(20)
        
        btn_save = QPushButton("ZAPISZ PROFIL")
        btn_save.setProperty("class", "ActionBtn")
        btn_save.setFixedHeight(45)
        btn_save.clicked.connect(self.save_config)
        
        btn_load = QPushButton("WCZYTAJ PROFIL")
        btn_load.setProperty("class", "ActionBtn")
        btn_load.setFixedHeight(45)
        btn_load.clicked.connect(self.load_config_dialog)
        
        l.addWidget(btn_save)
        l.addWidget(btn_load)
        layout.addWidget(card)
        layout.addStretch()

    def setup_info_tab(self, layout):
        card = QFrame()
        card.setProperty("class", "Card")
        l = QVBoxLayout(card)
        l.setContentsMargins(0, 0, 0, 0)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setProperty("class", "Card")
        
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(20, 20, 20, 20)
        
        def add_section(title, text):
            t_lbl = QLabel(title)
            t_lbl.setStyleSheet(f"color: {self.current_accent_color}; font-weight: bold; font-size: 16px; margin-top: 10px;")
            t_lbl.setWordWrap(True)
            
            c_lbl = QLabel(text)
            c_lbl.setWordWrap(True)
            c_lbl.setStyleSheet("line-height: 1.5; margin-bottom: 10px;")
            
            content_layout.addWidget(t_lbl)
            content_layout.addWidget(c_lbl)

        add_section("1. BEZPIECZEŃSTWO I ZAPORA PROCESÓW", 
                    "Keriheri Clicker posiada zaimplementowaną twardą zaporę (Strict Focus Isolation). Makro czatu ani żadne przyciski z zakładki Automation nie zadziałają, dopóki gra fizycznie nie będzie oknem aktywnym. Koniec z pisaniem komend na Messengerze czy blokowaniem klawiatury.")
        
        add_section("2. CLICKER (BLATANT I LEGIT GAUSS)", 
                    "Moduł Blatant obsługuje teraz natywne wsparcie do 100.0 CPS. Moduł Legit to technologia wprowadzająca matematyczny rozkład Gaussa, naturalnie naśladując ludzkie opóźnienia i zmęczenie. Do tego gładki 'Smooth Jitter' symulujący płynne mikrodrgania ramienia.")
        
        add_section("3. INTELIGENTNY CZAT", 
                    "Makro jest połączone z Twoją klawiaturą. Wejście w czat poprzez kliknięcie T lub / automatycznie czyści sprzętowy bufor i niepożądane skróty, eliminując zacinanie się okna przy powrocie (np. po wciśnięciu klawisza Esc). Możesz również swobodnie regulować prędkość makra czatowego.")
        
        add_section("4. ELASTYCZNA AUTOMATYZACJA (INSTANT DROP)", 
                    "System sprzętowej weryfikacji klawiszy (Debounce) dla Śnieżek i Pereł został opuszczony do 0.4s. Od teraz wystarczy kliknąć bind i przedmiot leci do przodu bez duszenia się skryptu czy wymogu wielokrotnego pukania w klawisz.")
        
        add_section("5. AUTO-GARDA I W-TAP", 
                    "Technologia Tick-Sync: Garda automatycznie wyzwala się we właściwych ramach czasowych Minecrafta, osłaniając przed atakami bez utraty Twojego pełnego pędu biegu. W-Tap sprzętowo uwalnia klawisz ruchu w dół na precyzyjnie wymierzony moment.")
        
        add_section("6. AUTO-ARMOR, V-ESCAPE I MLG", 
                    "Fast Equip nakłada cały pancerz w ułamku sekundy. Moduł ucieczki (V-Escape) sam zdejmuje kucanie przed lotem, ułatwiając perfekcyjne ucieczki w górę. Wektor kamery dla wody MLG można dostroić do każdego monitora, kompensując mechaniki ograniczeń myszy w Windowsie.")
        
        add_section("7. SYSTEM OCHRONY PRZED WYRZUCENIEM (DROP PROTECT)", 
                    "Makro przechwytuje Twój wciśnięty klawisz wyrzucania (np. Q) i ocenia, czy slot jest bezpieczny. Aby gra reagowała poprawnie, w Minecrafcie zmień klawisz wyrzucania na znak np. '[' i przypisz go w zakładce BINDS w pole 'Minecraft Drop Key'.")
        
        add_section("8. KONTAKT I WSPARCIE TECHNICZNE", 
                    "Masz pomysł na dalszy rozwój Keriheri Clicker lub napotkałeś błędy? Skontaktuj się ze mną na Discordzie:\n\nDiscord: keriheri")

        content_layout.addStretch()
        scroll.setWidget(content)
        l.addWidget(scroll)
        layout.addWidget(card)

    def update_nickname_display(self, text):
        display_text = text if text.strip() else "Niezalogowany"
        self.lbl_nickname.setText(f"User: {display_text}")

    def save_config(self):
        try:
            filepath, _ = QFileDialog.getSaveFileName(self, "Zapisz profil", "config.json", "JSON Files (*.json)")
            if not filepath: 
                return

            cmds_data = []
            for row in self.cmd_rows: 
                cmds_data.append({
                    "cmd": row.in_cmd.text(), 
                    "interval": row.spin_time.value(), 
                    "active": row.cb_active.isChecked()
                })
            
            chat_m = []
            for row in self.chat_macro_rows:
                b = row.btn_bind.current_key.lower()
                if b != "none": 
                    chat_m.append({"bind": b, "cmd": row.in_cmd.text()})

            data = {
                "user": {"nickname": self.input_nick.text()},
                "clicker": {
                    "lpm_en": self.cb_lpm_en.isChecked(), 
                    "lpm_cps": self.slider_lpm_cps.value(), 
                    "lpm_slots": [cb.isChecked() for cb in self.lpm_slots_cb], 
                    "lpm_mode": self.combo_lpm_mode.currentIndex(),
                    "dp_active": self.cb_dp_active.isChecked(),
                    "drop_protect": [cb.isChecked() for cb in self.dp_slots_cb],
                    "auto_garda": self.cb_auto_garda.isChecked(), 
                    "garda_interval": self.spin_garda_int.value(),
                    "lpm_wtap": self.cb_lpm_wtap.isChecked(), 
                    "lpm_wtap_ms": self.spin_lpm_wtap.value(),
                    "legit_en": self.cb_legit_en.isChecked(), 
                    "legit_cps": self.sld_legit_cps.value(), 
                    "legit_var": self.sld_legit_var.value(), 
                    "legit_jitter": self.cb_jitter.isChecked(), 
                    "legit_str": self.sld_jitter.value(), 
                    "legit_jitter_smooth": self.cb_jitter_smooth.isChecked(),
                    "legit_jitter_smooth_str": self.sld_jitter_smooth.value(),
                    "legit_fatigue": self.cb_legit_fatigue.isChecked(),
                    "legit_esports": self.cb_legit_esports.isChecked(),
                    "legit_esports_profile": self.combo_esports_profile.currentIndex(),
                    "legit_slots": [cb.isChecked() for cb in self.legit_slots_cb], 
                    "legit_mode": self.combo_legit_mode.currentIndex(),
                    "legit_garda": self.cb_legit_garda.isChecked(), 
                    "legit_garda_int": self.spin_legit_garda.value(), 
                    "legit_wtap": self.cb_legit_wtap.isChecked(), 
                    "legit_wtap_ms": self.spin_legit_wtap.value(),
                    "ppm_en": self.cb_ppm_en.isChecked(), 
                    "ppm_cps": self.slider_ppm_cps.value(), 
                    "ppm_slots": [cb.isChecked() for cb in self.ppm_slots_cb], 
                    "ppm_mode": self.combo_ppm_mode.currentIndex(),
                    "track_inv": self.cb_track_inv.isChecked()
                },
                "mining": {
                    "pickaxe_slot": self.spin_pickaxe_slot.value(), 
                    "food_slot": self.spin_food_slot.value(), 
                    "food_time": self.spin_food_time.value(),
                    "mode_up": self.rb_up.isChecked(), 
                    "w": self.spin_w.value(), 
                    "d": self.spin_d.value(), 
                    "sneak": self.cb_mining_sneak.isChecked(),
                    "commands": cmds_data,
                    "cmd_delay": self.spin_cmd_delay.value(),
                    "leaves_slot": self.spin_leaves_slot.value(), 
                    "shears_slot": self.spin_shears_slot.value(), 
                    "leaves_repair": self.spin_leaves_repair.value()
                },
                "chat_macro_delay": self.spin_chat_speed.value(),
                "auto": {
                    "pearl_bind": self.btn_a_pearl.current_key.lower(), 
                    "pearl_slot": self.sp_a_pearl_slot.value(), 
                    "pearl_delay": self.sp_a_pearl_ms.value(),
                    "snowball_bind": self.btn_a_snowball.current_key.lower(), 
                    "snowball_slot": self.sp_a_snowball_slot.value(), 
                    "snowball_delay": self.sp_a_snowball_ms.value(),
                    "rod_bind": self.btn_a_rod.current_key.lower(), 
                    "rod_slot": self.sp_a_rod_slot.value(), 
                    "rod_delay": self.sp_a_rod_ms.value(),
                    "water_bind": self.btn_a_water.current_key.lower(), 
                    "water_slot": self.sp_a_water_slot.value(), 
                    "water_delay": self.sp_a_water_ms.value(), 
                    "water_look": self.sp_a_water_look.value(),
                    "punch_bind": self.btn_a_punch.current_key.lower(), 
                    "punch_slot": self.sp_a_punch_slot.value(), 
                    "punch_delay": self.sp_a_punch_ms.value(),
                    "lag_bind": self.btn_a_lag.current_key.lower(),
                    "lag_time": self.sp_a_lag_sec.value(),
                    "vescape_bind": self.btn_a_vescape.current_key.lower(), 
                    "vescape_pickaxe_slot": self.sp_vescape_pick.value(), 
                    "vescape_block_slot": self.sp_vescape_block.value(), 
                    "vescape_time": self.sp_vescape_ms.value(), 
                    "vescape_pick_id": self.combo_vescape_pick.currentIndex(),
                    "eat_bind": self.btn_a_eat.current_key.lower(),
                    "eat_slot": self.sp_eat_slot.value(),
                    "eat_val1": self.sp_eat_v1.value(),
                    "eat_val2": self.sp_eat_v2.value(),
                    "eat_time": self.sp_eat_time.value(),
                    "armor_bind": self.btn_a_armor.current_key.lower(),
                    "requeue_bind": self.btn_a_requeue.current_key.lower(),
                    "requeue_cmd": self.in_requeue_cmd.text()
                },
                "binds": {
                    "global": self.btn_global_bind.current_key,
                    "hide": self.btn_hide_bind.current_key,
                    "panic": self.btn_panic_bind.current_key,
                    "slots": {
                        btn.action_name: btn.current_key 
                        for btn in self.all_bind_buttons 
                        if btn.action_name not in ["Szybki Czat", "Globalny Włącznik", "Ukryj GUI", "Self-Destruct", "Auto Pearl", "Auto Snowball", "Auto Rod", "Auto Water", "Auto Punch", "Lag Switch", "V-Escape Toggle", "Auto Eat", "Auto Armor", "Auto Requeue"]
                    }
                },
                "chat_macros": chat_m,
                "custom_window": self.input_window.text(),
                "topmost": self.cb_topmost.isChecked(),
                "accent_color": self.current_accent_color
            }
            with open(filepath, "w") as f: 
                json.dump(data, f, indent=4)
        except Exception: 
            pass

    def load_config_dialog(self):
        filepath, _ = QFileDialog.getOpenFileName(self, "Wczytaj profil", "", "JSON Files (*.json)")
        if filepath: 
            self.load_config(filepath)

    def load_config(self, filepath):
        if not os.path.exists(filepath): 
            return
        try:
            with open(filepath, "r") as f:
                d = json.load(f)
                
                ln = d.get("user", {}).get("nickname", "")
                self.input_nick.setText(ln)
                self.update_nickname_display(ln)
                self.input_window.setText(d.get("custom_window", ""))
                self.cb_topmost.setChecked(d.get("topmost", False))
                self.current_accent_color = d.get("accent_color", "#E84118")
                self.update_dynamic_colors()
                
                c = d.get("clicker", {})
                self.cb_lpm_en.setChecked(c.get("lpm_en", False))
                self.slider_lpm_cps.setValue(c.get("lpm_cps", 150))
                self.combo_lpm_mode.setCurrentIndex(c.get("lpm_mode", 0))
                self.cb_track_inv.setChecked(c.get("track_inv", True))
                
                self.cb_dp_active.setChecked(c.get("dp_active", False))
                for i, cb in enumerate(self.dp_slots_cb):
                    if i < len(c.get("drop_protect", [])): 
                        cb.setChecked(c.get("drop_protect", [])[i])
                
                self.cb_auto_garda.setChecked(c.get("auto_garda", False))
                self.spin_garda_int.setValue(c.get("garda_interval", 500))
                self.cb_lpm_wtap.setChecked(c.get("lpm_wtap", False))
                self.spin_lpm_wtap.setValue(c.get("lpm_wtap_ms", 500))

                self.cb_ppm_en.setChecked(c.get("ppm_en", False))
                self.slider_ppm_cps.setValue(c.get("ppm_cps", 30))
                self.combo_ppm_mode.setCurrentIndex(c.get("ppm_mode", 0))
                
                self.cb_legit_en.setChecked(c.get("legit_en", False))
                self.sld_legit_cps.setValue(c.get("legit_cps", 100))
                self.combo_legit_mode.setCurrentIndex(c.get("legit_mode", 0))
                self.sld_legit_var.setValue(c.get("legit_var", 30))
                self.cb_jitter.setChecked(c.get("legit_jitter", False))
                self.sld_jitter.setValue(c.get("legit_str", 2))
                
                self.cb_jitter_smooth.setChecked(c.get("legit_jitter_smooth", False))
                self.sld_jitter_smooth.setValue(c.get("legit_jitter_smooth_str", 2))
                self.cb_legit_fatigue.setChecked(c.get("legit_fatigue", False))
                self.cb_legit_esports.setChecked(c.get("legit_esports", False))
                self.combo_esports_profile.setCurrentIndex(c.get("legit_esports_profile", 0))
                
                self.cb_legit_garda.setChecked(c.get("legit_garda", False))
                self.spin_legit_garda.setValue(c.get("legit_garda_int", 500))
                self.cb_legit_wtap.setChecked(c.get("legit_wtap", False))
                self.spin_legit_wtap.setValue(c.get("legit_wtap_ms", 500))

                for i, cb in enumerate(self.lpm_slots_cb):
                    if i < len(c.get("lpm_slots", [])): 
                        cb.setChecked(c.get("lpm_slots", [])[i])
                for i, cb in enumerate(self.legit_slots_cb):
                    if i < len(c.get("legit_slots", [])): 
                        cb.setChecked(c.get("legit_slots", [])[i])
                for i, cb in enumerate(self.ppm_slots_cb):
                    if i < len(c.get("ppm_slots", [])): 
                        cb.setChecked(c.get("ppm_slots", [])[i])

                m = d.get("mining", {})
                self.spin_pickaxe_slot.setValue(m.get("pickaxe_slot", 1))
                self.spin_food_slot.setValue(m.get("food_slot", 9))
                self.spin_food_time.setValue(m.get("food_time", 5.0))
                if m.get("mode_up", True): 
                    self.rb_up.setChecked(True)
                else: 
                    self.rb_fwd.setChecked(True)
                    
                self.spin_w.setValue(m.get("w", 8))
                self.spin_d.setValue(m.get("d", 3))
                self.cb_mining_sneak.setChecked(m.get("sneak", False))
                self.spin_cmd_delay.setValue(m.get("cmd_delay", 40))
                
                self.spin_leaves_slot.setValue(m.get("leaves_slot", 2))
                self.spin_shears_slot.setValue(m.get("shears_slot", 1))
                self.spin_leaves_repair.setValue(m.get("leaves_repair", 5.0))

                while self.cmd_rows: 
                    self.remove_cmd_row(self.cmd_rows[0])
                for cd in m.get("commands", []):
                    self.add_cmd_row()
                    self.cmd_rows[-1].in_cmd.setText(cd.get("cmd", ""))
                    self.cmd_rows[-1].spin_time.setValue(cd.get("interval", 1.0))
                    self.cmd_rows[-1].cb_active.setChecked(cd.get("active", True))

                self.spin_chat_speed.setValue(d.get("chat_macro_delay", 50))

                while self.chat_macro_rows: 
                    self.remove_chat_macro_row(self.chat_macro_rows[0])
                for cm in d.get("chat_macros", []):
                    self.add_chat_macro_row()
                    vk = cm.get("bind", "None")
                    self.chat_macro_rows[-1].btn_bind.set_new_key(vk.upper() if len(vk)==1 else vk)
                    self.chat_macro_rows[-1].in_cmd.setText(cm.get("cmd", ""))

                a = d.get("auto", {})
                self.btn_a_pearl.set_new_key(a.get("pearl_bind", "None").title())
                self.sp_a_pearl_slot.setValue(a.get("pearl_slot", 2))
                self.sp_a_pearl_ms.setValue(a.get("pearl_delay", 50))
                
                self.btn_a_snowball.set_new_key(a.get("snowball_bind", "None").title())
                self.sp_a_snowball_slot.setValue(a.get("snowball_slot", 3))
                self.sp_a_snowball_ms.setValue(a.get("snowball_delay", 50))

                self.btn_a_rod.set_new_key(a.get("rod_bind", "None").title())
                self.sp_a_rod_slot.setValue(a.get("rod_slot", 4))
                self.sp_a_rod_ms.setValue(a.get("rod_delay", 150))
                
                self.btn_a_water.set_new_key(a.get("water_bind", "None").title())
                self.sp_a_water_slot.setValue(a.get("water_slot", 5))
                self.sp_a_water_ms.setValue(a.get("water_delay", 50))
                self.sp_a_water_look.setValue(a.get("water_look", 2000))
                
                self.btn_a_punch.set_new_key(a.get("punch_bind", "None").title())
                self.sp_a_punch_slot.setValue(a.get("punch_slot", 6))
                self.sp_a_punch_ms.setValue(a.get("punch_delay", 350))
                
                self.btn_a_lag.set_new_key(a.get("lag_bind", "None").title())
                self.sp_a_lag_sec.setValue(a.get("lag_time", 3))
                
                self.btn_a_vescape.set_new_key(a.get("vescape_bind", "None").title())
                self.sp_vescape_pick.setValue(a.get("vescape_pickaxe_slot", 1))
                self.sp_vescape_block.setValue(a.get("vescape_block_slot", 2))
                self.sp_vescape_ms.setValue(a.get("vescape_time", 200))
                self.combo_vescape_pick.setCurrentIndex(a.get("vescape_pick_id", 0))

                self.btn_a_eat.set_new_key(a.get("eat_bind", "None").title())
                self.sp_eat_slot.setValue(a.get("eat_slot", 9))
                self.sp_eat_v1.setValue(a.get("eat_val1", 20))
                self.sp_eat_v2.setValue(a.get("eat_val2", 150))
                self.sp_eat_time.setValue(a.get("eat_time", 2500))
                
                self.btn_a_armor.set_new_key(a.get("armor_bind", "None").title())
                self.btn_a_requeue.set_new_key(a.get("requeue_bind", "None").title())
                self.in_requeue_cmd.setText(a.get("requeue_cmd", "/play solo_normal"))

                sb = d.get("binds", {})
                self.btn_global_bind.set_new_key(sb.get("global", "F4"))
                self.btn_hide_bind.set_new_key(sb.get("hide", "Insert"))
                self.btn_panic_bind.set_new_key(sb.get("panic", "Delete"))
                
                s_b = sb.get("slots", {})
                for btn in self.all_bind_buttons:
                    if btn.action_name in s_b: 
                        btn.current_key = s_b[btn.action_name]
                        btn.setText(f"[ {btn.current_key} ]")
        except: 
            pass

    def start_timers(self): 
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.sync_engine)
        self.timer.start(50)

    def sync_engine(self):
        elapsed = int(time.time() - self.session_start)
        self.lbl_session.setText(f"Sesja: {elapsed // 3600:02d}:{(elapsed % 3600) // 60:02d}:{elapsed % 60:02d}")

        if self.engine:
            
            if self.engine.gui_hide_toggle:
                self.engine.gui_hide_toggle = False
                if self.isVisible(): 
                    self.hide()
                else: 
                    self.show()

            e = self.engine
            s = e.settings
            
            s["global_bind"] = self.btn_global_bind.current_key.lower()
            s["hide_bind"] = self.btn_hide_bind.current_key.lower()
            s["panic_bind"] = self.btn_panic_bind.current_key.lower()
            s["accent_color"] = self.current_accent_color

            s["lpm_active"] = self.cb_lpm_en.isChecked()
            s["lpm_cps_stale"] = self.slider_lpm_cps.value() / 10.0
            s["lpm_slots"] = [cb.isChecked() for cb in self.lpm_slots_cb]
            s["lpm_mode"] = "toggle" if self.combo_lpm_mode.currentIndex() == 1 else "hold"
            
            s["dp_active"] = self.cb_dp_active.isChecked()
            s["drop_protect"] = [cb.isChecked() for cb in self.dp_slots_cb]
            
            s["auto_garda"] = self.cb_auto_garda.isChecked()
            s["garda_interval"] = self.spin_garda_int.value()
            
            s["lpm_wtap"] = self.cb_lpm_wtap.isChecked()
            s["lpm_wtap_ms"] = self.spin_lpm_wtap.value()
            
            s["legit_active"] = self.cb_legit_en.isChecked()
            s["legit_cps"] = self.sld_legit_cps.value() / 10.0
            s["legit_variance"] = self.sld_legit_var.value()
            s["legit_jitter"] = self.cb_jitter.isChecked()
            s["legit_jitter_str"] = self.sld_jitter.value()
            
            s["legit_jitter_smooth"] = self.cb_jitter_smooth.isChecked()
            s["legit_jitter_smooth_str"] = self.sld_jitter_smooth.value()
            s["legit_fatigue"] = self.cb_legit_fatigue.isChecked()
            s["legit_esports"] = self.cb_legit_esports.isChecked()
            s["legit_esports_profile"] = self.combo_esports_profile.currentIndex()
            
            s["legit_slots"] = [cb.isChecked() for cb in self.legit_slots_cb]
            s["legit_mode"] = "toggle" if self.combo_legit_mode.currentIndex() == 1 else "hold"
            
            s["legit_garda"] = self.cb_legit_garda.isChecked()
            s["legit_garda_int"] = self.spin_legit_garda.value()
            s["legit_wtap"] = self.cb_legit_wtap.isChecked()
            s["legit_wtap_ms"] = self.spin_legit_wtap.value()

            s["track_inv"] = self.cb_track_inv.isChecked()

            _game_focused = _is_game_window_focused(self.input_window.text())
            _game_focused = _is_game_window_focused(self.input_window.text())
            _game_focused = _is_game_window_focused(self.input_window.text())
            s["ppm_active"] = self.cb_ppm_en.isChecked() and _game_focused and _game_focused and _game_focused
            s["ppm_cps"] = self.slider_ppm_cps.value()
            s["ppm_slots"] = [cb.isChecked() for cb in self.ppm_slots_cb]
            s["ppm_mode"] = "toggle" if self.combo_ppm_mode.currentIndex() == 1 else "hold"
            s["custom_window"] = self.input_window.text()
            
            sm = {}
            for i, btn in enumerate(self.slot_btns):
                v = btn.current_key.lower()
                if v != "none":
                    if v == "mouse4": 
                        v = "xbutton1"
                    elif v == "mouse5": 
                        v = "xbutton2"
                    sm[v] = i + 1
            s["slot_binds"] = sm

            s["sys_binds"] = {
                "inv": self.sys_btns["Ekwipunek w grze"].current_key.lower(),
                "chat": self.sys_btns["Otwarcie czatu"].current_key.lower(),
                "cmd": self.sys_btns["Wpisanie komendy"].current_key.lower(),
                "drop": self.sys_btns["Wyrzucenie przedmiotu"].current_key.lower(),
                "mc_real_drop": self.sys_btns["Klawisz wyrzucania MC"].current_key.lower(),
                "sneak": self.sys_btns["Kucanie"].current_key.lower()
            }

            pv = self.btn_ppm_bind.current_key.lower()
            if pv == "none": 
                pv = ""
            elif pv == "mouse4": 
                pv = "xbutton1"
            elif pv == "mouse5": 
                pv = "xbutton2"
            s["ppm_bind"] = pv
            
            s["chat_macro_delay"] = self.spin_chat_speed.value()

            s["auto"].update({
                "pearl_bind": self.btn_a_pearl.current_key.lower(), 
                "pearl_slot": self.sp_a_pearl_slot.value(), 
                "pearl_delay": self.sp_a_pearl_ms.value(),
                "snowball_bind": self.btn_a_snowball.current_key.lower(), 
                "snowball_slot": self.sp_a_snowball_slot.value(), 
                "snowball_delay": self.sp_a_snowball_ms.value(),
                "rod_bind": self.btn_a_rod.current_key.lower(), 
                "rod_slot": self.sp_a_rod_slot.value(), 
                "rod_delay": self.sp_a_rod_ms.value(),
                "water_bind": self.btn_a_water.current_key.lower(), 
                "water_slot": self.sp_a_water_slot.value(), 
                "water_delay": self.sp_a_water_ms.value(), 
                "water_look": self.sp_a_water_look.value(),
                "punch_bind": self.btn_a_punch.current_key.lower(), 
                "punch_slot": self.sp_a_punch_slot.value(), 
                "punch_delay": self.sp_a_punch_ms.value(),
                "lag_bind": self.btn_a_lag.current_key.lower(),
                "lag_time": self.sp_a_lag_sec.value(),
                "vescape_bind": self.btn_a_vescape.current_key.lower(), 
                "vescape_pickaxe_slot": self.sp_vescape_pick.value(), 
                "vescape_block_slot": self.sp_vescape_block.value(), 
                "vescape_time": self.sp_vescape_ms.value(), 
                "vescape_pick_id": self.combo_vescape_pick.currentIndex(),
                "eat_bind": self.btn_a_eat.current_key.lower(),
                "eat_slot": self.sp_eat_slot.value(),
                "eat_val1": self.sp_eat_v1.value(),
                "eat_val2": self.sp_eat_v2.value(),
                "eat_time": self.sp_eat_time.value(),
                "armor_bind": self.btn_a_armor.current_key.lower(),
                "requeue_bind": self.btn_a_requeue.current_key.lower(),
                "requeue_cmd": self.in_requeue_cmd.text()
            })

            cl = []
            for row in self.cmd_rows: 
                cl.append({
                    "cmd": row.in_cmd.text(), 
                    "interval": row.spin_time.value(), 
                    "active": row.cb_active.isChecked()
                })
            
            cm = []
            if e.global_enabled:  # Czat aktywny tylko gdy makro jest ON
                for row in self.chat_macro_rows:
                    b = row.btn_bind.current_key.lower()
                    if b == "none": 
                        b = ""
                    cm.append({"bind": b, "cmd": row.in_cmd.text()})
            s["chat_macros"] = cm
            
            b5 = self.btn_533_bind.current_key.lower()
            b6 = self.btn_633_bind.current_key.lower()
            bl = self.btn_leaves_bind.current_key.lower()
            
            if b5 == "none": b5 = ""
            if b6 == "none": b6 = ""
            if bl == "none": bl = ""
            
            s["mining"].update({
                "bind_533": b5, 
                "bind_633": b6, 
                "bind_leaves": bl,
                "pickaxe_slot": self.spin_pickaxe_slot.value(), 
                "food_slot": self.spin_food_slot.value(), 
                "food_interval": self.spin_food_time.value(),
                "leaves_slot": self.spin_leaves_slot.value(), 
                "shears_slot": self.spin_shears_slot.value(), 
                "leaves_repair_time": self.spin_leaves_repair.value(),
                "commands": cl, 
                "cmd_delay": self.spin_cmd_delay.value(),
                "mode_633": "up" if self.rb_up.isChecked() else "forward",
                "width": self.spin_w.value(), 
                "depth": self.spin_d.value(), 
                "length": self.spin_w.value(), 
                "sneak": self.cb_mining_sneak.isChecked()
            })

            if self.macro_enabled != e.global_enabled:
                self.macro_enabled = e.global_enabled
                if self.macro_enabled:
                    self.lbl_status.setText("STATUS: [ ON ]")
                    self.lbl_status.setStyleSheet(f"color: {self.current_accent_color}; font-size: 16px; font-weight: bold; padding-left: 20px;")
                else:
                    self.lbl_status.setText("STATUS: [ OFF ]")
                    self.lbl_status.setStyleSheet("color: #555; font-size: 16px; font-weight: bold; padding-left: 20px;")

    def close_app(self):
        if self.engine: 
            self.engine.running = False
        QApplication.quit()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and event.pos().y() < 40: 
            self.drag_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if hasattr(self, 'drag_pos') and event.buttons() == Qt.MouseButton.LeftButton and event.pos().y() < 40:
            diff = event.globalPosition().toPoint() - self.drag_pos
            self.move(self.pos() + diff)
            self.drag_pos = event.globalPosition().toPoint()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = KeriheriGUI()
    window.show()
    sys.exit(app.exec())