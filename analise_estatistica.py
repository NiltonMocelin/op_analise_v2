import re
import warnings
warnings.filterwarnings("ignore")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats
from statsmodels.stats.multicomp import pairwise_tukeyhsd
from statsmodels.stats.outliers_influence import variance_inflation_factor
import pingouin as pg

sns.set_theme(style="whitegrid")
plt.rcParams["figure.figsize"] = (10, 6)
plt.rcParams["figure.dpi"] = 120

OUTPUT_DIR = "/media/nnmoc/Data/DSC/artigo/op_analise"
DATA_DIR = "/media/nnmoc/Data/DSC/artigo/datasets"

# =============================================================================
# CARREGAR DADOS LIMPOS (reusa funções de limpeza)
# =============================================================================
def extrair_primeiro_numero(val):
    if pd.isna(val):
        return np.nan
    val = str(val).lower().strip()
    numeros = re.findall(r"[0-9.]+", val)
    for n in numeros:
        if n in [".", ".."]:
            continue
        try:
            return float(n)
        except:
            pass
    return np.nan

def padronizar_gpa(val):
    if pd.isna(val):
        return np.nan
    val = str(val).lower().strip()
    match_frac = re.search(r"([0-9.]+)\s*/\s*([0-9.]+)", val)
    if match_frac:
        try:
            num = float(match_frac.group(1))
            den = float(match_frac.group(2))
            if den > 0:
                return (num / den) * 4.0
        except:
            pass
    if "a-" in val:
        return 3.7
    if "a+" in val or "golden" in val:
        return 4.0
    if "b+" in val:
        return 3.3
    if "b" in val:
        return 3.0
    num = extrair_primeiro_numero(val)
    if num is not None and not np.isnan(num):
        if num > 5.0:
            return np.nan
        if num > 4.0:
            return (num / 5.0) * 4.0
        return num
    return np.nan

print("Carregando e limpando dados...")

# survey.csv
df_s = pd.read_csv(f"{OUTPUT_DIR}/survey.csv")
df_s.columns = [c.strip() for c in df_s.columns]
df_s.drop(columns=["Column 19"], inplace=True, errors="ignore")
df_s["gpa"] = df_s["Last Academic Result (GPA/CGPA)"].apply(padronizar_gpa)
df_s["social_time"] = df_s["Time spent in social media (hours)"].apply(extrair_primeiro_numero)
df_s["study_time"] = df_s["Study time (In Hours)"].apply(extrair_primeiro_numero)
df_s["attendance"] = df_s["Attendance rate (In Percentile)"].apply(extrair_primeiro_numero)
df_s = df_s.dropna(subset=["gpa"]).copy()
for col in ["social_time", "study_time", "attendance"]:
    df_s[col] = df_s[col].fillna(df_s[col].median())

# college_students_habits_1M (amostra)
df_c = pd.read_csv(f"{DATA_DIR}/college_students_habits_1M.csv", nrows=500000)
df_c["gpa_4"] = df_c["gpa"] * 4.0

# student_digital_life
df_d = pd.read_csv(f"{OUTPUT_DIR}/student_digital_life.csv")
df_d["gpa"] = df_d["final_exam_score"] / 100.0 * 4.0

print("Dados carregados.\n")

# =============================================================================
# 1. ANOVA: DISTRAÇÃO VS GPA (survey)
# =============================================================================
print("=" * 70)
print("1. ANOVA: DISTRAÇÃO VS GPA (survey.csv)")
print("=" * 70)

df_s["distracao"] = df_s["Social Media Distraction During Academic Activities"].astype(int)

# Estatísticas descritivas por grupo
desc_dist = df_s.groupby("distracao")["gpa"].describe()
print("\nEstatísticas descritivas por nível de distração:")
print(desc_dist.to_string())

# Teste de homogeneidade das variâncias (Levene)
levene_stat, levene_p = stats.levene(*[
    df_s[df_s["distracao"] == i]["gpa"].values
    for i in sorted(df_s["distracao"].unique())
])
print(f"\nTeste de Levene (homogeneidade): F = {levene_stat:.4f}, p = {levene_p:.4f}")

# ANOVA one-way
f_stat, anova_p = stats.f_oneway(*[
    df_s[df_s["distracao"] == i]["gpa"].values
    for i in sorted(df_s["distracao"].unique())
])
print(f"ANOVA one-way: F({len(df_s['distracao'].unique())-1}, {len(df_s)-len(df_s['distracao'].unique())}) = {f_stat:.4f}, p = {anova_p:.6f}")

