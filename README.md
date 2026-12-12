# Szkolne projekty NYC SCA — kontrola budżetu i rozkład przekroczeń

## 1. Główna analiza: poziom projektów (`n = 173`)

Celem projektu jest ocena dyscypliny budżetowej oraz wyznaczenie progów ryzyka (`P80`, `P90`, `P95`) dla szkolnych inwestycji realizowanych przez **New York City School Construction Authority (SCA)**.

Główna analiza została przeprowadzona na poziomie **unikalnych projektów (`1 wiersz = 1 projekt`)**, gdzie budżet projektu stanowi sumę budżetów wszystkich jego faz (`Project Budget Amount`), a wydatki są sumą rzeczywistych kosztów wszystkich faz (`Total Phase Actual Spending Amount`). Próba obejmuje **`173` w pełni zakończone projekty** o łącznym budżecie bazowym **`1 330 372 487 USD`** (`1,33 mld USD`) oraz rzeczywistych wydatkach **`1 132 898 900 USD`** (`1,13 mld USD`).

### Lejek selekcji danych (`8 276 → 1 066 → 173`)

Źródło danych stanowi zbiór **NYC Open Data — *Capital Project Schedules and Budgets*** (`14 069` rekordów fazowych odpowiadających **`8 276` unikalnym projektom**). Kody tekstowe `PNS` oraz `IEH` występujące w kolumnach finansowych i datach to **kody tekstowe oznaczające brak wartości liczbowej, znaczenie niepotwierdzone**, które na etapie czyszczenia zamieniono na braki danych (`NaN`).

| Etap filtrowania (poziom projektu) | Pozostało projektów | Odrzucono | Odrzucono (% ze startu) |
| :--- | :---: | :---: | :---: |
| **0. Wszystkie unikalne projekty w surowym pliku** | **8 276** | 0 | 0,0% |
| **1. Wszystkie fazy projektu mają status `Complete`** | **1 066** | 7 210 | 87,1% |
| **2. Kompletny budżet i wydatki we wszystkich fazach** | **173** | 893 | 10,8% |
| **3. Budżet projektu `≥ 10 000 USD`** | **173** | 0 | 0,0% |
| **4. Suma wydatków projektu `> 0 USD` (próba końcowa)** | **173** | 0 | 0,0% |

### Kluczowe wyniki z dashboardu (`n = 173` projektów)

* **Wynik typowy (mediana `P50`):** **`−13,2%`** — w typowym projekcie wydatki stanowią średnio `13,2%` mniej niż budżet bazowy. Przyczyna niższych wydatków nie jest wyjaśniona w danych.
* **Odsetek projektów powyżej budżetu:** **`26` z `173` projektów (`15,0%`)** przekroczyło swój łączny budżet bazowy.
* **Percentyle dla całego portfela (`n = 173`):** `P80` wynosi **`−0,4%`**, próg ogona **`P90`** wynosi **`+2,3%`**, a **`P95`** sięga **`+12,3%`**.
* **Rozkład wśród `26` przekroczonych projektów:**
  * **Mediana przekroczenia (`P50`):** **`+5,2%`** (**`+127 502 USD`**),
  * **90. percentyl przekroczenia (`P90`):** **`+33,8%`** (**`+1 280 559 USD`**),
  * **Maksimum (`max`):** **`+46,9%`** (**`+4 321 005 USD`**).

#### Zestawienie według typu projektu (`n ≥ 15` projektów)

| Typ projektu (`Project Type`) | Liczba projektów (`n`) | Mediana (`P50`) | `P80` | `P90` (ogon) | `P95` | Powyżej budżetu |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **SCA CIP** | **122** | −13,0% | −0,2% | **+5,1%** | +16,3% | 19,7% (`24` z `122`) |
| **SCA CIP RESOA** | **32** | −22,9% | −9,9% | **−7,4%** | −6,1% | 3,1% (`1` z `32`) |

#### Zestawienie według wielkości budżetu projektu

| Przedział budżetu projektu | Liczba projektów (`n`) | Mediana (`P50`) | `P80` | `P90` (ogon) | `P95` | Powyżej budżetu |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Małe (`< 100 tys. USD`)** | **3** | *za mało danych (`n < 15`)* | — | — | — | 0,0% (`0` z `3`) |
| **Średnie (`100–500 tys. USD`)** | **63** | −13,3% | −0,1% | **+1,8%** | +5,1% | 12,7% (`8` z `63`) |
| **Duże (`≥ 500 tys. USD`)** | **107** | −13,6% | −5,1% | **+3,0%** | +12,3% | 16,8% (`18` z `107`) |

