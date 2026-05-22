import re
import warnings
warnings.filterwarnings("ignore")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error
import pingouin as pg
import xgboost as xgb
import shap

sns.set_theme(style="whitegrid")
plt.rcParams["figure.figsize"] = (10, 6)
plt.rcParams["figure.dpi"] = 120

OUTPUT_DIR = "/media/nnmoc/Data/DSC/artigo/op_analise"
DATA_DIR = "/media/nnmoc/Data/DSC/artigo/datasets"

# =============================================================================
# 1. CARGA E LIMPEZA
# =============================================================================
print("=" * 70)
print("FASE 1: CARGA E LIMPEZA DOS DATASETS")
print("=" * 70)

# ----- 1.1 survey.csv -----
print("\n--- 1.1 survey.csv ---")
df_survey = pd.read_csv(f"{OUTPUT_DIR}/survey.csv")
df_survey.columns = [c.strip() for c in df_survey.columns]
df_survey.drop(columns=["Column 19"], inplace=True, errors="ignore")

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

df_survey["gpa"] = df_survey["Last Academic Result (GPA/CGPA)"].apply(padronizar_gpa)
df_survey["social_time"] = df_survey["Time spent in social media (hours)"].apply(extrair_primeiro_numero)
df_survey["study_time"] = df_survey["Study time (In Hours)"].apply(extrair_primeiro_numero)
df_survey["attendance"] = df_survey["Attendance rate (In Percentile)"].apply(extrair_primeiro_numero)

df_survey = df_survey.dropna(subset=["gpa"]).copy()
for col in ["social_time", "study_time", "attendance"]:
    df_survey[col] = df_survey[col].fillna(df_survey[col].median())

le_map = {"Male": 0, "Female": 1}
df_survey["gender_num"] = df_survey["Gender"].map(le_map)

print(f"  Registros após limpeza: {len(df_survey)}")
print(f"  GPA range: {df_survey['gpa'].min():.2f} - {df_survey['gpa'].max():.2f}")
print(f"  Social time médio: {df_survey['social_time'].mean():.2f}h")

# ----- 1.2 student_digital_life.csv -----
print("\n--- 1.2 student_digital_life.csv ---")
df_digital = pd.read_csv(f"{OUTPUT_DIR}/student_digital_life.csv")

# Normalizar final_exam_score (0-100) para escala 0-4
df_digital["gpa"] = df_digital["final_exam_score"] / 100.0 * 4.0
df_digital["total_digital_hours"] = (
    df_digital["social_media_hours"]
    + df_digital["gaming_hours"]
    + df_digital["streaming_hours"]
)

le_mental = LabelEncoder()
df_digital["mental_health_num"] = le_mental.fit_transform(df_digital["mental_health_status"])
le_parent = LabelEncoder()
df_digital["parent_education_num"] = le_parent.fit_transform(df_digital["parent_education_level"])
le_internet = LabelEncoder()
df_digital["internet_quality_num"] = le_internet.fit_transform(df_digital["internet_quality"])
le_motivation = LabelEncoder()
df_digital["motivation_num"] = le_motivation.fit_transform(df_digital["motivation_level"])

print(f"  Registros: {len(df_digital)}")
print(f"  GPA (normalizado) range: {df_digital['gpa'].min():.2f} - {df_digital['gpa'].max():.2f}")
print(f"  Social media médio: {df_digital['social_media_hours'].mean():.2f}h")
print(f"  Gaming médio: {df_digital['gaming_hours'].mean():.2f}h")

# ----- 1.3 college_students_habits_1M.csv -----
print("\n--- 1.3 college_students_habits_1M.csv (amostra de 500k para eficiência) ---")
df_college = pd.read_csv(f"{DATA_DIR}/college_students_habits_1M.csv", nrows=500000)

# GPA já está normalizado 0-1. Vamos escalar para 0-4 para consistência
df_college["gpa_4"] = df_college["gpa"] * 4.0

