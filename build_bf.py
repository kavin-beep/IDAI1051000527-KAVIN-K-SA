"""Builds and executes BlackFriday_Insights.ipynb (Summative: Stages 1-7; Stage 8 is app.py)."""
import sys
import nbformat as nbf
from nbclient import NotebookClient

REPO = sys.argv[1] if len(sys.argv) > 1 else ""   # "user/repo" once the GitHub repo exists

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# Beyond Discounts: Data-Driven Black Friday Sales Insights
### Mining the Future: Unlocking Business Intelligence with AI · Data Mining (Summative)
**Role:** Data Analyst, InsightMart Analytics · **Client:** a large retail chain, Black Friday mega sale

| Stage | What this notebook does |
|---|---|
| 1 | **Project scope**: goal, objectives, questions, columns and boundaries |
| 2 | **Cleaning & preprocessing**: missing values, encoding, scaling, duplicates, irrelevant data |
| 3 | **EDA**: who buys, what sells, relationships, with an *Observation / So what* under every chart |
| 4 | **Clustering**: K-Means on customers, k from the Elbow Method (checked with Silhouette), named segments |
| 5 | **Association rule mining**: Apriori, support / confidence / lift, combo-offer rules |
| 6 | **Anomaly detection**: Z-score and IQR (plus Isolation Forest) for unusually high spenders |
| 7 | **Insights & reporting**: answers to the brief's questions and recommendations |
| 8 | **Deployment**: `app.py` (Streamlit Cloud dashboard), in the same repository |

**How to run:** `Runtime → Run all` in Google Colab, or any Jupyter environment.
Every random step uses `RANDOM_STATE = 42`, so the results are the same on every run.
""")

# ------------------------------------------------------------------ Stage 0
md("# Setup")
code(f"""
!pip -q install mlxtend 2>/dev/null || true
""" if False else """
import importlib, subprocess, sys
if importlib.util.find_spec("mlxtend") is None:          # Colab does not ship mlxtend
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "mlxtend"], check=True)
""")
code(f"""
import os, warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import networkx as nx
from scipy import stats
from sklearn.preprocessing import MinMaxScaler, StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from mlxtend.frequent_patterns import apriori, association_rules

warnings.filterwarnings("ignore")
sns.set_theme(style="whitegrid", palette="deep")
plt.rcParams["figure.dpi"] = 110
pd.set_option("display.width", 160)
RANDOM_STATE = 42
os.makedirs("figures", exist_ok=True)
os.makedirs("outputs", exist_ok=True)

def save(name):
    plt.tight_layout()
    plt.savefig(f"figures/{{name}}.png", bbox_inches="tight")
    plt.show()

# Load the data: a local copy first, then the copy in this project's GitHub repo, so "Run all" works in Colab
REPO = "{REPO}"
DATA_SOURCES = ["data/train.csv", "train.csv"]
if REPO:
    DATA_SOURCES += [f"https://github.com/{{REPO}}/raw/main/data/train.csv",
                     f"https://raw.githubusercontent.com/{{REPO}}/main/data/train.csv"]
def load_data(sources):
    for src in sources:
        if not src.startswith("http") and not os.path.exists(src):
            continue
        try:
            data = pd.read_csv(src)
            print("Reading data from:", src)
            return data
        except Exception as e:
            print(f"Could not read {{src}}: {{type(e).__name__}}")
    raise FileNotFoundError("Dataset not found. Upload train.csv to the Colab Files panel.")

raw = load_data(DATA_SOURCES)
print(raw.shape)
raw.head()
""")

# ------------------------------------------------------------------ Stage 1
md("""
# Stage 1: Define the project scope

**Goal.** Understand how customers shop during the Black Friday sale (*who* buys *what*, *how much* they spend
and how that differs by demographic and product category) so the retailer can target marketing, design combo
offers and watch for unusual spending.

| # | Objective | Technique | Output |
|---|---|---|---|
| 1 | Identify shopping behaviours | EDA, statistical tests | Charts and answers by age, gender, city, occupation, category |
| 2 | Group customers into clusters | K-Means (Elbow Method) | Named segments with a marketing action each |
| 3 | Find product combinations bought together | Apriori association rules | Rules ranked by support, confidence and lift |
| 4 | Detect unusually big spenders | Z-score, IQR, Isolation Forest | Flagged customers and transactions with their profile |
| 5 | Share the insights | Streamlit Cloud app | Interactive dashboard |

**Questions this analysis must answer (from the brief)**
1. Which age group spends the most?
2. Which products are popular with men vs. women?
3. What type of buyers spend unusually high amounts?
4. Which product categories are bought together, and which combos should be offered?

**Stakeholders.** Marketing (segments, campaigns), merchandising (combos, stock), store and finance teams (anomalies).

**Boundaries and assumptions**
- One row = one customer buying one product during the sale. `Purchase` is the amount paid (already after any discount).
- The dataset has **no explicit discount or date column**, so "discount behaviour" is studied through what customers
  pay (average ticket size), and the analysis is a snapshot of the sale, not a time trend.
- Product categories are anonymised codes (1–20), so rules are reported as category numbers.
- Anomalies are *flagged for review*, not deleted. A big spender may be a valuable customer, not an error.
""")
code("""
# Columns and how each one is used
roles = pd.DataFrame({
    "Column": raw.columns,
    "Type": raw.dtypes.astype(str).values,
    "Unique values": [raw[c].nunique() for c in raw.columns],
    "Missing": raw.isna().sum().values,
    "Role in this project": [
        "Customer key: build customer profiles and shopping baskets",
        "Product key: count products (not used as a model feature)",
        "Demographic: spending by gender, encoded M=0 / F=1",
        "Demographic: 7 ordered bands, encoded 1-7",
        "Demographic: 21 masked occupation codes",
        "Demographic: city tier A / B / C",
        "Demographic: years in current city (0-4+)",
        "Demographic: 0 = single, 1 = married",
        "Main product category (always present)",
        "Secondary category tag (optional)",
        "Third category tag (optional)",
        "Target: amount spent on the item",
    ]})