*(W podsegmencie `SCA CIP × Duże ≥ 500 tys. USD`, `n = 71`, mediana wynosi `−11,3%`, `P80` wynosi `+1,1%`, `P90` wynosi `+5,9%`, a budżet przekroczyło `22,5%` projektów).*

---

## 2. Ograniczenia analizy i interpretacji

* **Selekcja próby (`2,1%` populacji):** Próba obejmuje **`173` z `8 276` projektów (`2,1%`)** — wyłącznie inwestycje w pełni zakończone (`Complete`) z kompletnymi danymi finansowymi we wszystkich fazach.
* **Definicja budżetu odniesienia:** Miara pokazuje wzrost kosztu względem budżetu bazowego przyznanego przy zlecaniu (*Award base budget by phase*), a nie względem kosztorysu inwestora sprzed przetargu.
* **Odrzucenia przez braki danych (`84%` zakończonych):** Z **`1 066`** zakończonych projektów **`893` (`84%`)** odpadło z powodu braku kwot budżetu lub wydatków w co najmniej jednej fazie (kody `PNS` / `IEH`). Próba obejmuje projekty z kompletną sprawozdawczością finansową i może nie reprezentować pozostałych.
* **Niepewność ogona rozkładu:** Tylko **`26` projektów** przekroczyło budżet bazowy — tak mała liczebność ogona oznacza wysoką niepewność estymacji wysokich percentyli (`P90`, `P95`) oraz wartości maksymalnych.
* **Zakres sektorowy:** Dane dotyczą wyłącznie **szkolnych projektów publicznych w Nowym Jorku (NYC SCA)** i nie muszą odzwierciedlać dynamiki kosztów w innych miastach ani w budownictwie komercyjnym.

---

## 3. Dziennik błędów

W trakcie rozwoju projektu zidentyfikowano i skorygowano cztery istotne błędy metodologiczne oraz wizualizacyjne:

1. **Dane demonstracyjne zamiast rzeczywistego pliku (`nyc_budget_dashboard.html`):** W pierwszej wersji prototypu dashboard ładował na starcie syntetyczne dane demonstracyjne (mylnie opisane jako „dane skalibrowane”) zamiast rzeczywistego zbioru `nyc_projects_aggregated.csv`. Generator danych syntetycznych został usunięty — aplikacja pracuje wyłącznie na rzeczywistych danych projektowych.
2. **Suma unikalnych budżetów zamiast sumy budżetów wszystkich faz:** W pierwszej wersji skryptu agregującego budżet projektu obliczano jako sumę unikalnych kwot (`unique().sum()`), co w przypadku dwóch faz o identycznym budżecie zaniżałoby budżet projektu (mediana przekroczeń wśród `26` projektów wynosiła wówczas `+5,59%` zamiast `+5,22%`, a `P90` portfela `+3,34%` zamiast `+2,31%`). Poprawiono agregację na sumę budżetów wszystkich faz zgodnie ze słownikiem NYC Open Data oraz dodano warunek kompletności wydatków we wszystkich fazach, aby suma budżetów i wydatków zawsze obejmowała te same fazy.
3. **Analiza faz zamiast całych projektów:** Pierwotna wersja analizy traktowała pojedyncze wiersze (fazy) jako niezależne inwestycje (`n = 2 661` faz), przez co `94,1%` projektów w próbie fazowej było reprezentowanych jedynie częściowo (głównie przez zakończone etapy wstępne `Scope` i `Design`, podczas gdy główna faza budowlana pozostawała w toku). Główną analizę przeniesiono na poziom kompletnych projektów (`n = 173`).
4. **Błędny opis wskaźnika `P80`:** W pierwotnej wersji dashboardu próg `P80` opisano jako „poziom, przy którym 80% projektów mieści się w budżecie bazowym”, co jest nieprawdziwe dla dodatnich wartości `P80`. Opis poprawiono we wszystkich elementach interfejsu na: *„poziom, przy którym 80% projektów wydaje nie więcej niż budżet bazowy plus X%”*.

---

## 4. Analiza uzupełniająca (poziom faz)

Uzupełniająca analiza na poziomie pojedynczych faz (`1 wiersz = 1 faza`) objęła **`2 661` zakończonych faz projektowych** (`Project Status Name == 'Complete'`, budżet fazy `≥ 10 000 USD`), wyodrębnionych z `14 069` surowych rekordów (po odfiltrowaniu `9 878` faz niezakończonych, `893` faz z brakiem kwoty budżetu oraz `637` faz o budżecie `< 10 000 USD`).