# Codificar variáveis categóricas
le_perf = LabelEncoder()
df_college["performance_num"] = le_perf.fit_transform(df_college["performance_level"])
le_parent_col = LabelEncoder()
df_college["parental_education_num"] = le_parent_col.fit_transform(
    df_college["parental_education_level"].astype(str)
)
le_internet_col = LabelEncoder()
df_college["internet_quality_num"] = le_internet_col.fit_transform(
    df_college["internet_quality"].astype(str)
)

print(f"  Registros: {len(df_college)}")
print(f"  GPA (0-4) range: {df_college['gpa_4'].min():.2f} - {df_college['gpa_4'].max():.2f}")
print(f"  Social media médio: {df_college['social_media_hours'].mean():.2f}h")
print(f"  Gaming médio: {df_college['gaming_hours'].mean():.2f}h")

print("\nLimpeza concluída.")
print("=" * 70)

# =============================================================================
# 2. EDA + VISUALIZAÇÕES
# =============================================================================
print("\n" + "=" * 70)
print("FASE 2: ANÁLISE EXPLORATÓRIA")
print("=" * 70)

fig, axes = plt.subplots(2, 3, figsize=(16, 10))

axes[0, 0].hist(df_survey["social_time"], bins=15, color="coral", edgecolor="white")
axes[0, 0].set_title("survey.csv: Tempo em Redes Sociais (h)")
axes[0, 0].set_xlabel("Horas")

axes[0, 1].hist(df_digital["social_media_hours"], bins=30, color="steelblue", edgecolor="white")
axes[0, 1].set_title("student_digital_life: Redes Sociais (h)")
axes[0, 1].set_xlabel("Horas")

axes[0, 2].hist(df_college["social_media_hours"], bins=50, color="forestgreen", edgecolor="white")
axes[0, 2].set_title("college_habits_1M: Redes Sociais (h)")
axes[0, 2].set_xlabel("Horas")

axes[1, 0].hist(df_survey["gpa"], bins=15, color="coral", edgecolor="white")
axes[1, 0].set_title("survey.csv: Distribuição do GPA")
axes[1, 0].set_xlabel("GPA (0-4)")

axes[1, 1].hist(df_digital["gpa"], bins=30, color="steelblue", edgecolor="white")
axes[1, 1].set_title("student_digital_life: GPA Normalizado")
axes[1, 1].set_xlabel("GPA (0-4)")

axes[1, 2].hist(df_college["gpa_4"], bins=50, color="forestgreen", edgecolor="white")
axes[1, 2].set_title("college_habits_1M: GPA (0-4)")
axes[1, 2].set_xlabel("GPA (0-4)")

plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/eda_distribuicoes.png")
plt.close()
print("  Gráfico salvo: eda_distribuicoes.png")

# --- Correlações pareadas (survey) ---
corr_cols_survey = [
    "gpa", "social_time", "study_time", "attendance",
    "Sleep Disturbance on Sleep Quality", "Anxiety Scale",
    "Depression Scale", "Self-esteem Scale",
    "Social Media Distraction During Academic Activities"
]
corr_survey = df_survey[corr_cols_survey].corr(method="spearman")
plt.figure(figsize=(10, 8))
sns.heatmap(corr_survey, annot=True, cmap="coolwarm", fmt=".2f", linewidths=0.5)
plt.title("survey.csv: Matriz de Correlação (Spearman)")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/eda_corr_survey.png")
plt.close()
print("  Gráfico salvo: eda_corr_survey.png")

# --- Correlações (digital life) ---
corr_cols_digital = [
    "gpa", "social_media_hours", "gaming_hours", "streaming_hours",
    "study_hours_per_day", "sleep_hours", "exercise_hours",
    "class_attendance_percent", "assignment_completion_percent",
    "caffeine_intake_cups", "motivation_num"
]
corr_digital = df_digital[corr_cols_digital].corr(method="spearman")
plt.figure(figsize=(10, 8))
sns.heatmap(corr_digital, annot=True, cmap="coolwarm", fmt=".2f", linewidths=0.5)
plt.title("student_digital_life.csv: Matriz de Correlação (Spearman)")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/eda_corr_digital.png")
plt.close()
print("  Gráfico salvo: eda_corr_digital.png")

