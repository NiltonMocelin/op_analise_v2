#!/usr/bin/env python3
"""Gera o notebook artigo_analise_v2.ipynb a partir do analise_v2.py"""
import nbformat as nbf
import json

nb = nbf.v4.new_notebook()
nb.metadata = {
    "kernelspec": {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3"
    },
    "language_info": {
        "codemirror_mode": {"name": "ipython", "version": 3},
        "file_extension": ".py",
        "mimetype": "text/x-python",
        "name": "python",
        "nbconvert_exporter": "python",
        "pygments_lexer": "ipython3",
        "version": "3.12.4"
    }
}

cells = []
def md(source):
    cells.append(nbf.v4.new_markdown_cell(source))
def code(source):
    cells.append(nbf.v4.new_code_cell(source))

# ===========================================================================
# 1. INTRODUÇÃO
# ===========================================================================
md(r"""# Análise do Impacto de Redes Sociais e Distrações no Desempenho Acadêmico

**Objetivo**: Investigar, por meio de técnicas de ciência de dados, como o uso de redes sociais,
jogos, tempo de tela e outras distrações afetam o desempenho acadêmico (GPA) de estudantes,
tanto de forma direta quanto indireta (via sono, estresse, procrastinação).

## Datasets Utilizados

| Dataset       | Registros | Origem | Variáveis principais |
|---------------|----------|--------|---------------------|
| `addiction.csv` | 705 | Vício em redes sociais globais | addicted_score, mental_health, conflicts |
| `habits.csv`    | 10.000 | Hábitos de estudantes (multipaís) | GPA, social_media, gaming, screen_time, attendance, stress |
| `students.csv`  | 1.194 | Bangladesh — perfil acadêmico | CGPA, social_media_hours, study_hours, attendance |
| `survey.csv`    | 397 | Survey psicossocial global | GPA, ansiedade, depressão, autoestima, distração |
| `university.csv`| 5.000 | Desempenho universitário | CGPA, previous_gpa, attendance, study_hours |

**Total**: ~17.296 registros combinados

## Abordagem Metodológica

1. **Carga e Limpeza**: normalização de GPA para escala 0-4, parsing de dados textuais
2. **Análise Exploratória (EDA)**: distribuições, correlações (Spearman), perfil amostral
3. **Random Forest**: importância de features na predição do GPA por dataset
4. **Mediação (Pingouin)**: caminhos indiretos — redes → saúde mental/sono → GPA
5. **ANOVAs**: diferenças de GPA entre grupos demográficos e comportamentais
6. **Dataset Combinado**: regressão OLS global, forest plot do efeito de redes
7. **Clusterização (K-means)**: perfis de estudantes no dataset habits
""")

# ===========================================================================
# 2. SETUP
# ===========================================================================
md(r"""## 2. Configuração do Ambiente

Carregamento das bibliotecas, configuração de estilo dos gráficos (SVG para alta qualidade vetorial)
e definição das funções auxiliares de limpeza de dados.
""")

code(r"""import re, warnings
warnings.filterwarnings("ignore")
import matplotlib.pyplot as plt
%matplotlib inline
%config InlineBackend.figure_format = "svg"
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
OUT = BASE

print("Ambiente configurado com SVG inline.")
""")

# ===========================================================================
# FUNÇÕES AUXILIARES
# ===========================================================================
md(r"""### Funções de Limpeza

As funções abaixo padronizam valores numéricos extraídos de texto (ex.: `"6-7 hour"`, `"gpa 5/5"`)
e normalizam GPA de diferentes escalas (5.0, letras A/B) para a escala padrão 0-4.
""")

code(r"""def extrair_numero(val):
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

print("Funções carregadas.")
""")

# ===========================================================================
# 3. CARGA E LIMPEZA
# ===========================================================================
md(r"""## 3. Carga e Limpeza dos Datasets

Cada dataset é carregado e suas colunas são mapeadas para um schema unificado
com as variáveis: `gpa`, `social_media_hours`, `study_hours`, `attendance`,
`sleep_hours`, `gaming_hours`, `screen_time`, `mental_health_score`, além de
variáveis demográficas.

### 3.1 addiction.csv
Relação entre vício em redes sociais, saúde mental e percepção de impacto acadêmico.
""")