roles
""")

# ------------------------------------------------------------------ Stage 2
md("""
# Stage 2: Data cleaning and preprocessing
Steps: (1) data quality report → (2) missing values → (3) duplicates and irrelevant data → (4) encoding →
(5) normalising purchase amounts → (6) final checks.
""")
code("""
df = raw.copy()
print("Rows:", len(df), "| Customers:", df.User_ID.nunique(), "| Products:", df.Product_ID.nunique())
print("\\nMissing values per column:")
miss = df.isna().sum().to_frame("Missing")
miss["%"] = (miss.Missing / len(df) * 100).round(1)
print(miss[miss.Missing > 0])
print("\\nPurchase summary:")
df.Purchase.describe().round(0)
""")
md("""
**Why are Product_Category_2 and Product_Category_3 missing?** A product can carry up to three category tags.
A blank means the product simply *has no second / third tag*. It is not a lost value.
Filling it with the mean or the most common category would invent tags that do not exist, so we:
- fill blanks with **0 = "no extra category"** (a real, meaningful value), and
- add flags `Has_Cat2` / `Has_Cat3`, so the information "this product has fewer tags" is kept.
""")
code("""
# Check: is a missing Cat3 always paired with a missing Cat2? (if Cat2 is empty, Cat3 should be too)
print("Rows with Cat3 but no Cat2:", ((df.Product_Category_2.isna()) & (df.Product_Category_3.notna())).sum())
print("Average purchase, products with / without a 2nd tag:",
      df.groupby(df.Product_Category_2.notna()).Purchase.mean().round(0).to_dict())

df["Has_Cat2"] = df.Product_Category_2.notna().astype(int)
df["Has_Cat3"] = df.Product_Category_3.notna().astype(int)
df[["Product_Category_2", "Product_Category_3"]] = df[["Product_Category_2", "Product_Category_3"]].fillna(0).astype(int)
print("Missing values left:", df.isna().sum().sum())
""")
code("""
# Duplicates and irrelevant data
print("Exact duplicate rows:", df.duplicated().sum())
print("Same customer + same product more than once:", df.duplicated(["User_ID", "Product_ID"]).sum())
print("Invalid purchases (<= 0):", (df.Purchase <= 0).sum())
print("Values outside the expected codes:")
print("  Occupation range:", df.Occupation.min(), "-", df.Occupation.max())
print("  Category 1 range:", df.Product_Category_1.min(), "-", df.Product_Category_1.max())
print("  Marital status values:", sorted(df.Marital_Status.unique()))
""")
md("""
- **No duplicates** and no customer bought the same product twice, so every row is a genuine, separate purchase.
- **No impossible values** (no zero or negative purchases, all codes in range).
- **Irrelevant data:** `Product_ID` has 3,631 values and carries no meaning as a number, so it is kept only to count
  products, not used as a model feature. `User_ID` is used to build customer-level profiles.
""")
code("""
# Encoding categorical data
AGE_MAP = {"0-17": 1, "18-25": 2, "26-35": 3, "36-45": 4, "46-50": 5, "51-55": 6, "55+": 7}   # ordered
df["Gender_Code"] = df.Gender.map({"M": 0, "F": 1})                                       # Male = 0, Female = 1
df["Age_Code"] = df.Age.map(AGE_MAP)
df["City_Code"] = df.City_Category.map({"A": 1, "B": 2, "C": 3})
df["Stay_Years"] = df.Stay_In_Current_City_Years.replace("4+", "4").astype(int)
df = pd.concat([df, pd.get_dummies(df.City_Category, prefix="City", dtype=int)], axis=1)  # one-hot for models

# Check the mappings
print(df.groupby("Age").Age_Code.first().to_dict())
print(df.groupby("Gender").Gender_Code.first().to_dict())
df[["Gender", "Gender_Code", "Age", "Age_Code", "City_Category", "City_Code", "Stay_In_Current_City_Years", "Stay_Years"]].head()
""")
md("""
| Column | Encoding | Why |
|---|---|---|
| Gender | M = 0, F = 1 | As set in the brief; binary |
| Age | 0–17 → 1, 18–25 → 2 … 55+ → 7 | Ordinal: keeps the natural order of age bands |
| City_Category | A = 1, B = 2, C = 3, plus one-hot columns | Code for charts; one-hot so models do not assume an order |
| Stay_In_Current_City_Years | "4+" → 4, then numbers | Keeps the order of years |
""")
code("""
# Normalise purchase amounts
df["Purchase_MinMax"] = MinMaxScaler().fit_transform(df[["Purchase"]])     # 0-1 scale
df["Purchase_Z"] = StandardScaler().fit_transform(df[["Purchase"]])        # mean 0, std 1 (used for outliers)

fig, ax = plt.subplots(1, 3, figsize=(15, 3.6))
sns.histplot(df.Purchase, bins=60, ax=ax[0]); ax[0].set_title("Purchase (original, $)")
sns.histplot(df.Purchase_MinMax, bins=60, ax=ax[1], color="tab:orange"); ax[1].set_title("Min-Max scaled (0-1)")
sns.histplot(df.Purchase_Z, bins=60, ax=ax[2], color="tab:green"); ax[2].set_title("Z-score scaled")
save("01_purchase_scaling")
print(df[["Purchase", "Purchase_MinMax", "Purchase_Z"]].describe().round(3).loc[["mean", "std", "min", "max"]])
""")
md("""
**Observation:** scaling changes the units, not the shape. The three histograms are identical in shape.
Purchases are **multi-peaked** (bumps near $7k, $11k, $16k and $19k) because different product categories have
different price points. **So what:** customers' spending depends heavily on *which* categories they buy, which is
why clustering and association rules are useful here. Original values are kept so results stay readable in dollars.
""")
code("""
# Customer-level table (one row per customer) used for clustering and anomaly detection
cust = df.groupby("User_ID").agg(
    Gender=("Gender", "first"), Gender_Code=("Gender_Code", "first"),
    Age=("Age", "first"), Age_Code=("Age_Code", "first"),
    Occupation=("Occupation", "first"), City_Category=("City_Category", "first"),
    Stay_Years=("Stay_Years", "first"), Marital_Status=("Marital_Status", "first"),
    Total_Spend=("Purchase", "sum"), Num_Purchases=("Purchase", "size"),
    Avg_Purchase=("Purchase", "mean"), Max_Purchase=("Purchase", "max"),
    Num_Categories=("Product_Category_1", "nunique"))
