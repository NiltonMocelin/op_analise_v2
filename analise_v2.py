import re, warnings
warnings.filterwarnings("ignore")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import r2_score, mean_absolute_error, accuracy_score
from scipy import stats
import pingouin as pg
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
import statsmodels.api as sm

sns.set_theme(style="whitegrid")
plt.rcParams["figure.dpi"] = 120
plt.rcParams["font.size"] = 11

BASE = "/media/nnmoc/Data/DSC/artigo/op_analise_v2"
DATA = f"{BASE}/datasets"

# =============================================================================
# 1. CARGA E LIMPEZA
# =============================================================================
print("=" * 65)
print("FASE 1: CARGA E LIMPEZA")
print("=" * 65)

def extrair_numero(val):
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
        try: n,d = float(m.group(1)), float(m.group(2))
        except: pass
        else:
            if d>0: return (n/d)*4.0
    if "a-" in val: return 3.7
    if "a+" in val or "golden" in val: return 4.0
    if "b+" in val: return 3.3
    if "b" in val: return 3.0
    num = extrair_numero(val)
    if num and not np.isnan(num):
        if num>5.0: return np.nan
        if num>4.0: return (num/5.0)*4.0
        return num
    return np.nan

def extrair_atendimento(val):
    if pd.isna(val): return np.nan
    val = str(val).strip().lower().replace("%","").replace(" ","")
    m = re.search(r"(\d+)-(\d+)", val)
    if m: return (float(m.group(1))+float(m.group(2)))/2
    return extrair_numero(val)

def extrair_horas(val):
    if pd.isna(val): return np.nan
    val = str(val).lower().strip()
    m = re.search(r"(\d+)[\s-]*(\d*)", val)
    if m and m.group(2): return (float(m.group(1))+float(m.group(2)))/2
    if m: return float(m.group(1))
    return extrair_numero(val)

datasets = {}

# ==== ADDICTION ====
print("\n>>> addiction.csv")
df = pd.read_csv(f"{DATA}/addiction.csv")
d = pd.DataFrame(index=range(len(df)))
d["dataset"] = "addiction"
d["affects_academic"] = df["Affects_Academic_Performance"].map({"Yes": 1, "No": 0})
d["social_media_hours"] = df["Avg_Daily_Usage_Hours"]
d["sleep_hours"] = df["Sleep_Hours_Per_Night"]
d["mental_health_score"] = df["Mental_Health_Score"]
d["addicted_score"] = df["Addicted_Score"]
d["conflicts"] = df["Conflicts_Over_Social_Media"]
d["gender"] = df["Gender"]
d["age"] = df["Age"]
d["academic_level"] = df["Academic_Level"]
d["country"] = df["Country"]
d["platform"] = df["Most_Used_Platform"]
d["relationship"] = df["Relationship_Status"]
d["gpa"] = np.nan
d["study_hours"] = np.nan
d["attendance"] = np.nan
d["gaming_hours"] = np.nan
d["screen_time"] = np.nan
print(f"  {len(d)} registros")
datasets["addiction"] = d

# ==== HABITS ====
print("\n>>> habits.csv")
df = pd.read_csv(f"{DATA}/habits.csv")
h = pd.DataFrame(index=range(len(df)))
h["dataset"] = "habits"
h["gpa"] = df["GPA"]
h["final_exam_score"] = df["final_exam_score"]
h["assignment_score"] = df["assignment_score"]
h["social_media_hours"] = df["social_media_hours"]
h["gaming_hours"] = df["gaming_hours"]
h["screen_time"] = df["screen_time_hours"]
h["study_hours"] = df["study_hours_per_day"]
h["attendance"] = df["class_attendance_percent"]
h["sleep_hours"] = df["sleep_hours"]
h["mental_stress"] = df["mental_stress_level"]
h["exercise_hours"] = df["exercise_hours_per_week"]
h["extracurricular"] = df["extracurricular_hours_per_week"]
h["coffee"] = df["coffee_consumption_per_day"]
h["ai_usage"] = df["AI_tool_usage_hours"]
h["exam_prep"] = df["exam_preparation_days"]
h["gender"] = df["gender"]
h["age"] = df["age"]
h["country"] = df["country"]
h["major"] = df["major"]
h["university_year"] = df["university_year"]
h["part_time"] = df["part_time_job"]
h["relationship"] = df["relationship_status"]
h["income_level"] = df["family_income_level"]
h["internet_quality"] = df["internet_quality"]
h["ai_tool"] = df["favorite_AI_tool"]
h["note_method"] = df["note_taking_method"]
print(f"  {len(h)} registros")
datasets["habits"] = h