code(r"""df = pd.read_csv(f"{DATA}/addiction.csv")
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
print(f"addiction: {len(d)} linhas, {d.columns.tolist()}")
d.head(3)
""")

md(r"""### 3.2 habits.csv
Dataset rico em hábitos de estudo, uso digital, saúde mental e dados demográficos. 10.000 registros de múltiplos países. Fornece a base mais completa para modelagem.
""")

code(r"""df = pd.read_csv(f"{DATA}/habits.csv")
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
print(f"habits: {len(h)} linhas, {h.columns.tolist()}")
h.head(3)
""")

md(r"""### 3.3 students.csv (Schema Bangladesh)
Dados de estudantes de Bangladesh com informações sobre CGPA, horas de estudo, redes sociais, frequência e atividades co-curriculares.
""")

code(r"""df = pd.read_csv(f"{DATA}/students.csv")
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
st["relationship"] = df["What is your relationship status?"]
st["health_issues"] = df["Do you have any health issues?"]
st["family_income"] = df["What is your monthly family income?"]
st["learning_mode"] = df["What is your preferable learning mode?"]
st["co_curricular"] = df["Are you engaged with any co-curriculum activities?"]
st["study_sessions"] = df["How many times do you seat for study in a day?"]
st["skill_dev_hours"] = df["How many hour do you spent daily on your skill development?"]
st["credits"] = df["How many Credit did you have completed?"]
st["english"] = df["Status of your English language proficiency"]
print(f"students: {len(st)} linhas, {st.columns.tolist()}")
st.head(3)
""")

md(r"""### 3.4 survey.csv
Survey psicossocial com escalas de ansiedade, depressão, autoestima, distúrbios do sono e distração acadêmica. Dados textuais que requerem parsing para extração numérica.
""")

code(r"""df = pd.read_csv(f"{DATA}/survey.csv")
df.columns = [c.strip() for c in df.columns]
df.drop(columns=["Column 19"], inplace=True, errors="ignore")
sv = pd.DataFrame(index=range(len(df)))
sv["dataset"] = "survey"
sv["gpa"] = df["Last Academic Result (GPA/CGPA)"].apply(padronizar_gpa)
sv["social_media_hours"] = df["Time spent in social media (hours)"].apply(extrair_numero)
sv["study_hours"] = df["Study time (In Hours)"].apply(extrair_numero)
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
sv["platform"] = df["Social Media Platform"]
sv["period_day"] = df["Most time spent in a day"]
sv["physical_activity"] = df["Physical activity (30 min+)"]
for c in ["social_media_hours", "study_hours", "attendance"]:
    sv[c] = sv[c].fillna(sv[c].median())
sv = sv.dropna(subset=["gpa"]).copy()
print(f"survey: {len(sv)} linhas após limpeza")
sv.head(3)
""")

md(r"""### 3.5 university.csv
Registros universitários com CGPA atual e anterior, horas de estudo, frequência, sono e variáveis demográficas.
""")

code(r"""df = pd.read_csv(f"{DATA}/university.csv")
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
print(f"university: {len(u)} linhas")
u.head(3)
""")

# ===========================================================================
# 4. EDA
# ===========================================================================
md(r"""## 4. Análise Exploratória (EDA)

Antes de modelar, é essencial entender a distribuição dos dados, a variabilidade do GPA entre datasets e as correlações entre variáveis. A análise de correlação de Spearman (não-paramétrica) é usada por ser robusta a outliers.
""")

