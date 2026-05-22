import re, warnings
warnings.filterwarnings("ignore")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

sns.set_theme(style="whitegrid")
plt.rcParams["figure.dpi"] = 120
plt.rcParams["font.size"] = 11

OUTPUT_DIR = "/media/nnmoc/Data/DSC/artigo/op_analise"
DATA_DIR = "/media/nnmoc/Data/DSC/artigo/datasets"

# === LIMPEZA ===
def extrair_primeiro_numero(val):
    if pd.isna(val): return np.nan
    val = str(val).lower().strip()
    n = re.findall(r"[0-9.]+", val)
    for v in n:
        if v in [".",".."]: continue
        try: return float(v)
        except: pass
    return np.nan

def padronizar_gpa(val):
    if pd.isna(val): return np.nan
    val = str(val).lower().strip()
    m = re.search(r"([0-9.]+)\s*/\s*([0-9.]+)", val)
    if m:
        try:
            n,d = float(m.group(1)), float(m.group(2))
            if d>0: return (n/d)*4.0
        except: pass
    if "a-" in val: return 3.7
    if "a+" in val or "golden"in val: return 4.0
    if "b+" in val: return 3.3
    if "b" in val: return 3.0
    num = extrair_primeiro_numero(val)
    if num and not np.isnan(num):
        if num>5.0: return np.nan
        if num>4.0: return (num/5.0)*4.0
        return num
    return np.nan

df_s = pd.read_csv(f"{OUTPUT_DIR}/survey.csv")
df_s.columns = [c.strip() for c in df_s.columns]
df_s.drop(columns=["Column 19"], inplace=True, errors="ignore")
df_s["gpa"] = df_s["Last Academic Result (GPA/CGPA)"].apply(padronizar_gpa)
df_s = df_s.dropna(subset=["gpa"]).copy()

df_d = pd.read_csv(f"{OUTPUT_DIR}/student_digital_life.csv")
df_d["gpa"] = df_d["final_exam_score"] / 100.0 * 4.0
df_d["mot_cat"] = pd.qcut(df_d["motivation_level"], q=3, labels=["Baixa", "Media", "Alta"])

df_c = pd.read_csv(f"{DATA_DIR}/college_students_habits_1M.csv", nrows=100000)
df_c["gpa_4"] = df_c["gpa"] * 4.0
df_c["rel_str"] = df_c["relationship_status"].map({0: "Solteiro(a)", 1: "Relacionamento"})
df_c["hostel_str"] = df_c["hostel_student"].map({0: "Nao mora", 1: "Mora"})
df_c["peer_str"] = df_c["peer_study_group"].map({0: "Sem grupo", 1: "Com grupo"})
df_c["parent_ed_str"] = df_c["parental_education_level"].map({
    0: "Sem escolaridade", 1: "Fundamental", 2: "Medio",
    3: "Superior", 4: "Pos-grad", 5: "Doutorado"
})

def anotar_significancia(ax, df, cat_col, val_col, x, y_max):
    groups = [g[val_col].values for _, g in df.groupby(cat_col)]
    f, p = stats.f_oneway(*groups)
    sig = "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else "ns"
    cor = "green" if p < 0.05 else "red"
    ax.text(x, y_max, f"p={p:.4f} {sig}", fontsize=10,
            bbox=dict(boxstyle="round", facecolor="white", alpha=0.8, edgecolor=cor))
    return p

def save_plot(fig, name):
    fig.tight_layout()
    fig.savefig(f"{OUTPUT_DIR}/{name}", bbox_inches="tight")
    plt.close(fig)
    print(f"  Salvo: {name}")

# =============================================================================
# SURVEY — Residence Area vs GPA
# =============================================================================
fig, ax = plt.subplots(figsize=(8, 5))
order = sorted(df_s["Residence Area"].dropna().unique())
sns.boxplot(data=df_s, x="Residence Area", y="gpa", order=order, palette="Set2", ax=ax)
sns.stripplot(data=df_s, x="Residence Area", y="gpa", order=order, color="black", alpha=0.2, size=4, ax=ax)
means = df_s.groupby("Residence Area")["gpa"].mean()
for i, m in means.items():
    ax.plot(order.index(i), m, "D", color="darkred", markersize=8, zorder=5)