# --- Correlações (college habits) ---
corr_cols_college = [
    "gpa_4", "social_media_hours", "gaming_hours", "netflix_hours",
    "screen_time", "study_hours", "sleep_hours", "stress",
    "anxiety", "depression", "motivation", "procrastination_score",
    "phone_unlocks_per_day", "physical_activity"
]
corr_college = df_college[corr_cols_college].corr(method="spearman")
plt.figure(figsize=(12, 10))
sns.heatmap(corr_college, annot=True, cmap="coolwarm", fmt=".2f", linewidths=0.5)
plt.title("college_habits_1M.csv: Matriz de Correlação (Spearman)")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/eda_corr_college.png")
plt.close()
print("  Gráfico salvo: eda_corr_college.png")

# =============================================================================
# 3. RANDOM FOREST — FEATURE IMPORTANCE POR DATASET
# =============================================================================
print("\n" + "=" * 70)
print("FASE 3: RANDOM FOREST — FEATURE IMPORTANCE")
print("=" * 70)

def treinar_rf(df, features, target, nome, amostra=None):
    if amostra and len(df) > amostra:
        df = df.sample(n=amostra, random_state=42)
    X = df[features]
    y = df[target]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    rf = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
    rf.fit(X_train, y_train)
    y_pred = rf.predict(X_test)
    r2 = r2_score(y_test, y_pred)
    mae = mean_absolute_error(y_test, y_pred)
    importances = pd.DataFrame({
        "Feature": features,
        "Importance": rf.feature_importances_
    }).sort_values("Importance", ascending=False)
    print(f"\n  [{nome}] R² = {r2:.4f}  |  MAE = {mae:.4f}")
    print(importances.to_string(index=False))
    return importances, rf

# --- survey.csv ---
features_survey = [
    "social_time", "study_time", "attendance",
    "Sleep Disturbance on Sleep Quality", "Anxiety Scale",
    "Depression Scale", "Self-esteem Scale",
    "Social Media Distraction During Academic Activities"
]
imp_survey, rf_survey = treinar_rf(
    df_survey, features_survey, "gpa", "survey.csv"
)

# --- student_digital_life.csv ---
features_digital = [
    "social_media_hours", "gaming_hours", "streaming_hours",
    "study_hours_per_day", "sleep_hours", "exercise_hours",
    "class_attendance_percent", "assignment_completion_percent",
    "caffeine_intake_cups", "mental_health_num",
    "parent_education_num", "internet_quality_num", "motivation_num"
]
imp_digital, rf_digital = treinar_rf(
    df_digital, features_digital, "gpa", "student_digital_life.csv"
)

# --- college_students_habits_1M.csv (subamostra de 100k para viabilidade) ---
features_college = [
    "social_media_hours", "gaming_hours", "netflix_hours",
    "screen_time", "study_hours", "sleep_hours", "stress",
    "anxiety", "depression", "motivation", "concentration",
    "time_management", "self_discipline", "physical_activity",
    "procrastination_score", "late_night_frequency",
    "phone_unlocks_per_day", "library_visits", "previous_gpa",
    "class_participation", "attendance", "assignment_completion"
]
imp_college, rf_college = treinar_rf(
    df_college, features_college, "gpa_4", "college_habits_1M.csv",
    amostra=100000
)

# --- Comparativo: top features dos 3 datasets ---
fig, axes = plt.subplots(1, 3, figsize=(18, 6))

sns.barplot(data=imp_survey.head(8), x="Importance", y="Feature",
            palette="Reds_r", ax=axes[0])
axes[0].set_title("survey.csv — Top Features")

sns.barplot(data=imp_digital.head(8), x="Importance", y="Feature",
            palette="Blues_r", ax=axes[1])