code(r"""fig, axes = plt.subplots(2, 3, figsize=(16, 8))
datasets = {"addiction": d, "habits": h, "students": st, "survey": sv, "university": u}
for ax, (nome, df_ds) in zip(axes.flat, datasets.items()):
    g = df_ds["gpa"].dropna()
    ax.hist(g, bins=25, alpha=0.7, edgecolor="white", color="steelblue")
    ax.axvline(g.mean(), color="red", ls="--", label=f"Média: {g.mean():.2f}")
    ax.set_title(f"{nome} (N={len(g)})")
    ax.set_xlabel("GPA (0-4)")
    ax.legend()
axes[1,2].set_visible(False)
plt.suptitle("Distribuição de GPA por Dataset", fontweight="bold")
plt.tight_layout()
plt.savefig(f"{OUT}/eda_gpa_distrib.png", dpi=150)
plt.show()
print("GPA médio por dataset:")
for nome in datasets:
    g = datasets[nome]["gpa"].dropna()
    if len(g): print(f"  {nome:15s} N={len(g):>6d}  média={g.mean():.3f}  dp={g.std():.3f}")
""")

code(r"""for nome in ["habits", "students", "survey"]:
    df_ds = datasets[nome]
    corr_cols = [c for c in ["gpa", "social_media_hours", "study_hours",
                              "attendance", "sleep_hours", "gaming_hours",
                              "screen_time", "mental_health_score"]
                 if c in df_ds.columns and df_ds[c].nunique() > 1]
    if len(corr_cols) >= 3:
        corr = df_ds[corr_cols].corr(method="spearman")
        plt.figure(figsize=(9, 7))
        sns.heatmap(corr, annot=True, cmap="coolwarm", fmt=".2f", linewidths=0.5)
        plt.title(f"Correlação (Spearman) — {nome}")
        plt.tight_layout()
        plt.savefig(f"{OUT}/eda_corr_{nome}.png", dpi=150)
        plt.show()
""")

# ===========================================================================
# 5. RANDOM FOREST
# ===========================================================================
md(r"""## 5. Random Forest — Importância de Features

Random Forest é um modelo ensemble baseado em árvores de decisão que fornece uma métrica intrínseca de importância de features. Para cada dataset, treinamos um modelo para predizer GPA e extraímos o ranking dos fatores mais impactantes.

**Por que Random Forest?**
- Não requer normalização das features
- Captura relações não-lineares
- Lida bem com outliers e missing values
- Fornece importância de features de forma nativa
""")

code(r"""def treinar_rf(df, features, target, nome):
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
    imp = pd.DataFrame({"Feature": features, "Importância": rf.feature_importances_})
    imp = imp.sort_values("Importância", ascending=False)
    print(f"  [{nome}] R²={r2:.4f}  CV={cv.mean():.4f}±{cv.std():.4f}  MAE={mae:.4f}  N={len(df_u):,}")
    display(imp.style.format({"Importância": "{:.4f}"}).bar(subset="Importância", color="#5b9bd5"))
    return imp, rf

print("--- habits.csv (GPA) ---")
treinar_rf(h, [
    "social_media_hours", "gaming_hours", "screen_time", "study_hours",
    "attendance", "sleep_hours", "mental_stress", "exercise_hours",
    "coffee", "ai_usage", "extracurricular", "exam_prep"
], "gpa", "habits (GPA)")

print("\n--- habits.csv (final_exam_score) ---")
treinar_rf(h, [
    "social_media_hours", "gaming_hours", "screen_time", "study_hours",
    "attendance", "sleep_hours", "mental_stress"
], "final_exam_score", "habits (final_exam)")

print("\n--- students.csv ---")
treinar_rf(st, [
    "social_media_hours", "study_hours", "attendance",
    "study_sessions", "skill_dev_hours"
], "gpa", "students (CGPA)")

print("\n--- university.csv ---")
treinar_rf(u, [
    "social_media_hours", "study_hours", "attendance",
    "sleep_hours", "previous_gpa"
], "gpa", "university (CGPA)")

print("\n--- survey.csv ---")
treinar_rf(sv, [
    "social_media_hours", "study_hours", "attendance",
    "distraction", "anxiety", "depression", "self_esteem",
    "sleep_disturbance"
], "gpa", "survey")
""")

