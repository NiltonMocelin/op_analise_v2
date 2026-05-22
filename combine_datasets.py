import re, warnings
warnings.filterwarnings("ignore")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_absolute_error
from scipy import stats
import pingouin as pg

sns.set_theme(style="whitegrid")
plt.rcParams["figure.dpi"] = 120
plt.rcParams["font.size"] = 11

OUTPUT_DIR = "/media/nnmoc/Data/DSC/artigo/op_analise"
DATA_DIR = "/media/nnmoc/Data/DSC/artigo/datasets"

# =============================================================================
# FUNÇÕES DE LIMPEZA
# =============================================================================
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
        try: n,d = float(m.group(1)), float(m.group(2))
        except: pass
        else:
            if d>0: return (n/d)*4.0
    if "a-" in val: return 3.7
    if "a+" in val or "golden" in val: return 4.0
    if "b+" in val: return 3.3
    if "b" in val: return 3.0
    num = extrair_primeiro_numero(val)
    if num and not np.isnan(num):
        if num>5.0: return np.nan
        if num>4.0: return (num/5.0)*4.0
        return num
    return np.nan

def extrair_atendimento(val):
    """Attendance pode vir como '80', '70%', '95 %', '80-90'."""
    if pd.isna(val): return np.nan
    val = str(val).strip().lower().replace("%","").replace(" ","")
    m = re.search(r"(\d+)-(\d+)", val)
    if m: return (float(m.group(1))+float(m.group(2)))/2
    return extrair_primeiro_numero(val)

def extrair_horas(val):
    """Converte '6-7 hour', '1-2hrs', '4 hours' para float."""
    if pd.isna(val): return np.nan
    val = str(val).lower().strip()
    m = re.search(r"(\d+)[\s-]*(\d*)", val)
    if m:
        if m.group(2):
            return (float(m.group(1)) + float(m.group(2))) / 2
        return float(m.group(1))
    return extrair_primeiro_numero(val)

# =============================================================================
# 1. CARGA E NORMALIZAÇÃO
# =============================================================================
print("=" * 70)
print("COMBINAÇÃO DOS 3 DATASETS — SCHEMA UNIFICADO")
print("=" * 70)

# ----- 1.1 survey.csv -----
print("\n>>> survey.csv")
df_s = pd.read_csv(f"{OUTPUT_DIR}/survey.csv")
df_s.columns = [c.strip() for c in df_s.columns]
df_s.drop(columns=["Column 19"], inplace=True, errors="ignore")

s = pd.DataFrame(index=range(len(df_s)))
s["dataset"] = "survey"
s["gpa"] = df_s["Last Academic Result (GPA/CGPA)"].apply(padronizar_gpa)
s["social_media_hours"] = df_s["Time spent in social media (hours)"].apply(extrair_horas)
s["study_hours"] = df_s["Study time (In Hours)"].apply(extrair_horas)
s["attendance"] = df_s["Attendance rate (In Percentile)"].apply(extrair_atendimento)
s["gender"] = df_s["Gender"].map({"Male": "Masculino", "Female": "Feminino"})

# Survey: atividade física é binária
s["physical_activity_hours"] = df_s["Physical activity (30 min+)"].map({"Yes": 1.0, "No": 0.0, np.nan: np.nan})

# Sleep: survey usa escala de distúrbio (1-5) — manter como "sleep_disturbance"
s["sleep_disturbance"] = df_s["Sleep Disturbance on Sleep Quality"]

# Parental education
ed_map = {
    "No education": 1, "SSC / O' Level": 2, "HSC / A' Level": 3,
    "Tertiary Education": 4, "Postgraduate": 5
}
s["parental_education"] = df_s["Socioeconomic status (Parent's education level)"].map(ed_map).fillna(3)