cust["Avg_Purchase"] = cust.Avg_Purchase.round(0)
print("Customers:", len(cust))
cust.describe().round(0)
""")
code("""
print("Clean dataset:", df.shape, "| missing values:", df.isna().sum().sum())
df.to_csv("outputs/black_friday_clean.csv.gz", index=False, compression="gzip")
print("Saved outputs/black_friday_clean.csv.gz")
""")

# ------------------------------------------------------------------ Stage 3
md("""
# Stage 3: Exploratory data analysis
Each chart is followed by **Observation** (what we see) and **So what** (what the retailer should do).
""")
md("## 3.1 Purchase by age and gender (histograms and box plots)")
code("""
age_order = list(AGE_MAP)
fig, ax = plt.subplots(2, 2, figsize=(15, 9))
sns.histplot(data=df, x="Purchase", hue="Gender", bins=60, element="step", stat="density", common_norm=False, ax=ax[0, 0])
ax[0, 0].set_title("Purchase distribution by gender")
sns.boxplot(data=df, x="Gender", y="Purchase", ax=ax[0, 1], showfliers=True)
ax[0, 1].set_title("Purchase by gender")
sns.boxplot(data=df, x="Age", y="Purchase", order=age_order, ax=ax[1, 0], color="tab:blue")
ax[1, 0].set_title("Purchase by age group")
by_age = df.groupby("Age").Purchase.agg(["sum", "mean"]).loc[age_order]
(by_age["sum"] / 1e6).plot.bar(ax=ax[1, 1], color="tab:purple")
ax[1, 1].set_title("Total spend by age group ($ millions)"); ax[1, 1].set_ylabel("$ millions")
for p in ax[1, 1].patches:
    ax[1, 1].annotate(f"{p.get_height():,.0f}", (p.get_x() + p.get_width() / 2, p.get_height()), ha="center", va="bottom")
save("02_age_gender")

g = df.groupby("Gender").Purchase.agg(["count", "mean", "median", "sum"]).round(0)
g["share_of_revenue_%"] = (g["sum"] / g["sum"].sum() * 100).round(1)
print(g)
t = stats.ttest_ind(df[df.Gender == "M"].Purchase, df[df.Gender == "F"].Purchase, equal_var=False)
print(f"\\nMen vs women average purchase: t-test p = {t.pvalue:.2e}")
by_age["share_%"] = (by_age["sum"] / by_age["sum"].sum() * 100).round(1)
print(by_age.round(0))
f = stats.f_oneway(*[df[df.Age == a].Purchase for a in age_order])
print(f"ANOVA across age groups: p = {f.pvalue:.2e}")
""")
md("""
**Observation:**
- Men make **75% of purchases and 77% of revenue**, and spend more per item ($9,438 vs $8,735, a significant difference).
- The **26–35** group brings in the most money (**40% of revenue**, $2.03 bn). It is the biggest group, not the highest spender per item.
- Per item, the **51–55** group spends the most ($9,535) and **0–17** the least ($8,933). The age differences per item are small (under 7%).

**So what:** the volume is in **men aged 26–35**, so the main campaigns should target them. Customers aged **51–55** are fewer but buy higher-value items,
so they are worth a premium-product campaign. Women spend less per item, so offers aimed at them (bundles, see Stage 5) can raise their basket value.
""")
md("## 3.2 Which product categories are most popular?")
code("""
cat = df.groupby("Product_Category_1").agg(Purchases=("Purchase", "size"), Revenue=("Purchase", "sum"),
                                          Avg_Purchase=("Purchase", "mean")).sort_values("Purchases", ascending=False)
cat["Revenue_share_%"] = (cat.Revenue / cat.Revenue.sum() * 100).round(1)
fig, ax = plt.subplots(1, 2, figsize=(16, 5))
cat.Purchases.plot.bar(ax=ax[0], color="tab:blue"); ax[0].set_title("Number of purchases by main category")
cat.sort_values("Revenue", ascending=False).Revenue.div(1e6).plot.bar(ax=ax[1], color="tab:green")
ax[1].set_title("Revenue by main category ($ millions)")
for a in ax: a.set_xlabel("Product_Category_1")
save("03_category_popularity")
cat.head(8).round(0)
""")
md("""
**Observation:** three categories dominate. **Categories 5, 1 and 8 make up 74% of all purchases.**
By revenue, **category 1 alone earns 38%**, because it is both popular and expensive (about $13.6k per item).
Category 5 is the most bought but cheap (about $6.2k), so it brings in less money.

**So what:** category 1 is the money-maker and should never run out of stock. Category 5 brings in footfall and is a natural
"add-on" to pair with category 1 in combos (Stage 5 tests this).
""")
md("## 3.3 Average purchase per category")
code("""
avg_cat = df.groupby("Product_Category_1").Purchase.mean().sort_values(ascending=False)
plt.figure(figsize=(14, 4.5))
ax = avg_cat.plot.bar(color=sns.color_palette("viridis", len(avg_cat)))
ax.axhline(df.Purchase.mean(), ls="--", color="red", label=f"Overall average ${df.Purchase.mean():,.0f}")
ax.set_title("Average purchase per main category"); ax.set_ylabel("$"); ax.legend()
save("04_avg_per_category")
avg_cat.round(0).to_frame("Average purchase ($)").T
""")
md("""
**Observation:** prices range from about **$20k (category 10)** down to **$37 (category 19)**. Categories 10, 7, 6, 9, 15, 16, 1 and 14 are premium
(above $13k); 4, 12, 13, 19 and 20 are low-price items.

**So what:** premium categories should be pushed to high-value segments. Low-price ones make good cheap add-ons at the checkout.
""")
md("## 3.4 Popular products: men vs. women")
code("""
share = pd.crosstab(df.Product_Category_1, df.Gender, normalize="columns") * 100
share["F_minus_M"] = share.F - share.M
fig, ax = plt.subplots(1, 2, figsize=(16, 5))
share[["M", "F"]].plot.bar(ax=ax[0]); ax[0].set_title("Share of each gender's purchases by category (%)")
share.F_minus_M.sort_values().plot.barh(ax=ax[1], color=np.where(share.F_minus_M.sort_values() > 0, "tab:pink", "tab:blue"))
ax[1].set_title("Female minus male share (percentage points)"); ax[1].axvline(0, color="black", lw=0.8)
save("05_gender_categories")
print("Top 3 categories for men:  ", share.M.sort_values(ascending=False).head(3).round(1).to_dict())
print("Top 3 categories for women:", share.F.sort_values(ascending=False).head(3).round(1).to_dict())
chi2 = stats.chi2_contingency(pd.crosstab(df.Product_Category_1, df.Gender))
print(f"Chi-square test (category choice depends on gender): p = {chi2.pvalue:.2e}")
""")
md("""
**Observation:** both genders mostly buy categories **5, 1 and 8**, but the mix differs (chi-square p < 0.001).
Women lean more towards **categories 5 and 8** (cheaper items), and men towards **category 1** (premium).
This explains why women's average purchase is lower.