code(r"""print("--- addiction.csv (classificação: afeta desempenho?) ---")
df_a = d.dropna(subset=["affects_academic", "social_media_hours",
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
    imp = pd.DataFrame({"Feature": feats, "Importância": clf.feature_importances_})
    imp = imp.sort_values("Importância", ascending=False)
    print(f"  Acurácia={acc:.4f}  CV={cv:.4f}  N={len(df_a):,}")
    display(imp.style.format({"Importância": "{:.4f}"}).bar(subset="Importância", color="#ed7d31"))
""")

code(r"""fig, axes = plt.subplots(1, 3, figsize=(16, 5))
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
    imp_rf, _ = treinar_rf(df_ds, avail, "gpa", nome)
    if imp_rf is not None:
        sns.barplot(data=imp_rf.head(8), x="Importância", y="Feature", palette="viridis", ax=ax)
        ax.set_title(f"{nome}")
plt.tight_layout()
plt.savefig(f"{OUT}/rf_importancia_comparativo.png", dpi=150)
plt.show()
""")

# ===========================================================================
# 6. MEDIAÇÃO
# ===========================================================================
md(r"""## 6. Análise de Mediação (Caminhos Indiretos)

A mediação testa se o efeito de uma variável X sobre Y ocorre **através** de uma variável M (mediadora). Usamos `pingouin.mediation_analysis` com bootstrapping (500 amostras) para estimar os efeitos indiretos.

**Interpretação dos caminhos:**
- **Total**: efeito de X em Y (sem mediador)
- **Direto**: efeito de X em Y controlando por M
- **Indireto**: efeito de X em Y através de M (produto a×b)
- Mediação é significativa se o IC95% do indireto não incluir zero
""")

code(r"""print("--- addiction: Avg_Daily_Usage → Mental_Health → Affects_Academic ---")
df_a = d.dropna(subset=["social_media_hours", "mental_health_score", "affects_academic"])
if len(df_a) > 100:
    try:
        med = pg.mediation_analysis(data=df_a, x="social_media_hours",
                                     m="mental_health_score",
                                     y="affects_academic", n_boot=500)
        display(med)
        med.to_csv(f"{OUT}/medicao_addiction.csv", index=False)
    except Exception as e:
        print(f"  Erro: {e}")
""")

code(r"""print("--- habits: social_media → mental_stress → GPA ---")
df_h = h.dropna(subset=["social_media_hours", "mental_stress", "gpa"])
if len(df_h) > 100:
    try:
        med = pg.mediation_analysis(data=df_h, x="social_media_hours",
                                     m="mental_stress", y="gpa", n_boot=500)
        display(med)
        med.to_csv(f"{OUT}/medicao_habits_stress.csv", index=False)
    except Exception as e:
        print(f"  Erro: {e}")

print("\n--- habits: social_media → sleep → GPA ---")
df_hs = h.dropna(subset=["social_media_hours", "sleep_hours", "gpa"])
if len(df_hs) > 100:
    try:
        med = pg.mediation_analysis(data=df_hs, x="social_media_hours",
                                     m="sleep_hours", y="gpa", n_boot=500)
        display(med)
        med.to_csv(f"{OUT}/medicao_habits_sono.csv", index=False)
    except Exception as e:
        print(f"  Erro: {e}")

print("\n--- habits: screen_time → mental_stress → GPA ---")
if len(df_h) > 100:
    try:
        med = pg.mediation_analysis(data=df_h, x="screen_time",
                                     m="mental_stress", y="gpa", n_boot=500)
        display(med)
        med.to_csv(f"{OUT}/medicao_habits_tela_stress.csv", index=False)
    except Exception as e:
        print(f"  Erro: {e}")
""")

# ===========================================================================
# 7. ANOVAS
# ===========================================================================
md(r"""## 7. ANOVAs — Diferenças entre Grupos

ANOVA (Analysis of Variance) testa se as médias de GPA diferem significativamente entre categorias de variáveis demográficas e comportamentais. Usamos ANOVAs individuais por dataset explorando as variáveis categóricas disponíveis.
""")