# ==== STUDENTS (schema Bangladesh) ====
print("\n>>> students.csv")
df = pd.read_csv(f"{DATA}/students.csv")
st = pd.DataFrame(index=range(len(df)))
st["dataset"] = "students"
st["gpa"] = df["What is your current CGPA?"]
st["previous_gpa"] = df["What was your previous SGPA?"]
st["social_media_hours"] = df["How many hour do you spent daily in social media?"].astype(float)
st["study_hours"] = df["How many hour do you study daily?"].astype(float)
st["attendance"] = pd.to_numeric(df["Average attendance on class"], errors="coerce")
st["gender"] = df["Gender"]
st["age"] = df["Age"]
st["program"] = df["Program"]
st["semester"] = df["Current Semester"]
st["scholarship"] = df["Do you have meritorious scholarship ?"]
st["transportation"] = df["Do you use University transportation?"]
st["relationship"] = df["What is your relationship status?"]
st["health_issues"] = df["Do you have any health issues?"]
st["family_income"] = df["What is your monthly family income?"]
st["learning_mode"] = df["What is your preferable learning mode?"]
st["co_curricular"] = df["Are you engaged with any co-curriculum activities?"]
st["study_sessions"] = df["How many times do you seat for study in a day?"]
st["skill_dev_hours"] = df["How many hour do you spent daily on your skill development?"]
st["credits"] = df["How many Credit did you have completed?"]
st["english"] = df["Status of your English language proficiency"]
st["sleep_hours"] = np.nan
st["gaming_hours"] = np.nan
st["screen_time"] = np.nan
st["mental_health_score"] = np.nan
print(f"  {len(st)} registros")
datasets["students"] = st

# ==== SURVEY ====
print("\n>>> survey.csv")
df = pd.read_csv(f"{DATA}/survey.csv")
df.columns = [c.strip() for c in df.columns]
df.drop(columns=["Column 19"], inplace=True, errors="ignore")
sv = pd.DataFrame(index=range(len(df)))
sv["dataset"] = "survey"
sv["gpa"] = df["Last Academic Result (GPA/CGPA)"].apply(padronizar_gpa)
sv["social_media_hours"] = df["Time spent in social media (hours)"].apply(extrair_horas)
sv["study_hours"] = df["Study time (In Hours)"].apply(extrair_horas)
sv["attendance"] = df["Attendance rate (In Percentile)"].apply(extrair_atendimento)
sv["distraction"] = df["Social Media Distraction During Academic Activities"]
sv["anxiety"] = df["Anxiety Scale"]
sv["depression"] = df["Depression Scale"]
sv["self_esteem"] = df["Self-esteem Scale"]
sv["sleep_disturbance"] = df["Sleep Disturbance on Sleep Quality"]
sv["mood_mod"] = df["Mood Modification Scale"]
sv["gender"] = df["Gender"]
sv["residence"] = df["Residence Area"]
sv["education"] = df["Education Level"]
sv["parent_edu"] = df["Socioeconomic status (Parent's education level)"]
sv["platform"] = df["Social Media Platform"]
sv["period_day"] = df["Most time spent in a day"]
sv["physical_activity"] = df["Physical activity (30 min+)"]
sv["withdrawal"] = df["Withdrawal symptoms (Side effects of not using social media)"]
sv["sleep_hours"] = np.nan
sv["gaming_hours"] = np.nan
sv["screen_time"] = np.nan
sv["mental_health_score"] = np.nan
for c in ["social_media_hours", "study_hours", "attendance"]:
    sv[c] = sv[c].fillna(sv[c].median())
