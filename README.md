# Gruzin Birthday

Minimalna polskojęzyczna aplikacja Astro generująca statyczny kalendarz wpisów.

## Uruchomienie

Wymagany jest Node.js 18.17 lub nowszy.

```bash
npm install
npm run dev
```

Walidacja katalogu oraz build statyczny i lokalny podgląd:

```bash
npm run validate
npm run build
npm run preview
```

## Dane

Katalog znajduje się w `src/data/entries.json`, a model w `src/data/entries.ts`. `entriesByDay` mapuje klucz `MM-DD` na niepustą tablicę wpisów. Klucz wynika z daty zdarzenia, nie daty publikacji; jeden dzień może zawierać wpisy z różnych lat. Brak klucza oznacza dzień bez wpisu.

Każdy wpis wymaga pól `eventDate` i `publicationDate` w formacie `YYYY-MM-DD`, `originalTitle`, `sourceUrl`, `summaryPl` oraz `imageRights`. Tytuł musi zachować sens oryginalnego nagłówka, a streszczenie powinno ograniczać dane osobowe i przypisywać niepotwierdzone twierdzenia źródłu. `imageUrl` jest opcjonalny; `imageRights` opisuje źródło i podstawę użycia obrazu albo wyjaśnia jego brak. Akapity `summaryPl` oddziela pusta linia (`\n\n`).

Przed dodaniem każdego wpisu trzeba ręcznie sprawdzić bezpośredni, bezpłatny artykuł w polskojęzycznym źródle, jego nagłówek, datę publikacji i dokładną datę zdarzenia oraz zgodność streszczenia. Nie używamy mediów społecznościowych ani treści za paywallem. Jeśli daty zdarzenia lub podstawy użycia obrazu nie można potwierdzić, odpowiednio pomijamy wpis lub obraz.

Opcjonalne `imageInSource: true` oznacza, że ilustrację można zobaczyć pod adresem `sourceUrl`; samo oznaczenie nie daje prawa do osadzenia obrazu na stronie. `imageRights` opisuje sytuację dla danego wpisu.

`npm run validate` sprawdza strukturę, daty, klucze, URL-e, rekordy demonstracyjne i obecne minimum 5 wpisów. Pierwotnym celem pozostaje 50 wpisów; katalog należy stopniowo uzupełniać. Walidacja nie sprawdza dostępności artykułów, paywalla, faktów ani praw do obrazów; wymagana jest osobna kontrola redakcyjna.

## Przygotowanie GitHub Pages

Build jest przeznaczony pod `https://vistula-dev.github.io/gruzin-birthday/`. Workflow `.github/workflows/pages.yml` uruchamia się wyłącznie ręcznie, waliduje katalog i buduje artefakt, a następnie przekazuje go do wdrożenia w środowisku `github-pages`.

Przed pierwszym uruchomieniem administrator musi w ustawieniach repozytorium wybrać GitHub Actions jako źródło Pages oraz skonfigurować istniejące środowisko `github-pages`: włączyć wymaganych recenzentów (required reviewers), wyznaczyć osoby uprawnione do redakcyjnej akceptacji katalogu i ograniczyć dozwolone gałęzie zgodnie z polityką repozytorium. Należy sprawdzić, czy dana konfiguracja GitHub obsługuje wymaganych recenzentów. Sam plik workflow nie wymusza tej ochrony: bez niej ręczne uruchomienie może od razu opublikować stronę. Nie uruchamiać wdrożenia przed skonfigurowaniem i sprawdzeniem tej blokady. Recenzent zatwierdza konkretny katalog i wersję artefaktu przed zwolnieniem zadania wdrożenia.

Jeśli wpis zawiera `imageUrl`, wymagany jest także opis `imageAlt`. Brak obrazu należy uzasadnić w `imageRights`.