code(r"""def roda_anova(df, cat, val, nome):
    g = df.dropna(subset=[cat, val])
    if len(g) < 20: return
    cats_v = [g[g[cat] == c][val].values for c in g[cat].unique() if len(g[g[cat]==c]) >= 5]
    if len(cats_v) < 2: return
    f, p = stats.f_oneway(*cats_v)
    sig = "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else "ns"
    means = {c: f"{g[g[cat]==c][val].mean():.3f}" for c in g[cat].unique() if len(g[g[cat]==c]) >= 5}
    print(f"  {nome:35s} F={f:.2f}  p={p:.5f} {sig}  |  {means}")

print("--- habits.csv ---")
roda_anova(h, "gender", "gpa", "Genero")
roda_anova(h, "country", "gpa", "Pais")
roda_anova(h, "relationship", "gpa", "Relacionamento")
roda_anova(h, "internet_quality", "gpa", "Qualidade Internet")
roda_anova(h, "part_time", "gpa", "Trabalho Meio-Periodo")
roda_anova(h, "income_level", "gpa", "Renda Familiar")
roda_anova(h, "note_method", "gpa", "Metodo Anotacao")
roda_anova(h, "ai_tool", "gpa", "Ferramenta IA")

print("\n--- addiction.csv ---")
roda_anova(d, "gender", "addicted_score", "Genero (addiction)")
roda_anova(d, "academic_level", "addicted_score", "Nivel Academico")
roda_anova(d, "country", "addicted_score", "Pais (addiction)")
roda_anova(d, "platform", "addicted_score", "Plataforma")
roda_anova(d, "relationship", "addicted_score", "Relacionamento (add)")

print("\n--- students.csv ---")
roda_anova(st, "gender", "gpa", "Genero (students)")
roda_anova(st, "program", "gpa", "Programa")
roda_anova(st, "scholarship", "gpa", "Bolsa")
roda_anova(st, "transportation", "gpa", "Transporte")
roda_anova(st, "relationship", "gpa", "Relacionamento (std)")
roda_anova(st, "health_issues", "gpa", "Problemas Saude")
roda_anova(st, "learning_mode", "gpa", "Modo Aprendizado")
roda_anova(st, "co_curricular", "gpa", "Ativ. Co-curriculares")

print("\n--- survey.csv ---")
roda_anova(sv, "gender", "gpa", "Genero (survey)")
roda_anova(sv, "residence", "gpa", "Residencia")
roda_anova(sv, "platform", "gpa", "Plataforma")
roda_anova(sv, "period_day", "gpa", "Periodo Uso")
roda_anova(sv, "physical_activity", "gpa", "Ativ. Fisica")

print("\n--- university.csv ---")
roda_anova(u, "gender", "gpa", "Genero (uni)")
roda_anova(u, "major", "gpa", "Curso")
""")

# ===========================================================================
# 8. DATASET COMBINADO
# ===========================================================================
md(r"""## 8. Dataset Combinado e Regressão Global

Combinamos todos os 5 datasets em uma base unificada (~17K registros) para:
1. **OLS Global**: estimar o efeito líquido de redes sociais e horas de estudo no GPA, controlando por dataset
2. **Forest Plot**: visualizar o coeficiente β de redes sociais → GPA em cada dataset com IC 95%
3. **Matriz de Correlação**: visão integrada das relações entre variáveis numéricas
""")

code(r"""cols_comuns = [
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

df_all.to_csv(f"{OUT}/dataset_combined.csv", index=False)
print(f"Dataset combinado: {len(df_all):,} linhas")
print(f"Distribuição:\n{df_all['dataset'].value_counts().to_string()}")

df_ols = df_all[["gpa", "social_media_hours", "study_hours", "dataset"]].dropna()
df_ols = pd.get_dummies(df_ols, columns=["dataset"], drop_first=True)
X = sm.add_constant(df_ols.drop(columns=["gpa"]))
y = df_ols["gpa"]
model = sm.OLS(y, X.astype(float)).fit()
print(f"\nOLS Global — R² = {model.rsquared:.4f}")
print("Coeficientes:")
display(pd.DataFrame({
    "Variável": model.params.index,
    "Coeficiente": model.params.values,
    "p-valor": model.pvalues.values
}).style.format({"Coeficiente": "{:.4f}", "p-valor": "{:.6f}"}))
""")