sv = sv.dropna(subset=["gpa"]).copy()
print(f"  {len(sv)} registros")
datasets["survey"] = sv

# ==== UNIVERSITY ====
print("\n>>> university.csv")
df = pd.read_csv(f"{DATA}/university.csv")
u = pd.DataFrame(index=range(len(df)))
u["dataset"] = "university"
u["gpa"] = df["Final_CGPA"]
u["previous_gpa"] = df["Previous_CGPA"]
u["study_hours"] = df["Study_Hours_Per_Day"]
u["attendance"] = df["Attendance_Pct"]
u["sleep_hours"] = df["Sleep_Hours"]
u["social_media_hours"] = df["Social_Hours_Week"] / 7.0
u["gender"] = df["Gender"]
u["age"] = df["Age"]
u["major"] = df["Major"]
u["gaming_hours"] = np.nan
u["screen_time"] = np.nan
u["mental_health_score"] = np.nan
print(f"  {len(u)} registros")
datasets["university"] = u

print(f"\nTotal: {sum(len(v) for v in datasets.values())} registros em {len(datasets)} datasets")

# =============================================================================
# 2. EDA
# =============================================================================
print("\n" + "=" * 65)
print("FASE 2: EDA")
print("=" * 65)

fig, axes = plt.subplots(2, 3, figsize=(16, 8))
for ax, (nome, df_ds) in zip(axes.flat, datasets.items()):
    g = df_ds["gpa"].dropna()
    ax.hist(g, bins=25, alpha=0.7, edgecolor="white")
    ax.axvline(g.mean(), color="red", ls="--", label=f"Média: {g.mean():.2f}")
    ax.set_title(f"{nome} (N={len(g)})")
    ax.set_xlabel("GPA (0-4)")
    ax.legend()
plt.suptitle("Distribuição de GPA por Dataset", fontweight="bold")
plt.tight_layout()
plt.savefig(f"{BASE}/eda_gpa_distrib.png")
plt.close()
print("  eda_gpa_distrib.png")

for nome in ["habits", "students", "survey"]:
    df_ds = datasets[nome]
    corr_cols = [c for c in ["gpa", "social_media_hours", "study_hours",
                              "attendance", "sleep_hours", "gaming_hours",
                              "screen_time", "mental_health_score"]
                 if c in df_ds.columns and df_ds[c].nunique() > 1]
    if len(corr_cols) >= 3:
        corr = df_ds[corr_cols].corr(method="spearman")
        plt.figure(figsize=(9, 7))
        sns.heatmap(corr, annot=True, cmap="coolwarm", fmt=".2f", linewidths=0.5)
        plt.title(f"Correlação — {nome}")
        plt.tight_layout()
        plt.savefig(f"{BASE}/eda_corr_{nome}.png")
        plt.close()
        print(f"  eda_corr_{nome}.png")

print("\nEstatísticas descritivas de GPA:")
for nome in datasets:
    g = datasets[nome]["gpa"].dropna()
    if len(g) > 0:
        print(f"  {nome:15s} N={len(g):>6d}  média={g.mean():.3f}  dp={g.std():.3f}")

# =============================================================================
# 3. RANDOM FOREST
# =============================================================================
print("\n" + "=" * 65)
print("FASE 3: RANDOM FOREST")
print("=" * 65)