# Se homogeneidade falhar (Levene p < 0.05), usar Welch ANOVA
if levene_p < 0.05:
    print("\n⚠  Variâncias não homogêneas — usando Welch ANOVA:")
    welch = pg.welch_anova(data=df_s, dv="gpa", between="distracao")
    print(welch.to_string())
    anova_p = welch["p-unc"].values[0]

# Post-hoc Tukey HSD
if anova_p < 0.05:
    print("\nPost-hoc Tukey HSD:")
    tukey = pairwise_tukeyhsd(df_s["gpa"], df_s["distracao"], alpha=0.05)
    print(tukey)

    # Tamanho de efeito (eta-squared)
    ss_between = sum(
        len(g) * (g.mean() - df_s["gpa"].mean()) ** 2
        for _, g in df_s.groupby("distracao")
    )
    ss_total = ((df_s["gpa"] - df_s["gpa"].mean()) ** 2).sum()
    eta_sq = ss_between / ss_total
    print(f"Eta-quadrado: {eta_sq:.4f} (pequeno < 0.06, médio < 0.14, grande >= 0.14)")
else:
    print("\nANOVA não significativa — pulando post-hoc.")
    eta_sq = np.nan

# Cohen's d: distração baixa (1-2) vs alta (4-5)
gpa_baixa = df_s[df_s["distracao"].isin([1, 2])]["gpa"]
gpa_alta = df_s[df_s["distracao"].isin([4, 5])]["gpa"]
if len(gpa_baixa) > 0 and len(gpa_alta) > 0:
    cohens_d = (gpa_alta.mean() - gpa_baixa.mean()) / np.sqrt(
        ((len(gpa_baixa)-1)*gpa_baixa.var() + (len(gpa_alta)-1)*gpa_alta.var()) /
        (len(gpa_baixa) + len(gpa_alta) - 2)
    )
    print(f"\nCohen's d (distração baixa vs alta): {cohens_d:.4f}")
    print(f"  Direção: {'GPA menor com alta distração' if cohens_d < 0 else 'GPA maior com alta distração'}")
    if abs(cohens_d) < 0.2:
        print("  Tamanho de efeito: desprezível")
    elif abs(cohens_d) < 0.5:
        print("  Tamanho de efeito: pequeno")
    elif abs(cohens_d) < 0.8:
        print("  Tamanho de efeito: médio")
    else:
        print("  Tamanho de efeito: grande")

# =============================================================================
# 2. ANOVA: PLATAFORMA VS GPA (survey)
# =============================================================================
print("\n" + "=" * 70)
print("2. ANOVA: PLATAFORMA DE REDE SOCIAL VS GPA (survey.csv)")
print("=" * 70)

plataformas = df_s["Social Media Platform"].value_counts()
print(f"\nDistribuição por plataforma:\n{plataformas.to_string()}")

# Filtrar plataformas com pelo menos 5 registros
plataformas_validas = plataformas[plataformas >= 5].index.tolist()
df_plat = df_s[df_s["Social Media Platform"].isin(plataformas_validas)]

desc_plat = df_plat.groupby("Social Media Platform")["gpa"].describe()
print(f"\nMédias de GPA por plataforma:")
print(desc_plat.to_string())

# ANOVA
groups_plat = [g["gpa"].values for _, g in df_plat.groupby("Social Media Platform")]
f_plat, p_plat = stats.f_oneway(*groups_plat)
print(f"\nANOVA: F({len(groups_plat)-1}, {sum(len(g) for g in groups_plat)-len(groups_plat)}) = {f_plat:.4f}, p = {p_plat:.6f}")

if p_plat < 0.05:
    print("\nPost-hoc Tukey HSD (Plataforma vs GPA):")
    tukey_plat = pairwise_tukeyhsd(df_plat["gpa"], df_plat["Social Media Platform"], alpha=0.05)
    print(tukey_plat)
else:
    print("Diferenças entre plataformas não significativas.")

# =============================================================================
# 3. KRUSKAL-WALLIS: GRUPOS DE DESEMPENHO VS HORAS DE REDES (college_habits)
# =============================================================================
print("\n" + "=" * 70)
print("3. KRUSKAL-WALLIS: DESEMPENHO VS HORAS DE REDES (college_habits_1M)")
print("=" * 70)

# Criar grupos de desempenho a partir do GPA (já que performance_level é quase todo "Low")
df_c["perf_group"] = pd.qcut(df_c["gpa_4"], q=3, labels=["Baixo", "Médio", "Alto"])

desc_perf = df_c.groupby("perf_group")["social_media_hours"].describe()
print(f"\nHoras de redes por tercil de GPA:")
print(desc_perf.to_string())

# Kruskal-Wallis (alternativa não-paramétrica à ANOVA)
groups_kw = [g["social_media_hours"].values for _, g in df_c.groupby("perf_group")]
h_stat, kw_p = stats.kruskal(*groups_kw)
print(f"\nKruskal-Wallis: H = {h_stat:.4f}, p = {kw_p:.6f}")