**So what:** promote category 1 to men. For women, promote bundles that pair categories 5 and 8 with a premium item, to raise their spend per visit.
""")
md("## 3.5 Purchase vs. occupation and years in the city (scatter plots)")
code("""
sample = df.sample(20000, random_state=RANDOM_STATE)
occ = df.groupby("Occupation").Purchase.agg(["mean", "size"])
stay = df.groupby("Stay_In_Current_City_Years").Purchase.agg(["mean", "size"])
fig, ax = plt.subplots(1, 2, figsize=(16, 5))
ax[0].scatter(sample.Occupation + np.random.uniform(-0.3, 0.3, len(sample)), sample.Purchase, s=3, alpha=0.15)
ax[0].plot(occ.index, occ["mean"], "o-", color="red", label="Average")
ax[0].set_title("Purchase vs. Occupation (20k-row sample, jittered)"); ax[0].set_xlabel("Occupation code"); ax[0].legend()
ax[1].scatter(sample.Stay_Years + np.random.uniform(-0.3, 0.3, len(sample)), sample.Purchase, s=3, alpha=0.15, color="tab:green")
ax[1].plot(range(5), stay["mean"].values, "o-", color="red", label="Average")
ax[1].set_title("Purchase vs. years in current city"); ax[1].set_xticks(range(5)); ax[1].set_xticklabels(stay.index); ax[1].legend()
save("06_occupation_stay")
print("Occupation average purchase: min", occ["mean"].min().round(0), "| max", occ["mean"].max().round(0),
      "| spread", f"{(occ['mean'].max() / occ['mean'].min() - 1) * 100:.1f}%")
print("Stay-years average purchase:", stay["mean"].round(0).to_dict())
print("Correlation Purchase vs Occupation:", df.Purchase.corr(df.Occupation).round(3),
      "| vs Stay years:", df.Purchase.corr(df.Stay_Years).round(3))
""")
md("""
**Observation:** the clouds of points look the same for every occupation and every stay length. Averages differ by at most 14% with no
clear pattern, and the correlations are close to zero (r = 0.02 and 0.005).

**So what:** occupation and how long someone has lived in the city **do not predict spending**. Targeting should rely on age,
gender, city and, above all, *what customers buy* (categories, Stage 4–5), not on job type.
""")
md("## 3.6 City and marital status")
code("""
fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
c = df.groupby("City_Category").Purchase.agg(["mean", "sum"])
c["mean"].plot.bar(ax=ax[0], color="tab:orange"); ax[0].set_title("Average purchase by city"); ax[0].set_ylim(8500, 10000)
(c["sum"] / 1e9).plot.bar(ax=ax[1], color="tab:cyan"); ax[1].set_title("Total revenue by city ($ bn)")
m = df.groupby("Marital_Status").Purchase.mean()
m.index = ["Single", "Married"]; m.plot.bar(ax=ax[2], color="tab:gray"); ax[2].set_title("Average purchase by marital status")
ax[2].set_ylim(8500, 10000)
save("07_city_marital")
print(c.round(0))
print("City ANOVA p =", f"{stats.f_oneway(*[g.Purchase for _, g in df.groupby('City_Category')]).pvalue:.2e}")
print("Married vs single t-test p =", round(stats.ttest_ind(df[df.Marital_Status == 0].Purchase, df[df.Marital_Status == 1].Purchase).pvalue, 3))
""")
md("""
**Observation:** **city C customers spend the most per item** ($9,720 vs $8,911 in city A), while **city B brings the most total revenue**
(most shoppers). Married and single customers spend almost exactly the same.

**So what:** city B is the volume market and city C the higher-value market. Marital status is not useful for targeting.
""")
md("## 3.7 Correlation heatmap of key features")
code("""
num_cols = ["Purchase", "Gender_Code", "Age_Code", "Occupation", "City_Code", "Stay_Years", "Marital_Status",
            "Product_Category_1", "Product_Category_2", "Product_Category_3", "Has_Cat2", "Has_Cat3"]
corr = df[num_cols].corr()
plt.figure(figsize=(11, 8.5))
sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", center=0, square=True, cbar_kws={"shrink": 0.75})
plt.title("Correlation heatmap (transaction level)")
save("08_correlation")
print(corr.Purchase.drop("Purchase").sort_values(key=abs, ascending=False).round(3))
""")
md("""
**Observation:** purchase amount is linked mainly to the **product category** (Product_Category_1 r ≈ −0.34, Has_Cat3 r ≈ +0.31).
All demographic features correlate with purchase below 0.07. Age and marital status are related to each other (r ≈ 0.31), which is natural.

**So what:** *what* a customer buys matters far more than *who* they are. This is why the next stages segment customers by
their buying behaviour and mine which categories go together.
""")

# ------------------------------------------------------------------ Stage 4
md("""
# Stage 4: Clustering analysis (K-Means on customers)
We cluster **customers, not single transactions**: one row per customer (5,891 customers), because marketing targets people.

**Features** (as the brief suggests, Age, Occupation, Marital Status and Purchase, with "Purchase" described three ways):
`Age_Code`, `Occupation`, `Marital_Status`, `Total_Spend`, `Num_Purchases`, `Avg_Purchase`.
Total spend and number of purchases are very skewed (a few customers buy 1,000 items), so they are log-transformed,
and then all features are standardised, so no single feature dominates the distance.
""")
code("""
FEATURES = ["Age_Code", "Occupation", "Marital_Status", "Total_Spend", "Num_Purchases", "Avg_Purchase"]
X = cust[FEATURES].copy()
X["Total_Spend"] = np.log1p(X.Total_Spend)
X["Num_Purchases"] = np.log1p(X.Num_Purchases)
Xs = StandardScaler().fit_transform(X)

ks = range(2, 11)
inertia, sil = [], []
for k in ks:
    km = KMeans(n_clusters=k, n_init=10, random_state=RANDOM_STATE).fit(Xs)
    inertia.append(km.inertia_)
    sil.append(silhouette_score(Xs, km.labels_, sample_size=4000, random_state=RANDOM_STATE))