# Colunas extras do survey
s["distraction_level"] = df_s["Social Media Distraction During Academic Activities"]
s["anxiety"] = df_s["Anxiety Scale"]
s["depression"] = df_s["Depression Scale"]
s["self_esteem"] = df_s["Self-esteem Scale"]
s["mood_modification"] = df_s["Mood Modification Scale"]
s["sleep_quality_disturbance"] = df_s["Sleep Disturbance on Sleep Quality"]
s["platform"] = df_s["Social Media Platform"]
s["period_day"] = df_s["Most time spent in a day"]
s["withdrawal_symptoms"] = df_s["Withdrawal symptoms (Side effects of not using social media)"]

# Colunas vazias (preencher com NaN)
s["gaming_hours"] = np.nan
s["streaming_hours"] = np.nan
s["procrastination"] = np.nan
s["concentration"] = np.nan
s["phone_unlocks"] = np.nan
s["stress"] = np.nan
s["motivation"] = np.nan
s["caffeine"] = np.nan

s = s.dropna(subset=["gpa"]).copy()
num_cols = ["social_media_hours", "study_hours", "attendance"]
for c in num_cols:
    s[c] = s[c].fillna(s[c].median())

s.to_csv(f"{OUTPUT_DIR}/dataset_combined_part_survey.csv", index=False)
print(f"  {len(s)} registros, colunas: {list(s.columns)}")

# ----- 1.2 student_digital_life.csv -----
print("\n>>> student_digital_life.csv")
df_d = pd.read_csv(f"{OUTPUT_DIR}/student_digital_life.csv")

d = pd.DataFrame(index=range(len(df_d)))
d["dataset"] = "digital_life"
d["gpa"] = df_d["final_exam_score"] / 100.0 * 4.0
d["social_media_hours"] = df_d["social_media_hours"]
d["study_hours"] = df_d["study_hours_per_day"]
d["attendance"] = df_d["class_attendance_percent"]
d["gender"] = df_d["gender"].map({"Female": "Feminino", "Male": "Masculino"})
d["physical_activity_hours"] = df_d["exercise_hours"]
d["sleep_disturbance"] = np.nan  # não tem análogo direto

# Para digital_life, temos sono real em horas - manter como coluna separada
d["sleep_hours_real"] = df_d["sleep_hours"]

# Parental education
pe_map = {"HighSchool": 2, "Bachelors": 3, "Masters": 4, "PhD": 5}
d["parental_education"] = df_d["parent_education_level"].map(pe_map).fillna(3)

# Extras
d["gaming_hours"] = df_d["gaming_hours"]
d["streaming_hours"] = df_d["streaming_hours"]
d["caffeine"] = df_d["caffeine_intake_cups"]
d["assignment_completion"] = df_d["assignment_completion_percent"]
d["motivation"] = df_d["motivation_level"]
d["internet_quality"] = df_d["internet_quality"]
d["mental_health_status"] = df_d["mental_health_status"]

# Vazios
d["distraction_level"] = np.nan
d["anxiety"] = np.nan
d["depression"] = np.nan
d["self_esteem"] = np.nan
d["mood_modification"] = np.nan
d["sleep_quality_disturbance"] = np.nan
d["platform"] = np.nan
d["period_day"] = np.nan
d["withdrawal_symptoms"] = np.nan
d["procrastination"] = np.nan
d["concentration"] = np.nan
d["phone_unlocks"] = np.nan
d["stress"] = np.nan

print(f"  {len(d)} registros, colunas: {list(d.columns)}")

# ----- 1.3 college_students_habits_1M.csv -----
print(f"\n>>> college_students_habits_1M.csv")
df_c = pd.read_csv(f"{DATA_DIR}/college_students_habits_1M.csv", nrows=500000)