def treinar_rf(df, features, target, nome):
    df_u = df[features + [target]].dropna()
    if len(df_u) < 100:
        print(f"  [PULAR] {nome}: apenas {len(df_u)} amostras")
        return None, None
    X, y = df_u[features], df_u[target]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42)
    rf = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
    rf.fit(X_tr, y_tr)
    r2 = r2_score(y_te, rf.predict(X_te))
    mae = mean_absolute_error(y_te, rf.predict(X_te))
    cv = cross_val_score(rf, X, y, cv=5, scoring="r2")
    imp = pd.DataFrame({"Feature": features, "Importance": rf.feature_importances_})
    imp = imp.sort_values("Importance", ascending=False)
    top3 = " | ".join([f"{r['Feature']} ({r['Importance']:.3f})" for _, r in imp.head(3).iterrows()])
    print(f"  [{nome}] R²={r2:.4f}  CV={cv.mean():.4f}±{cv.std():.4f}  MAE={mae:.4f}  N={len(df_u):,}")
    print(f"    Top3: {top3}")
    return imp, rf

print("\n--- habits.csv ---")
treinar_rf(datasets["habits"], [
    "social_media_hours", "gaming_hours", "screen_time", "study_hours",
    "attendance", "sleep_hours", "mental_stress", "exercise_hours",
    "coffee", "ai_usage", "extracurricular", "exam_prep"
], "gpa", "habits (GPA)")

treinar_rf(datasets["habits"], [
    "social_media_hours", "gaming_hours", "screen_time", "study_hours",
    "attendance", "sleep_hours", "mental_stress"
], "final_exam_score", "habits (final_exam)")

print("\n--- students.csv ---")
treinar_rf(datasets["students"], [
    "social_media_hours", "study_hours", "attendance",
    "study_sessions", "skill_dev_hours"
], "gpa", "students (CGPA)")

print("\n--- university.csv ---")
treinar_rf(datasets["university"], [
    "social_media_hours", "study_hours", "attendance",
    "sleep_hours", "previous_gpa"
], "gpa", "university (CGPA)")

print("\n--- survey.csv ---")
treinar_rf(datasets["survey"], [
    "social_media_hours", "study_hours", "attendance",
    "distraction", "anxiety", "depression", "self_esteem",
    "sleep_disturbance"
], "gpa", "survey")

print("\n--- addiction.csv (classificação) ---")
df_a = datasets["addiction"].dropna(subset=["affects_academic", "social_media_hours",
                                              "sleep_hours", "mental_health_score",
                                              "addicted_score", "conflicts"])
if len(df_a) > 50:
    feats = ["social_media_hours", "sleep_hours", "mental_health_score",
             "addicted_score", "conflicts"]
    X, y = df_a[feats], df_a["affects_academic"]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42)
    clf = RandomForestClassifier(n_estimators=100, random_state=42)
    clf.fit(X_tr, y_tr)
    acc = accuracy_score(y_te, clf.predict(X_te))
    cv = cross_val_score(clf, X, y, cv=5).mean()
    imp = pd.DataFrame({"Feature": feats, "Importance": clf.feature_importances_})
    imp = imp.sort_values("Importance", ascending=False)
    print(f"  Acurácia={acc:.4f}  CV={cv:.4f}  N={len(df_a):,}")
    print(f"    Top: {imp.iloc[0]['Feature']} ({imp.iloc[0]['Importance']:.3f})")

# Gráfico comparativo
print("\n--- Gráfico comparativo ---")
fig, axes = plt.subplots(1, 3, figsize=(16, 5))
plot_ds = [
    ("habits", ["social_media_hours","gaming_hours","screen_time","study_hours",
                "attendance","sleep_hours","mental_stress","exercise_hours"]),
    ("students", ["social_media_hours","study_hours","attendance",
                  "study_sessions","skill_dev_hours"]),
    ("survey", ["social_media_hours","study_hours","attendance",
                "distraction","anxiety","depression","self_esteem"])
]
for ax, (nome, feats) in zip(axes, plot_ds):
    df_ds = datasets[nome]
    avail = [f for f in feats if f in df_ds.columns]
    imp_rf = treinar_rf(df_ds, avail, "gpa", nome)
    if imp_rf is not None and imp_rf[0] is not None:
        sns.barplot(data=imp_rf[0].head(8), x="Importance", y="Feature", palette="viridis", ax=ax)
        ax.set_title(f"{nome}")
