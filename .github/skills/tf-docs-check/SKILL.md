---
name: tf-docs-check
description: Sprawdza w oficjalnej dokumentacji Terraform Registry (przez Playwright MCP), czy argument istnieje w zasobie AzureRM w wersji dostawcy z .terraform.lock.hcl. Użyj, gdy użytkownik pyta, czy dany argument zasobu `azurerm_*` jest obsługiwany, albo przed dodaniem lub zmianą argumentu w pliku .tf, gdy nie masz pewności co do jego nazwy lub dostępności w używanej wersji.
---

## Wejście

Potrzebujesz dwóch wartości. Jeśli użytkownik nie podał którejś z nich, dopytaj, zamiast zgadywać.

- **Typ zasobu AzureRM**, np. `azurerm_monitor_activity_log_alert`. Musi zaczynać się od `azurerm_`.
- **Nazwa argumentu**, np. `location`. Może to być argument zagnieżdżonego bloku (np. `criteria.operation_name`).

## Instrukcje

1. **Ustal wersję dostawcy.** Jeśli plik `.terraform.lock.hcl` istnieje w katalogu repozytorium, odczytaj z niego
   wersję z bloku `provider "registry.terraform.io/hashicorp/azurerm"` (linia `version = "X.Y.Z"`).
   Czytaj tylko ten plik. Nie czytaj `~/.tf-training/`, zmiennych środowiskowych ani plików `.env`.
   Jeśli pliku nie ma albo nie ma w nim bloku `azurerm`, wersja jest **nieustalona**: zapamiętaj ten brak
   i użyj w kroku 2 wersji `latest`.
2. **Zbuduj adres dokumentacji.** Nazwa zasobu w adresie to typ bez przedrostka `azurerm_`:
   - znana wersja: `https://registry.terraform.io/providers/hashicorp/azurerm/<wersja>/docs/resources/<nazwa>`
   - wersja nieustalona: `https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/<nazwa>`
3. **Otwórz stronę przez Playwright MCP.** Użyj `playwright-browser_navigate`. Strona renderuje się po stronie
   klienta i zaraz po wejściu może pokazywać tylko baner prywatności, więc poczekaj na treść
   (`playwright-browser_wait_for` na nazwę zasobu) i dopiero wtedy ją czytaj. Snapshot całej strony jest bardzo duży,
   dlatego zamiast niego użyj `playwright-browser_evaluate`, np. żeby pobrać nagłówki `h1,h2,h3` oraz fragment
   `document.body.innerText` wokół nazwy argumentu. Potwierdź też, że `Page Title` zawiera nazwę zasobu.
   Jeśli narzędzia `playwright-*` są niedostępne, nie zastępuj ich wiedzą z pamięci. Przejdź do wyniku
   `NIE ZWERYFIKOWANO`.
4. **Wyszukaj argument na stronie.** Szukaj go w sekcji **Arguments Reference** (w starszych wersjach
   **Argument Reference**), łącznie z blokami zagnieżdżonymi (dla `blok.argument` znajdź najpierw blok, potem
   argument w jego opisie). Sekcja **Attributes Reference** opisuje atrybuty tylko do odczytu i nie dowodzi, że
   argument można ustawić. Jeśli nazwa występuje tylko tam, zaznacz to w uzasadnieniu.
5. **Wybierz wynik.** Opieraj się wyłącznie na treści załadowanej strony:
   - `ZNALEZIONO`: argument jest opisany w Arguments Reference (lub w jej bloku zagnieżdżonym).
   - `NIE ZNALEZIONO W SPRAWDZONEJ WERSJI`: strona załadowała się w całości (jest sekcja Arguments Reference),
     ale argumentu w niej nie ma. Nie sugeruj, że argument istnieje w innej wersji, chyba że sprawdziłeś to na stronie.
   - `NIE ZWERYFIKOWANO`: nie dało się obejrzeć dokumentacji (błąd 404, błąd sieci, pusta lub niepełna strona,
     niedostępny Playwright MCP, nieistniejący typ zasobu). Podaj przyczynę.
6. **Podaj raport** w formacie poniżej, a następnie zakończ pracę.

## Format odpowiedzi

```
Wynik: ZNALEZIONO | NIE ZNALEZIONO W SPRAWDZONEJ WERSJI | NIE ZWERYFIKOWANO
Zasób: azurerm_<nazwa>
Argument: <nazwa lub blok.argument>
Adres strony: <pełny adres>
Sprawdzona wersja: <X.Y.Z, jeśli widoczna na stronie lub w adresie; w przeciwnym razie "nieustalona">
Uzasadnienie: <1-2 zdania: co zobaczyłeś na stronie, np. fragment opisu argumentu albo brak sekcji>
```

Jeśli nie udało się ustalić wersji z `.terraform.lock.hcl`, dodaj w odpowiedzi osobną linię:

```
Uwaga: nie ustalono wersji dostawcy (brak .terraform.lock.hcl lub bloku azurerm). Wynik sprawdzono w najnowszej dokumentacji.
```

W takim przypadku pole `Sprawdzona wersja` wypełnij numerem widocznym na stronie `latest`, a jeśli go nie widać, wpisz
`nieustalona (najnowsza dokumentacja)`.

## Zasady

- Skill służy tylko do sprawdzenia dokumentacji. Po wypisaniu raportu **zakończ pracę**.
- **Nie edytuj** żadnych plików `.tf` ani innych plików repozytorium. Nie proponuj poprawek w kodzie, chyba że użytkownik o to poprosi osobno.
- Nie uruchamiaj `terraform init`, `plan`, `apply` ani `destroy`.
- Nie zapisuj zrzutów ekranu ani plików z Playwright do repozytorium. Po sprawdzeniu zamknij przeglądarkę (`playwright-browser_close`).
- Nie wypisuj zmiennych środowiskowych ani poświadczeń.