anotar_significancia(ax, df_s, "Residence Area", "gpa", 0.5, df_s["gpa"].max()+0.15)
ax.set_title("GPA por Area de Residencia")
ax.set_ylabel("GPA (0-4)")
save_plot(fig, "anova_residencia_vs_gpa.png")

# =============================================================================
# SURVEY — Most time spent vs GPA
# =============================================================================
fig, ax = plt.subplots(figsize=(9, 5))
order = ["Morning", "Afternoon", "Evening", "Night"]
order_clean = ["Manha", "Tarde", "Noite", "Madrugada"]
df_s["periodo"] = pd.Categorical(df_s["Most time spent in a day"], categories=order, ordered=True)
df_s["periodo_clean"] = df_s["periodo"].cat.rename_categories(order_clean)
sns.boxplot(data=df_s, x="periodo_clean", y="gpa", palette="Blues", ax=ax,
            order=order_clean)
sns.stripplot(data=df_s, x="periodo_clean", y="gpa", color="black", alpha=0.2, size=4, ax=ax,
              order=order_clean)
means = df_s.groupby("periodo_clean")["gpa"].mean()
for i, m in means.items():
    ax.plot(order_clean.index(i), m, "D", color="darkblue", markersize=8, zorder=5)
anotar_significancia(ax, df_s, "periodo_clean", "gpa", 0.5, df_s["gpa"].max()+0.15)
ax.set_title("GPA por Periodo de Maior Uso de Redes Sociais")
ax.set_xlabel("Periodo do dia")
ax.set_ylabel("GPA (0-4)")
save_plot(fig, "anova_periodo_vs_gpa.png")

# =============================================================================
# DIGITAL — Mental Health vs GPA
# =============================================================================
fig, ax = plt.subplots(figsize=(9, 5))
order_mh = ["Poor", "Average", "Good"]
order_mh_br = ["Ruim", "Media", "Boa"]
df_d["mh_br"] = pd.Categorical(df_d["mental_health_status"], categories=order_mh, ordered=True)
df_d["mh_br"] = df_d["mh_br"].cat.rename_categories(order_mh_br)
sns.boxplot(data=df_d, x="mh_br", y="gpa", palette="RdYlGn_r", ax=ax, order=order_mh_br)
sns.stripplot(data=df_d.sample(n=2000, random_state=42), x="mh_br", y="gpa",
              color="black", alpha=0.15, size=2, ax=ax, order=order_mh_br)
means = df_d.groupby("mh_br")["gpa"].mean()
for i, m in means.items():
    ax.plot(order_mh_br.index(i), m, "D", color="black", markersize=8, zorder=5)
anotar_significancia(ax, df_d, "mh_br", "gpa", 0.5, df_d["gpa"].max()+0.2)
ax.set_title("GPA por Status de Saude Mental")
ax.set_xlabel("Saude Mental")
ax.set_ylabel("GPA (0-4)")
save_plot(fig, "anova_saude_mental_vs_gpa.png")

# =============================================================================
# DIGITAL — Parent Education vs GPA
# =============================================================================
fig, ax = plt.subplots(figsize=(10, 5))
order_pe = ["HighSchool", "Bachelors", "Masters", "PhD"]
order_pe_br = ["Ensino Medio", "Graduacao", "Mestrado", "Doutorado"]
df_d["pe_br"] = pd.Categorical(df_d["parent_education_level"], categories=order_pe, ordered=True)
df_d["pe_br"] = df_d["pe_br"].cat.rename_categories(order_pe_br)
sns.boxplot(data=df_d, x="pe_br", y="gpa", palette="Purples", ax=ax, order=order_pe_br)
sns.stripplot(data=df_d.sample(n=2000, random_state=42), x="pe_br", y="gpa",
              color="black", alpha=0.1, size=2, ax=ax, order=order_pe_br)
means = df_d.groupby("pe_br")["gpa"].mean()
for i, m in means.items():
    ax.plot(order_pe_br.index(i), m, "D", color="darkred", markersize=8, zorder=5)