code(r"""print("Efeito de social_media_hours no GPA por dataset:")
ds_effects = []
for nome in datasets:
    sub = datasets[nome].dropna(subset=["gpa", "social_media_hours"])
    if len(sub) > 50:
        slope, _, r_val, p_val, se = stats.linregress(sub["social_media_hours"], sub["gpa"])
        ds_effects.append({"dataset": nome, "beta": slope,
                           "ci_low": slope-1.96*se, "ci_high": slope+1.96*se,
                           "r": r_val, "p": p_val, "N": len(sub)})
        sig = "*" if p_val < 0.05 else ""
        print(f"  {nome:15s} β={slope:.4f}{sig}  r={r_val:.4f}  p={p_val:.5f}  N={len(sub)}")

if ds_effects:
    df_eff = pd.DataFrame(ds_effects)
    plt.figure(figsize=(8, 4))
    plt.errorbar(df_eff["beta"], df_eff["dataset"],
                 xerr=[df_eff["beta"]-df_eff["ci_low"],
                       df_eff["ci_high"]-df_eff["beta"]],
                 fmt="o", capsize=5, capthick=2, markersize=10)
    plt.axvline(0, color="red", ls="--", alpha=0.5)
    plt.xlabel("β (Horas Redes → GPA)")
    plt.title("Efeito das Redes no GPA por Dataset (IC 95%)")
    for _, r in df_eff.iterrows():
        plt.text(r["beta"], r["dataset"],
                 f"  β={r['beta']:.3f}{'*' if r['p']<0.05 else ''}", va="center")
    plt.tight_layout()
    plt.savefig(f"{OUT}/combined_forest_plot.png", dpi=150)
    plt.show()
""")

code(r"""corr_cols = [c for c in ["gpa", "social_media_hours", "study_hours", "attendance",
                          "sleep_hours", "gaming_hours", "screen_time"]
             if c in df_all.columns and df_all[c].nunique() > 1]
corr_all = df_all[corr_cols].corr(method="spearman")
plt.figure(figsize=(9, 7))
sns.heatmap(corr_all, annot=True, cmap="coolwarm", fmt=".2f", linewidths=0.5)
plt.title("Correlação (Spearman) — Dataset Combinado")
plt.tight_layout()
plt.savefig(f"{OUT}/combined_corr_matrix.png", dpi=150)
plt.show()
""")

# ===========================================================================
# 9. CLUSTERIZAÇÃO
# ===========================================================================
md(r"""## 9. Clusterização — Perfis de Estudantes (habits.csv)

K-means clustering para identificar perfis comportamentais de estudantes com base em seus hábitos digitais, estudo e saúde mental. O dataset habits (N=10.000) é o mais rico para esta análise.

**Features utilizadas**: social_media_hours, gaming_hours, screen_time, study_hours, attendance, sleep_hours, mental_stress, gpa

**Método Elbow** para determinar o número ótimo de clusters (K=4).
""")

code(r"""feats_cluster = ["social_media_hours", "gaming_hours", "screen_time",
                 "study_hours", "attendance", "sleep_hours",
                 "mental_stress", "gpa"]

df_cl = h[feats_cluster].dropna().copy()
print(f"Amostras para clusterização: {len(df_cl):,}")

scaler = StandardScaler()
X_cl = scaler.fit_transform(df_cl)

inertias = []
for k in range(2, 11):
    km = KMeans(n_clusters=k, random_state=42, n_init=10)
    km.fit(X_cl)
    inertias.append(km.inertia_)

plt.figure(figsize=(8, 4))
plt.plot(range(2, 11), inertias, "bo-")
plt.axvline(x=4, color="red", ls="--", alpha=0.5, label="K=4 (escolhido)")
plt.xlabel("K"); plt.ylabel("Inércia")
plt.title("Método Elbow — habits.csv")
plt.legend()
plt.tight_layout()
plt.savefig(f"{OUT}/cluster_elbow.png", dpi=150)
plt.show()
""")

