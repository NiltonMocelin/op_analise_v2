import warnings
warnings.filterwarnings("ignore")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

sns.set_theme(style="whitegrid")
plt.rcParams["figure.dpi"] = 120
plt.rcParams["font.size"] = 11

OUTPUT_DIR = "/media/nnmoc/Data/DSC/artigo/op_analise"

print("Carregando dataset combinado...")
df = pd.read_csv(f"{OUTPUT_DIR}/dataset_combined.csv")
print(f"Dataset: {len(df):,} linhas, {len(df.columns)} colunas")

# =============================================================================
# 1. CLUSTERING GLOBAL (features comuns)
# =============================================================================
print("\n" + "=" * 70)
print("CLUSTERING GLOBAL — FEATURES COMUNS AOS 3 DATASETS")
print("=" * 70)

features_global = [
    "social_media_hours", "study_hours", "attendance",
    "physical_activity_hours", "gpa"
]

df_clust = df[features_global].dropna().copy()
print(f"Amostras com todas as features: {len(df_clust):,}")

scaler = StandardScaler()
X_scaled = scaler.fit_transform(df_clust)

# Elbow method
inertias = []
K_range = range(2, 11)
for k in K_range:
    km = KMeans(n_clusters=k, random_state=42, n_init=10)
    km.fit(X_scaled)
    inertias.append(km.inertia_)

fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(K_range, inertias, "bo-")
ax.axvline(x=4, color="red", ls="--", alpha=0.5, label="K=4 escolhido")
ax.set_xlabel("Número de Clusters (K)")
ax.set_ylabel("Inércia")
ax.set_title("Método Elbow para K-means (Global)")
ax.legend()
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/cluster_elbow_global.png")
plt.close()
print("  elbow_global.png")

# K=4
k_global = 4
km_global = KMeans(n_clusters=k_global, random_state=42, n_init=10)
df_clust["cluster"] = km_global.fit_predict(X_scaled)

# Profile
print("\nPerfil dos clusters (médias das features normalizadas):")
centroids = pd.DataFrame(
    scaler.inverse_transform(km_global.cluster_centers_),
    columns=features_global
)
centroids.index.name = "cluster"
print(centroids.round(2).to_string())

# Média das variáveis originais por cluster
profile = df_clust.groupby("cluster")[features_global].mean().round(3)
counts = df_clust["cluster"].value_counts().sort_index()
profile["N"] = counts.values
profile["%"] = (counts.values / len(df_clust) * 100).round(1)
print(f"\nPerfil detalhado por cluster:")
print(profile.to_string())

# Nomear clusters
cluster_names = {}
for c in range(k_global):
    row = centroids.loc[c]
    nome = f"Cluster {c}"
    if row["gpa"] == centroids["gpa"].max():
        nome += " (Alto Desempenho)"
    elif row["gpa"] == centroids["gpa"].min():
        nome += " (Baixo Desempenho)"
    if row["social_media_hours"] == centroids["social_media_hours"].max():
        nome += " · Muitas Redes"
    elif row["social_media_hours"] == centroids["social_media_hours"].min():
        nome += " · Poucas Redes"
    if row["study_hours"] == centroids["study_hours"].max():
        nome += " · Muito Estudo"
    cluster_names[c] = nome

# Radar chart
fig, axes = plt.subplots(1, 4, figsize=(16, 4), subplot_kw={"polar": True})
angles = np.linspace(0, 2 * np.pi, len(features_global), endpoint=False).tolist()
angles += angles[:1]

for idx, c in enumerate(range(k_global)):
    values = scaler.inverse_transform(km_global.cluster_centers_)[c].tolist()
    values += values[:1]
    axes[idx].plot(angles, values, "o-", linewidth=2)
    axes[idx].fill(angles, values, alpha=0.25)
    axes[idx].set_xticks(angles[:-1])
    axes[idx].set_xticklabels(features_global, fontsize=9)
    axes[idx].set_title(cluster_names.get(c, f"Cluster {c}"), fontsize=10, fontweight="bold")
    axes[idx].set_ylim(0, max(values) * 1.3)

plt.suptitle("Perfil dos Clusters (Valores Absolutos)", fontweight="bold")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/cluster_radar_global.png")
plt.close()
print("  cluster_radar_global.png")