# Elbow point = the k furthest below the straight line joining the first and last points
# (both axes rescaled to 0-1 first, so k and inertia are comparable)
kx = (np.array(ks) - ks[0]) / (ks[-1] - ks[0])
iy = (np.array(inertia) - min(inertia)) / (max(inertia) - min(inertia))
dist = (1 - kx) - iy            # line from (0, 1) to (1, 0) is y = 1 - x
K = list(ks)[int(np.argmax(dist))]

fig, ax = plt.subplots(1, 2, figsize=(14, 4.5))
ax[0].plot(ks, inertia, "o-"); ax[0].axvline(K, ls="--", color="red", label=f"Elbow at k = {K}")
ax[0].set_title("Elbow Method (inertia)"); ax[0].set_xlabel("k"); ax[0].legend()
ax[1].plot(ks, sil, "o-", color="tab:green"); ax[1].axvline(K, ls="--", color="red")
ax[1].set_title("Silhouette score (higher = better separated)"); ax[1].set_xlabel("k")
save("09_elbow_silhouette")
print(pd.DataFrame({"k": ks, "inertia": np.round(inertia), "silhouette": np.round(sil, 3)}).to_string(index=False))
print("Chosen k (elbow):", K)
""")
code("""
kmeans = KMeans(n_clusters=K, n_init=20, random_state=RANDOM_STATE).fit(Xs)
cust["Cluster_ID"] = kmeans.labels_
prof = cust.groupby("Cluster_ID").agg(Customers=("Total_Spend", "size"), Avg_Total_Spend=("Total_Spend", "mean"),
                                       Avg_Num_Purchases=("Num_Purchases", "mean"), Avg_Ticket=("Avg_Purchase", "mean"),
                                       Avg_Age_Code=("Age_Code", "mean"), Married_pct=("Marital_Status", "mean"),
                                       Female_pct=("Gender_Code", "mean"), Avg_Occupation=("Occupation", "mean"))

# Name the clusters from their profile with fixed rules, so the names stay correct if the data changes:
#  highest average ticket            -> Big-Ticket Occasionals
#  the high-spend half of the rest   -> Premium Families (mostly married) / Premium Singles
#  the low-spend half of the rest    -> Budget Families (mostly married) / Discount Lovers (singles, lowest ticket)
names, left = {}, list(prof.index)
big_ticket = prof.Avg_Ticket.idxmax(); names[big_ticket] = "Big-Ticket Occasionals"; left.remove(big_ticket)
by_spend = sorted(left, key=lambda c: -prof.Avg_Total_Spend[c])
half = (len(by_spend) + 1) // 2
for group, (fam, single) in [(by_spend[:half], ("Premium Families", "Premium Singles")),
                              (by_spend[half:], ("Budget Families", "Discount Lovers"))]:
    for c in group:
        base = fam if prof.Married_pct[c] >= 0.5 else single
        names[c] = base if base not in names.values() else f"{base} {sum(v.startswith(base) for v in names.values()) + 1}"
cust["Segment"] = cust.Cluster_ID.map(names)
prof.insert(0, "Segment", prof.index.map(names))
prof["Revenue_share_%"] = cust.groupby("Cluster_ID").Total_Spend.sum() / cust.Total_Spend.sum() * 100
prof.sort_values("Avg_Total_Spend", ascending=False).round(2)
""")
code("""
pca = PCA(n_components=2, random_state=RANDOM_STATE).fit(Xs)
pc = pca.transform(Xs)
cust["PC1"], cust["PC2"] = pc[:, 0], pc[:, 1]
seg_order = prof.sort_values("Avg_Total_Spend", ascending=False).Segment.tolist()
fig, ax = plt.subplots(1, 2, figsize=(16, 6))
sns.scatterplot(data=cust, x="PC1", y="PC2", hue="Segment", hue_order=seg_order, s=12, alpha=0.6, ax=ax[0])
ax[0].set_title(f"Customer clusters on 2 principal components ({pca.explained_variance_ratio_.sum() * 100:.0f}% of variance)")
sns.scatterplot(data=cust, x="Num_Purchases", y="Avg_Purchase", hue="Segment", hue_order=seg_order, s=12, alpha=0.6, ax=ax[1])
ax[1].set_xscale("log"); ax[1].set_title("Clusters by number of purchases (log) vs average ticket")
save("10_clusters_scatter")
""")
code("""
fig, ax = plt.subplots(1, 3, figsize=(17, 4.5))
for a, col, t in zip(ax, ["Total_Spend", "Avg_Purchase", "Age_Code"], ["Total spend ($)", "Average ticket ($)", "Age band (1-7)"]):
    sns.boxplot(data=cust, x="Segment", y=col, order=seg_order, ax=a, showfliers=False)
    a.set_title(t); a.tick_params(axis="x", rotation=20); a.set_xlabel("")
save("11_cluster_profiles")
seg_cat = pd.crosstab(df.User_ID.map(cust.Segment), df.Product_Category_1, normalize="index") * 100
print("Share of each segment's purchases in the top categories (%):")
print(seg_cat[[1, 5, 8]].loc[seg_order].round(1))
""")
md("""
**Interpreting the 5 segments** (numbers from the profile table above):

| Segment | Customers | Who they are | Marketing action |
|---|---|---|---|
| **Premium Singles** | 1,331 | Single, about 187 purchases each, $1.69 m average spend: **44% of all revenue** | Loyalty programme, early access to deals, wide multi-category bundles |
| **Premium Families** | 1,087 | Married, slightly older, about 168 purchases each, $1.54 m: **33% of revenue** | Family bundles and household combos; loyalty rewards |
| **Big-Ticket Occasionals** | 921 | Only about 46 purchases, but the **highest average ticket ($12.3k)**; 46% of their items are premium category 1 | Premium launches and high-end bundles; follow-ups to bring them back |
| **Budget Families** | 1,270 | Married, the oldest group, about 30 purchases, low spend | Value family packs and "buy 2 get 1" offers |
| **Discount Lovers** | 1,282 | Young singles, about 30 purchases, the **lowest average ticket ($8.6k)**; most likely to pick cheap categories 5 and 8 | Volume deals, cheap add-ons, student / first-job offers |

