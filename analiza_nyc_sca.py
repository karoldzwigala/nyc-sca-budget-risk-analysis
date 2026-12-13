import json
import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

try:
    import seaborn as sns
except ImportError:
    sns = None

# Konfiguracja wyświetlania tabel w konsoli oraz stylu wykresów z polskimi znakami
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 1000)
plt.rcParams["font.sans-serif"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False
if sns is not None:
    sns.set_theme(style="whitegrid", font="DejaVu Sans")
else:
    plt.style.use("seaborn-v0_8-whitegrid") if "seaborn-v0_8-whitegrid" in plt.style.available else None

# =============================================================================
# STAŁE KONFIGURACYJNE POTOKU ANALITYCZNEGO
# =============================================================================
RAW_CSV_PATH = "export.csv"
CLEANED_PHASES_CSV_PATH = "nyc_capital_projects_cleaned.csv"
AGGREGATED_PROJECTS_CSV_PATH = "nyc_projects_aggregated.csv"

MIN_BUDGET_USD = 10_000      # Próg odcięcia mikro-korekt księgowych (< 10 tys. USD)
MIN_SEGMENT_PROJECTS = 15    # Minimalna liczebność segmentu na wykresach głównych


def fmt_pl(value: float, decimals: int = 1, signed: bool = False) -> str:
    """Formatuje liczbę zgodnie z polskim zapisem (przecinek dziesiętny, spacja jako separator tysięcy)."""
    if pd.isna(value):
        return "brak"
    pattern = f"{{:{'+' if signed else ''},.{decimals}f}}"
    return pattern.format(value).replace(",", " ").replace(".", ",")


# =============================================================================
# 1. WCZYTANIE I CZYSZCZENIE SUROWYCH DANYCH (export.csv)
# =============================================================================
def load_and_clean_raw_data(filepath: str) -> pd.DataFrame:
    """
    Wczytuje surowy plik NYC Open Data (export.csv), standaryzuje nazwy kolumn,
    czyści pola tekstowe oraz konwertuje kwoty i daty (zamieniając kody PNS/IEH na NaN/NaT).
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(
            f"Nie znaleziono pliku źródłowego '{filepath}'. "
            "Umieść plik export.csv w folderze projektu i uruchom skrypt ponownie."
        )

    df_raw = None
    last_exc = None
    for enc in ("utf-8-sig", "cp1252", "latin1"):
        try:
            df_raw = pd.read_csv(filepath, low_memory=False, encoding=enc)
            break
        except Exception as exc:
            last_exc = exc

    if df_raw is None:
        raise RuntimeError(f"Nie udało się odczytać pliku '{filepath}': {last_exc}") from last_exc

    df = df_raw.copy()
    df.columns = df.columns.str.strip()

    # Czyszczenie kolumn tekstowych
    text_columns = [
        "Project Building Identifier",
        "Project School Name",
        "Project Type",
        "Project Description",
        "Project Phase Name",
        "Project Status Name",
        "DSF Number(s)",
    ]
    for col in text_columns:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()
            df.loc[df[col].isin(["nan", "None", ""]), col] = np.nan

    # Konwersja kolumn kwotowych (usunięcie znaków '$' i ',', kody tekstowe -> NaN)
    money_columns = [
        "Project Budget Amount",
        "Final Estimate of Actual Costs Through End of Phase Amount",
        "Total Phase Actual Spending Amount",
    ]
    for col in money_columns:
        if col in df.columns:
            df[col] = (
                df[col]
                .astype(str)
                .str.replace(r"[\$,]", "", regex=True)
                .str.strip()
            )
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Konwersja kolumn dat (kody tekstowe PNS/IEH -> NaT)
    date_columns = [
        "Project Phase Actual Start Date",
        "Project Phase Planned End Date",
        "Project Phase Actual End Date",
    ]
    for col in date_columns:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    # Klucz unikalnego projektu: priorytetowo 'DSF Number(s)', awaryjnie (Budynek + Opis)
    df["project_id"] = df["DSF Number(s)"].fillna(
        df["Project Building Identifier"].fillna("BRAK_ID")
        + " | "
        + df["Project Description"].fillna("BRAK_OPISU")
    )

    return df


# =============================================================================
# 2. BUDOWA ZBIORU FAZOWEGO (nyc_capital_projects_cleaned.csv)
# =============================================================================
def build_phase_level_dataset(df: pd.DataFrame, output_path: str) -> pd.DataFrame:
    """
    Oblicza wskaźniki odchyleń kosztowych i harmonogramowych na poziomie pojedynczej fazy
    oraz zapisuje oczyszczony zbiór fazowy do pliku CSV.
    """
    phases = df.copy()
    phases["is_valid_budget"] = (
        phases["Project Budget Amount"].notna()
        & (phases["Project Budget Amount"] >= MIN_BUDGET_USD)
    )
    phases["cost_variance"] = (
        phases["Project Budget Amount"] - phases["Total Phase Actual Spending Amount"]
    )
    phases["cost_overrun_pct"] = np.where(
        phases["Project Budget Amount"] > 0,
        (phases["Total Phase Actual Spending Amount"] - phases["Project Budget Amount"])
        / phases["Project Budget Amount"],
        np.nan,
    )
    phases["schedule_variance_days"] = (
        phases["Project Phase Actual End Date"] - phases["Project Phase Planned End Date"]
    ).dt.days
    phases["is_on_budget"] = (
        phases["Total Phase Actual Spending Amount"] <= phases["Project Budget Amount"]
    )
    phases["is_on_time"] = (
        phases["Project Phase Actual End Date"] <= phases["Project Phase Planned End Date"]
    )

    try:
        phases.to_csv(output_path, index=False, encoding="utf-8")
    except PermissionError as exc:
        raise PermissionError(
            f"Nie można zapisać '{output_path}', ponieważ plik jest otwarty w innym programie (np. Excel/Power BI). Zamknij go i spróbuj ponownie."
        ) from exc
    except Exception as exc:
        raise RuntimeError(f"Błąd zapisu pliku '{output_path}': {exc}") from exc

    return phases


# =============================================================================
# 3. AGREGACJA DO POZIOMU PROJEKTU: 1 WIERSZ = 1 PROJEKT
# =============================================================================
def _aggregate_single_project(group: pd.DataFrame) -> pd.Series:
    """
    Budżet projektu = SUMA budżetów wszystkich faz (słownik NYC: 'Award base budget by phase').
    Wydatki projektu = suma wydatków wszystkich faz.
    Prognoza końcowa projektu = suma 'Final Estimate of Actual Costs Through End of Phase Amount' po fazach.
    Projekt z brakiem budżetu LUB wydatków w jakiejkolwiek fazie jest oznaczany
    (a potem odrzucany w lejku), żeby suma budżetów i suma wydatków obejmowały te same fazy.
    Dodatkowo liczymy warianty budżetu do testu wrażliwości.
    """
    budgets = group["Project Budget Amount"]
    spendings = group["Total Phase Actual Spending Amount"]
    final_estimates = group["Final Estimate of Actual Costs Through End of Phase Amount"]

    has_missing_budget = bool(budgets.isna().any())
    has_missing_spending = bool(spendings.isna().any())
    has_missing_final_estimate = bool(final_estimates.isna().any())

    budgets_valid = budgets.dropna()
    final_estimates_valid = final_estimates.dropna()
    project_budget = float(budgets_valid.sum()) if len(budgets_valid) > 0 else np.nan
    project_spending = float(spendings.dropna().sum()) if spendings.notna().any() else np.nan
    project_final_estimate = (
        float(final_estimates_valid.sum()) if len(final_estimates_valid) > 0 else np.nan
    )

    # Warianty do testu wrażliwości
    budget_unique_sum = float(budgets_valid.unique().sum()) if len(budgets_valid) > 0 else np.nan
    budget_max = float(budgets_valid.max()) if len(budgets_valid) > 0 else np.nan
    budgets_identical = bool(len(group) > 1 and budgets_valid.nunique() == 1)

    statuses = group["Project Status Name"].dropna()
    all_complete = bool(len(statuses) == len(group) and (statuses == "Complete").all())

    def first_or(col: str, default: str) -> str:
        return group[col].dropna().iloc[0] if group[col].notna().any() else default

    return pd.Series(
        {
            "Project Type": first_or("Project Type", "Nieznany"),
            "Project School Name": first_or("Project School Name", "Brak nazwy"),
            "Project Building Identifier": first_or("Project Building Identifier", "Brak ID"),
            "liczba_faz": int(len(group)),
            "fazy_lista": " -> ".join(group["Project Phase Name"].dropna().unique()),
            "all_phases_complete": all_complete,
            "has_missing_budget": has_missing_budget,
            "has_missing_spending": has_missing_spending,
            "has_missing_final_estimate": has_missing_final_estimate,
            "budgets_identical": budgets_identical,
            "project_budget": project_budget,
            "project_spending": project_spending,
            "project_final_estimate": project_final_estimate,
            "budget_unique_sum": budget_unique_sum,
            "budget_max": budget_max,
        }
    )


def build_project_level_dataset(df: pd.DataFrame, output_path: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Tworzy tabelę projektową (1 wiersz = 1 projekt), nakłada filtry jakościowe
    (wszystkie fazy Complete, brak kodów PNS/IEH w budżecie i wydatkach, budżet >= 10 000 USD, wydatki > 0 USD),
    wylicza przekroczenia, stosunki względem prognozy końcowej i przedziały wielkości budżetu oraz zapisuje wynik do CSV.
    """
    agg_cols = [
        "Project Type",
        "Project School Name",
        "Project Building Identifier",
        "Project Phase Name",
        "Project Status Name",
        "Project Budget Amount",
        "Final Estimate of Actual Costs Through End of Phase Amount",
        "Total Phase Actual Spending Amount",
    ]
    projects_all = (
        df.groupby("project_id", as_index=False)[agg_cols]
        .apply(_aggregate_single_project)
    )

    # Lejek selekcji projektów
    step_0 = projects_all
    step_1 = step_0[step_0["all_phases_complete"]]
    step_2 = step_1[
        step_1["project_budget"].notna()
        & (~step_1["has_missing_budget"])
        & (~step_1["has_missing_spending"])
    ]
    step_3 = step_2[step_2["project_budget"] >= MIN_BUDGET_USD]
    projects_clean = step_3[
        step_3["project_spending"].notna() & (step_3["project_spending"] > 0)
    ].copy()

    funnel = pd.DataFrame(
        [
            ("0. Wszystkie unikalne projekty w surowym pliku", len(step_0), 0),
            ("1. Filtr: Wszystkie fazy projektu mają status 'Complete'", len(step_1), len(step_0) - len(step_1)),
            ("2. Filtr: Kompletny budżet i wydatki we wszystkich fazach", len(step_2), len(step_1) - len(step_2)),
            ("3. Filtr: Budżet projektu >= 10 000 USD", len(step_3), len(step_2) - len(step_3)),
            ("4. Filtr: Suma wydatków projektu > 0 USD", len(projects_clean), len(step_3) - len(projects_clean)),
        ],
        columns=["Etap filtrowania (poziom projektu)", "Pozostało projektów", "Odrzucono"],
    )
    funnel["Odrzucono (% ze startu)"] = (funnel["Odrzucono"] / len(step_0) * 100).round(2)

    # Miary odchylenia budżetowego na poziomie projektu
    projects_clean["cost_variance_usd"] = (
        projects_clean["project_budget"] - projects_clean["project_spending"]
    )
    projects_clean["cost_overrun_pct"] = (
        (projects_clean["project_spending"] - projects_clean["project_budget"])
        / projects_clean["project_budget"]
        * 100
    )
    projects_clean["is_over_budget"] = projects_clean["cost_overrun_pct"] > 0

    projects_clean["przedzial_budzetu"] = np.select(
        [
            projects_clean["project_budget"] < 100_000,
            projects_clean["project_budget"] < 500_000,
        ],
        ["Małe (< 100 tys. USD)", "Średnie (100–500 tys. USD)"],
        default="Duże (≥ 500 tys. USD)",
    )

    valid_fe = (
        (~projects_clean["has_missing_final_estimate"])
        & projects_clean["project_final_estimate"].notna()
        & (projects_clean["project_final_estimate"] > 0)
    )
    projects_clean["spending_to_final_estimate_ratio"] = np.where(
        valid_fe,
        projects_clean["project_spending"] / projects_clean["project_final_estimate"],
        np.nan,
    )
    projects_clean["final_estimate_to_budget_ratio"] = np.where(
        valid_fe & (projects_clean["project_budget"] > 0),
        projects_clean["project_final_estimate"] / projects_clean["project_budget"],
        np.nan,
    )

    try:
        projects_clean.to_csv(output_path, index=False, encoding="utf-8")
    except PermissionError as exc:
        raise PermissionError(
            f"Nie można zapisać '{output_path}', ponieważ plik jest otwarty w innym programie (np. Excel/Power BI). Zamknij go i spróbuj ponownie."
        ) from exc
    except Exception as exc:
        raise RuntimeError(f"Błąd zapisu pliku '{output_path}': {exc}") from exc

    return projects_clean, funnel


# =============================================================================
# 4. OBLICZENIA STATYSTYCZNE (P50, P80, P90, P95) I RAPORT W KONSOLI
# =============================================================================
def run_statistical_report(projects: pd.DataFrame, funnel: pd.DataFrame) -> dict:
    """
    Oblicza i wypisuje zestawienia statystyczne dla próby projektowej:
    - lejek selekcji projektów,
    - podsumowanie portfela,
    - percentyle P50, P80, P90, P95 według typu projektu, wielkości budżetu i krzyżówki segmentów.
    """
    print("=========================================================================")
    print("1. LEJEK SELEKCJI PROJEKTÓW (1 WIERSZ = 1 PROJEKT)")
    print("=========================================================================")
    print(funnel.to_string(index=False))

    n_proj = len(projects)
    tot_budget = projects["project_budget"].sum()
    tot_spending = projects["project_spending"].sum()
    over_pct_rate = projects["is_over_budget"].mean() * 100
    p50_all = projects["cost_overrun_pct"].median()
    p80_all = np.percentile(projects["cost_overrun_pct"], 80)
    p90_all = np.percentile(projects["cost_overrun_pct"], 90)
    p95_all = np.percentile(projects["cost_overrun_pct"], 95)

    print("\n=========================================================================")
    print("2. PODSUMOWANIE PORTFELA — SZKOLNE PROJEKTY NYC SCA (POZIOM PROJEKTU)")
    print("=========================================================================")
    print(f"Liczba projektów w próbie (n):      {n_proj:,}")
    print(f"Łączny budżet projektów:            ${tot_budget:,.0f}")
    print(f"Łączne wydatki projektów:           ${tot_spending:,.0f}")
    print(f"Odsetek projektów powyżej budżetu:  {over_pct_rate:.1f}% ({projects['is_over_budget'].sum()} z {n_proj})")
    print(f"Mediana przekroczenia (P50):        {p50_all:+.2f}%")
    print(f"80. percentyl przekroczenia (P80):  {p80_all:+.2f}%")
    print(f"90. percentyl przekroczenia (P90):  {p90_all:+.2f}%")
    print(f"95. percentyl przekroczenia (P95):  {p95_all:+.2f}%")

    # Tabela A: Według typu projektu (n >= 15)
    by_type = (
        projects.groupby("Project Type")["cost_overrun_pct"]
        .agg(
            n_projektow="count",
            mediana_p50="median",
            p80=lambda s: np.percentile(s, 80),
            p90=lambda s: np.percentile(s, 90),
            p95=lambda s: np.percentile(s, 95),
            ponad_budzet_pct=lambda s: (s > 0).mean() * 100,
        )
        .query(f"n_projektow >= {MIN_SEGMENT_PROJECTS}")
        .sort_values("p80", ascending=False)
        .reset_index()
    )

    print(f"\n--- 3A. WEDŁUG TYPU PROJEKTU (n >= {MIN_SEGMENT_PROJECTS} projektów) ---")
    print(by_type.round(2).to_string(index=False))

    # Tabela B: Według przedziału wielkości budżetu
    size_order = [
        "Małe (< 100 tys. USD)",
        "Średnie (100–500 tys. USD)",
        "Duże (≥ 500 tys. USD)",
    ]
    by_size = (
        projects.groupby("przedzial_budzetu")["cost_overrun_pct"]
        .agg(
            n_projektow="count",
            mediana_p50="median",
            p80=lambda s: np.percentile(s, 80),
            p90=lambda s: np.percentile(s, 90),
            p95=lambda s: np.percentile(s, 95),
            ponad_budzet_pct=lambda s: (s > 0).mean() * 100,
        )
        .reindex(size_order)
        .reset_index()
    )

    print("\n--- 3B. WEDŁUG WIELKOŚCI BUDŻETU PROJEKTU ---")
    print(by_size.round(2).to_string(index=False))

    # Tabela C: Segmenty łączone (Typ projektu x Wielkość budżetu, n >= 15)
    by_combo = (
        projects.groupby(["Project Type", "przedzial_budzetu"])["cost_overrun_pct"]
        .agg(
            n_projektow="count",
            mediana_p50="median",
            p80=lambda s: np.percentile(s, 80),
            p90=lambda s: np.percentile(s, 90),
            p95=lambda s: np.percentile(s, 95),
            ponad_budzet_pct=lambda s: (s > 0).mean() * 100,
        )
        .query(f"n_projektow >= {MIN_SEGMENT_PROJECTS}")
        .sort_values("p80", ascending=False)
        .reset_index()
    )

    print(f"\n--- 3C. SEGMENTY (TYP x WIELKOŚĆ BUDŻETU, n >= {MIN_SEGMENT_PROJECTS} projektów) ---")
    print(by_combo.round(2).to_string(index=False))

    if len(by_combo) > 0:
        top = by_combo.iloc[0]
        rez = max(0.0, top["p80"])
        print(
            "\n--- WNIOSEK GŁÓWNY Z DANYCH ---\n"
            f"Dla szkolnych projektów NYC SCA typu „{top['Project Type']}” "
            f"o budżecie {top['przedzial_budzetu']} (n = {int(top['n_projektow'])} projektów) "
            f"rezerwa {fmt_pl(rez, 1)}% pokrywa 80% przypadków "
            f"(mediana = {fmt_pl(top['mediana_p50'], 1, signed=True)}%)."
        )

    # Rozkład dla projektów powyżej budżetu (n = 26) liczony z aktualnego zbioru
    over_proj = projects[projects["cost_overrun_pct"] > 0].copy()
    if len(over_proj) > 0:
        over_usd = over_proj["project_spending"] - over_proj["project_budget"]
        print(f"\n--- 3D. PROJEKTY POWYŻEJ BUDŻETU (n = {len(over_proj)}) — Z AKTUALNEGO ZBIORU ---")
        print(
            f"Przekroczenie (%):   min = {over_proj['cost_overrun_pct'].min():+.2f}%, "
            f"mediana (P50) = {over_proj['cost_overrun_pct'].median():+.2f}%, "
            f"P90 = {np.percentile(over_proj['cost_overrun_pct'], 90):+.2f}%, "
            f"max = {over_proj['cost_overrun_pct'].max():+.2f}%"
        )
        print(
            f"Przekroczenie (USD): min = ${over_usd.min():,.0f}, "
            f"mediana (P50) = ${over_usd.median():,.0f}, "
            f"P90 = ${np.percentile(over_usd, 90):,.0f}, "
            f"max = ${over_usd.max():,.0f}"
        )

    # Analiza Final Estimate (prognozy końcowej) dla SCA CIP i SCA CIP RESOA
    print("\n--- 3E. STOSUNEK WYDATKÓW DO PROGNOZY KOŃCOWEJ ORAZ PROGNOZY DO BUDŻETU ---")
    fe_rows = []
    for p_type in ["SCA CIP", "SCA CIP RESOA"]:
        sub = projects[
            (projects["Project Type"] == p_type)
            & projects["spending_to_final_estimate_ratio"].notna()
            & projects["final_estimate_to_budget_ratio"].notna()
        ]
        if len(sub) > 0:
            s_to_fe = sub["spending_to_final_estimate_ratio"]
            fe_to_b = sub["final_estimate_to_budget_ratio"]
            fe_rows.append(
                {
                    "Project Type": p_type,
                    "n": len(sub),
                    "Wydatki/Prognoza P10": round(np.percentile(s_to_fe, 10), 4),
                    "Wydatki/Prognoza Mediana": round(s_to_fe.median(), 4),
                    "Wydatki/Prognoza P90": round(np.percentile(s_to_fe, 90), 4),
                    "Prognoza/Budżet P10": round(np.percentile(fe_to_b, 10), 4),
                    "Prognoza/Budżet Mediana": round(fe_to_b.median(), 4),
                    "Prognoza/Budżet P90": round(np.percentile(fe_to_b, 90), 4),
                }
            )
    if fe_rows:
        print(pd.DataFrame(fe_rows).to_string(index=False))

    return {
        "by_type": by_type,
        "by_size": by_size,
        "by_combo": by_combo,
        "p50_all": p50_all,
        "p80_all": p80_all,
        "p90_all": p90_all,
        "p95_all": p95_all,
    }


# =============================================================================
# 5. GENEROWANIE WYKRESÓW ANALITYCZNYCH NA POZIOMIE PROJEKTU
# =============================================================================
def generate_project_charts(projects: pd.DataFrame, stats_dict: dict) -> None:
    """
    Generuje 3 wykresy PNG oparte na zagregowanym zbiorze projektowym:
    1. wykres_1_projekty_typy.png — Mediana (P50) i rezerwa P80 według typu projektu.
    2. wykres_2_projekty_skala.png — Mediana (P50) i rezerwa P80 według wielkości budżetu.
    3. wykres_3_projekty_rozklad.png — Rozkład przekroczeń wszystkich projektów z progami P50/P80/P90/P95.
    """
    by_type = stats_dict["by_type"].copy()
    by_size = stats_dict["by_size"].copy()

    # -------------------------------------------------------------------------
    # WYKRES 1: Mediana i P80 według typu projektu (n >= 15 projektów)
    # -------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(11, 5.2))
    y = np.arange(len(by_type))
    bar_h = 0.35

    ax.barh(
        y - bar_h / 2,
        by_type["mediana_p50"],
        height=bar_h,
        color="#1E3A8A",
        label="Mediana przekroczenia (P50)",
    )
    ax.barh(
        y + bar_h / 2,
        by_type["p80"],
        height=bar_h,
        color="#DC2626",
        label="80. percentyl przekroczenia (P80)",
    )
    ax.axvline(0, color="#334155", linestyle="--", linewidth=1.4, label="Granica budżetu (0%)")

    min_x = min(by_type["mediana_p50"].min(), by_type["p80"].min()) - 5
    max_x = max(5.0, by_type["p80"].max() + 5)
    ax.set_xlim(min_x, max_x)

    for idx, row in by_type.iterrows():
        m_val = row["mediana_p50"]
        ax.text(
            m_val - 0.5 if m_val < 0 else m_val + 0.5,
            y[idx] - bar_h / 2,
            f"{fmt_pl(m_val, 1, signed=True)}%",
            va="center",
            ha="right" if m_val < 0 else "left",
            fontsize=9.5,
            fontweight="bold",
            color="#1E3A8A",
        )
        p80_val = row["p80"]
        ax.text(
            p80_val - 0.5 if p80_val < 0 else p80_val + 0.5,
            y[idx] + bar_h / 2,
            f"{fmt_pl(p80_val, 1, signed=True)}%",
            va="center",
            ha="right" if p80_val < 0 else "left",
            fontsize=9.5,
            fontweight="bold",
            color="#DC2626",
        )

    y_labels = [
        f"{r['Project Type']}\n(n = {int(r['n_projektow'])} projektów)"
        for _, r in by_type.iterrows()
    ]
    ax.set_yticks(y)
    ax.set_yticklabels(y_labels, fontsize=10.5, fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlabel("Odchylenie wydatków od budżetu projektu (%)  [+ przekroczenie / − oszczędność]")
    ax.set_title(
        f"Szkolne projekty NYC SCA: przekroczenie budżetu według typu (n = {len(projects)} projektów)",
        fontsize=12.5,
        fontweight="bold",
        pad=14,
    )
    ax.legend(loc="lower left", fontsize=9, frameon=True, facecolor="#F8FAFC")
    plt.tight_layout()
    plt.savefig("wykres_1_projekty_typy.png", dpi=300, bbox_inches="tight")
    plt.close()

    # -------------------------------------------------------------------------
    # WYKRES 2: Mediana i P80 według wielkości budżetu projektu
    # -------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(10.5, 5.5))
    x = np.arange(len(by_size))
    bar_w = 0.35

    ax.bar(
        x - bar_w / 2,
        by_size["mediana_p50"],
        width=bar_w,
        color="#1E3A8A",
        label="Mediana przekroczenia (P50)",
    )
    ax.bar(
        x + bar_w / 2,
        by_size["p80"],
        width=bar_w,
        color="#DC2626",
        label="80. percentyl przekroczenia (P80)",
    )
    ax.axhline(0, color="#334155", linestyle="--", linewidth=1.4, label="Granica budżetu (0%)")

    min_y = min(by_size["mediana_p50"].min(), by_size["p80"].min()) - 4
    max_y = max(4.0, by_size["p80"].max() + 4)
    ax.set_ylim(min_y, max_y)

    for idx, row in by_size.iterrows():
        m_val = row["mediana_p50"]
        ax.text(
            x[idx] - bar_w / 2,
            m_val - 0.8 if m_val < 0 else m_val + 0.5,
            f"{fmt_pl(m_val, 1, signed=True)}%",
            ha="center",
            va="top" if m_val < 0 else "bottom",
            fontsize=9.5,
            fontweight="bold",
            color="#1E3A8A",
        )
        p80_val = row["p80"]
        ax.text(
            x[idx] + bar_w / 2,
            p80_val - 0.8 if p80_val < 0 else p80_val + 0.5,
            f"{fmt_pl(p80_val, 1, signed=True)}%",
            ha="center",
            va="top" if p80_val < 0 else "bottom",
            fontsize=9.5,
            fontweight="bold",
            color="#DC2626",
        )

    x_labels = [
        f"{r['przedzial_budzetu']}\n(n = {int(r['n_projektow'])} projektów)"
        for _, r in by_size.iterrows()
    ]
    ax.set_xticks(x)
    ax.set_xticklabels(x_labels, fontsize=10, fontweight="bold")
    ax.set_ylabel("Odchylenie wydatków od budżetu projektu (%)")
    ax.set_title(
        "Szkolne projekty NYC SCA: wpływ wielkości budżetu na przekroczenia",
        fontsize=12.5,
        fontweight="bold",
        pad=14,
    )
    ax.legend(loc="lower left", fontsize=9, frameon=True, facecolor="#F8FAFC")
    plt.tight_layout()
    plt.savefig("wykres_2_projekty_skala.png", dpi=300, bbox_inches="tight")
    plt.close()

    # -------------------------------------------------------------------------
    # WYKRES 3: Rozkład odchyleń kosztowych wszystkich projektów z progami percentylowymi
    # -------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(11, 5.2))
    if sns is not None:
        sns.histplot(
            projects["cost_overrun_pct"],
            bins=28,
            kde=True,
            color="#3B82F6",
            edgecolor="#FFFFFF",
            alpha=0.65,
            ax=ax,
        )
    else:
        ax.hist(
            projects["cost_overrun_pct"].dropna(),
            bins=28,
            color="#3B82F6",
            edgecolor="#FFFFFF",
            alpha=0.75,
        )

    p50_v = stats_dict["p50_all"]
    p80_v = stats_dict["p80_all"]
    p90_v = stats_dict["p90_all"]
    p95_v = stats_dict["p95_all"]

    ax.axvline(p50_v, color="#1E3A8A", linestyle="-.", linewidth=1.8, label=f"Mediana P50: {fmt_pl(p50_v, 1, signed=True)}%")
    ax.axvline(0, color="#0F172A", linestyle="--", linewidth=1.6, label="Granica budżetu: 0,0%")
    ax.axvline(p80_v, color="#F59E0B", linestyle="-", linewidth=1.8, label=f"P80: {fmt_pl(p80_v, 1, signed=True)}%")
    ax.axvline(p90_v, color="#EA580C", linestyle="-", linewidth=1.8, label=f"P90: {fmt_pl(p90_v, 1, signed=True)}%")
    ax.axvline(p95_v, color="#DC2626", linestyle="-", linewidth=1.8, label=f"P95: {fmt_pl(p95_v, 1, signed=True)}%")

    ax.set_title(
        f"Rozkład odchylenia kosztowego szkolnych projektów NYC SCA (n = {len(projects)} projektów)",
        fontsize=12.5,
        fontweight="bold",
        pad=14,
    )
    ax.set_xlabel("Odchylenie wydatków od budżetu projektu (%)  [wartości > 0% oznaczają przekroczenie]")
    ax.set_ylabel("Liczba projektów")
    ax.legend(loc="upper right", fontsize=9, frameon=True, facecolor="#F8FAFC")
    plt.tight_layout()
    plt.savefig("wykres_3_projekty_rozklad.png", dpi=300, bbox_inches="tight")
    plt.close()


# =============================================================================
# 5B. TEST WRAŻLIWOŚCI METODY LICZENIA BUDŻETU PROJEKTU
# =============================================================================
def print_budget_sensitivity(projects: pd.DataFrame) -> None:
    """
    Porównuje wskaźniki przekroczenia budżetu dla trzech metod agregacji budżetu
    (suma budżetów faz wg słownika NYC, suma unikalnych budżetów, maks. budżet fazy).
    """
    variants = {
        "A: suma budżetów faz (wg słownika NYC)": "project_budget",
        "B: suma UNIKALNYCH budżetów (stara wersja)": "budget_unique_sum",
        "C: maks. budżet fazy (gdy budżet powtarza się)": "budget_max",
    }
    rows = []
    for label, col in variants.items():
        base = projects[col]
        valid = base > 0
        overrun = ((projects.loc[valid, "project_spending"] - base[valid]) / base[valid]) * 100
        rows.append(
            {
                "wariant": label,
                "n": int(valid.sum()),
                "mediana": overrun.median(),
                "P80": np.percentile(overrun, 80),
                "P90": np.percentile(overrun, 90),
                "P95": np.percentile(overrun, 95),
                "% powyżej budżetu": (overrun > 0).mean() * 100,
            }
        )
    print("\n=========================================================================")
    print("TEST WRAŻLIWOŚCI: przekroczenie przy trzech sposobach liczenia budżetu")
    print("=========================================================================")
    print(pd.DataFrame(rows).round(2).to_string(index=False))

    multi = projects[projects["liczba_faz"] > 1]
    if len(multi) > 0:
        share = multi["budgets_identical"].mean() * 100
        print(
            f"\nProjekty wielofazowe: {len(multi)}; z identycznym budżetem we wszystkich fazach: "
            f"{int(multi['budgets_identical'].sum())} ({share:.1f}%)"
        )
        print("Duży udział identycznych budżetów = budżet może być powtarzany na poziomie projektu (wtedy wariant C).")


# =============================================================================
# 6. URUCHOMIENIE CAŁEGO POTOKU
# =============================================================================
def main() -> None:
    try:
        print(f"Wczytywanie i czyszczenie surowego zbioru '{RAW_CSV_PATH}'...")
        df_cleaned = load_and_clean_raw_data(RAW_CSV_PATH)
        print(f"Wczytano {len(df_cleaned):,} wierszy (faz) i {df_cleaned['project_id'].nunique():,} unikalnych projektów.\n")

        build_phase_level_dataset(df_cleaned, CLEANED_PHASES_CSV_PATH)
        print(f"Zapisano oczyszczony zbiór fazowy:      {CLEANED_PHASES_CSV_PATH}")

        projects_df, funnel_df = build_project_level_dataset(df_cleaned, AGGREGATED_PROJECTS_CSV_PATH)
        print(f"Zapisano zagregowany zbiór projektowy:  {AGGREGATED_PROJECTS_CSV_PATH} (n = {len(projects_df)} projektów)\n")

        stats_summary = run_statistical_report(projects_df, funnel_df)
        print_budget_sensitivity(projects_df)

        print("\nGenerowanie wykresów analitycznych PNG...")
        generate_project_charts(projects_df, stats_summary)
        print(
            "Gotowe! Zapisano 3 wykresy:\n"
            "  - wykres_1_projekty_typy.png\n"
            "  - wykres_2_projekty_skala.png\n"
            "  - wykres_3_projekty_rozklad.png"
        )

        # Automatyczna aktualizacja danych zaszytych wewnątrz nyc_budget_dashboard.html
        dashboard_html_path = "nyc_budget_dashboard.html"
        start_marker = "// === EMBEDDED_CSV_START ==="
        end_marker = "// === EMBEDDED_CSV_END ==="

        if os.path.exists(dashboard_html_path) and os.path.exists(AGGREGATED_PROJECTS_CSV_PATH):
            with open(AGGREGATED_PROJECTS_CSV_PATH, "r", encoding="utf-8") as f_csv:
                csv_payload = json.dumps(f_csv.read())
            with open(dashboard_html_path, "r", encoding="utf-8") as f_html:
                html_source = f_html.read()

            if start_marker in html_source and end_marker in html_source:
                start_idx = html_source.index(start_marker) + len(start_marker)
                end_idx = html_source.index(end_marker)
                if start_idx < end_idx:
                    injected_block = f"\n        const EMBEDDED_CSV_TEXT = {csv_payload};\n        "
                    html_updated = html_source[:start_idx] + injected_block + html_source[end_idx:]
                    with open(dashboard_html_path, "w", encoding="utf-8") as f_out:
                        f_out.write(html_updated)
                    print(
                        f"\nZaktualizowano dane bezpośrednio w pliku: {dashboard_html_path}\n"
                        f"  -> Zaszyto {len(projects_df)} projektów (gotowe do otwarcia lokalnie, na GitHubie i Google Sites)."
                    )
            else:
                print(
                    f"\n[UWAGA] W pliku '{dashboard_html_path}' nie znaleziono znaczników "
                    f"'{start_marker}' oraz '{end_marker}'. Dane HTML nie zostały nadpisane."
                )
        else:
            print(
                f"\n[INFO] Umieść plik '{dashboard_html_path}' w folderze projektu, "
                "aby Python automatycznie aktualizował w nim dane po każdym uruchomieniu."
            )
    except Exception as error:
        print(f"\n[BŁĄD KRYTYCZNY] {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()