axes[1].set_title("student_digital_life — Top Features")

sns.barplot(data=imp_college.head(8), x="Importance", y="Feature",
            palette="Greens_r", ax=axes[2])
axes[2].set_title("college_habits_1M — Top Features")

plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/rf_feature_importance_comparativo.png")
plt.close()
print("\n  Gráfico salvo: rf_feature_importance_comparativo.png")

# =============================================================================
# 4. MODELAGEM DE MEDIAÇÃO (CAMINHOS INDIRETOS)
# =============================================================================
print("\n" + "=" * 70)
print("FASE 4: ANÁLISE DE MEDIAÇÃO (CAMINHOS INDIRETOS)")
print("=" * 70)

# 4.1 survey: social_time -> Sleep Disturbance -> gpa
print("\n--- 4.1 survey.csv: Social Time -> Sleep Disturbance -> GPA ---")
try:
    med_sleep = pg.mediation_analysis(
        data=df_survey,
        x="social_time",
        m="Sleep Disturbance on Sleep Quality",
        y="gpa",
        n_boot=500
    )
    print(med_sleep)
    med_sleep.to_csv(f"{OUTPUT_DIR}/medicao_sono_survey.csv", index=False)
except Exception as e:
    print(f"  Erro: {e}")

# 4.2 survey: social_time -> Depression -> gpa
print("\n--- 4.2 survey.csv: Social Time -> Depression -> GPA ---")
try:
    med_dep = pg.mediation_analysis(
        data=df_survey,
        x="social_time",
        m="Depression Scale",
        y="gpa",
        n_boot=500
    )
    print(med_dep)
    med_dep.to_csv(f"{OUTPUT_DIR}/medicao_depressao_survey.csv", index=False)
except Exception as e:
    print(f"  Erro: {e}")

# 4.3 student_digital_life: social_media_hours -> sleep_hours -> gpa
print("\n--- 4.3 digital_life: Social Media -> Sleep -> GPA ---")
try:
    med_sleep_digital = pg.mediation_analysis(
        data=df_digital.sample(n=5000, random_state=42),
        x="social_media_hours",
        m="sleep_hours",
        y="gpa",
        n_boot=500
    )
    print(med_sleep_digital)
    med_sleep_digital.to_csv(f"{OUTPUT_DIR}/medicao_sono_digital.csv", index=False)
except Exception as e:
    print(f"  Erro: {e}")

# 4.4 college_habits: social_media_hours -> procrastination_score -> gpa_4
print("\n--- 4.4 college_habits: Social Media -> Procrastination -> GPA ---")
try:
    med_proc = pg.mediation_analysis(
        data=df_college.sample(n=10000, random_state=42),
        x="social_media_hours",
        m="procrastination_score",
        y="gpa_4",
        n_boot=500
    )
    print(med_proc)
    med_proc.to_csv(f"{OUTPUT_DIR}/medicao_procrastinacao_college.csv", index=False)
except Exception as e:
    print(f"  Erro: {e}")

# 4.5 college_habits: social_media_hours -> stress -> gpa_4
print("\n--- 4.5 college_habits: Social Media -> Stress -> GPA ---")
try:
    med_stress = pg.mediation_analysis(
        data=df_college.sample(n=10000, random_state=42),
        x="social_media_hours",
        m="stress",
        y="gpa_4",
        n_boot=500
    )
    print(med_stress)
    med_stress.to_csv(f"{OUTPUT_DIR}/medicao_stress_college.csv", index=False)
except Exception as e:
    print(f"  Erro: {e}")

# 4.6 college_habits: social_media_hours -> sleep_hours -> gpa_4
print("\n--- 4.6 college_habits: Social Media -> Sleep -> GPA ---")
try:
    med_sleep_college = pg.mediation_analysis(
        data=df_college.sample(n=10000, random_state=42),
        x="social_media_hours",
        m="sleep_hours",
        y="gpa_4",
        n_boot=500
    )
    print(med_sleep_college)
    med_sleep_college.to_csv(f"{OUTPUT_DIR}/medicao_sono_college.csv", index=False)