* **Definicja przekroczenia budżetu:** Na poziomie faz za przekroczenie budżetu uznaje się sytuację, w której rzeczywiste wydatki przewyższają budżet bazowy fazy o więcej niż **`1%`** (tolerancja `1%` eliminuje drobne zaokrąglenia i korekty księgowe na granicy `0%`; bez tolerancji odsetek faz powyżej budżetu wynosi `41,9%`, a mediana odchylenia dla całej próby fazowej wynosi `−9,0%`).
* **H1 — Porównanie programów inwestycyjnych (`Project Type`):**
  * `SCA CIP` (`n = 2 254` faz): mediana `−7,7%`, `P80` = `+51,4%`,
  * `SCA CIP RESOA` (`n = 281` faz): mediana `−7,3%`, `P80` = `+28,7%`,
  * `SCA Capacity` (`n = 91` faz): mediana `−42,7%`, `P80` = `−16,5%`.
* **H2 — Wielkość budżetu fazy (korelacja słaba):**
  * W zestawieniu przedziałowym małe fazy (`< 100 tys. USD`, `n = 1 071`) osiągają medianę `+10,7%` (`P80` = `+91,5%`), średnie (`100–500 tys. USD`, `n = 971`) medianę `−4,6%` (`P80` = `+37,4%`), a duże (`≥ 500 tys. USD`, `n = 619`) medianę `−30,9%` (`P80` = `−9,4%`).
  * **Korelacja słaba:** Zależność między wielkością budżetu fazy a procentowym odchyleniem kosztowym jest słaba.
  * **Zastrzeżenie o zależności obserwacji:** Rekordy w próbie fazowej nie są statystycznie niezależne — `2 661` faz należy do `1 455` unikalnych projektów (wiele faz pochodzi z tego samego projektu, a `94,1%` tych projektów ma w próbie fazowej tylko część swoich etapów).
* **H3 — Etapy realizacji projektu (`Scope`, `Design`, `Construction`, `CM,F&E`):**
  * Rozkłady odchyleń kosztowych różnią się między wczesnymi fazami przygotowawczymi (`Scope`, `Design`) a fazami wykonawczymi (`Construction`, `CM,F&E`), przy czym etapy przygotowawcze występują w podzbiorze faz zakończonych częściej niż trwające prace budowlane.

### Hipotezy do zbadania

1. **Hipoteza 1 (efekt małej bazy w zadaniach `< 100 tys. USD`):** Do zbadania pozostaje, czy wysokie wartości `P80` (`+91,5%`) w małych fazach wynikają z efektu niskiego mianownika (niewielkie kwotowe korekty generują wysokie odchylenia procentowe), czy z odmiennego sposobu budżetowania drobnych prac.
2. **Hipoteza 2 (nadwyżki w dużych zadaniach `≥ 500 tys. USD` i `SCA Capacity`):** Do zbadania pozostaje, czy ujemne mediany w dużych fazach (`−30,9%`) i nowych budowach (`−42,7%`) wynikają z rozstrzygnięć przetargowych poniżej kosztorysów bazowych, czy z buforów ujmowanych w budżetach bazowych faz.
3. **Hipoteza 3 (kompensacja odchyleń między fazami w cyklu życia projektu):** Do zbadania pozostaje, w jakim stopniu przekroczenia na etapach `Scope` i `Design` są kompensowane na etapie `Construction` po rozliczeniu całego projektu.

---

## 5. Struktura plików i autorstwo

* **`analiza_nyc_sca.py`** — główny skrypt analityczny w Pythonie: wczytuje surowy plik `export.csv`, czyści dane, agreguje je do poziomu projektów (`1 wiersz = 1 projekt`), oblicza statystyki i zapisuje zbiór projektowy oraz wykresy.
* **`nyc_projects_aggregated.csv`** — zagregowany zbiór wynikowy obejmujący `173` unikalne projekty szkolne NYC SCA.
* **`nyc_budget_dashboard.html`** — interaktywny dashboard przeglądarkowy (HTML / Tailwind CSS / D3.js) prezentujący wniosek portfelowy, karty KPI, wykresy z filtrowaniem krzyżowym, symulator scenariuszy `P80 / P90 / P95` oraz panel ograniczeń.
* **`zrzuty ekranu`** — zrzuty ekranu dashboardu oraz wygenerowane wykresy analityczne (`wykres_1_projekty_typy.png`, `wykres_2_projekty_skala.png`, `wykres_3_projekty_rozklad.png`).

*Kod analityczny w Pythonie oraz interaktywny dashboard HTML powstały z pomocą narzędzia AI (Gemini).*