if kw_p < 0.05:
    print("Diferenças significativas entre grupos de desempenho.")
    # Post-hoc Mann-Whitney com correção Bonferroni
    from itertools import combinations
    print("\nPost-hoc (Mann-Whitney com Bonferroni):")
    pairs = list(combinations(df_c["perf_group"].unique(), 2))
    for g1, g2 in pairs:
        u_stat, p_mw = stats.mannwhitneyu(
            df_c[df_c["perf_group"] == g1]["social_media_hours"],
            df_c[df_c["perf_group"] == g2]["social_media_hours"],
            alternative="two-sided"
        )
        p_corrected = p_mw * len(pairs)
        print(f"  {g1} vs {g2}: U = {u_stat:.1f}, p (corr) = {p_corrected:.6f}")

# Também para gaming_hours
desc_gaming = df_c.groupby("perf_group")["gaming_hours"].describe()
print(f"\nHoras de gaming por tercil de GPA:")
print(desc_gaming.to_string())
h_gaming, p_gaming = stats.kruskal(*[
    g["gaming_hours"].values for _, g in df_c.groupby("perf_group")
])
print(f"Kruskal-Wallis (gaming): H = {h_gaming:.4f}, p = {p_gaming:.6f}")

# =============================================================================
# 4. VIF (MULTICOLINEARIDADE) — college_habits
# =============================================================================
print("\n" + "=" * 70)
print("4. VIF — MULTICOLINEARIDADE (college_habits_1M)")
print("=" * 70)

vif_features = [
    "social_media_hours", "gaming_hours", "netflix_hours", "screen_time",
    "study_hours", "sleep_hours", "stress", "anxiety", "depression",
    "motivation", "procrastination_score", "phone_unlocks_per_day"
]
df_vif = df_c[vif_features].dropna().sample(n=50000, random_state=42)

vif_data = pd.DataFrame({"feature": df_vif.columns})
vif_data["VIF"] = [
    variance_inflation_factor(df_vif.values, i)
    for i in range(len(df_vif.columns))
]
print(f"\nVIF > 5 indica multicolinearidade alta (features redundantes):")
print(vif_data.to_string(index=False))

# =============================================================================
# 5. CORRELAÇÕES PARCIAIS
# =============================================================================
print("\n" + "=" * 70)
print("5. CORRELAÇÕES PARCIAIS (controlando por study_hours)")
print("=" * 70)

# No college_habits, qual a correlação entre social_media_hours e gpa_4
# controlando por study_hours?
df_partial = df_c.sample(n=50000, random_state=42)
r_partial = pg.partial_corr(
    data=df_partial,
    x="social_media_hours", y="gpa_4",
    covar=["study_hours"]
)
print(f"\nCorrelação parcial: social_media_hours vs GPA (controlando study_hours):")
print(r_partial.to_string())

# Correlação parcial: gaming_hours vs GPA controlando study_hours
r_partial_gaming = pg.partial_corr(
    data=df_partial,
    x="gaming_hours", y="gpa_4",
    covar=["study_hours"]
)
print(f"\nCorrelação parcial: gaming_hours vs GPA (controlando study_hours):")
print(r_partial_gaming.to_string())

# =============================================================================
# 6. QUI-QUADRADO: performance_level vs categorias
# =============================================================================
print("\n" + "=" * 70)
print("6. QUI-QUADRADO: performance_level vs variáveis categóricas")
print("=" * 70)

# Relação entre performance_level e internet_quality
df_c_sub = df_c.sample(n=50000, random_state=42)
tabela = pd.crosstab(df_c_sub["performance_level"], df_c_sub["internet_quality"])
chi2, chi_p, dof, expected = stats.chi2_contingency(tabela)
print(f"\nPerformance vs Internet Quality:")
print(f"  χ²({dof}) = {chi2:.4f}, p = {chi_p:.6f}")
print(f"  Tabela de contingência:\n{tabela}")

# Relação com hostel_student
tabela2 = pd.crosstab(df_c_sub["performance_level"], df_c_sub["hostel_student"])
chi2_2, chi_p_2, dof_2, _ = stats.chi2_contingency(tabela2)
print(f"\nPerformance vs Hostel Student:")
print(f"  χ²({dof_2}) = {chi2_2:.4f}, p = {chi_p_2:.6f}")
print(f"  Tabela:\n{tabela2}")

# =============================================================================
# 7. GRÁFICO: ANOVA BOXPLOT COM SIGNIFICÂNCIA
# =============================================================================
print("\n" + "=" * 70)
print("7. GRÁFICOS ADICIONAIS")
print("=" * 70)