except Exception as e:
    print(f"  Erro: {e}")

print("\nResultados de mediação salvos em CSV.")

# =============================================================================
# 5. XGBoost + SHAP — DATASET DE 1M
# =============================================================================
print("\n" + "=" * 70)
print("FASE 5: XGBoost + SHAP NO DATASET COLLEGE_HABITS (1M)")
print("=" * 70)

# Subamostra de 200k para XGBoost (balance performance vs tempo)
df_xgb = df_college.sample(n=200000, random_state=42)

features_xgb = [
    "study_hours", "attendance", "assignment_completion",
    "social_media_hours", "gaming_hours", "netflix_hours", "screen_time",
    "sleep_hours", "stress", "anxiety", "depression",
    "motivation", "concentration", "time_management", "self_discipline",
    "physical_activity", "procrastination_score", "late_night_frequency",
    "phone_unlocks_per_day", "library_visits", "previous_gpa",
    "class_participation", "financial_stress"
]

X_xgb = df_xgb[features_xgb]
y_xgb = df_xgb["gpa_4"]

X_train_xgb, X_test_xgb, y_train_xgb, y_test_xgb = train_test_split(
    X_xgb, y_xgb, test_size=0.2, random_state=42
)

model_xgb = xgb.XGBRegressor(
    n_estimators=200, max_depth=8, learning_rate=0.1,
    random_state=42, n_jobs=-1, verbosity=0
)
model_xgb.fit(X_train_xgb, y_train_xgb)

y_pred_xgb = model_xgb.predict(X_test_xgb)
r2_xgb = r2_score(y_test_xgb, y_pred_xgb)
mae_xgb = mean_absolute_error(y_test_xgb, y_pred_xgb)
rmse_xgb = np.sqrt(mean_squared_error(y_test_xgb, y_pred_xgb))

print(f"\n  XGBoost Performance:")
print(f"  R²  = {r2_xgb:.4f}")
print(f"  MAE = {mae_xgb:.4f}")
print(f"  RMSE= {rmse_xgb:.4f}")

# Feature Importance (Gain)
imp_xgb = pd.DataFrame({
    "Feature": features_xgb,
    "Importance": model_xgb.feature_importances_
}).sort_values("Importance", ascending=False)
print(f"\n  Top 15 Features (XGBoost):")
print(imp_xgb.head(15).to_string(index=False))

# SHAP (sample de 2000 para viabilidade)
print("\n  Calculando SHAP values (amostra de 2000)...")
X_shap = X_test_xgb.sample(n=2000, random_state=42)
explainer = shap.TreeExplainer(model_xgb)
shap_values = explainer.shap_values(X_shap)

# SHAP Summary Plot
plt.figure(figsize=(12, 10))
shap.summary_plot(shap_values, X_shap, show=False, max_display=20)
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/xgb_shap_summary.png", bbox_inches="tight")
plt.close()
print("  Gráfico salvo: xgb_shap_summary.png")

# SHAP Bar Plot (importância global)
plt.figure(figsize=(10, 8))
shap.summary_plot(shap_values, X_shap, plot_type="bar", show=False, max_display=20)
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/xgb_shap_bar.png", bbox_inches="tight")
plt.close()
print("  Gráfico salvo: xgb_shap_bar.png")

# =============================================================================
# 6. GRÁFICOS FINAIS PARA O ARTIGO
# =============================================================================
print("\n" + "=" * 70)
print("FASE 6: GRÁFICOS FINAIS PARA O ARTIGO")
print("=" * 70)