plt.tight_layout()
plt.savefig(f"{BASE}/rf_importancia_comparativo.png")
plt.close()
print("  rf_importancia_comparativo.png")

# =============================================================================
# 4. MEDIAÇÃO
# =============================================================================
print("\n" + "=" * 65)
print("FASE 4: MEDIAÇÃO")
print("=" * 65)

print("\n--- addiction: Avg_Daily_Usage → Mental_Health → Affects_Academic ---")
df_a = datasets["addiction"].dropna(subset=["social_media_hours", "mental_health_score", "affects_academic"])
if len(df_a) > 100:
    try:
        med = pg.mediation_analysis(data=df_a, x="social_media_hours", m="mental_health_score",
                                     y="affects_academic", n_boot=500)
        print(med.to_string())
        med.to_csv(f"{BASE}/medicao_addiction.csv", index=False)
    except Exception as e:
        print(f"  Erro: {e}")

print("\n--- habits: social_media → mental_stress → GPA ---")
df_h = datasets["habits"].dropna(subset=["social_media_hours", "mental_stress", "gpa"])
if len(df_h) > 100:
    try:
        med = pg.mediation_analysis(data=df_h, x="social_media_hours", m="mental_stress",
                                     y="gpa", n_boot=500)
        print(med.to_string())
        med.to_csv(f"{BASE}/medicao_habits_stress.csv", index=False)
    except Exception as e:
        print(f"  Erro: {e}")

print("\n--- habits: social_media → sleep → GPA ---")
df_hs = datasets["habits"].dropna(subset=["social_media_hours", "sleep_hours", "gpa"])
if len(df_hs) > 100:
    try:
        med = pg.mediation_analysis(data=df_hs, x="social_media_hours", m="sleep_hours",
                                     y="gpa", n_boot=500)
        print(med.to_string())
        med.to_csv(f"{BASE}/medicao_habits_sono.csv", index=False)
    except Exception as e:
        print(f"  Erro: {e}")

print("\n--- habits: screen_time → mental_stress → GPA ---")
if len(df_h) > 100:
    try:
        med = pg.mediation_analysis(data=df_h, x="screen_time", m="mental_stress",
                                     y="gpa", n_boot=500)
        print(med.to_string())
        med.to_csv(f"{BASE}/medicao_habits_tela_stress.csv", index=False)
    except Exception as e:
        print(f"  Erro: {e}")

# =============================================================================
# 5. ANOVAS
# =============================================================================
print("\n" + "=" * 65)
print("FASE 5: ANOVAS")
print("=" * 65)

def roda_anova(df, cat, val, nome):
    g = df.dropna(subset=[cat, val])
    if len(g) < 20: return
    cats_v = [g[g[cat] == c][val].values for c in g[cat].unique() if len(g[g[cat]==c]) >= 5]
    if len(cats_v) < 2: return
    f, p = stats.f_oneway(*cats_v)
    sig = "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else "ns"
    means = {c: f"{g[g[cat]==c][val].mean():.3f}" for c in g[cat].unique() if len(g[g[cat]==c]) >= 5}
    print(f"  {nome:35s} F={f:.2f}  p={p:.5f} {sig}  |  {means}")

print("\n--- habits.csv ---")
roda_anova(datasets["habits"], "gender", "gpa", "Genero")
roda_anova(datasets["habits"], "country", "gpa", "Pais")
roda_anova(datasets["habits"], "relationship", "gpa", "Relacionamento")
roda_anova(datasets["habits"], "internet_quality", "gpa", "Qualidade Internet")
roda_anova(datasets["habits"], "part_time", "gpa", "Trabalho Meio-Periodo")
roda_anova(datasets["habits"], "income_level", "gpa", "Renda Familiar")
roda_anova(datasets["habits"], "note_method", "gpa", "Metodo Anotacao")
roda_anova(datasets["habits"], "ai_tool", "gpa", "Ferramenta IA")