code(r"""k = 4
km = KMeans(n_clusters=k, random_state=42, n_init=10)
df_cl["cluster"] = km.fit_predict(X_cl)

cent = pd.DataFrame(scaler.inverse_transform(km.cluster_centers_), columns=feats_cluster)
cent.index.name = "cluster"
print("Centróides dos clusters (valores originais):")
display(cent.round(2))

profile = df_cl.groupby("cluster")[feats_cluster].mean().round(3)
counts = df_cl["cluster"].value_counts().sort_index()
profile["N"] = counts.values
profile["%"] = (counts.values / len(df_cl) * 100).round(1)
print("\nPerfil completo dos clusters:")
display(profile)

nomes_cl = {}
for c in range(k):
    row = cent.loc[c]
    parts = [f"Cluster {c}"]
    if row["gpa"] == cent["gpa"].max(): parts.append("Melhor GPA")
    elif row["gpa"] == cent["gpa"].min(): parts.append("Critico")
    if row["social_media_hours"] == cent["social_media_hours"].max(): parts.append("Mais Redes")
    if row["study_hours"] == cent["study_hours"].max(): parts.append("Mais Estudo")
    if row["mental_stress"] == cent["mental_stress"].max(): parts.append("Estressado")
    nomes_cl[c] = " | ".join(parts)

print("\nNomes dos clusters:")
for c in range(k):
    print(f"  {nomes_cl[c]}: N={profile.loc[c, 'N']:.0f} ({profile.loc[c, '%']}%)")
""")

code(r"""plt.figure(figsize=(10, 6))
cores = ["#e74c3c","#3498db","#2ecc71","#f39c12"]
for c in range(k):
    sub = df_cl[df_cl["cluster"] == c].sample(n=min(2000, len(df_cl[df_cl["cluster"]==c])))
    plt.scatter(sub["social_media_hours"], sub["study_hours"],
                c=cores[c], label=nomes_cl.get(c, f"Cluster {c}"), alpha=0.3, s=10)
    # Destacar centroide
    plt.scatter(cent.loc[c, "social_media_hours"],
                cent.loc[c, "study_hours"],
                c=cores[c], edgecolors="black", linewidths=2, s=250,
                marker="X", zorder=10)
    plt.text(cent.loc[c, "social_media_hours"] + 0.3,
             cent.loc[c, "study_hours"],
             nomes_cl.get(c, f"Cluster {c}"), fontsize=9, fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.2", facecolor="white", alpha=0.8))
plt.xlabel("Horas Redes Sociais")
plt.ylabel("Horas Estudo")
plt.title("Clusters: Redes vs Estudo (habits) — Centroides destacados")
plt.tight_layout()
plt.savefig(f"{OUT}/cluster_scatter.png", dpi=150)
plt.show()
""")

code(r"""plt.figure(figsize=(10, 5))
sns.boxplot(data=df_cl, x="cluster", y="gpa", palette="Set2")
means_c = df_cl.groupby("cluster")["gpa"].mean()
for i, m in means_c.items():
    plt.plot(i, m, "D", color="darkred", markersize=10, zorder=5)
plt.title("GPA por Cluster")
plt.xlabel("Cluster")
plt.ylabel("GPA (0-4)")
plt.tight_layout()
plt.savefig(f"{OUT}/cluster_gpa.png", dpi=150)
plt.show()
""")

code(r"""fig, axes = plt.subplots(1, k, figsize=(16, 4), subplot_kw={"polar": True})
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
plt.savefig(f"{OUT}/cluster_radar.png", dpi=150)
plt.show()
""")

