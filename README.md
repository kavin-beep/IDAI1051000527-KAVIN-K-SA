# Beyond Discounts: Data-Driven Black Friday Sales Insights

**Mining the Future: Unlocking Business Intelligence with AI** · CRS: Artificial Intelligence · Course: Data Mining (Summative)

🔗 **Live app:** _(add the Streamlit Cloud link after deploying)_
📓 **Notebook:** [`BlackFriday_Insights.ipynb`](BlackFriday_Insights.ipynb) · [Open in Colab](https://colab.research.google.com/github/kavin-beep/IDAI1051000527-KAVIN-K-SA/blob/main/BlackFriday_Insights.ipynb)

---

## 1. Project scope

As a Data Analyst at **InsightMart Analytics**, I analysed **550,068 Black Friday transactions from 5,891 customers**
to understand *who buys what, how much they spend, and which products go together*.

| Objective | Technique | Result |
|---|---|---|
| Identify shopping behaviours | EDA with statistical tests | 26–35-year-olds and men drive revenue; category 1 earns 38% |
| Group customers into clusters | K-Means (Elbow Method, k = 5) | 5 named segments with a marketing action each |
| Find products bought together | Apriori association rules | Combo rules with lift up to 1.79 (baskets) and 17.9 (category tags) |
| Detect unusually big spenders | Z-score, IQR, Isolation Forest | 409 big spenders (6.9%) bring 28% of revenue |
| Share the insights | Streamlit Cloud dashboard | Interactive app with 6 pages |

**Assumptions:** `Purchase` is the amount paid after any discount. The data has no date or discount column, so "discount behaviour"
is studied through the average ticket. Product categories are anonymised codes 1–20.

## 2. Dataset

`data/train.csv` is the Black Friday sales dataset (Kaggle): 550,068 rows × 12 columns.

| Column | Meaning |
|---|---|
| User_ID, Product_ID | Customer and product keys |
| Gender, Age, Occupation, City_Category, Stay_In_Current_City_Years, Marital_Status | Customer demographics |
| Product_Category_1 / 2 / 3 | Main category and up to two extra category tags |
| Purchase | Amount spent on the item ($) |

## 3. Preprocessing (Stage 2)

- **Missing values:** only `Product_Category_2` (31.6%) and `Product_Category_3` (69.7%). A blank means the product *has no extra tag*,
  so it is filled with **0 = "no extra category"**, plus flags `Has_Cat2` / `Has_Cat3`. No values were invented.
- **Duplicates and irrelevant data:** 0 duplicate rows, no customer bought the same product twice, no zero or negative purchases, all codes in range.
  `Product_ID` is kept only as a key.
- **Encoding:** Gender M = 0 / F = 1; Age bands 0–17 → 1 … 55+ → 7 (ordered); City A/B/C → 1–3 plus one-hot columns; Stay "4+" → 4.
- **Normalisation:** `Purchase` scaled with Min-Max (0–1) and Z-score; original dollars kept for reporting.
- **Customer table:** one row per customer (total spend, number of purchases, average ticket, categories bought) for clustering and anomalies.

## 4. EDA highlights (Stage 3)

| Chart | Finding |
|---|---|
| ![](figures/02_age_gender.png) | **26–35 brings 40% of revenue**; 51–55 spends the most per item; men spend more per item and bring 77% of revenue |
| ![](figures/03_category_popularity.png) | **Categories 5, 1 and 8 = 74% of purchases**; category 1 alone = 38% of revenue |
| ![](figures/05_gender_categories.png) | Women lean to cheaper categories 5 and 8; men to premium category 1 (chi-square p < 0.001) |
| ![](figures/06_occupation_stay.png) | Occupation and years in the city barely change spending (r = 0.02 and 0.005) |
| ![](figures/08_correlation.png) | Purchase depends on the product category, not on demographics |

Other charts are in [`figures/`](figures): purchase scaling, average purchase per category, city and marital status.

## 5. Clustering (Stage 4)

K-Means on customers using **Age, Occupation, Marital status and Purchase behaviour** (log total spend, log number of purchases, average ticket),
all standardised. The **Elbow Method selects k = 5**, and the silhouette score is shown as a check.

![](figures/10_clusters_scatter.png)

| Segment | Customers | Profile | Revenue share | Action |
|---|---|---|---|---|
| Premium Singles | 1,331 | Single, about 187 purchases, $1.69 m spend | 44% | Loyalty programme, multi-category bundles |
| Premium Families | 1,087 | Married, about 168 purchases, $1.54 m spend | 33% | Family bundles, loyalty rewards |
| Big-Ticket Occasionals | 921 | About 46 purchases, highest ticket ($12.3k) | 10% | Premium launches, win-back offers |
| Budget Families | 1,270 | Married, oldest, about 30 purchases | 7% | Value family packs |
| Discount Lovers | 1,282 | Young singles, lowest ticket ($8.6k) | 6% | Volume deals, cheap add-ons |

## 6. Association rule mining (Stage 5)

Apriori with **support, confidence and lift**, in two ways:
- **Customer baskets** (categories each customer bought) for cross-selling. Best rule: **Cat 10 + Cat 11 → Cat 15**
  (confidence 74%, **lift 1.79**). Categories 1, 5 and 8 are bought by over 96% of customers, so rules about them have lift ≈ 1.
- **Product category tags** (the brief's "If Category_1 = X then Category_2 = Y"). Best rule: **C1=3 → C2=4** (confidence 83%, **lift 17.9**);
  every product tagged C2=2 is a category-1 product.

![](figures/13_basket_rules.png)

## 7. Anomaly detection (Stage 6)

- **Transactions:** no purchase has |z| > 3 (prices are capped at $23,961). IQR flags 2,677 items above $21,400, all in premium categories 10, 15 and 9:
  expensive products, not suspicious purchases.
- **Customers:** IQR flags **409 big spenders (> $2.44 m, 6.9% of customers) who bring 28% of revenue**. They make about 395 purchases each
  (vs 71), with a normal ticket. They are more often men and 26–35, and almost all live in cities A and B (0.5% in city C vs 57% of other customers).
  Z-score flags 141 and Isolation Forest 118 unusual profiles.

![](figures/15_customer_anomalies.png)

## 8. Key insights (Stage 7)

1. **Which age group spends the most?** 26–35 in total (40% of revenue); 51–55 per item.
2. **Men vs women:** both buy 5, 1 and 8 most; women lean to 5 and 8, men to premium category 1.
3. **Who spends unusually high amounts?** Very frequent multi-category shoppers, mostly men aged 26–35 from cities A and B: VIPs, not fraud.
4. **Combos:** bundle 10 + 11 with 15, and 10 + 3 with 13 (lift ≈ 1.8); use tag families (3 + 4, 1 + 2 + 15) for "complete the set" displays.
5. **Segments:** the two Premium segments (41% of customers) bring 77% of revenue.
6. Occupation, years in the city and marital status barely affect spending.

## 9. Streamlit app (Stage 8)

`app.py` is deployed on Streamlit Cloud: **_(add the Streamlit Cloud link after deploying)_**

**Design:** a custom "InsightMart" interface built on top of Streamlit (`ui.py`): a floating dark/light panel over a store photo,
a top navigation bar with a Filters pop-over, isometric animated 3-D illustrations (drawn in SVG), a photo insight carousel,
module cards, vertical and horizontal tab menus, and a themed Plotly chart style.

| Page | What you can do |
|---|---|
| Overview | Landing page: hero, KPIs, insight carousel, 4 chart views, module cards; Filters (gender, age, city, marital status) |
| Patterns | Interactive EDA: age/gender box plots, category rankings, occupation, correlation heatmap |
| Segments | Change k with a slider and re-run K-Means live; Elbow chart, PCA scatter, segment profiles and actions |
| Combos | Set minimum support / confidence / lift; pick categories a customer already buys; see suggested combos |
| Big Spenders | Switch between IQR, Z-score and Isolation Forest, tune thresholds, compare flagged customers' demographics |
| Lookup | Pick any customer: segment, spend rank, what they bought and next-best combo offers |

**Run locally:**
```bash
pip install -r requirements.txt
streamlit run app.py
```

## 10. Repository structure

```
├── app.py                         Streamlit dashboard (Stage 8)
├── ui.py                          Theme, layout and SVG illustrations for the app
├── BlackFriday_Insights.ipynb     Full analysis, Stages 1-7 (runs in Colab with "Run all")
├── requirements.txt               Libraries for the app and notebook
├── data/train.csv                 Black Friday dataset
├── figures/                       16 charts saved by the notebook
└── outputs/                       Results: clean data, customer segments, rules, anomalies
```

## 11. References

- Black Friday dataset, Kaggle
- data-to-viz.com: choosing the right chart
- Neptune.ai: K-Means clustering guide
- Analytics Vidhya: comprehensive guide on market basket analysis
- DataCamp: anomaly detection in Python
- Photos: [Unsplash](https://unsplash.com) (Unsplash License), loaded from the Unsplash CDN
- Documentation: pandas, scikit-learn, mlxtend, Plotly, Streamlit