print("\n--- addiction.csv ---")
roda_anova(datasets["addiction"], "gender", "addicted_score", "Genero (addiction)")
roda_anova(datasets["addiction"], "academic_level", "addicted_score", "Nivel Academico")
roda_anova(datasets["addiction"], "country", "addicted_score", "Pais (addiction)")
roda_anova(datasets["addiction"], "platform", "addicted_score", "Plataforma")
roda_anova(datasets["addiction"], "relationship", "addicted_score", "Relacionamento (add)")

print("\n--- students.csv ---")
roda_anova(datasets["students"], "gender", "gpa", "Genero (students)")
roda_anova(datasets["students"], "program", "gpa", "Programa")
roda_anova(datasets["students"], "scholarship", "gpa", "Bolsa")
roda_anova(datasets["students"], "transportation", "gpa", "Transporte")
roda_anova(datasets["students"], "relationship", "gpa", "Relacionamento (std)")
roda_anova(datasets["students"], "health_issues", "gpa", "Problemas Saude")
roda_anova(datasets["students"], "learning_mode", "gpa", "Modo Aprendizado")
roda_anova(datasets["students"], "co_curricular", "gpa", "Ativ. Co-curriculares")

print("\n--- survey.csv ---")
roda_anova(datasets["survey"], "gender", "gpa", "Genero (survey)")
roda_anova(datasets["survey"], "residence", "gpa", "Residencia")
roda_anova(datasets["survey"], "platform", "gpa", "Plataforma")
roda_anova(datasets["survey"], "period_day", "gpa", "Periodo Uso")
roda_anova(datasets["survey"], "physical_activity", "gpa", "Ativ. Fisica")

print("\n--- university.csv ---")
roda_anova(datasets["university"], "gender", "gpa", "Genero (uni)")
roda_anova(datasets["university"], "major", "gpa", "Curso")

# =============================================================================
# 6. DATASET COMBINADO
# =============================================================================
print("\n" + "=" * 65)
print("FASE 6: DATASET COMBINADO")
print("=" * 65)

cols_comuns = [
    "dataset", "gpa", "social_media_hours", "study_hours", "attendance",
    "sleep_hours", "gaming_hours", "screen_time", "mental_health_score",
    "gender", "age", "relationship"
]
for nome, df_ds in datasets.items():
    for c in cols_comuns:
        if c not in df_ds.columns:
            df_ds[c] = np.nan

df_all = pd.concat([datasets[n] for n in datasets], ignore_index=True)
for c in cols_comuns[1:]:
    df_all[c] = pd.to_numeric(df_all[c], errors="coerce")

df_all.to_csv(f"{BASE}/dataset_combined.csv", index=False)
print(f"  Dataset combinado: {len(df_all):,} linhas")
print(f"  Distribuição:\n{df_all['dataset'].value_counts().to_string()}")

df_ols = df_all[["gpa", "social_media_hours", "study_hours", "dataset"]].dropna()
df_ols = pd.get_dummies(df_ols, columns=["dataset"], drop_first=True)
X = sm.add_constant(df_ols.drop(columns=["gpa"]))
y = df_ols["gpa"]
model = sm.OLS(y, X.astype(float)).fit()
print(f"\nOLS Global — R² = {model.rsquared:.4f}")
print("  Coeficientes:")
print(model.params.to_string())

print("\nEfeito de social_media_hours no GPA por dataset:")
ds_effects = []
for nome in datasets:
    sub = datasets[nome].dropna(subset=["gpa", "social_media_hours"])
    if len(sub) > 50:
        slope, _, r_val, p_val, se = stats.linregress(sub["social_media_hours"], sub["gpa"])
        ds_effects.append({"dataset": nome, "beta": slope, "ci_low": slope-1.96*se,
                           "ci_high": slope+1.96*se, "r": r_val, "p": p_val, "N": len(sub)})
        sig = "*" if p_val < 0.05 else ""
        print(f"  {nome:15s} β={slope:.4f}{sig}  r={r_val:.4f}  p={p_val:.5f}  N={len(sub)}")

