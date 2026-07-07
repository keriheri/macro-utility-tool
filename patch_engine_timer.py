"""
Uruchom: python patch_engine_timer.py
Dodaje timeBeginPeriod(1) do engine.py - dokladny timer 1ms dla CPS.
"""

with open('engine.py', 'r', encoding='utf-8') as f:
    content = f.read()

if 'timeBeginPeriod' in content:
    print("[SKIP] timeBeginPeriod juz istnieje w engine.py")
else:
    timer_block = (
        "import ctypes as _ctypes\n"
        "_winmm = _ctypes.WinDLL('winmm')\n"
        "_winmm.timeBeginPeriod(1)  # Rozdzielczosc timera 1ms - dokladny CPS\n"
        "\n"
    )
    # Wstaw na samym poczatku pliku
    content = timer_block + content

    with open('engine.py', 'w', encoding='utf-8') as f:
        f.write(content)

    print("[OK] Dodano timeBeginPeriod(1) na poczatek engine.py!")
    print("     Przy zamknieciu programu timeEndPeriod(1) jest wywolywane automatycznie przez OS.")