anotar_significancia(ax, df_d, "pe_br", "gpa", 0.5, df_d["gpa"].max()+0.2)
ax.set_title("GPA por Nivel de Escolaridade dos Pais")
ax.set_xlabel("Escolaridade dos Pais")
ax.set_ylabel("GPA (0-4)")
ax.set_xticklabels(order_pe_br, rotation=20)
save_plot(fig, "anova_educacao_parental_vs_gpa.png")

# =============================================================================
# DIGITAL — Motivation vs GPA
# =============================================================================
fig, ax = plt.subplots(figsize=(8, 5))
order_mot = ["Baixa", "Media", "Alta"]
sns.boxplot(data=df_d, x="mot_cat", y="gpa", palette="viridis", ax=ax, order=order_mot)
sns.stripplot(data=df_d.sample(n=2000, random_state=42), x="mot_cat", y="gpa",
              color="black", alpha=0.1, size=2, ax=ax, order=order_mot)
means = df_d.groupby("mot_cat")["gpa"].mean()
for i, m in means.items():
    ax.plot(order_mot.index(i), m, "D", color="black", markersize=8, zorder=5)
anotar_significancia(ax, df_d, "mot_cat", "gpa", 0.5, df_d["gpa"].max()+0.2)
ax.set_title("GPA por Nivel de Motivacao")
ax.set_xlabel("Motivacao")
ax.set_ylabel("GPA (0-4)")
save_plot(fig, "anova_motivacao_vs_gpa.png")

# =============================================================================
# COLLEGE — Relationship Status vs GPA
# =============================================================================
fig, ax = plt.subplots(figsize=(8, 5))
order_rel = ["Solteiro(a)", "Relacionamento"]
sns.boxplot(data=df_c, x="rel_str", y="gpa_4", palette="Set2", ax=ax, order=order_rel)
sns.stripplot(data=df_c.sample(n=3000, random_state=42), x="rel_str", y="gpa_4",
              color="black", alpha=0.1, size=2, ax=ax, order=order_rel)
means = df_c.groupby("rel_str")["gpa_4"].mean()
for i, m in means.items():
    ax.plot(order_rel.index(i), m, "D", color="darkred", markersize=8, zorder=5)
anotar_significancia(ax, df_c, "rel_str", "gpa_4", 0.5, df_c["gpa_4"].max()+0.2)
ax.set_title("GPA por Status de Relacionamento")
ax.set_xlabel("Status")
ax.set_ylabel("GPA (0-4)")
save_plot(fig, "anova_relacionamento_vs_gpa.png")

# =============================================================================
# COLLEGE — Hostel vs GPA
# =============================================================================
fig, ax = plt.subplots(figsize=(8, 5))
order_host = ["Nao mora", "Mora"]
sns.boxplot(data=df_c, x="hostel_str", y="gpa_4", palette="Set2", ax=ax, order=order_host)
sns.stripplot(data=df_c.sample(n=3000, random_state=42), x="hostel_str", y="gpa_4",
              color="black", alpha=0.1, size=2, ax=ax, order=order_host)
means = df_c.groupby("hostel_str")["gpa_4"].mean()
for i, m in means.items():
    ax.plot(order_host.index(i), m, "D", color="darkred", markersize=8, zorder=5)
anotar_significancia(ax, df_c, "hostel_str", "gpa_4", 0.5, df_c["gpa_4"].max()+0.2)
ax.set_title("GPA por Moradia (Alojamento Estudantil)")
ax.set_xlabel("Mora em alojamento?")
ax.set_ylabel("GPA (0-4)")
save_plot(fig, "anova_alojamento_vs_gpa.png")

# =============================================================================
# COLLEGE — Peer Study Group vs GPA
# =============================================================================
fig, ax = plt.subplots(figsize=(8, 5))
order_peer = ["Sem grupo", "Com grupo"]
sns.boxplot(data=df_c, x="peer_str", y="gpa_4", palette="Set2", ax=ax, order=order_peer)
sns.stripplot(data=df_c.sample(n=3000, random_state=42), x="peer_str", y="gpa_4",
              color="black", alpha=0.1, size=2, ax=ax, order=order_peer)