**What drives the clusters:** spending behaviour (how many items and how much per item) separates high from low spenders,
and marital status splits each level into singles and families. Together, the two premium segments make up 41% of customers and bring **77% of revenue**.

The silhouette score is moderate (about 0.2), which is normal for shopping data: customers form a *continuum* rather than sharply
separated groups. The segments still differ clearly in spend, ticket size and age (box plots), which is what marketing needs.
""")
code("""
cust.reset_index()[["User_ID", "Segment", "Gender", "Age", "Occupation", "City_Category", "Marital_Status",
                    "Total_Spend", "Num_Purchases", "Avg_Purchase", "Num_Categories", "PC1", "PC2"]
                   ].to_csv("outputs/customer_segments.csv", index=False)
prof.round(2).to_csv("outputs/segment_profiles.csv")
print("Saved outputs/customer_segments.csv and outputs/segment_profiles.csv")
""")

# ------------------------------------------------------------------ Stage 5
md("""
# Stage 5: Association rule mining (Apriori)
We mine rules in two ways:

**A. Product tags (inside one product).** Each product carries up to three category tags. Apriori finds which tags appear together,
exactly like the brief's example *"If Product_Category_1 = X, then Product_Category_2 = Y"*.

**B. Customer baskets (cross-selling).** Each customer's Black Friday basket = the set of main categories they bought.
Apriori finds categories that are bought by the same customers, which is the basis for combo offers.

**Measures:** **support** = how often the combination appears; **confidence** = P(consequent | antecedent);
**lift** = confidence ÷ how common the consequent is anyway. Lift > 1 means a real association, not chance.
""")
md("## 5A. Rules between product category tags")
code("""
tags = pd.DataFrame({
    **{f"C1={v}": df.Product_Category_1 == v for v in sorted(df.Product_Category_1.unique())},
    **{f"C2={v}": df.Product_Category_2 == v for v in sorted(df.Product_Category_2.unique()) if v != 0},
    **{f"C3={v}": df.Product_Category_3 == v for v in sorted(df.Product_Category_3.unique()) if v != 0}})
freq_tags = apriori(tags, min_support=0.02, use_colnames=True, max_len=3)
rules_tags = association_rules(freq_tags, metric="confidence", min_threshold=0.3)
rules_tags = rules_tags[rules_tags.lift > 1].sort_values("lift", ascending=False)
fmt = lambda s: ", ".join(sorted(s))
rules_tags["rule"] = rules_tags.antecedents.apply(fmt) + "  →  " + rules_tags.consequents.apply(fmt)
print(f"{len(freq_tags)} frequent itemsets, {len(rules_tags)} rules with confidence ≥ 0.3 and lift > 1")
rules_tags[["rule", "support", "confidence", "lift"]].head(12).round(3)
""")
code("""
top = rules_tags.head(12).iloc[::-1]
plt.figure(figsize=(12, 6))
plt.barh(top.rule, top.lift, color=plt.cm.viridis(top.confidence))
for y, (l, c) in enumerate(zip(top.lift, top.confidence)):
    plt.text(l, y, f"  lift {l:.1f} | conf {c:.0%}", va="center", fontsize=9)
plt.title("Top product-tag rules by lift (colour = confidence)"); plt.xlabel("Lift")
save("12_tag_rules")
""")
md("""
**Observation:** the strongest rule is **C1=3 → C2=4** (lift ≈ 18, confidence ≈ 83%): products whose main category is 3
almost always also carry tag 4. **Every product with tag C2=2 is a category-1 product** (confidence 100%).

**So what:** these tag families describe product *ranges* (for example 3+4 or 1+2+15). The retailer can use them to place
related products together in store and online, and to build "complete the set" offers within a range.
""")
md("## 5B. Customer basket rules (cross-selling between categories)")
code("""
basket = pd.crosstab(df.User_ID, df.Product_Category_1).gt(0)
basket.columns = [f"Cat {c}" for c in basket.columns]
print("Share of customers who bought each category:")
print((basket.mean() * 100).round(1).sort_values(ascending=False).head(10).to_dict())

freq = apriori(basket, min_support=0.20, use_colnames=True, max_len=3)
rules = association_rules(freq, metric="lift", min_threshold=1.05)
rules = rules[rules.confidence >= 0.5].sort_values(["lift", "confidence"], ascending=False)
rules["rule"] = rules.antecedents.apply(fmt) + "  →  " + rules.consequents.apply(fmt)
print(f"\\n{len(freq)} frequent itemsets, {len(rules)} rules with lift ≥ 1.05 and confidence ≥ 0.5")
rules[["rule", "support", "confidence", "lift"]].head(15).round(3)
""")
md("""
Categories 1, 5 and 8 are bought by almost everyone (over 85% of customers), so rules that *end* in them have lift ≈ 1 and
tell us nothing new. The useful cross-selling rules are about the **less common categories**, shown below.
""")
code("""
fig, ax = plt.subplots(1, 2, figsize=(17, 6.5))
sc = ax[0].scatter(rules.support, rules.confidence, c=rules.lift, cmap="plasma", s=25, alpha=0.8)
plt.colorbar(sc, ax=ax[0], label="Lift"); ax[0].set_xlabel("Support"); ax[0].set_ylabel("Confidence")
ax[0].set_title("All basket rules: support vs confidence (colour = lift)")

# Network of the strongest one-to-one rules
pairs = rules[(rules.antecedents.apply(len) == 1) & (rules.consequents.apply(len) == 1)].head(25)
G = nx.DiGraph()
for _, r in pairs.iterrows():
    G.add_edge(fmt(r.antecedents), fmt(r.consequents), weight=r.lift)
pos = nx.spring_layout(G, seed=RANDOM_STATE, k=1.2)
w = [G[u][v]["weight"] for u, v in G.edges]
nx.draw_networkx_nodes(G, pos, node_size=1300, node_color="#9ecae1", ax=ax[1])
nx.draw_networkx_labels(G, pos, font_size=9, ax=ax[1])
nx.draw_networkx_edges(G, pos, width=[(x - 1) * 12 for x in w], edge_color=w, edge_cmap=plt.cm.Reds,
                       arrows=True, arrowsize=14, connectionstyle="arc3,rad=0.1", ax=ax[1])