c = pd.DataFrame(index=range(len(df_c)))
c["dataset"] = "college"
c["gpa"] = df_c["gpa"] * 4.0  # normalized 0-1 -> 0-4
c["social_media_hours"] = df_c["social_media_hours"]
c["study_hours"] = df_c["study_hours"]
c["attendance"] = df_c["attendance"]
c["gender"] = np.nan  # college não tem gênero
c["physical_activity_hours"] = df_c["physical_activity"]
c["sleep_disturbance"] = np.nan
c["sleep_hours_real"] = df_c["sleep_hours"]

# Parental education
c["parental_education"] = df_c["parental_education_level"].fillna(3)

# Extras
c["gaming_hours"] = df_c["gaming_hours"]
c["streaming_hours"] = df_c["netflix_hours"]
c["caffeine"] = df_c["caffeine_mg"]
c["procrastination"] = df_c["procrastination_score"]
c["concentration"] = df_c["concentration"]
c["phone_unlocks"] = df_c["phone_unlocks_per_day"]
c["stress"] = df_c["stress"]
c["anxiety_num"] = df_c["anxiety"]
c["depression_num"] = df_c["depression"]
c["motivation_num"] = df_c["motivation"]
c["screen_time"] = df_c["screen_time"]
c["class_participation"] = df_c["class_participation"]
c["time_management"] = df_c["time_management"]
c["self_discipline"] = df_c["self_discipline"]
c["late_night"] = df_c["late_night_frequency"]
c["library_visits"] = df_c["library_visits"]
c["peer_study"] = df_c["peer_study_group"].map({0: "Sem grupo", 1: "Com grupo"})
c["relationship"] = df_c["relationship_status"].map({0: "Solteiro", 1: "Relacionamento"})
c["hostel"] = df_c["hostel_student"].map({0: "Nao mora", 1: "Mora"})
c["previous_gpa"] = df_c["previous_gpa"]
c["financial_stress"] = df_c["financial_stress"]
c["internet_quality_num"] = df_c["internet_quality"]
c["online_courses"] = df_c["online_courses_completed"]
c["extracurricular"] = df_c["extracurricular_hours"]
c["backlogs"] = df_c["backlogs"]

# Vazios
c["distraction_level"] = np.nan
c["anxiety"] = np.nan
c["depression"] = np.nan
c["self_esteem"] = np.nan
c["mood_modification"] = np.nan
c["sleep_quality_disturbance"] = np.nan
c["platform"] = np.nan
c["period_day"] = np.nan
c["withdrawal_symptoms"] = np.nan
c["assignment_completion"] = np.nan
c["internet_quality"] = np.nan
c["mental_health_status"] = np.nan
c["motivation"] = np.nan

print(f"  {len(c)} registros, colunas: {list(c.columns)}")

# =============================================================================
# 2. CONCATENAÇÃO FINAL
# =============================================================================
print("\n" + "=" * 70)
print("CONCATENANDO DATASETS...")
print("=" * 70)

# Colunas comuns (presentes em pelo menos 2 datasets)
cols_comuns = [
    "dataset", "gpa", "social_media_hours", "study_hours", "attendance",
    "gender", "physical_activity_hours", "parental_education",
    "gaming_hours", "streaming_hours", "caffeine",
    "distraction_level", "anxiety", "depression", "self_esteem",
    "mood_modification", "sleep_quality_disturbance",
    "platform", "period_day", "withdrawal_symptoms",
    "procrastination", "concentration", "phone_unlocks", "stress",
    "motivation", "sleep_disturbance",
    # extras digital_life
    "assignment_completion", "internet_quality", "mental_health_status",
    "sleep_hours_real",
    # extras college
    "screen_time", "class_participation", "time_management",
    "self_discipline", "late_night", "library_visits",
    "peer_study", "relationship", "hostel",
    "previous_gpa", "financial_stress", "internet_quality_num",
    "online_courses", "extracurricular", "backlogs",
    "anxiety_num", "depression_num", "motivation_num"
]

# Garantir que todos os DataFrames tenham todas as colunas
for nome, df in [("survey", s), ("digital_life", d), ("college", c)]:
    for col in cols_comuns:
        if col not in df.columns:
            df[col] = np.nan