if ds_effects:
    df_eff = pd.DataFrame(ds_effects)
    plt.figure(figsize=(8, 4))
    plt.errorbar(df_eff["beta"], df_eff["dataset"],
                 xerr=[df_eff["beta"]-df_eff["ci_low"], df_eff["ci_high"]-df_eff["beta"]],
                 fmt="o", capsize=5, capthick=2, markersize=10)
    plt.axvline(0, color="red", ls="--", alpha=0.5)
    plt.xlabel("β (Horas Redes → GPA)")
    plt.title("Efeito das Redes no GPA por Dataset (IC 95%)")
    for _, r in df_eff.iterrows():
        plt.text(r["beta"], r["dataset"], f"  β={r['beta']:.3f}{'*' if r['p']<0.05 else ''}", va="center")
    plt.tight_layout()
    plt.savefig(f"{BASE}/combined_forest_plot.png")
    plt.close()
    print("  combined_forest_plot.png")

corr_cols = [c for c in ["gpa", "social_media_hours", "study_hours", "attendance",
                          "sleep_hours", "gaming_hours", "screen_time"]
             if c in df_all.columns and df_all[c].nunique() > 1]
corr_all = df_all[corr_cols].corr(method="spearman")
plt.figure(figsize=(9, 7))
sns.heatmap(corr_all, annot=True, cmap="coolwarm", fmt=".2f", linewidths=0.5)
plt.title("Correlação — Dataset Combinado (Spearman)")
plt.tight_layout()
plt.savefig(f"{BASE}/combined_corr_matrix.png")
plt.close()
print("  combined_corr_matrix.png")

# =============================================================================
# 7. CLUSTERING (habits)
# =============================================================================
print("\n" + "=" * 65)
print("FASE 7: CLUSTERING — habits.csv")
print("=" * 65)

feats_cluster = ["social_media_hours", "gaming_hours", "screen_time",
                 "study_hours", "attendance", "sleep_hours",
                 "mental_stress", "gpa"]

df_cl = datasets["habits"][feats_cluster].dropna().copy()
print(f"  Amostras: {len(df_cl):,}")

scaler = StandardScaler()
X_cl = scaler.fit_transform(df_cl)

inertias = []
for k in range(2, 11):
    km = KMeans(n_clusters=k, random_state=42, n_init=10)
    km.fit(X_cl)
    inertias.append(km.inertia_)

plt.figure(figsize=(8, 4))
plt.plot(range(2, 11), inertias, "bo-")
plt.axvline(x=4, color="red", ls="--", alpha=0.5, label="K=4")
plt.xlabel("K"); plt.ylabel("Inércia")
plt.title("Elbow — habits.csv")
plt.legend()
plt.tight_layout()
plt.savefig(f"{BASE}/cluster_elbow.png")
plt.close()
print("  cluster_elbow.png")

k = 4
km = KMeans(n_clusters=k, random_state=42, n_init=10)
df_cl["cluster"] = km.fit_predict(X_cl)

cent = pd.DataFrame(scaler.inverse_transform(km.cluster_centers_), columns=feats_cluster)
cent.index.name = "cluster"
print(f"\nPerfil dos clusters (médias):")
print(cent.round(2).to_string())

profile = df_cl.groupby("cluster")[feats_cluster].mean().round(3)
counts = df_cl["cluster"].value_counts().sort_index()
profile["N"] = counts.values
profile["%"] = (counts.values / len(df_cl) * 100).round(1)
print(f"\nPerfil completo:")
print(profile.to_string())