# Scatter: social_media vs study_hours colorido por cluster
fig, ax = plt.subplots(figsize=(10, 6))
cores = ["#e74c3c", "#3498db", "#2ecc71", "#f39c12", "#9b59b6", "#1abc9c"]
for c in range(k_global):
    sub = df_clust[df_clust["cluster"] == c].sample(n=min(5000, len(df_clust[df_clust["cluster"]==c])), random_state=42)
    ax.scatter(sub["social_media_hours"], sub["study_hours"],
               c=cores[c % len(cores)], label=cluster_names.get(c, f"Cluster {c}"),
               alpha=0.4, s=10, edgecolors="none")
ax.set_xlabel("Horas em Redes Sociais")
ax.set_ylabel("Horas de Estudo")
ax.set_title("Clusters: Redes Sociais vs Horas de Estudo")
ax.legend(fontsize=8, loc="upper right")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/cluster_scatter_global.png")
plt.close()
print("  cluster_scatter_global.png")

# GPA por cluster
fig, ax = plt.subplots(figsize=(10, 5))
order = sorted(df_clust["cluster"].unique())
sns.boxplot(data=df_clust, x="cluster", y="gpa", palette="Set2", ax=ax, order=order)
sns.stripplot(data=df_clust.sample(n=3000, random_state=42),
              x="cluster", y="gpa", color="black", alpha=0.15, size=2, ax=ax, order=order)
means = df_clust.groupby("cluster")["gpa"].mean()
for i, m in means.items():
    ax.plot(i, m, "D", color="darkred", markersize=10, zorder=5)
ax.set_title("Distribuição de GPA por Cluster")
ax.set_xlabel("Cluster")
ax.set_ylabel("GPA (0-4)")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/cluster_gpa_global.png")
plt.close()
print("  cluster_gpa_global.png")

# =============================================================================
# 2. CLUSTERING COLLEGE-ONLY (com procrastinação, concentração)
# =============================================================================
print("\n" + "=" * 70)
print("CLUSTERING COLLEGE-ONLY (COM PROCRASTINAÇÃO + CONCENTRAÇÃO)")
print("=" * 70)

features_college = [
    "social_media_hours", "study_hours", "attendance",
    "gaming_hours", "procrastination", "concentration",
    "stress", "phone_unlocks", "sleep_hours_real",
    "physical_activity_hours", "gpa"
]

df_coll = df[df["dataset"] == "college"][features_college].dropna().sample(n=100000, random_state=42)
print(f"Amostras: {len(df_coll):,}")

X_coll = StandardScaler().fit_transform(df_coll)

# Elbow
inertias_c = []
for k in K_range:
    km = KMeans(n_clusters=k, random_state=42, n_init=10)
    km.fit(X_coll)
    inertias_c.append(km.inertia_)

fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(K_range, inertias_c, "bo-")
ax.axvline(x=5, color="red", ls="--", alpha=0.5, label="K=5 escolhido")
ax.set_xlabel("K")
ax.set_ylabel("Inércia")
ax.set_title("Elbow (College-only)")
ax.legend()
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/cluster_elbow_college.png")
plt.close()
print("  elbow_college.png")

# K=5
k_coll = 5
km_coll = KMeans(n_clusters=k_coll, random_state=42, n_init=10)
df_coll["cluster"] = km_coll.fit_predict(X_coll)

scaler_c = StandardScaler()
scaler_c.fit(df_coll[features_college])
centroids_c = pd.DataFrame(
    scaler_c.inverse_transform(km_coll.cluster_centers_),
    columns=features_college
)
centroids_c.index.name = "cluster"

profile_c = df_coll.groupby("cluster")[features_college].mean().round(3)
counts_c = df_coll["cluster"].value_counts().sort_index()
profile_c["N"] = counts_c.values
profile_c["%"] = (counts_c.values / len(df_coll) * 100).round(1)
print(f"\nPerfil dos clusters (médias):")
print(profile_c.to_string())