# 6.1 Boxplot: Distração vs GPA (survey)
plt.figure()
sns.boxplot(
    data=df_survey,
    x="Social Media Distraction During Academic Activities",
    y="gpa",
    palette="Reds",
)
plt.title("Impacto da Distração por Redes Sociais no GPA")
plt.xlabel("Nível de Distração Auto-relatado (1 a 5)")
plt.ylabel("GPA Convertido (Escala 4.0)")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/analise_A_distracao_vs_gpa.png")
plt.close()
print("  Gráfico salvo: analise_A_distracao_vs_gpa.png")

# 6.2 Barplot: Período de uso vs Distúrbio do Sono (survey)
plt.figure()
sns.barplot(
    data=df_survey,
    x="Most time spent in a day",
    y="Sleep Disturbance on Sleep Quality",
    palette="Blues_d",
    errorbar=None,
)
plt.title("Distúrbio do Sono Médio por Período de Maior Uso das Redes")
plt.xlabel("Período de Maior Uso das Redes")
plt.ylabel("Índice de Distúrbio do Sono (1 a 5)")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/analise_B_janela_uso_vs_sono.png")
plt.close()
print("  Gráfico salvo: analise_B_janela_uso_vs_sono.png")

# 6.3 Boxplot das plataformas sociais vs GPA (survey)
plt.figure(figsize=(12, 6))
plataforma_gpa = df_survey.groupby("Social Media Platform")["gpa"].agg(["mean", "count"]).sort_values("mean")
sns.boxplot(
    data=df_survey,
    x="Social Media Platform",
    y="gpa",
    palette="Set2",
    order=plataforma_gpa.index
)
plt.title("GPA por Plataforma de Rede Social")
plt.xlabel("Plataforma")
plt.ylabel("GPA (0-4)")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/analise_gpa_por_plataforma.png")
plt.close()
print("  Gráfico salvo: analise_gpa_por_plataforma.png")

# 6.4 Scatterplot: Tempo em redes vs GPA (digital life)
plt.figure(figsize=(10, 6))
sns.scatterplot(
    data=df_digital.sample(n=3000, random_state=42),
    x="social_media_hours", y="gpa",
    hue="gaming_hours", size="study_hours_per_day",
    alpha=0.6, palette="viridis"
)
plt.title("Relação entre Tempo em Redes Sociais e GPA")
plt.xlabel("Horas em Redes Sociais (por dia)")
plt.ylabel("GPA Normalizado (0-4)")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/analise_scatter_redes_vs_gpa.png")
plt.close()
print("  Gráfico salvo: analise_scatter_redes_vs_gpa.png")

# 6.5 Heatmap expandido consolidado (college habits)
plt.figure(figsize=(14, 12))
sns.heatmap(corr_college, annot=True, cmap="coolwarm", fmt=".2f", linewidths=0.5)
plt.title("Matriz de Correlação: Variáveis Digitais, Saúde Mental e GPA (college_habits)")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/analise_C_matrix_correlacao.png")
plt.close()
print("  Gráfico salvo: analise_C_matrix_correlacao.png")

# 6.6 Mapa de mediação visual (textual + salvos)
print("\nResumo dos Caminhos de Mediação Encontrados:")

# =============================================================================
# RESUMO FINAL
# =============================================================================
print("\n" + "=" * 70)
print("RESUMO DOS RESULTADOS")
print("=" * 70)
print(f"""
1. survey.csv ({len(df_survey)} registros):
   - Correlações e RF calculados
   - Mediação: social_time -> sono -> GPA
   - Mediação: social_time -> depressão -> GPA

2. student_digital_life.csv ({len(df_digital)} registros):
   - Correlações e RF calculados
   - Inclui gaming_hours, streaming_hours como preditores
   - Mediação: social_media -> sono -> GPA

3. college_students_habits_1M.csv (500k amostrados):
   - RF (100k) e XGBoost (200k) com SHAP
   - Mediação: redes -> procrastinação -> GPA
   - Mediação: redes -> stress -> GPA
   - Mediação: redes -> sono -> GPA

Arquivos gerados em: {OUTPUT_DIR}/
""")
print("Análise completa! Todos os gráficos e resultados foram salvos.")