df_combined = pd.concat([s, d, c], ignore_index=True)

for col in cols_comuns:
    if col not in ["dataset", "gender", "platform", "period_day",
                   "withdrawal_symptoms", "internet_quality",
                   "mental_health_status", "peer_study", "relationship",
                   "hostel"]:
        df_combined[col] = pd.to_numeric(df_combined[col], errors="coerce")

# Exportar
df_combined.to_csv(f"{OUTPUT_DIR}/dataset_combined.csv", index=False)
print(f"\nDataset combinado salvo: {len(df_combined)} linhas x {len(cols_comuns)} colunas")
print(f"Distribuição por fonte:")
print(df_combined["dataset"].value_counts().to_string())

# =============================================================================
# 3. ANÁLISE GLOBAL
# =============================================================================
print("\n" + "=" * 70)
print("ANÁLISE GLOBAL NO DATASET COMBINADO")
print("=" * 70)

# 3.1 Correlação combinada
corr_cols = ["gpa", "social_media_hours", "study_hours", "attendance",
             "gaming_hours", "procrastination", "stress", "motivation",
             "sleep_hours_real", "concentration"]
corr_exists = [c for c in corr_cols if c in df_combined.columns and df_combined[c].nunique() > 1]
corr_df = df_combined[corr_exists].corr(method="spearman")

plt.figure(figsize=(10, 8))
sns.heatmap(corr_df, annot=True, cmap="coolwarm", fmt=".2f", linewidths=0.5)
plt.title("Matriz de Correlação (Dataset Combinado — Spearman)")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/combined_correlation_matrix.png")
plt.close()
print("  Gráfico: combined_correlation_matrix.png")

# 3.2 GPA médio por dataset
print("\nGPA médio por dataset:")
print(df_combined.groupby("dataset")["gpa"].describe().round(3).to_string())

# 3.3 ANOVA: GPA ~ dataset (as fontes são diferentes?)
groups_ds = [g["gpa"].values for _, g in df_combined.groupby("dataset")]
f_ds, p_ds = stats.f_oneway(*groups_ds)
print(f"\nANOVA: GPA ~ dataset: F = {f_ds:.2f}, p = {p_ds:.6f}")

# 3.4 Regressão global: social_media_hours ~ gpa (controlado por dataset)
import statsmodels.api as sm
df_ols = df_combined[["gpa", "social_media_hours", "study_hours", "dataset"]].dropna()
df_ols = pd.get_dummies(df_ols, columns=["dataset"], drop_first=True)
X = df_ols.drop(columns=["gpa"])
X = sm.add_constant(X)
y = df_ols["gpa"]
model = sm.OLS(y, X.astype(float)).fit()
print("\nRegressão Global (OLS): GPA ~ social_media + study_hours + dataset")
print(model.summary().tables[1])
coef_social = model.params.get("social_media_hours", 0)
p_social = model.pvalues.get("social_media_hours", 1)
print(f"\nEfeito de social_media_hours no GPA: β = {coef_social:.4f} (p = {p_social:.6f})")

# 3.5 Random Forest global (por dataset separado + combinado)
print("\nRandom Forest no dataset combinado...")

def treinar_rf_com_features(df, features, target, nome):
    df_use = df[features + [target]].dropna()
    if len(df_use) < 500:
        return
    X = df_use[features]
    y = df_use[target]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42)
    rf = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
    rf.fit(X_tr, y_tr)
    r2 = r2_score(y_te, rf.predict(X_te))
    mae = mean_absolute_error(y_te, rf.predict(X_te))
    imp = pd.DataFrame({"Feature": features, "Importance": rf.feature_importances_})
    imp = imp.sort_values("Importance", ascending=False)
    print(f"  [{nome}] R²={r2:.4f}, MAE={mae:.4f}, N={len(df_use):,}")
    print(f"    Top: {imp.iloc[0]['Feature']} ({imp.iloc[0]['Importance']:.3f}) | "
          f"{imp.iloc[1]['Feature']} ({imp.iloc[1]['Importance']:.3f}) | "
          f"{imp.iloc[2]['Feature']} ({imp.iloc[2]['Importance']:.3f})")