# Boxplot com stripplot e linhas de média
plt.figure(figsize=(10, 6))
sns.boxplot(data=df_s, x="distracao", y="gpa", palette="Reds", width=0.5)
sns.stripplot(data=df_s, x="distracao", y="gpa", color="black", alpha=0.3, size=4)
means = df_s.groupby("distracao")["gpa"].mean()
for i, m in means.items():
    plt.plot(i-1, m, marker="D", color="darkblue", markersize=8, zorder=5)
if anova_p < 0.05:
    plt.text(0.5, df_s["gpa"].max() + 0.1,
             f"ANOVA p = {anova_p:.4f}*  |  η² = {eta_sq:.3f}",
             fontsize=11, bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.8))
plt.title("GPA por Nível de Distração com Médias e Significância")
plt.xlabel("Nível de Distração (1 = baixo, 5 = alto)")
plt.ylabel("GPA (0-4)")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/anova_distracao_vs_gpa.png")
plt.close()
print("  Gráfico salvo: anova_distracao_vs_gpa.png")

# Violin plot: plataforma vs GPA
plt.figure(figsize=(12, 6))
sns.violinplot(data=df_plat, x="Social Media Platform", y="gpa",
               palette="Set2", inner="quartile", order=plataformas_validas)
sns.stripplot(data=df_plat, x="Social Media Platform", y="gpa",
              color="black", alpha=0.2, size=3, order=plataformas_validas)
if p_plat < 0.05:
    plt.text(0.5, df_plat["gpa"].max() + 0.1,
             f"ANOVA p = {p_plat:.4f}*", fontsize=11,
             bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.8))
plt.title("Distribuição do GPA por Plataforma de Rede Social")
plt.xlabel("Plataforma")
plt.ylabel("GPA (0-4)")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/anova_plataforma_vs_gpa.png")
plt.close()
print("  Gráfico salvo: anova_plataforma_vs_gpa.png")

# Barplot: horas de redes por nível de desempenho
plt.figure(figsize=(10, 6))
order_perf = ["Baixo", "Médio", "Alto"]
sns.barplot(data=df_c.sample(n=50000, random_state=42),
            x="perf_group", y="social_media_hours",
            palette="RdYlGn_r", order=order_perf, errorbar="ci")
if kw_p < 0.05:
    plt.text(0.5, df_c["social_media_hours"].max() * 0.95,
             f"Kruskal-Wallis p < 0.001*", fontsize=11,
             bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.8))
plt.title("Média de Horas em Redes Sociais por Nível de Desempenho")
plt.xlabel("Nível de Desempenho")
plt.ylabel("Horas em Redes Sociais (por dia)")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/kruskal_redes_vs_desempenho.png")
plt.close()
print("  Gráfico salvo: kruskal_redes_vs_desempenho.png")

# VIF heatmap
plt.figure(figsize=(10, 8))
corr_vif = df_vif.corr(method="spearman")
sns.heatmap(corr_vif, annot=True, cmap="coolwarm", fmt=".2f", linewidths=0.5)
plt.title("Correlação entre Features (para avaliação de multicolinearidade)")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/vif_correlation_heatmap.png")
plt.close()
print("  Gráfico salvo: vif_correlation_heatmap.png")

# =============================================================================
# RESUMO
# =============================================================================
print("\n" + "=" * 70)
print("RESUMO DAS ANÁLISES ESTATÍSTICAS ADICIONAIS")
print("=" * 70)

print(f"""
1. ANOVA Distração vs GPA:
   - F({len(df_s['distracao'].unique())-1}, {len(df_s)-len(df_s['distracao'].unique())}) = {f_stat:.4f}, p = {anova_p:.6f}
   - Eta² = {eta_sq:.4f} {'(significativo)' if anova_p < 0.05 else '(não significativo)'}

2. ANOVA Plataforma vs GPA:
   - F({len(groups_plat)-1}, {sum(len(g) for g in groups_plat)-len(groups_plat)}) = {f_plat:.4f}, p = {p_plat:.6f}

3. Kruskal-Wallis (redes por desempenho):
   - H = {h_stat:.4f}, p = {kw_p:.6f}
   - Gaming: H = {h_gaming:.4f}, p = {p_gaming:.6f}

4. VIF: verificar features com VIF > 5 para possível remoção

5. Correlação parcial (social_media vs GPA | study_hours):
   - r = {r_partial['r'].values[0]:.4f}, p-val = {r_partial['p_val'].values[0]:.6f}

Arquivos gerados:
   - anova_distracao_vs_gpa.png
   - anova_plataforma_vs_gpa.png
   - kruskal_redes_vs_desempenho.png
   - vif_correlation_heatmap.png
""")
