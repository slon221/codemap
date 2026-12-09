---
name: bug
description: Zapisz bug do naprawy i przypnij go do miejsca w kodzie (plik + funkcja) przez codemap. Trigger: /bug <opis>, "dodaj buga", "zapisz do naprawy", "lista bugow".
---

# /bug - notatka z bugiem do naprawy

Argument to opis buga od usera. **Nie naprawiaj go teraz**, chyba ze user o to prosi. Zadanie: zapisac bug i znalezc, gdzie trzeba bedzie poprawic.

1. Bez argumentu albo `list`: pokaz `codemap bug list` i koniec.
2. Zapisz: `codemap bug add "<opis usera>"`. Zapamietaj ID.
3. Zlokalizuj tanio:
   - `codemap find` / `codemap def` na slowach kluczowych;
   - `codemap refs` na podejrzanej funkcji;
   - `codemap show PLIK FUNKCJA` dla 1-3 kandydatow.
   Nie czytaj calych plikow.
4. Przypnij kazde prawdopodobne miejsce: `codemap bug at ID PLIK FUNKCJA "krotko: co tu jest podejrzane"`.
   - Komenda sprawdza, czy funkcja istnieje. Gdy zwroci "NIE przypieto", popraw nazwe.
   - Mozna przypiac kilka miejsc.
5. Jesli lokalizacja jest niepewna, dopisz `codemap bug note ID "hipoteza / co sprawdzic"`.
6. Odpowiedz userowi krotko: `#ID zapisany` oraz miejsce lub miejsca: `plik:linie funkcja()`, z jednym zdaniem dlaczego.

Inne akcje:
- naprawione: `codemap bug done ID "jak"`;
- ponownie otwarte: `codemap bug reopen ID`;
- wszystkie, takze naprawione: `codemap bug list --all`.

Bugi sa w `.codemap/bugs.json`, a czytelna kopia w `.codemap/BUGS.md`. Oba pliki ida do repo.