ax[1].set_title("Network of the top 25 one-to-one rules (thicker/redder = higher lift)"); ax[1].axis("off")
save("13_basket_rules")
""")
code("""
# Turn the best rules into combo-offer recommendations
combos = rules[rules.antecedents.apply(len) <= 2].head(8)
for _, r in combos.iterrows():
    print(f"Customers who buy {fmt(r.antecedents)} also buy {fmt(r.consequents)} "
          f"{r.confidence:.0%} of the time ({r.lift:.2f}x more than average) → offer them as a combo")
""")
md("""
**Observation:** the strongest basket rules link the less common categories **10, 11, 13 and 15** (with 3, 4 and 6).
For example, **customers who buy categories 10 and 11 also buy category 15 74% of the time (lift 1.79)**, and those who buy
10 and 3 also buy 13 69% of the time (lift 1.79).

**So what:** these are the cross-selling opportunities: bundle the linked categories, place them together, and show
"customers also bought" suggestions at checkout. A lift of about 1.8 means these combos happen **about 80% more often than chance**.
""")
code("""
cols = ["antecedents", "consequents", "support", "confidence", "lift"]
out = rules[cols].copy(); out[["antecedents", "consequents"]] = out[["antecedents", "consequents"]].map(fmt)
out.round(4).to_csv("outputs/basket_rules.csv", index=False)
out = rules_tags[cols].copy(); out[["antecedents", "consequents"]] = out[["antecedents", "consequents"]].map(fmt)
out.round(4).to_csv("outputs/tag_rules.csv", index=False)
print("Saved outputs/basket_rules.csv and outputs/tag_rules.csv")
""")

# ------------------------------------------------------------------ Stage 6
md("""
# Stage 6: Anomaly detection (unusually high spenders)
Two levels, because "big spender" can mean a single expensive purchase or a customer who spends far more in total:
1. **Transactions:** Z-score (|z| > 3) and IQR (above Q3 + 1.5 × IQR) on `Purchase`.
2. **Customers:** Z-score and IQR on total spend, plus **Isolation Forest** on the full profile (spend, count, ticket).
Then we compare the anomalies' demographics with everyone else.
""")
code("""
# 1. Transaction level
q1, q3 = df.Purchase.quantile([0.25, 0.75]); iqr = q3 - q1; hi = q3 + 1.5 * iqr
df["Outlier_Z"] = (df.Purchase_Z.abs() > 3).astype(int)
df["Outlier_IQR"] = (df.Purchase > hi).astype(int)
print(f"Z-score outliers (|z| > 3): {df.Outlier_Z.sum()}  (max z = {df.Purchase_Z.max():.2f})")
print(f"IQR outliers (> ${hi:,.0f}): {df.Outlier_IQR.sum()} ({df.Outlier_IQR.mean() * 100:.2f}% of transactions)")
print("Which categories the IQR outliers are in:", df[df.Outlier_IQR == 1].Product_Category_1.value_counts().to_dict())

fig, ax = plt.subplots(1, 2, figsize=(15, 4.5))
sns.histplot(df.Purchase, bins=80, ax=ax[0]); ax[0].axvline(hi, color="red", ls="--", label=f"IQR limit ${hi:,.0f}")
ax[0].set_title("Transaction purchases with the IQR limit"); ax[0].legend()
sns.boxplot(data=df, x="Product_Category_1", y="Purchase", ax=ax[1], fliersize=1)
ax[1].set_title("Purchase by category (dots = outliers within each category)")
save("14_transaction_outliers")
""")
md("""
**Observation:** **no transaction has |z| > 3** (the largest is z = 2.93) because the store caps prices: the most expensive
item is $23,961. The IQR rule flags **2,677 transactions above $21,400** (0.5%). They are all in premium categories (mostly 10, 15 and 9),
so they are **expensive products, not suspicious purchases**.

**So what:** single receipts are not where unusual behaviour hides. It shows up in how much *customers* spend in total, next.
""")
code("""
# 2. Customer level
c_z = stats.zscore(cust.Total_Spend)
cq1, cq3 = cust.Total_Spend.quantile([0.25, 0.75]); c_hi = cq3 + 1.5 * (cq3 - cq1)
cust["Anom_Z"] = (c_z > 3).astype(int)
cust["Anom_IQR"] = (cust.Total_Spend > c_hi).astype(int)
iso_X = StandardScaler().fit_transform(np.log1p(cust[["Total_Spend", "Num_Purchases", "Avg_Purchase", "Num_Categories"]]))
iso = IsolationForest(contamination=0.02, random_state=RANDOM_STATE).fit(iso_X)
cust["Anom_IForest"] = (iso.predict(iso_X) == -1).astype(int)
cust["Anomaly_Votes"] = cust[["Anom_Z", "Anom_IQR", "Anom_IForest"]].sum(axis=1)
cust["Big_Spender"] = ((cust.Anom_IQR == 1) | (cust.Anom_Z == 1)).astype(int)

print(f"Z-score (> 3): {cust.Anom_Z.sum()} customers spending > ${cust.Total_Spend.mean() + 3 * cust.Total_Spend.std():,.0f}")
print(f"IQR (> ${c_hi:,.0f}): {cust.Anom_IQR.sum()} customers")
print(f"Isolation Forest (2%): {cust.Anom_IForest.sum()} unusual profiles "
      f"({(cust[cust.Anom_IForest == 1].Total_Spend > c_hi).sum()} of them big spenders, the rest unusually small/odd baskets)")
print(f"Flagged by all three methods: {(cust.Anomaly_Votes == 3).sum()}")
big = cust[cust.Big_Spender == 1]
print(f"\\nBig spenders: {len(big)} customers ({len(big) / len(cust) * 100:.1f}%) bring "
      f"{big.Total_Spend.sum() / cust.Total_Spend.sum() * 100:.1f}% of all revenue")
""")
code("""
fig, ax = plt.subplots(1, 2, figsize=(16, 5))
sns.scatterplot(data=cust, x="Num_Purchases", y="Total_Spend", hue="Big_Spender", palette={0: "lightgray", 1: "red"},
                s=12, ax=ax[0], legend=False)
