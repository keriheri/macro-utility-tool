"""
Uruchom ten skrypt z katalogu projektu:
    python apply_patches.py

Wprowadza 3 zmiany w main.py:
  1. Czat aktywny TYLKO gdy makro jest ON (global_enabled)
  2. PPM nie dziala poza oknem gry (sprawdzenie focusu okna)
  3. Dodaje pomocnicza funkcje _is_game_window_focused()
"""

with open('main.py', 'r', encoding='utf-8') as f:
    content = f.read()

# --- Usun ewentualne U+00A0 z main.py tez ---
content = content.replace('\u00a0', ' ')

# -------------------------------------------------------
# POPRAWKA 1: Dodaj import win32gui (po import winsound)
# -------------------------------------------------------
if 'import win32gui' not in content:
    content = content.replace(
        'import winsound\n',
        'import winsound\nimport win32gui\n',
        1
    )
    print("[OK] Dodano import win32gui")
else:
    print("[SKIP] import win32gui juz istnieje")

# -------------------------------------------------------
# POPRAWKA 2: Dodaj funkcje sprawdzajaca focus okna gry
# -------------------------------------------------------
helper = '''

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

'''

if '_is_game_window_focused' not in content:
    content = content.replace(
        '\nclass BindButton(QPushButton):',
        helper + '\nclass BindButton(QPushButton):',
        1
    )
    print("[OK] Dodano funkcje _is_game_window_focused()")
else:
    print("[SKIP] _is_game_window_focused juz istnieje")

# -------------------------------------------------------
# POPRAWKA 3: PPM aktywne TYLKO gdy gra jest w focusie
# -------------------------------------------------------
OLD_PPM = 's["ppm_active"] = self.cb_ppm_en.isChecked()'
NEW_PPM = ('_game_focused = _is_game_window_focused(self.input_window.text())\n'
           '            s["ppm_active"] = self.cb_ppm_en.isChecked() and _game_focused')

if OLD_PPM in content:
    content = content.replace(OLD_PPM, NEW_PPM, 1)
    print("[OK] Naprawiono: PPM dziala tylko gdy gra jest aktywna")
elif '_game_focused' in content:
    print("[SKIP] Poprawka PPM juz zastosowana")
else:
    print("[WARN] Nie znaleziono linii PPM do poprawienia!")

# -------------------------------------------------------
# POPRAWKA 4: Chat macros aktywne TYLKO gdy makro jest ON
# -------------------------------------------------------
OLD_CHAT = (
    '            cm = []\n'
    '            for row in self.chat_macro_rows:\n'
    '                b = row.btn_bind.current_key.lower()\n'
    '                if b == "none": \n'
    '                    b = ""\n'
    '                cm.append({"bind": b, "cmd": row.in_cmd.text()})\n'
    '            s["chat_macros"] = cm'
)

NEW_CHAT = (
    '            cm = []\n'
    '            if e.global_enabled:  # Czat aktywny tylko gdy makro jest ON\n'
    '                for row in self.chat_macro_rows:\n'
    '                    b = row.btn_bind.current_key.lower()\n'
    '                    if b == "none": \n'
    '                        b = ""\n'
    '                    cm.append({"bind": b, "cmd": row.in_cmd.text()})\n'
    '            s["chat_macros"] = cm'
)

if OLD_CHAT in content:
    content = content.replace(OLD_CHAT, NEW_CHAT, 1)
    print("[OK] Naprawiono: zakładka CZAT dziala tylko przy makro ON")
elif 'global_enabled:  # Czat' in content:
    print("[SKIP] Poprawka czatu juz zastosowana")
else:
    print("[WARN] Nie znaleziono bloku chat_macros do poprawienia!")

with open('main.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("\n>>> Gotowe! Uruchom teraz: python main.py")
