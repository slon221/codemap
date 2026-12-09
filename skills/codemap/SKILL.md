---
name: codemap
description: Spis kodu GDScript/Python z numerami linii (outline/def/refs/show) i lista bugow przypietych do funkcji. Uzywaj ZANIM czytasz pliki .gd/.py, zeby czytac tylko potrzebne linie. Trigger: /codemap, pytania "gdzie jest funkcja X", "kto wywoluje X".
---

# codemap

Komenda `codemap` jest w PATH. Indeks lezy w `<projekt>/.codemap/index.json`. Projekt to najblizszy folder w gore, ktory ma `.codemap`, `project.godot` albo `.git`.

| Komenda | Co daje |
|---|---|
| `codemap update` | buduje lub odswieza indeks (pierwszy raz w projekcie) |
| `codemap outline PLIK -f` | funkcje, klasy i sygnaly z liniami `od-do` (bez `-f` takze zmienne, eksporty i stale) |
| `codemap def NAZWA` | definicja (`Klasa.metoda` tez dziala) |
| `codemap find TEKST` | szukanie w nazwach symboli |
| `codemap refs NAZWA` | uzycia: `plik:linia [funkcja]  kod` |
| `codemap show PLIK FUNKCJA` | sam kod funkcji z numerami linii |
| `codemap files` | pliki: liczba linii i funkcji |
| `codemap html --open` | podglad w przegladarce (`.codemap/codemap.html`): pliki, funkcje, szukajka, bugi, TODO; odswieza sie sam |
| `codemap todo` | komentarze TODO / FIXME / BUG / HACK z funkcja |

Pliki mozna podawac skrotem (`zombie.gd`), jesli nazwa jest jednoznaczna.

Kolejnosc pracy:
1. `def` albo `outline -f`;
2. `show` albo Read z offset/limit na wskazane linie;
3. edycja.

Hook sam odswieza indeks po Edit/Write, wiec linie sa aktualne.

Bugi: `codemap bug list | add | at | note | done`. Szczegoly w skillu `bug`.