means = df_c.groupby("peer_str")["gpa_4"].mean()
for i, m in means.items():
    ax.plot(order_peer.index(i), m, "D", color="darkred", markersize=8, zorder=5)
anotar_significancia(ax, df_c, "peer_str", "gpa_4", 0.5, df_c["gpa_4"].max()+0.2)
ax.set_title("GPA por Participacao em Grupo de Estudo")
ax.set_xlabel("Grupo de Estudo")
ax.set_ylabel("GPA (0-4)")
save_plot(fig, "anova_grupo_estudo_vs_gpa.png")

# =============================================================================
# COLLEGE — Parental Education vs GPA
# =============================================================================
fig, ax = plt.subplots(figsize=(10, 5))
order_pe_college = ["Sem escolaridade", "Fundamental", "Medio", "Superior", "Pos-grad", "Doutorado"]
df_c_pe = df_c.dropna(subset=["parent_ed_str"])
sns.boxplot(data=df_c_pe, x="parent_ed_str", y="gpa_4", palette="PuBuGn", ax=ax,
            order=order_pe_college)
sns.stripplot(data=df_c_pe.sample(n=3000, random_state=42), x="parent_ed_str", y="gpa_4",
              color="black", alpha=0.1, size=2, ax=ax, order=order_pe_college)
means = df_c_pe.groupby("parent_ed_str")["gpa_4"].mean()
for i, m in means.items():
    ax.plot(order_pe_college.index(i), m, "D", color="darkred", markersize=8, zorder=5)
anotar_significancia(ax, df_c_pe, "parent_ed_str", "gpa_4", 0.5, df_c["gpa_4"].max()+0.2)
ax.set_title("GPA por Escolaridade dos Pais")
ax.set_xlabel("Escolaridade dos Pais")
ax.set_ylabel("GPA (0-4)")
ax.set_xticklabels(order_pe_college, rotation=20)
save_plot(fig, "anova_parental_educacao_vs_gpa.png")

# =============================================================================
# GRÁFICO CONSOLIDADO: Todas as ANOVAs em um painel
# =============================================================================
fig, axes = plt.subplots(2, 4, figsize=(20, 12))

def mini_box(df, cat, val, ax, title, pal, order):
    sns.boxplot(data=df, x=cat, y=val, palette=pal, ax=ax, order=order, width=0.6)
    groups = [g[val].values for _, g in df.groupby(cat)]
    _, p = stats.f_oneway(*groups)
    sig = "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else "ns"
    ax.set_title(f"{title} (p={p:.4f} {sig})", fontsize=11)
    ax.set_xlabel("")
    ax.set_ylabel("GPA")
    ax.tick_params(axis="x", rotation=25)

mini_box(df_s, "Residence Area", "gpa", axes[0,0], "Residencia", "Set2",
         sorted(df_s["Residence Area"].dropna().unique()))
mini_box(df_s, "periodo_clean", "gpa", axes[0,1], "Periodo Uso", "Blues", order_clean)
mini_box(df_d, "mh_br", "gpa", axes[0,2], "Saude Mental", "RdYlGn_r", order_mh_br)
mini_box(df_d, "pe_br", "gpa", axes[0,3], "Educ. Parental", "Purples", order_pe_br)
mini_box(df_d, "mot_cat", "gpa", axes[1,0], "Motivacao", "viridis", order_mot)
mini_box(df_c, "rel_str", "gpa_4", axes[1,1], "Relacionamento", "Set2", order_rel)
mini_box(df_c, "hostel_str", "gpa_4", axes[1,2], "Alojamento", "Set2", order_host)
mini_box(df_c, "peer_str", "gpa_4", axes[1,3], "Grupo Estudo", "Set2", order_peer)

fig.suptitle("ANOVAs: Diferencas de GPA entre Grupos", fontsize=14, fontweight="bold", y=1.01)
save_plot(fig, "anova_painel_consolidado.png")

print("\nTodos os graficos ANOVA gerados com sucesso!")