nomes_cl = {}
for c in range(k):
    row = cent.loc[c]
    parts = [f"Cluster {c}"]
    if row["gpa"] == cent["gpa"].max(): parts.append("🎯 Top")
    elif row["gpa"] == cent["gpa"].min(): parts.append("⚠️ Critico")
    if row["social_media_hours"] == cent["social_media_hours"].max(): parts.append("Redes")
    elif row["social_media_hours"] == cent["social_media_hours"].min(): parts.append("Focado")
    if row["study_hours"] == cent["study_hours"].max(): parts.append("Estudo")
    if row["gaming_hours"] == cent["gaming_hours"].max(): parts.append("Games")
    if row["mental_stress"] == cent["mental_stress"].max(): parts.append("Estressado")
    nomes_cl[c] = " | ".join(parts)

plt.figure(figsize=(10, 6))
cores = ["#e74c3c","#3498db","#2ecc71","#f39c12","#9b59b6"]
for c in range(k):
    sub = df_cl[df_cl["cluster"] == c].sample(n=min(2000, len(df_cl[df_cl["cluster"]==c])))
    plt.scatter(sub["social_media_hours"], sub["study_hours"],
                c=cores[c], label=nomes_cl.get(c, f"Cluster {c}"), alpha=0.4, s=12)
plt.xlabel("Horas Redes Sociais")
plt.ylabel("Horas Estudo")
plt.title("Clusters: Redes vs Estudo (habits)")
plt.legend(fontsize=8)
plt.tight_layout()
plt.savefig(f"{BASE}/cluster_scatter.png")
plt.close()
print("  cluster_scatter.png")

plt.figure(figsize=(10, 5))
sns.boxplot(data=df_cl, x="cluster", y="gpa", palette="Set2")
means_c = df_cl.groupby("cluster")["gpa"].mean()
for i, m in means_c.items():
    plt.plot(i, m, "D", color="darkred", markersize=10, zorder=5)
plt.title("GPA por Cluster")
plt.xlabel("Cluster")
plt.ylabel("GPA (0-4)")
plt.tight_layout()
plt.savefig(f"{BASE}/cluster_gpa.png")
plt.close()
print("  cluster_gpa.png")

fig, axes = plt.subplots(1, k, figsize=(16, 4), subplot_kw={"polar": True})
angles = np.linspace(0, 2*np.pi, len(feats_cluster), endpoint=False).tolist()
angles += angles[:1]
for idx in range(k):
    values = scaler.inverse_transform(km.cluster_centers_)[idx].tolist()
    values_norm = ((np.array(values) - df_cl[feats_cluster].mean()) / df_cl[feats_cluster].std()).tolist()
    values_norm += values_norm[:1]
    axes[idx].plot(angles, values_norm, "o-", linewidth=2)
    axes[idx].fill(angles, values_norm, alpha=0.25)
    axes[idx].set_xticks(angles[:-1])
    axes[idx].set_xticklabels(feats_cluster, fontsize=8, rotation=45)
    axes[idx].set_title(nomes_cl.get(idx, f"Cluster {idx}"), fontsize=10, fontweight="bold")
    axes[idx].set_ylim(-2, 2)
plt.suptitle("Perfil dos Clusters (Z-scores)", fontweight="bold", fontsize=13)
plt.tight_layout()
plt.savefig(f"{BASE}/cluster_radar.png")
plt.close()
print("  cluster_radar.png")

print("\nResumo dos clusters:")
for c in range(k):
    print(f"\n  {nomes_cl.get(c, f'Cluster {c}')}:")
    for f in feats_cluster:
        print(f"    {f}: {cent.loc[c, f]:.2f}")
    print(f"    N: {profile.loc[c, 'N']} ({profile.loc[c, '%']}%)")

print("\n" + "=" * 65)
print("ANÁLISE CONCLUÍDA")
print("=" * 65)
print(f"\nArquivos gerados em: {BASE}/")
print("  - eda_gpa_distrib.png, eda_corr_*.png")
print("  - rf_importancia_comparativo.png")
print("  - medicao_*.csv (mediação)")
print("  - combined_forest_plot.png, combined_corr_matrix.png")
print("  - dataset_combined.csv")
print("  - cluster_*.png")
