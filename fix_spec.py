"""
Uruchom: python fix_spec.py
Naprawia blad circular import w skompilowanym .exe (PyInstaller).
Dodaje brakujace hidden imports do main.spec.
"""

with open('main.spec', 'r', encoding='utf-8') as f:
    content = f.read()

# Potrzebne hidden imports dla win32 i poprawnej inicjalizacji modulow
needed = [
    'win32gui',
    'win32process',
    'win32api',
    'win32con',
    'pywintypes',
]

if 'hiddenimports' in content:
    # Spec juz ma hiddenimports - dodaj brakujace
    for imp in needed:
        if imp not in content:
            # Znajdz liste i dodaj
            content = content.replace(
                'hiddenimports=[',
                f"hiddenimports=['{imp}', ",
                1
            )
            print(f"[OK] Dodano hidden import: {imp}")
        else:
            print(f"[SKIP] {imp} juz jest")
else:
    # Brak hiddenimports - dodaj caly blok
    imports_str = ", ".join(f"'{i}'" for i in needed)
    content = content.replace(
        'a = Analysis(',
        f"a = Analysis(",
        1
    )
    content = content.replace(
        'excludes=[],',
        f"excludes=[],\n             hiddenimports=[{imports_str}],",
        1
    )
    print(f"[OK] Dodano hiddenimports do spec: {needed}")

with open('main.spec', 'w', encoding='utf-8') as f:
    f.write(content)

print("\n[OK] main.spec zaktualizowany!")
