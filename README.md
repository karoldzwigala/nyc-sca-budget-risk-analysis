# Szkolne projekty NYC SCA: ile naprawdę przekraczają budżet?

Analiza 173 zakończonych szkolnych projektów inwestycyjnych New York City School Construction Authority (SCA). Pytanie: **jak często i o ile projekty wydają więcej niż budżet bazowy oraz jaką rezerwę (P80 / P90 / P95) przyjąć, żeby pokryć większość z nich?**

**Wynik w skrócie:**
- W badanej próbie **15,0% projektów (26 z 173)** przekroczyło budżet bazowy. Mediana to **−13,2%** (wydatki niższe niż budżet).
- Progi rezerwy dla całego portfela: **P80 = −0,4%**, **P90 = +2,3%**, **P95 = +12,3%**.
- Próba to tylko **2,1%** wszystkich projektów (wyłącznie zakończone, z kompletnymi danymi finansowymi), więc wyniki opisują tę próbę i nie wolno ich uogólniać na cały portfel SCA.

**Dashboard (interaktywny, D3.js):** [otwórz dashboard](https://karoldzwigala.github.io/nyc-sca-budget-risk-analysis/nyc_budget_dashboard.html) · kod: `nyc_budget_dashboard.html`

---

## 1. Dane i metoda

**Źródło:** NYC Open Data, *Capital Project Schedules and Budgets* — 14 069 rekordów fazowych, 8 276 unikalnych projektów.
**Link do zbioru:** [Capital Project Schedules and Budgets (NYC Open Data)](https://data.cityofnewyork.us/d/2xh6-psuq)

**Poziom analizy:** 1 wiersz = 1 projekt. Budżet projektu to suma budżetów wszystkich faz (`Project Budget Amount`), wydatki to suma rzeczywistych kosztów wszystkich faz (`Total Phase Actual Spending Amount`). Odchylenie = (wydatki − budżet) / budżet. Budżet odniesienia to budżet bazowy z momentu zlecenia (*Award base budget by phase*), a nie kosztorys sprzed przetargu.

**Lejek selekcji:**

| Etap filtrowania | Pozostało projektów | Odrzucono |
| --- | --- | --- |
| 0. Wszystkie unikalne projekty | 8 276 | 0 |
| 1. Wszystkie fazy mają status `Complete` | 1 066 | 7 210 |
| 2. Kompletny budżet i wydatki we wszystkich fazach | **173** | 893 |

Dodatkowe filtry (budżet projektu ≥ 10 000 USD, wydatki > 0) nie usunęły żadnego projektu.

**Braki danych:** w kolumnach finansowych i datach występują kody tekstowe `PNS` i `IEH`. Zamieniono je na braki (`NaN`). Znaczenie tych kodów jest niepotwierdzone. Brak kwot związany z tymi kodami spowodował odrzucenie 893 z 1 066 zakończonych projektów (84%) w ostatnim kroku lejka, więc to najważniejsze ograniczenie analizy.

## 2. Wyniki (n = 173)

Łączny budżet bazowy: **1,33 mld USD**, rzeczywiste wydatki: **1,13 mld USD**.

- **Mediana (P50):** −13,2%. Przyczyna niższych wydatków nie wynika z danych.
- **Powyżej budżetu:** 26 z 173 projektów (15,0%).
- **Wśród 26 przekroczonych:** mediana +5,2% (+127 502 USD), P90 +33,8% (+1 280 559 USD), maksimum +46,9% (+4 321 005 USD).
- **Jak czytać P80 / P90 / P95:** P90 = +2,3% oznacza, że 90% projektów wydało nie więcej niż budżet bazowy plus 2,3%.

**Według typu projektu** (n ≥ 15):

| Typ | n | P50 | P80 | P90 | P95 | Powyżej budżetu |
| --- | --- | --- | --- | --- | --- | --- |
| SCA CIP | 122 | −13,0% | −0,2% | +5,1% | +16,3% | 19,7% (24 z 122) |
| SCA CIP RESOA | 32 | −22,9% | −9,9% | −7,4% | −6,1% | 3,1% (1 z 32) |

**Według wielkości budżetu:**

| Przedział | n | P50 | P80 | P90 | P95 | Powyżej budżetu |
| --- | --- | --- | --- | --- | --- | --- |
| < 100 tys. USD | 3 | za mało danych | — | — | — | 0 z 3 |
| 100–500 tys. USD | 63 | −13,3% | −0,1% | +1,8% | +5,1% | 12,7% (8 z 63) |
| ≥ 500 tys. USD | 107 | −13,6% | −5,1% | +3,0% | +12,3% | 16,8% (18 z 107) |

## 3. Ograniczenia

- **Selekcja próby:** 173 z 8 276 projektów (2,1%). Z 1 066 zakończonych projektów 893 (84%) odpadło z powodu braków kwot budżetu lub wydatków w co najmniej jednej fazie. Próba może nie reprezentować pozostałych, a niska mediana może częściowo wynikać z tego, które projekty mają kompletne dane.
- **Mały ogon:** tylko 26 projektów przekroczyło budżet, więc P90, P95 i maksima są szacowane z dużą niepewnością.
- **Budżet odniesienia:** budżet bazowy z momentu zlecenia, więc analiza nie pokazuje błędów kosztorysowania przed przetargiem.
- **Zakres:** wyłącznie szkolne projekty publiczne SCA w Nowym Jorku.
- **Perspektywa:** analiza z punktu widzenia zamawiającego (inwestora), nie wykonawcy.

## 4. Analiza uzupełniająca na poziomie faz (eksploracyjna)

Dla porównania policzono to samo dla 2 661 zakończonych faz (budżet fazy ≥ 10 000 USD). Za przekroczenie uznano wydatki o ponad 1% wyższe niż budżet fazy. Wyniki na poziomie faz **nie są porównywalne** z wynikiem z sekcji 2 (inna jednostka analizy, a fazy z jednego projektu nie są niezależne: 2 661 faz należy do 1 455 projektów). Wnioski pozostają hipotezami do zbadania:

- małe fazy (< 100 tys. USD) mają wysokie odchylenia procentowe (P80 = +91,5%); możliwy efekt niskiego mianownika,
- duże fazy i nowe budowy (SCA Capacity) mają silnie ujemne mediany (−30,9% i −42,7%); nie wiadomo, czy to efekt przetargów, czy buforów w budżetach.

## 5. Notatki metodologiczne

Korekty wprowadzone w trakcie pracy:

1. Wczesny prototyp dashboardu używał danych demonstracyjnych zamiast `nyc_projects_aggregated.csv`. Usunięto je; dashboard działa wyłącznie na rzeczywistych danych.
2. Budżet projektu liczono początkowo jako sumę unikalnych kwot (`unique().sum()`), co zaniżało budżet przy fazach o identycznych kwotach. Poprawiono na sumę budżetów wszystkich faz i dodano warunek kompletności wydatków we wszystkich fazach.
3. Pierwotnie fazy traktowano jak niezależne inwestycje. Główną analizę przeniesiono na poziom całych projektów.
4. Poprawiono opis P80 w dashboardzie: „poziom, przy którym 80% projektów wydaje nie więcej niż budżet bazowy plus X%".

## 6. Jak uruchomić

1. Pobierz dane ze zbioru wskazanego w sekcji 1 jako plik CSV i zapisz go w folderze projektu pod nazwą `export.csv`. Zbiór bywa aktualizowany przez miasto, więc na świeżo pobranych danych wyniki mogą się nieznacznie różnić od opisanych powyżej.
2. Zainstaluj Pythona 3 i biblioteki: `pip install pandas numpy matplotlib seaborn` (`seaborn` jest opcjonalny, służy wyłącznie do wygładzania krzywej KDE na histogramie).
3. Uruchom: `python analiza_nyc_sca.py`. Skrypt zapisze `nyc_projects_aggregated.csv`, wykresy PNG oraz zaktualizuje dane zaszyte w `nyc_budget_dashboard.html`.

## 7. Pliki

- `analiza_nyc_sca.py` — czyszczenie danych, agregacja do poziomu projektów, statystyki, wykresy.
- `nyc_projects_aggregated.csv` — zbiór wynikowy (173 projekty).
- `nyc_budget_dashboard.html` — interaktywny dashboard (HTML / Tailwind CSS / D3.js).
- `zrzuty ekranu/` — zrzuty dashboardu i wykresy analityczne.