# Nomear
coll_names = {}
for c in range(k_coll):
    row = centroids_c.loc[c]
    parts = [f"Cluster {c}"]
    if row["gpa"] == centroids_c["gpa"].max():
        parts.append("🏆 Top")
    elif row["gpa"] == centroids_c["gpa"].min():
        parts.append("⚠️ Crítico")
    if row["procrastination"] == centroids_c["procrastination"].max():
        parts.append("Procrastina")
    if row["concentration"] == centroids_c["concentration"].max():
        parts.append("Focado")
    if row["social_media_hours"] == centroids_c["social_media_hours"].max():
        parts.append("Viciado Redes")
    coll_names[c] = "·".join(parts)

# Radar
fig, axes = plt.subplots(2, 3, figsize=(18, 10), subplot_kw={"polar": True})
axes_flat = axes.flatten()
for idx in range(k_coll):
    ax = axes_flat[idx]
    values = scaler_c.inverse_transform(km_coll.cluster_centers_)[idx].tolist()
    vals_norm = (np.array(values) - df_coll[features_college].mean()) / df_coll[features_college].std()
    vals_norm = vals_norm.tolist() + vals_norm[:1].tolist()
    angles = np.linspace(0, 2*np.pi, len(features_college), endpoint=False).tolist() + [0]
    ax.plot(angles, vals_norm, "o-", linewidth=2)
    ax.fill(angles, vals_norm, alpha=0.25)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(features_college, fontsize=8, rotation=45)
    ax.set_title(coll_names.get(c, f"Cluster {c}"), fontsize=10, fontweight="bold")
    ax.set_ylim(-2, 2)
for idx in range(k_coll, len(axes_flat)):
    axes_flat[idx].axis("off")
plt.suptitle("Perfil dos Clusters College-only (Z-scores)", fontweight="bold", fontsize=13)
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/cluster_radar_college.png")
plt.close()
print("  cluster_radar_college.png")

# Heatmap dos clusters
plt.figure(figsize=(12, 8))
sns.heatmap(centroids_c.round(2), annot=True, cmap="YlOrRd", fmt=".1f",
            linewidths=1, cbar_kws={"label": "Valor médio"})
plt.title("Mapa de Calor: Perfil dos Clusters College (valores absolutos)", fontsize=13)
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/cluster_heatmap_college.png")
plt.close()
print("  cluster_heatmap_college.png")

# GPA por cluster (college)
fig, ax = plt.subplots(figsize=(12, 5))
order_c = sorted(df_coll["cluster"].unique())
pal = [cores[i % len(cores)] for i in order_c]
sns.boxplot(data=df_coll, x="cluster", y="gpa", palette=pal, ax=ax, order=order_c)
sns.stripplot(data=df_coll.sample(n=5000, random_state=42),
              x="cluster", y="gpa", color="black", alpha=0.1, size=2, ax=ax, order=order_c)
means_c = df_coll.groupby("cluster")["gpa"].mean()
for i, m in means_c.items():
    ax.plot(i, m, "D", color="darkred", markersize=10, zorder=5)
ax.set_title("GPA por Cluster (College)", fontsize=13)
ax.set_xlabel("Cluster")
ax.set_ylabel("GPA (0-4)")
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/cluster_gpa_college.png")
plt.close()
print("  cluster_gpa_college.png")

# =============================================================================
# 3. TABELA RESUMO
# =============================================================================
print("\n" + "=" * 70)
print("RESUMO DOS CLUSTERS — GLOBAL")
print("=" * 70)
for c in range(k_global):
    print(f"\n{cluster_names[c]}:")
    row = centroids.loc[c]
    for feat in features_global:
        print(f"  {feat}: {row[feat]:.2f}")
    print(f"  N: {profile.loc[c, 'N']} ({profile.loc[c, '%']}%)")

print("\n" + "=" * 70)
print("RESUMO DOS CLUSTERS — COLLEGE")
print("=" * 70)
for c in range(k_coll):
    print(f"\n{coll_names[c]}:")
    row = centroids_c.loc[c]
    for feat in features_college[:6]:
        print(f"  {feat}: {row[feat]:.2f}")
    print(f"  GPA: {row['gpa']:.3f}")
    print(f"  N: {profile_c.loc[c, 'N']} ({profile_c.loc[c, '%']}%)")

print("\n" + "=" * 70)
print("INTERPRETAÇÃO DOS PERFIS ENCONTRADOS")
print("=" * 70)