ax[0].axhline(c_hi, ls="--", color="red"); ax[0].set_title("Customers: big spenders (red) above the IQR limit")
iso_flag = cust[cust.Anom_IForest == 1]
ax[1].scatter(cust.Num_Purchases, cust.Avg_Purchase, s=6, c="lightgray")
ax[1].scatter(iso_flag.Num_Purchases, iso_flag.Avg_Purchase, s=14, c="purple", label="Isolation Forest anomaly")
ax[1].set_xscale("log"); ax[1].set_xlabel("Number of purchases (log)"); ax[1].set_ylabel("Average ticket ($)")
ax[1].set_title("Unusual profiles found by Isolation Forest"); ax[1].legend()
save("15_customer_anomalies")
""")
code("""
# Who are the big spenders? Compare their demographics with everyone else
def share(col):
    t = pd.crosstab(cust[col], cust.Big_Spender, normalize="columns") * 100
    t.columns = ["Others %", "Big spenders %"]
    t["Difference (pts)"] = t["Big spenders %"] - t["Others %"]
    return t.round(1)

for col in ["Gender", "Age", "City_Category", "Marital_Status"]:
    print(share(col), "\\n")
occ_cmp = share("Occupation").sort_values("Difference (pts)", ascending=False)
print("Occupations most over-represented among big spenders:\\n", occ_cmp.head(4))
print("\\nAverage profile:")
print(cust.groupby("Big_Spender")[["Num_Purchases", "Avg_Purchase", "Num_Categories", "Total_Spend"]].mean().round(0)
      .rename(index={0: "Others", 1: "Big spenders"}))
print("\\nBig spenders by segment:", big.Segment.value_counts().to_dict())
""")
code("""
fig, ax = plt.subplots(1, 3, figsize=(17, 4.5))
for a, col in zip(ax, ["Age", "City_Category", "Gender"]):
    share(col)[["Others %", "Big spenders %"]].plot.bar(ax=a); a.set_title(f"{col}: big spenders vs others (%)")
    a.tick_params(axis="x", rotation=0)
save("16_big_spender_profile")
""")
md("""
**Observation:** **409 customers (6.9%) are big spenders** (total spend above $2.44 m), and they bring in **28% of all revenue**.
They stand out by **how much they buy, not what they pay per item**: about 395 purchases each vs 71 for everyone else,
while their average ticket is slightly *lower* ($9,068 vs $9,606). Compared with other customers they are **more often men (80% vs 71%)**
and **more often aged 26–35 (46% vs 34%)**, and they come **almost only from cities A and B**: just 0.5% live in city C, although 57% of other customers do.
All but one are in the **Premium Singles / Premium Families** segments, which confirms the clustering.

**So what:** these are the most valuable customers, not fraud. Protect them with a VIP/loyalty programme and personal offers.
Isolation Forest also flags odd *small* profiles (very few purchases with an unusual ticket), which are worth a data-quality check.
""")
code("""
cust.reset_index()[["User_ID", "Segment", "Gender", "Age", "Occupation", "City_Category", "Total_Spend", "Num_Purchases",
                    "Avg_Purchase", "Anom_Z", "Anom_IQR", "Anom_IForest", "Anomaly_Votes", "Big_Spender"]
                   ].to_csv("outputs/customer_anomalies.csv", index=False)
print("Saved outputs/customer_anomalies.csv")
""")

# ------------------------------------------------------------------ Stage 7
md("# Stage 7: Insights and reporting")
code("""
age_sum = df.groupby("Age").Purchase.sum(); age_avg = df.groupby("Age").Purchase.mean()
summary = pd.DataFrame({"Answer": [
    f"{age_sum.idxmax()} spends the most in total ({age_sum.max() / age_sum.sum() * 100:.0f}% of revenue); "
    f"{age_avg.idxmax()} spends the most per item (${age_avg.max():,.0f})",
    f"Men: categories {', '.join(map(str, pd.crosstab(df.Product_Category_1, df.Gender, normalize='columns').M.nlargest(3).index))}; "
    f"women: {', '.join(map(str, pd.crosstab(df.Product_Category_1, df.Gender, normalize='columns').F.nlargest(3).index))} "
    "(women lean more to 5 and 8, men to premium category 1)",
    f"{len(big)} customers ({len(big) / len(cust) * 100:.1f}%) spend over ${c_hi:,.0f}: frequent, multi-category shoppers, "
    "mostly men aged 26-35 from cities A and B; they bring "
    f"{big.Total_Spend.sum() / cust.Total_Spend.sum() * 100:.0f}% of revenue",
    f"{rules.iloc[0]['rule']} (lift {rules.iloc[0]['lift']:.2f}); within products: {rules_tags.iloc[0]['rule']} (lift {rules_tags.iloc[0]['lift']:.1f})",
    f"{K} segments: " + ", ".join(f"{s} ({n})" for s, n in cust.Segment.value_counts().items()),
]}, index=["Which age group spends the most?", "Popular products: men vs women?", "Who spends unusually high amounts?",
           "Strongest combo rule?", "Customer segments?"])
summary.style.set_properties(**{"text-align": "left", "white-space": "pre-wrap"})
""")
md("""
## Key insights and recommendations
1. **Focus on 26–35-year-olds and men.** They bring the most revenue (26–35: 40%; men: 77%). Customers aged 51–55 pay the most per item, so target them with premium items.
2. **Category 1 is the revenue engine (38%)**; categories 5 and 8 bring volume. Keep category 1 in stock and use 5 and 8 as add-ons.
3. **Women prefer categories 5 and 8**, men category 1. Gender-specific bundles can lift women's average basket.
4. **City B = volume, city C = higher value per item.** But big spenders live almost only in cities A and B; city C has many one-off shoppers.
5. **Five customer segments** need different treatment: reward *Premium Singles* and *Premium Families* (77% of revenue), bring *Big-Ticket Occasionals* back with premium launches, give *Budget Families* value packs, and run volume deals for *Discount Lovers*.
6. **Combo offers:** bundle the categories with the highest lift (for example 10 + 11 → 15, or 10 + 3 → 13, lift about 1.8); use tag families (3+4, 1+2+15) for "complete the set" displays.
7. **Big spenders are VIPs, not fraud.** 6.9% of customers bring 28% of revenue by shopping very often. Start a loyalty programme for them.
8. **Occupation, years in the city and marital status barely affect spending.** Do not spend targeting budget on them.

**Dashboard:** these results are shown interactively in the Streamlit app (`app.py`, Stage 8): filters, live re-clustering,
rule explorer and anomaly finder.
""")

nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                                                "colab": {"provenance": []}})
NotebookClient(nb, timeout=1800, kernel_name="python3").execute()
nbf.write(nb, "BlackFriday_Insights.ipynb")
print("Notebook built and executed.")