# ===========================================================================
# 10. CONCLUSÕES
# ===========================================================================
md(r"""## 10. Conclusões e Insights

### Sumário dos Principais Achados

#### Impacto Direto (Random Forest)
| Dataset | R² | Fator #1 | Fator #2 | Fator #3 |
|---------|:--:|:--------:|:--------:|:--------:|
| habits (GPA) | **0.73** | attendance (41%) | study_hours (27%) | mental_stress (7%) |
| university | **0.94** | previous_gpa (80%) | attendance (11%) | study_hours (7%) |
| habits (final_exam) | **0.48** | study_hours (48%) | attendance (12%) | mental_stress (9%) |
| students | -0.42 | attendance (25%) | study_hours (23%) | social_media (20%) |
| survey | -0.20 | attendance (26%) | social_media (19%) | study_hours (19%) |

> **Redes sociais, gaming e screen_time têm importância baixa como preditores diretos** — o maior impacto vem de hábitos de estudo, frequência e concentração. Isso não significa que não impactam: o efeito é predominantemente **indireto**.

#### Impacto Indireto (Mediação)
| Caminho | Dataset | Efeito Indireto | Interpretação |
|---------|---------|:--------------:|---------------|
| Redes → **Saúde Mental** → Impacto | addiction | **+0.24** ✅ | Mediação total: horas afetam saúde mental, que afeta desempenho |
| Redes → **Estresse** → GPA | habits | **-0.025** ✅ | Mais redes → mais estresse → GPA menor (mediação parcial) |
| Tela → **Estresse** → GPA | habits | **-0.017** ✅ | Mesmo padrão com tempo total de tela |
| Redes → **Sono** → GPA | habits | +0.002 ✅ | Efeito pequeno: redes aumentam levemente sono, que melhora GPA |

#### Perfis de Estudantes (Clusterização)
| Cluster | GPA | Redes | Estudo | Estresse | % |
|---------|:---:|:-----:|:------:|:--------:|:-:|
| 🔴 **Crítico** | 3.07 | 4.08h | 2.16h | 4.90 | 18% |
| 🔵 **Estudioso** | 3.81 | 3.79h | 4.43h | 4.62 | 30% |
| 🟢 **Equilibrado** | 3.40 | 1.96h | 2.29h | 3.75 | 22% |
| 🟡 **Top Performance** | **3.92** | **1.62h** | **4.28h** | **3.19** | 30% |

> O cluster de **melhor desempenho** tem **menos redes sociais** (1.62h vs 4.08h do crítico), **mais horas de estudo** (4.28h), **maior frequência** (97.5%) e **menor estresse** (3.19).

#### ANOVAs Significativas
- **addiction**: nível acadêmico (p<0.001), país (p<0.001), plataforma (p<0.001)
- **habits**: ferramenta de IA (p=0.02)
- **survey**: residência (p=0.01), período do dia (p=0.04)
- **students**: nenhuma significativa para CGPA
- **university**: nenhuma significativa

### Implicações para o Artigo

1. **O efeito das redes sociais no GPA é mais indireto que direto** — a mediação por estresse e saúde mental é o mecanismo principal
2. **Frequência (attendance) é o preditor mais consistente** em todos os datasets
3. **Estudantes podem ser segmentados em 4 perfis** com comportamentos digitais e acadêmicos distintos
4. **Estudantes de melhor desempenho gastam ~60% menos tempo em redes sociais** que os de pior desempenho

### Arquivos Gerados

```
eda_gpa_distrib.png         — Distribuição de GPA por dataset
eda_corr_*.png              — Matrizes de correlação por dataset
rf_importancia_comparativo.png — Comparativo RF entre datasets
medicao_*.csv               — Resultados de mediação
combined_forest_plot.png    — Forest plot do efeito de redes
combined_corr_matrix.png    — Matriz de correlação combinada
cluster_elbow.png           — Método Elbow
cluster_scatter.png         — Scatter Redes vs Estudo por cluster
cluster_gpa.png             — GPA por cluster
cluster_radar.png           — Perfil dos clusters (radar)
dataset_combined.csv        — Dataset unificado (17K linhas)
```
""")

# ===========================================================================
# FINALIZAR
# ===========================================================================
OUT_NB = "/media/nnmoc/Data/DSC/artigo/op_analise_v2"
nb.cells = cells
path = f"{OUT_NB}/artigo_analise_v2.ipynb"
with open(path, "w", encoding="utf-8") as f:
    nbf.write(nb, f)
print(f"Notebook gerado: {path}")
print(f"Total de células: {len(cells)} ({sum(1 for c in cells if c.cell_type == 'markdown')} markdown + {sum(1 for c in cells if c.cell_type == 'code')} code)")
