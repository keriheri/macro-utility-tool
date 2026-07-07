"""
Uruchom ten skrypt z katalogu projektu:
    python fix_engine.py
Naprawia blad: SyntaxError: invalid non-printable character U+00A0
"""

with open('engine.py', 'r', encoding='utf-8') as f:
    content = f.read()

fixed = content.replace('\u00a0', ' ')  # Non-breaking space -> zwykla spacja

if fixed != content:
    count = content.count('\u00a0')
    with open('engine.py', 'w', encoding='utf-8') as f:
        f.write(fixed)
    print(f"[OK] Naprawiono {count} nieprawidlowych znakow (U+00A0) w engine.py!")
else:
    print("[INFO] Nie znaleziono bledow U+00A0 w engine.py.")
