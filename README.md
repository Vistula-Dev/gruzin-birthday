# Gruzin Birthday

Minimalna polskojęzyczna aplikacja Astro generująca statyczny kalendarz wpisów.

## Uruchomienie

Wymagany jest Node.js 18.17 lub nowszy.

```bash
npm install
npm run dev
```

Build statyczny i jego lokalny podgląd:

```bash
npm run build
npm run preview
```

## Dane

Wpisy znajdują się w `src/data/entries.ts`. `entriesByDay` mapuje klucz `MM-DD` na tablicę wpisów, więc brak klucza oznacza brak wpisu, a jeden dzień może mieć wpisy z wielu lat. Każdy wpis zawiera tytuł źródłowy, URL źródła, datę publikacji, prawa do obrazu i polskie streszczenie; `imageUrl` jest opcjonalny. W `summaryPl` akapity oddziela pusta linia (`\n\n`); krótkie streszczenie może zawierać jeden akapit. Dla dostępnego obrazu `imageRights` powinno określać jego źródło lub prawa użycia.