# Features comuns (disponíveis em >= 2 datasets)
rf_base = ["social_media_hours", "study_hours", "attendance"]
treinar_rf_com_features(df_combined, rf_base, "gpa", "Combinado (base)")

# College com features extras
rf_college = ["social_media_hours", "study_hours", "attendance",
              "gaming_hours", "procrastination", "concentration",
              "stress", "phone_unlocks", "parental_education"]
treinar_rf_com_features(
    df_combined[df_combined["dataset"] == "college"],
    rf_college, "gpa", "College (extra)"
)

# Survey com features psicológicas
rf_survey = ["social_media_hours", "study_hours", "attendance",
             "anxiety", "depression", "self_esteem",
             "distraction_level", "sleep_quality_disturbance"]
treinar_rf_com_features(
    df_combined[df_combined["dataset"] == "survey"],
    rf_survey, "gpa", "Survey (psicológico)"
)

# 3.6 Efeito de redes sociais por dataset (interação)
print("\nEfeito de social_media_hours no GPA separado por dataset:")
for ds_name in df_combined["dataset"].unique():
    sub = df_combined[df_combined["dataset"] == ds_name].dropna(subset=["gpa", "social_media_hours"])
    if len(sub) > 50:
        slope, intercept, r_val, p_val, se = stats.linregress(sub["social_media_hours"], sub["gpa"])
        print(f"  {ds_name}: β = {slope:.4f}, r = {r_val:.4f}, p = {p_val:.6f} (N={len(sub)})")

# =============================================================================
# 4. GRÁFICOS DA COMBINAÇÃO
# =============================================================================
print("\n" + "=" * 70)
print("GRÁFICOS DA COMBINAÇÃO")
print("=" * 70)

# 4.1 Distribuição de GPA por dataset
fig, axes = plt.subplots(1, 3, figsize=(15, 4))
for i, ds in enumerate(["survey", "digital_life", "college"]):
    sub = df_combined[df_combined["dataset"] == ds]["gpa"].dropna()
    axes[i].hist(sub, bins=30, alpha=0.7, edgecolor="white")
    axes[i].axvline(sub.mean(), color="red", ls="--", label=f"Média: {sub.mean():.2f}")
    axes[i].set_title(f"{ds} (N={len(sub)})")
    axes[i].set_xlabel("GPA (0-4)")
    axes[i].legend()
plt.suptitle("Distribuição de GPA por Dataset", fontweight="bold")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/combined_gpa_distribuicao.png")
plt.close()
print("  combined_gpa_distribuicao.png")

# 4.2 Social media hours vs GPA por dataset
plt.figure(figsize=(10, 6))
sns.scatterplot(
    data=df_combined.dropna(subset=["gpa", "social_media_hours"]).sample(n=10000, random_state=42),
    x="social_media_hours", y="gpa", hue="dataset", alpha=0.4, s=15
)
# Linhas de regressão
for ds in df_combined["dataset"].unique():
    sub = df_combined[df_combined["dataset"] == ds].dropna(subset=["gpa", "social_media_hours"])
    if len(sub) > 50:
        slope, intercept, *_ = stats.linregress(sub["social_media_hours"], sub["gpa"])
        x_line = np.linspace(sub["social_media_hours"].min(), sub["social_media_hours"].max(), 100)
        plt.plot(x_line, intercept + slope * x_line,
                 label=f"{ds} (β={slope:.3f})", linewidth=2)
plt.title("Relação entre Redes Sociais e GPA por Dataset")
plt.xlabel("Horas em Redes Sociais (por dia)")
plt.ylabel("GPA (0-4)")
plt.legend()
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/combined_social_vs_gpa_por_dataset.png")
plt.close()
print("  combined_social_vs_gpa_por_dataset.png")

# 4.3 Boxplot: comparação das distribuições de GPA
plt.figure(figsize=(8, 5))
sns.boxplot(data=df_combined, x="dataset", y="gpa", palette="Set2")
sns.stripplot(data=df_combined.sample(n=3000, random_state=42),
              x="dataset", y="gpa", color="black", alpha=0.1, size=2)
plt.title("Comparação de GPA entre os Datasets")
plt.xlabel("Dataset")
plt.ylabel("GPA (0-4)")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/combined_boxplot_gpa_datasets.png")
plt.close()
print("  combined_boxplot_gpa_datasets.png")

# 4.4 Heatmap das variáveis compartilhadas
plt.figure(figsize=(12, 10))
sns.heatmap(df_combined[corr_exists].isna(), cbar=False, cmap="viridis")
plt.title("Mapa de Valores Disponíveis por Variável (amarelo = NaN)")
plt.xlabel("Variável")
plt.ylabel("Amostra")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/combined_missing_heatmap.png")
plt.close()
print("  combined_missing_heatmap.png")

# 4.5 Efeito de redes no GPA: forest plot dos coeficientes por dataset
ds_effects = []
for ds_name in df_combined["dataset"].unique():
    sub = df_combined[df_combined["dataset"] == ds_name].dropna(subset=["gpa", "social_media_hours"])
    if len(sub) > 50:
        slope, intercept, r_val, p_val, se = stats.linregress(sub["social_media_hours"], sub["gpa"])
        ds_effects.append({
            "dataset": ds_name,
            "beta": slope,
            "ci_low": slope - 1.96 * se,
            "ci_high": slope + 1.96 * se,
            "p": p_val,
            "N": len(sub)
        })

if ds_effects:
    df_effects = pd.DataFrame(ds_effects)
    plt.figure(figsize=(8, 4))
    plt.errorbar(df_effects["beta"], df_effects["dataset"],
                 xerr=[df_effects["beta"] - df_effects["ci_low"],
                       df_effects["ci_high"] - df_effects["beta"]],
                 fmt="o", capsize=5, capthick=2, markersize=10)
    plt.axvline(0, color="red", ls="--", alpha=0.5)
    plt.xlabel("Coeficiente β (Horas Redes → GPA)")
    plt.ylabel("Dataset")
    plt.title("Efeito das Redes Sociais no GPA por Dataset (IC 95%)")
    for _, row in df_effects.iterrows():
        sig = "*" if row["p"] < 0.05 else ""
        plt.text(row["beta"], row["dataset"], f"  β={row['beta']:.3f}{sig}", va="center")
    plt.tight_layout()
    plt.savefig(f"{OUTPUT_DIR}/combined_forest_plot.png")
    plt.close()
    print("  combined_forest_plot.png")

print("\n" + "=" * 70)
print("DATASET COMBINADO COMPLETO")
print("=" * 70)
print(f"\nArquivo: {OUTPUT_DIR}/dataset_combined.csv")
print(f"Registros: {len(df_combined):,}")
print(f"Colunas: {len(cols_comuns)}")
print(f"Tamanho: ~{df_combined.memory_usage(deep=True).sum()/1e6:.0f} MB")
print(f"\nResumo das variáveis do schema unificado:")
print(f"  - gpa (float, 0-4)")
print(f"  - social_media_hours, study_hours, gaming_hours, streaming_hours")
print(f"  - attendance, physical_activity_hours")
print(f"  - procrastination, concentration, stress, motivation")
print(f"  - parental_education (ordinal)")
print(f"  - gender, dataset, platform, period_day, peer_study, relationship, hostel")
print(f"\nColunas exclusivas preservadas por dataset (com NaN nos demais)")
print(f"\nPronto para análises avançadas!")
