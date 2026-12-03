"""Beyond Discounts: Black Friday Sales Insights, Streamlit dashboard (Stage 8)."""
import os

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui  # noqa: E402
from mlxtend.frequent_patterns import apriori, association_rules
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

st.set_page_config(page_title="InsightMart · Black Friday Insights", page_icon="◆", layout="wide", initial_sidebar_state="collapsed")
RANDOM_STATE = 42
HERE = os.path.dirname(os.path.abspath(__file__))
AGE_ORDER = ["0-17", "18-25", "26-35", "36-45", "46-50", "51-55", "55+"]
AGE_MAP = {a: i + 1 for i, a in enumerate(AGE_ORDER)}


# ------------------------------------------------------------------ data
@st.cache_data(show_spinner="Loading and cleaning 550,068 transactions…")
def load_data():
    df = pd.read_csv(os.path.join(HERE, "data", "train.csv"))
    df["Has_Cat2"] = df.Product_Category_2.notna().astype(int)
    df["Has_Cat3"] = df.Product_Category_3.notna().astype(int)
    df[["Product_Category_2", "Product_Category_3"]] = df[["Product_Category_2", "Product_Category_3"]].fillna(0).astype(int)
    df["Gender_Code"] = df.Gender.map({"M": 0, "F": 1})
    df["Age_Code"] = df.Age.map(AGE_MAP)
    df["City_Code"] = df.City_Category.map({"A": 1, "B": 2, "C": 3})
    df["Stay_Years"] = df.Stay_In_Current_City_Years.replace("4+", "4").astype(int)
    df["Marital"] = df.Marital_Status.map({0: "Single", 1: "Married"})
    return df


@st.cache_data
def customer_table(df):
    c = df.groupby("User_ID").agg(
        Gender=("Gender", "first"), Age=("Age", "first"), Age_Code=("Age_Code", "first"),
        Occupation=("Occupation", "first"), City_Category=("City_Category", "first"),
        Marital_Status=("Marital_Status", "first"), Total_Spend=("Purchase", "sum"),
        Num_Purchases=("Purchase", "size"), Avg_Purchase=("Purchase", "mean"),
        Num_Categories=("Product_Category_1", "nunique"))
    c["Avg_Purchase"] = c.Avg_Purchase.round(0)
    return c


FEATURES = ["Age_Code", "Occupation", "Marital_Status", "Total_Spend", "Num_Purchases", "Avg_Purchase"]


def scaled_features(cust):
    X = cust[FEATURES].copy()
    X["Total_Spend"] = np.log1p(X.Total_Spend)
    X["Num_Purchases"] = np.log1p(X.Num_Purchases)
    return StandardScaler().fit_transform(X)


@st.cache_data(show_spinner="Running K-Means…")
def run_kmeans(cust, k):
    Xs = scaled_features(cust)
    km = KMeans(n_clusters=k, n_init=20, random_state=RANDOM_STATE).fit(Xs)
    pc = PCA(n_components=2, random_state=RANDOM_STATE).fit_transform(Xs)
    out = cust.copy()
    out["Cluster_ID"], out["PC1"], out["PC2"] = km.labels_, pc[:, 0], pc[:, 1]
    prof = out.groupby("Cluster_ID").agg(Customers=("Total_Spend", "size"), Avg_Total_Spend=("Total_Spend", "mean"),
                                         Avg_Ticket=("Avg_Purchase", "mean"), Avg_Num_Purchases=("Num_Purchases", "mean"),
                                         Married_pct=("Marital_Status", "mean"), Avg_Age_Code=("Age_Code", "mean"))
    # Same naming rules as the notebook
    names, left = {}, list(prof.index)
    big_ticket = prof.Avg_Ticket.idxmax(); names[big_ticket] = "Big-Ticket Occasionals"; left.remove(big_ticket)
    by_spend = sorted(left, key=lambda c: -prof.Avg_Total_Spend[c])
    half = (len(by_spend) + 1) // 2
    for group, (fam, single) in [(by_spend[:half], ("Premium Families", "Premium Singles")),
                                  (by_spend[half:], ("Budget Families", "Discount Lovers"))]:
        for c in group:
            base = fam if prof.Married_pct[c] >= 0.5 else single
            names[c] = base if base not in names.values() else f"{base} {sum(v.startswith(base) for v in names.values()) + 1}"
    out["Segment"] = out.Cluster_ID.map(names)
    prof.insert(0, "Segment", prof.index.map(names))
    prof["Revenue_share_%"] = out.groupby("Cluster_ID").Total_Spend.sum() / out.Total_Spend.sum() * 100
    return out, prof.sort_values("Avg_Total_Spend", ascending=False)


@st.cache_data(show_spinner="Choosing k (Elbow Method)…")
def elbow(cust):
    Xs = scaled_features(cust)
    rows = []
    for k in range(2, 11):
        km = KMeans(n_clusters=k, n_init=10, random_state=RANDOM_STATE).fit(Xs)
        rows.append((k, km.inertia_, silhouette_score(Xs, km.labels_, sample_size=3000, random_state=RANDOM_STATE)))
    return pd.DataFrame(rows, columns=["k", "Inertia", "Silhouette"])


fmt = lambda s: ", ".join(sorted(s))


@st.cache_data(show_spinner="Mining association rules (Apriori)…")
def basket_rules(df, min_support):
    basket = pd.crosstab(df.User_ID, df.Product_Category_1).gt(0)
    basket.columns = [f"Cat {c}" for c in basket.columns]
    freq = apriori(basket, min_support=min_support, use_colnames=True, max_len=3)
    r = association_rules(freq, metric="lift", min_threshold=1.0)
    r["Antecedent"], r["Consequent"] = r.antecedents.apply(fmt), r.consequents.apply(fmt)
    return r[["Antecedent", "Consequent", "support", "confidence", "lift"]].sort_values(["lift", "confidence"], ascending=False), basket.mean()


@st.cache_data(show_spinner="Mining product-tag rules…")
def tag_rules(df):
    tags = pd.DataFrame({
        **{f"C1={v}": df.Product_Category_1 == v for v in sorted(df.Product_Category_1.unique())},
        **{f"C2={v}": df.Product_Category_2 == v for v in sorted(df.Product_Category_2.unique()) if v != 0},
        **{f"C3={v}": df.Product_Category_3 == v for v in sorted(df.Product_Category_3.unique()) if v != 0}})
    r = association_rules(apriori(tags, min_support=0.02, use_colnames=True, max_len=3), metric="confidence", min_threshold=0.3)
    r = r[r.lift > 1]
    r["Antecedent"], r["Consequent"] = r.antecedents.apply(fmt), r.consequents.apply(fmt)
    return r[["Antecedent", "Consequent", "support", "confidence", "lift"]].sort_values("lift", ascending=False)


@st.cache_data
def isolation_forest(cust, contamination):
    X = StandardScaler().fit_transform(np.log1p(cust[["Total_Spend", "Num_Purchases", "Avg_Purchase", "Num_Categories"]]))
    return pd.Series(IsolationForest(contamination=contamination, random_state=RANDOM_STATE).fit_predict(X) == -1, index=cust.index)


df_all = load_data()
cust_all = customer_table(df_all)

# ------------------------------------------------------------------ frame, splash, nav
ui.inject_css()
ui.frame_labels()
ui.splash()

PAGES = ["Overview", "Patterns", "Segments", "Combos", "Big Spenders", "Lookup"]
if "page" not in st.session_state:
    st.session_state.page = "Overview"

def go_to(p):
    st.session_state.page = p

with st.container(key="navbar"):
    c_logo, c_nav, c_filter, c_cta = st.columns([1.35, 5.2, 0.9, 1.25], vertical_alignment="center")
    c_logo.markdown(f'<div style="display:flex;align-items:center;gap:9px;color:#fff;font:600 17px var(--sans);letter-spacing:.01em">'
                    f'{ui.logo_svg(20)}INSIGHTMART</div>', unsafe_allow_html=True)
    page = c_nav.radio("Navigation", PAGES, horizontal=True, key="page", label_visibility="collapsed")
    with c_filter.popover("Filters"):
        st.caption("Apply to Overview and Patterns")
        f_gender = st.multiselect("Gender", ["M", "F"], default=["M", "F"])
        f_age = st.multiselect("Age group", AGE_ORDER, default=AGE_ORDER)
        f_city = st.multiselect("City", ["A", "B", "C"], default=["A", "B", "C"])
        f_mar = st.multiselect("Marital status", ["Single", "Married"], default=["Single", "Married"])
    c_cta.link_button("View notebook", "https://colab.research.google.com/github/kavin-beep/IDAI1051000527-KAVIN-K-SA/blob/main/BlackFriday_Insights.ipynb")

ui.page_transition(page, f"{PAGES.index(page) + 1:02d}")

df = df_all[df_all.Gender.isin(f_gender) & df_all.Age.isin(f_age) & df_all.City_Category.isin(f_city) & df_all.Marital.isin(f_mar)]
filtered = len(df) < len(df_all)
if df.empty and page in ("Overview", "Patterns"):
    with st.container(key="dark_empty"):
        st.warning("No transactions match these filters. Widen them in Filters.")
    st.stop()


def footer():
    ui.html(f"""<div class="foot">
<div><div style="display:flex;align-items:center;gap:9px;color:#fff;font:600 17px var(--sans)">{ui.logo_svg(18)}INSIGHTMART</div>
<p style="font-size:12.5px;color:#7d7f84;margin-top:22px;max-width:260px">Black Friday sales intelligence: segmentation, combo mining and
anomaly detection on 550,068 receipts.</p></div>
<div><h6>Analysis</h6><li>Shopping patterns</li><li>Customer segments</li><li>Combo finder</li><li>Big spenders</li><li>Customer lookup</li></div>
<div><h6>Methods</h6><li>K-Means + Elbow</li><li>Apriori (support · confidence · lift)</li><li>Z-score · IQR</li><li>Isolation Forest</li><li>PCA</li></div>
<div><h6>Project</h6><li>Data Mining · Summative</li><li>InsightMart Analytics</li><li>Photos: Unsplash</li><li>Built with Streamlit</li></div>
</div><div class="legal"><span>© 2026 InsightMart Analytics · student project</span><span>Black Friday dataset · 550,068 rows · 5,891 customers</span></div>""")


def page_header(num, eyebrow, title, lead, scene):
    with st.container(key=f"dark_head_{num}"):
        a, b = st.columns([1.05, 1], vertical_alignment="center")
        with a:
            ui.section_head(num, eyebrow, title, lead)
        with b:
            ui.html(scene)


# ================================================================== OVERVIEW (landing page)
if page == "Overview":
    # ---- hero (dark) ----
    with st.container(key="dark_hero"):
        a, b = st.columns([1, 1.15], vertical_alignment="center")
        with a:
            ui.html("""<div class="fade" style="padding-top:26px">
<h1 class="display" style="font-size:58px;color:#f4f2ed">Black Friday,<br>decoded by data</h1>
<p class="lead" style="margin:22px 0 26px">InsightMart mines 550,068 sale receipts to reveal who buys what,
which products sell together and which shoppers spend far beyond the rest.</p></div>""")
            with st.container(key="ghost_hero"):
                st.button("Explore the segments  →", on_click=go_to, args=("Segments",))
        with b:
            ui.html(ui.hero_scene())
        ui.html("""<div class="strip">
<div><b>Explore</b>your shoppers</div><div><b>Segment</b>every customer</div><div><b>Bundle</b>smarter combos</div>
<div><b>Flag</b>big spenders</div><div><b>Look up</b>any customer</div><div><b>Mine</b>550k receipts</div></div>""")

    # ---- KPI band (dark) ----
    with st.container(key="dark_kpi"):
        if filtered:
            st.caption(f"Filtered view: {len(df):,} of {len(df_all):,} transactions")
        k = st.columns(5)
        k[0].metric("Revenue", f"${df.Purchase.sum() / 1e9:,.2f} bn")
        k[1].metric("Transactions", f"{len(df):,}")
        k[2].metric("Customers", f"{df.User_ID.nunique():,}")
        k[3].metric("Avg purchase", f"${df.Purchase.mean():,.0f}")
        k[4].metric("Items per customer", f"{len(df) / df.User_ID.nunique():,.0f}")

    # ---- "why" section (light) ----
    ui.html(f"""<div class="sec light guides">
<h2 class="display fade" style="font-size:38px;max-width:620px">Discounts don't explain Black Friday.<br>Data does, so we mined it.</h2>
<div style="height:40px"></div>
<div class="frow"><div class="h">{ui.icon(0, "#222", 22)}<span>Clean, consistent<br>and complete</span></div>
<div class="b"><b>No invented values. Every receipt is kept.</b>Missing category tags mean "no extra tag", so they become 0 with a flag. No duplicates,
no impossible purchases. Gender, age and city are encoded and purchases are scaled for modelling.</div></div>
<div class="frow"><div class="h">{ui.icon(3, "#222", 22)}<span>Segmented and<br>ready to act on</span></div>
<div class="b"><b>Five customer segments from K-Means.</b>The elbow method picks k = 5. Two premium segments (41% of customers) bring 77% of revenue,
and each segment comes with its own marketing play.</div></div>
<div class="frow"><div class="h">{ui.icon(4, "#222", 22)}<span>Bundled, flagged,<br>explained</span></div>
<div class="b"><b>Apriori combos and VIP detection.</b>Rules with support, confidence and lift reveal what sells together. Z-score, IQR and
Isolation Forest show that big spenders are frequent shoppers, not fraud.</div></div>
</div>""")

    # ---- trusted-by style: insight stories with real photos (light) ----
    with st.container(key="light_story"):
        ui.html("""<div style="text-align:center;padding:30px 0 34px" class="fade">
<h2 class="display" style="font-size:50px;color:#151515">Insights from<br>550,068 receipts</h2>
<p class="lead dark" style="margin:18px auto 0;max-width:330px;font-size:14px">Every finding below comes straight from the
notebook's analysis, checked against the data.</p></div>
<div class="logos"><span>Cat 1</span><span>CAT 5</span><span>cat_8</span><span>CAT 6</span><span>Cat 2</span></div>""")
        n = len(ui.STORIES)
        st.session_state.setdefault("story", 0)
        left, mid, right = st.columns([0.06, 1, 0.06], vertical_alignment="center")
        with left, st.container(key="arrow_l"):
            if st.button("←", key="prev_story"):
                st.session_state.story = (st.session_state.story - 1) % n
        with right, st.container(key="arrow_r"):
            if st.button("→", key="next_story"):
                st.session_state.story = (st.session_state.story + 1) % n
        s = ui.STORIES[st.session_state.story]
        with mid:
            ui.html(f"""<div class="story" key="{st.session_state.story}">
<div class="img" style="background-image:url('{ui.photo(s['img'], 900)}')"></div>
<div class="q"><p>{s['quote']}</p>
<div style="display:flex;justify-content:space-between;align-items:flex-end"><div class="who">{s['who']}<span>{s['role']}</span></div>
<div class="badge">{ui.logo_svg(26, "#f2b632")}</div></div></div></div>
<div style="text-align:center;font:500 11px var(--mono);color:#8a867f;margin-top:10px">{st.session_state.story + 1:02d} / {n:02d}</div>""")
        ui.html("""<div class="stats"><div><b>40%</b><span>of revenue from 26–35-year-olds</span></div>
<div><b>77%</b><span>of revenue from two premium segments</span></div><div><b>1.79×</b><span>lift on the strongest combo rule</span></div></div>""")

    # ---- module section with charts (dark, left vertical tabs) ----
    with st.container(key="dark_modules"):
        a, b = st.columns([1, 1], vertical_alignment="bottom")
        a.markdown('<h2 class="display" style="font-size:36px;color:#f2f0eb">Aggregate, segment<br>and analyse in one place</h2>', unsafe_allow_html=True)
        b.markdown('<p class="lead">Pick a view on the left. Every chart responds to the filters in the top bar.</p>', unsafe_allow_html=True)
        ui.html('<div style="height:26px"></div><div class="hr-dash"></div>')
        tabs_col, body = st.columns([0.9, 2.6])
        with tabs_col, st.container(key="vtabs_overview"):
            view = st.radio("View", ["Age", "Categories", "Gender mix", "Cities"], key="ov_view", label_visibility="collapsed")
        with body:
            if view == "Age":
                age = df.groupby("Age").Purchase.agg(["sum", "mean"]).reindex(AGE_ORDER).dropna().reset_index()
                fig = px.bar(age, x="Age", y="sum", text=(age["sum"] / age["sum"].sum() * 100).round(1).astype(str) + "%",
                             title="Revenue by age group", labels={"sum": "Revenue ($)"})
                fig.update_traces(marker_color=ui.BLUE, textfont=dict(family="JetBrains Mono", size=11))
                st.plotly_chart(ui.style_fig(fig, legend=False, height=380), width="stretch")
                st.caption("26–35-year-olds bring 40% of revenue; 51–55 spend the most per item.")
            elif view == "Categories":
                cat = df.groupby("Product_Category_1").Purchase.sum().sort_values(ascending=False).head(10).reset_index()
                cat["Category"] = "Cat " + cat.Product_Category_1.astype(str)
                fig = px.pie(cat, names="Category", values="Purchase", hole=0.62, title="Revenue share: top 10 categories")
                fig.update_traces(marker=dict(line=dict(color="#141414", width=2)), textfont=dict(family="JetBrains Mono"))
                st.plotly_chart(ui.style_fig(fig, height=380), width="stretch")
                st.caption("Category 1 earns 38% of revenue; 5, 1 and 8 make up 74% of purchases.")
            elif view == "Gender mix":
                share = (pd.crosstab(df.Product_Category_1, df.Gender, normalize="columns") * 100).round(1).reset_index()
                share = share.melt(id_vars="Product_Category_1", var_name="Gender", value_name="Share %")
                fig = px.bar(share, x="Product_Category_1", y="Share %", color="Gender", barmode="group",
                             color_discrete_map={"M": ui.BLUE, "F": "#e35fb4"}, title="What men and women buy (% of each gender's purchases)")
                st.plotly_chart(ui.style_fig(fig, height=380), width="stretch")
                st.caption("Women lean to categories 5 and 8; men to premium category 1.")
            else:
                c = df.groupby("City_Category").Purchase.agg(["mean", "sum"]).reset_index()
                fig = go.Figure()
                fig.add_bar(x=c.City_Category, y=c["sum"] / 1e9, name="Revenue ($ bn)", marker_color=ui.BLUE)
                fig.add_scatter(x=c.City_Category, y=c["mean"], name="Avg purchase ($)", yaxis="y2", mode="lines+markers",
                                line=dict(color="#f2b632", width=2), marker=dict(size=9))
                fig.update_layout(title="Revenue and average purchase by city", yaxis2=dict(overlaying="y", side="right", showgrid=False))
                st.plotly_chart(ui.style_fig(fig, height=380), width="stretch")
                st.caption("City B is the volume market; city C pays the most per item.")

    # ---- module cards (light) ----
    with st.container(key="light_cards"):
        ui.html('<h2 class="display fade" style="font-size:36px;color:#151515;margin:10px 0 26px">Modules for every<br>retail question</h2>')
        mods = [("Shopping patterns", "EDA · 4 views", "Patterns"), ("Customer segments", "K-Means · k = 5", "Segments"),
                ("Combo finder", "Apriori · lift", "Combos"), ("Big spenders", "Z-score · IQR · IForest", "Big Spenders"),
                ("Customer lookup", "5,891 profiles", "Lookup"), ("Overview", "KPIs · stories", "Overview")]
        cols = st.columns(3)
        for i, (t, sub, target) in enumerate(mods):
            with cols[i % 3]:
                ui.html(f'<div class="card" style="margin-top:8px">{ui.icon(i, "#3d3d3d")}<div><div class="t">{t}</div><div class="s">{sub}</div></div></div>')
                with st.container(key=f"ghost_mod{i}"):
                    st.button("Open", key=f"mod_{i}", on_click=go_to, args=(target,))

    # ---- CTA (light2) ----
    with st.container(key="paper2_cta"):
        ui.html(f"""<div style="position:relative">{ui.wire_corner_scene()}
<div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center">
<h2 class="display" style="font-size:44px;color:#151515">Read your<br>customers now.</h2>
<p class="lead dark" style="font-size:13px;margin:12px 0 0">Five segments. 877 combo rules. 409 VIPs.</p></div></div>""")
        _, mid, _ = st.columns([2.2, 1, 2.2])
        mid.button("Find a combo  →", on_click=go_to, args=("Combos",), width="stretch")
    footer()


# ================================================================== PATTERNS
elif page == "Patterns":
    page_header("01", "Shopping patterns", "Analyse what<br>matters most",
                "Exploratory analysis of every receipt: who spends, what sells and which features actually move the purchase amount.",
                ui.module_scene("EDA", tall=True))
    with st.container(key="dark_pat"):
        if filtered:
            st.caption(f"Filtered view: {len(df):,} of {len(df_all):,} transactions")
        tabs_col, body = st.columns([0.8, 2.7])
        with tabs_col, st.container(key="vtabs_pat"):
            view = st.radio("View", ["Age & gender", "Categories", "Occupation & city", "Correlations"], label_visibility="collapsed")
        with body:
            if view == "Age & gender":
                fig = px.box(df.sample(min(len(df), 40000), random_state=1), x="Age", y="Purchase", color="Gender",
                             category_orders={"Age": AGE_ORDER}, color_discrete_map={"M": ui.BLUE, "F": "#e35fb4"},
                             title="Purchase by age and gender")
                st.plotly_chart(ui.style_fig(fig, height=390), width="stretch")
                fig = px.histogram(df, x="Purchase", color="Gender", nbins=60, histnorm="probability density", barmode="overlay",
                                   opacity=0.65, color_discrete_map={"M": ui.BLUE, "F": "#e35fb4"}, title="Purchase distribution by gender")
                st.plotly_chart(ui.style_fig(fig, height=330), width="stretch")
                g = df.groupby("Gender").Purchase.agg(Transactions="size", Avg_purchase="mean", Revenue="sum").round(0)
                st.dataframe(g, width="stretch")
            elif view == "Categories":
                with st.container(key="htabs_rank"):
                    metric = st.radio("Rank by", ["Number of purchases", "Revenue", "Average purchase"], horizontal=True,
                                      label_visibility="collapsed")
                col = {"Number of purchases": "size", "Revenue": "sum", "Average purchase": "mean"}[metric]
                cat = df.groupby("Product_Category_1").Purchase.agg(col).sort_values(ascending=False).reset_index()
                cat["Category"] = "Cat " + cat.Product_Category_1.astype(str)
                fig = px.bar(cat, x="Category", y="Purchase", title=f"{metric} by main category", labels={"Purchase": metric})
                fig.update_traces(marker_color=ui.BLUE)
                st.plotly_chart(ui.style_fig(fig, legend=False, height=380), width="stretch")
                share = (pd.crosstab(df.Product_Category_1, df.Gender, normalize="columns") * 100).round(1).reset_index()
                share = share.melt(id_vars="Product_Category_1", var_name="Gender", value_name="Share %")
                fig = px.bar(share, x="Product_Category_1", y="Share %", color="Gender", barmode="group",
                             color_discrete_map={"M": ui.BLUE, "F": "#e35fb4"}, title="What men and women buy (% of each gender's purchases)")
                st.plotly_chart(ui.style_fig(fig, height=340), width="stretch")
            elif view == "Occupation & city":
                occ = df.groupby("Occupation").Purchase.agg(["mean", "size"]).reset_index()
                fig = px.scatter(occ, x="Occupation", y="mean", size="size", title="Average purchase by occupation (size = transactions)",
                                 labels={"mean": "Average purchase ($)"})
                fig.update_traces(marker=dict(color=ui.BLUE, line=dict(color="#9fa6ff", width=1)))
                st.plotly_chart(ui.style_fig(fig, legend=False, height=360), width="stretch")
                stay = df.groupby(["Stay_In_Current_City_Years", "City_Category"]).Purchase.mean().reset_index()
                fig = px.line(stay, x="Stay_In_Current_City_Years", y="Purchase", color="City_Category", markers=True,
                              title="Average purchase by years in city and city")
                st.plotly_chart(ui.style_fig(fig, height=340), width="stretch")
                st.caption("Occupation and years in the city barely change spending (r = 0.02 and 0.005).")
            else:
                cols = ["Purchase", "Gender_Code", "Age_Code", "Occupation", "City_Code", "Stay_Years", "Marital_Status",
                        "Product_Category_1", "Product_Category_2", "Product_Category_3", "Has_Cat2", "Has_Cat3"]
                fig = px.imshow(df[cols].corr().round(2), text_auto=True, zmin=-1, zmax=1, title="Correlation heatmap",
                                color_continuous_scale=[[0, "#ef4b4b"], [0.5, "#1c1c1c"], [1, ui.BLUE]])
                st.plotly_chart(ui.style_fig(fig, legend=False, height=640), width="stretch")
                st.info("Purchase depends mostly on the product category, not on demographics (all demographic correlations are below 0.07).")
    footer()


# ================================================================== SEGMENTS
elif page == "Segments":
    seg5, prof5 = run_kmeans(cust_all, 5)
    page_header("02", "Customer segments", "Segment every<br>shopper",
                "K-Means on age, occupation, marital status and purchase behaviour. The elbow method picks k = 5.",
                ui.module_scene("K-Means", color=ui.BLUE, h=30))
    # Industry-style section: coloured cubes on a platform, one per segment
    with st.container(key="light_platform"):
        ui.html('<div style="text-align:center" class="fade"><h2 class="display" style="font-size:44px;color:#151515">'
                'Five segments,<br>one playbook each</h2><p class="lead dark" style="margin:14px auto 26px;max-width:420px;font-size:13.5px">'
                'Cube height shows each segment\'s share of revenue. Pick a segment to see who they are and how to market to them.</p></div>')
        order5 = prof5.Segment.tolist()
        with st.container(key="htabs_seg"):
            pick = st.radio("Segment", order5, horizontal=True, label_visibility="collapsed")
        segs = [(r.Segment, r["Revenue_share_%"], ui.SEG_COLORS.get(r.Segment, ui.BLUE)) for _, r in prof5.iterrows()]
        a, b = st.columns([1.7, 1], vertical_alignment="center")
        a.markdown(ui.platform_scene(segs), unsafe_allow_html=True)
        r = prof5.set_index("Segment").loc[pick]
        plays = {"Premium Singles": "Loyalty programme, early access, wide multi-category bundles",
                 "Premium Families": "Family bundles and household combos, loyalty rewards",
                 "Big-Ticket Occasionals": "Premium launches and high-end bundles; follow-ups to bring them back",
                 "Budget Families": "Value family packs and 'buy 2 get 1' offers",
                 "Discount Lovers": "Volume deals, cheap add-ons, student and first-job offers"}
        with b:
            ui.html(f"""<div class="fade" key="{pick}"><div class="eyebrow" style="color:#77746f">Segment profile</div>
<h3 style="font-size:28px;margin:8px 0 2px;color:#151515">{pick}</h3>
<div style="width:46px;height:4px;background:{ui.SEG_COLORS.get(pick, ui.BLUE)};margin:10px 0 16px"></div>
<div class="stats" style="grid-template-columns:1fr 1fr;border:none">
<div style="padding:10px 0"><b>{int(r.Customers):,}</b><span>customers</span></div>
<div style="padding:10px 0 10px 16px"><b>{r['Revenue_share_%']:.0f}%</b><span>of revenue</span></div>
<div style="padding:10px 0"><b>${r.Avg_Ticket:,.0f}</b><span>average ticket</span></div>
<div style="padding:10px 0 10px 16px"><b>{r.Avg_Num_Purchases:,.0f}</b><span>purchases each</span></div></div>
<p style="font-size:13.5px;color:#333;margin-top:12px"><b>Play:</b> {plays.get(pick, '')}</p></div>""")

    with st.container(key="dark_seg"):
        el = elbow(cust_all)
        tabs_col, body = st.columns([0.8, 2.7])
        with tabs_col, st.container(key="vtabs_seg"):
            view = st.radio("View", ["Clusters", "Elbow", "Profiles"], label_visibility="collapsed")
            k = st.slider("k (clusters)", 2, 8, 5, help="5 is the elbow point found in the notebook")
            st.metric("Silhouette", f"{el.set_index('k').Silhouette.get(k, np.nan):.3f}")
        seg, prof = run_kmeans(cust_all, k)
        cmap = {s: ui.SEG_COLORS.get(s.rstrip(" 0123456789"), "#9aa0a6") for s in prof.Segment}
        with body:
            if view == "Clusters":
                with st.container(key="htabs_scatter"):
                    sv = st.radio("Scatter", ["PCA (all features)", "Purchases vs average ticket"], horizontal=True, label_visibility="collapsed")
                if sv.startswith("PCA"):
                    fig = px.scatter(seg.reset_index(), x="PC1", y="PC2", color="Segment", color_discrete_map=cmap,
                                     category_orders={"Segment": prof.Segment.tolist()}, hover_data=["User_ID", "Total_Spend", "Num_Purchases"],
                                     opacity=0.65, title=f"{k} clusters on two principal components")
                else:
                    fig = px.scatter(seg.reset_index(), x="Num_Purchases", y="Avg_Purchase", color="Segment", log_x=True,
                                     color_discrete_map=cmap, category_orders={"Segment": prof.Segment.tolist()},
                                     hover_data=["User_ID", "Total_Spend"], opacity=0.65, title="Number of purchases (log) vs average ticket")
                fig.update_traces(marker=dict(size=5))
                st.plotly_chart(ui.style_fig(fig, height=520), width="stretch")
            elif view == "Elbow":
                fig = go.Figure()
                fig.add_scatter(x=el.k, y=el.Inertia, mode="lines+markers", name="Inertia", line=dict(color=ui.BLUE, width=2))
                fig.add_scatter(x=el.k, y=el.Silhouette, mode="lines+markers", name="Silhouette", yaxis="y2", line=dict(color="#f2b632", width=2))
                fig.add_vline(x=k, line_dash="dash", line_color="#ef4b4b")
                fig.update_layout(title="Elbow Method (inertia) and silhouette", xaxis_title="k",
                                  yaxis2=dict(overlaying="y", side="right", showgrid=False))
                st.plotly_chart(ui.style_fig(fig, height=460), width="stretch")
            else:
                show = prof.copy()
                show["Married_pct"] = (show.Married_pct * 100).round(0)
                st.dataframe(show.round(1).rename(columns={"Married_pct": "Married %", "Avg_Age_Code": "Avg age band (1-7)"}),
                             width="stretch", hide_index=True)
                fig = px.bar(prof, x="Segment", y="Revenue_share_%", color="Segment", color_discrete_map=cmap,
                             text=prof["Revenue_share_%"].round(1), title="Share of revenue by segment (%)")
                st.plotly_chart(ui.style_fig(fig, legend=False, height=380), width="stretch")
    footer()


# ================================================================== COMBOS
elif page == "Combos":
    page_header("03", "Combo finder", "Bundle what<br>sells together",
                "Apriori association rules on 5,891 customer baskets and on product category tags, ranked by support, confidence and lift.",
                ui.module_scene("Apriori", color=ui.BLUE, h=22, tall=True))
    with st.container(key="light_combo"):
        c1, c2, c3 = st.columns(3)
        sup = c1.slider("Minimum support", 0.15, 0.50, 0.20, 0.05, help="Share of customers who bought the whole combination")
        conf = c2.slider("Minimum confidence", 0.3, 0.95, 0.5, 0.05)
        lift = c3.slider("Minimum lift", 1.0, 2.0, 1.05, 0.05)
        rules, pop = basket_rules(df_all, sup)
        cats = sorted(set(", ".join(rules.Antecedent).split(", ")) - {""}, key=lambda s: int(s.split()[1])) if len(rules) else []
        pick = st.multiselect("Customer already buys… (leave empty for all)", cats)
        r = rules[(rules.confidence >= conf) & (rules.lift >= lift)]
        if pick:
            r = r[r.Antecedent.apply(lambda a: set(pick) <= set(a.split(", ")))]
        ui.html(f'<h2 class="display" style="font-size:34px;color:#151515;margin:26px 0 18px">{len(r)} combo rules match</h2>')
        if len(r):
            cols = st.columns(3)
            for i, (_, x) in enumerate(r.head(6).iterrows()):
                cols[i % 3].markdown(
                    f'<div class="card fade" style="margin-bottom:8px;animation-delay:{i * .07:.2f}s">{ui.icon(1 if i % 2 else 0, "#3d3d3d")}'
                    f'<div><div class="t">{x.Antecedent} → <b>{x.Consequent}</b></div>'
                    f'<div class="s">conf {x.confidence:.0%} · lift {x.lift:.2f} · support {x.support:.2f}</div></div></div>', unsafe_allow_html=True)
            best = r.iloc[0]
            st.success(f"**Suggested combo:** customers who buy **{best.Antecedent}** also buy **{best.Consequent}** "
                       f"{best.confidence:.0%} of the time ({best.lift:.2f}× more than average). Offer them together.")
        else:
            st.info("No rules at these thresholds. Lower the sliders.")
    with st.container(key="dark_combo"):
        tabs_col, body = st.columns([0.8, 2.7])
        with tabs_col, st.container(key="vtabs_combo"):
            view = st.radio("View", ["Rule map", "Top rules", "All rules", "Product tags", "Popularity"], label_visibility="collapsed")
        with body:
            if view == "Rule map" and len(r):
                fig = px.scatter(r, x="support", y="confidence", color="lift", size="lift", hover_data=["Antecedent", "Consequent"],
                                 color_continuous_scale=[[0, "#1d27c9"], [0.5, "#e35fb4"], [1, "#f2b632"]],
                                 title="Rules: support vs confidence (colour = lift)")
                st.plotly_chart(ui.style_fig(fig, height=480), width="stretch")
            elif view == "Top rules" and len(r):
                top = r.head(15).copy(); top["Rule"] = top.Antecedent + " → " + top.Consequent
                fig = px.bar(top.iloc[::-1], x="lift", y="Rule", orientation="h", color="confidence",
                             color_continuous_scale=[[0, "#1d27c9"], [1, "#9fa6ff"]], title="Top rules by lift")
                st.plotly_chart(ui.style_fig(fig, height=540), width="stretch")
            elif view == "All rules":
                st.dataframe(r.round(3), width="stretch", hide_index=True, height=480)
            elif view == "Product tags":
                st.caption("Each product has up to 3 category tags (C1 = main, C2, C3). These rules show which tags go together.")
                tr = tag_rules(df_all)
                top = tr.head(10).copy(); top["Rule"] = top.Antecedent + " → " + top.Consequent
                fig = px.bar(top.iloc[::-1], x="lift", y="Rule", orientation="h", color="confidence",
                             color_continuous_scale=[[0, "#1d27c9"], [1, "#f2b632"]], title="Strongest tag rules by lift")
                st.plotly_chart(ui.style_fig(fig, height=420), width="stretch")
                st.dataframe(tr.round(3), width="stretch", hide_index=True)
            elif view == "Popularity":
                p = (pop * 100).sort_values(ascending=False).reset_index()
                p.columns = ["Category", "Share of customers %"]
                fig = px.bar(p, x="Category", y="Share of customers %", title="How many customers buy each category")
                fig.update_traces(marker_color=ui.BLUE)
                st.plotly_chart(ui.style_fig(fig, legend=False, height=420), width="stretch")
            else:
                st.info("No rules at these thresholds. Lower the sliders above.")
    footer()


# ================================================================== BIG SPENDERS
elif page == "Big Spenders":
    page_header("04", "Anomaly detection", "Flag the<br>big spenders",
                "Z-score, IQR and Isolation Forest, applied to single receipts and to each customer's total spend.",
                ui.module_scene("Flag", color="#ef4b4b", h=26))
    with st.container(key="dark_anom"):
        tabs_col, body = st.columns([0.8, 2.7])
        with tabs_col, st.container(key="vtabs_anom"):
            level = st.radio("Level", ["Customers", "Transactions"], label_visibility="collapsed")
        with body:
            if level == "Transactions":
                with st.container(key="htabs_tm"):
                    method = st.radio("Method", ["IQR", "Z-score"], horizontal=True, label_visibility="collapsed")
                if method == "IQR":
                    m = st.slider("IQR multiplier", 1.0, 3.0, 1.5, 0.25)
                    q1, q3 = df_all.Purchase.quantile([0.25, 0.75]); limit = q3 + m * (q3 - q1)
                else:
                    z = st.slider("Z threshold", 2.0, 4.0, 3.0, 0.25)
                    limit = df_all.Purchase.mean() + z * df_all.Purchase.std()
                out = df_all[df_all.Purchase > limit]
                c1, c2 = st.columns(2)
                c1.metric("Limit", f"${limit:,.0f}"); c2.metric("Flagged transactions", f"{len(out):,} ({len(out) / len(df_all):.2%})")
                fig = px.histogram(df_all, x="Purchase", nbins=80, title="Purchases with the outlier limit")
                fig.update_traces(marker_color=ui.BLUE)
                fig.add_vline(x=limit, line_dash="dash", line_color="#ef4b4b")
                st.plotly_chart(ui.style_fig(fig, legend=False, height=380), width="stretch")
                if len(out):
                    st.write("Flagged transactions by category:", out.Product_Category_1.value_counts().to_dict())
                    st.info("Single-receipt outliers are expensive products (premium categories), not suspicious purchases.")
                else:
                    st.info("No transaction passes this limit: prices are capped at $23,961 (largest z = 2.93).")
            else:
                with st.container(key="htabs_cm"):
                    method = st.radio("Method", ["IQR", "Z-score", "Isolation Forest"], horizontal=True, label_visibility="collapsed")
                cust = cust_all.copy()
                if method == "IQR":
                    m = st.slider("IQR multiplier", 1.0, 3.0, 1.5, 0.25)
                    q1, q3 = cust.Total_Spend.quantile([0.25, 0.75]); flag = cust.Total_Spend > q3 + m * (q3 - q1)
                elif method == "Z-score":
                    z = st.slider("Z threshold", 2.0, 4.0, 3.0, 0.25)
                    flag = pd.Series(stats.zscore(cust.Total_Spend) > z, index=cust.index)
                else:
                    cont = st.slider("Expected share of anomalies", 0.01, 0.10, 0.02, 0.01)
                    flag = isolation_forest(cust, cont)
                cust["Flag"] = np.where(flag, "Anomaly", "Normal")
                a = cust[flag]
                c1, c2, c3 = st.columns(3)
                c1.metric("Flagged customers", f"{len(a):,} ({len(a) / len(cust):.1%})")
                c2.metric("Share of revenue", f"{a.Total_Spend.sum() / cust.Total_Spend.sum():.1%}")
                c3.metric("Purchases: flagged vs others", f"{a.Num_Purchases.mean():,.0f} vs {cust[~flag].Num_Purchases.mean():,.0f}")
                y = "Total_Spend" if method != "Isolation Forest" else "Avg_Purchase"
                fig = px.scatter(cust.reset_index(), x="Num_Purchases", y=y, color="Flag", log_x=True,
                                 color_discrete_map={"Anomaly": "#ef4b4b", "Normal": "#3a3d4a"},
                                 hover_data=["User_ID", "Age", "City_Category"], title="Customers (red = flagged)")
                fig.update_traces(marker=dict(size=5))
                st.plotly_chart(ui.style_fig(fig, height=430), width="stretch")
                if len(a):
                    col = st.selectbox("Compare flagged customers by", ["Age", "Gender", "City_Category", "Marital_Status", "Occupation"])
                    comp = pd.concat([cust[~flag][col].value_counts(normalize=True).rename("Others"),
                                      a[col].value_counts(normalize=True).rename("Flagged")], axis=1).fillna(0) * 100
                    comp = comp.reindex(AGE_ORDER) if col == "Age" else comp.sort_index()
                    fig = px.bar(comp.reset_index(), x=col, y=["Others", "Flagged"], barmode="group", labels={"value": "% of customers"},
                                 color_discrete_map={"Others": "#5a5d66", "Flagged": "#ef4b4b"}, title=f"Who are they? ({col})")
                    st.plotly_chart(ui.style_fig(fig, height=360), width="stretch")
                    st.dataframe(a.sort_values("Total_Spend", ascending=False).reset_index().head(100), width="stretch", hide_index=True)
    # photo story band
    ui.html(f"""<div class="sec light" style="padding:0"><div class="story" style="min-height:330px">
<div class="img" style="min-height:330px;background-image:url('{ui.photo(ui.STORIES[3]['img'], 900)}')"></div>
<div class="q"><p>Big spenders shop far more often, not more expensively: about 395 purchases each vs 71, with a normal ticket.
Protect them with a VIP programme.</p><div class="who">Anomaly insight<span>409 customers · 28% of revenue · cities A and B</span></div></div></div></div>""")
    footer()


# ================================================================== LOOKUP
elif page == "Lookup":
    page_header("05", "Customer lookup", "Know every<br>customer",
                "Pick any of the 5,891 shoppers to see their segment, spending rank, basket and the next best combo to offer.",
                ui.module_scene("Profile", color=ui.BLUE, h=18))
    seg, _ = run_kmeans(cust_all, 5)
    with st.container(key="light_lookup"):
        uid = st.selectbox("Choose a customer (User_ID), sorted by total spend", seg.sort_values("Total_Spend", ascending=False).index,
                           format_func=lambda u: f"{u}  ·  ${seg.Total_Spend[u]:,.0f}")
        row = seg.loc[uid]
        a, b = st.columns([1, 1.6])
        with a:
            img = ui.STORIES[uid % len(ui.STORIES)]["img"]
            ui.html(f"""<div class="fade" style="background:url('{ui.photo(img, 700)}') center/cover;height:330px"></div>
<div style="background:#d6d2cb;padding:16px 18px"><div class="eyebrow" style="color:#77746f">Customer {uid}</div>
<div style="font-size:15px;margin-top:8px;color:#151515">{'Woman' if row.Gender == 'F' else 'Man'}, {row.Age} · occupation {row.Occupation}<br>
City {row.City_Category} · {'married' if row.Marital_Status else 'single'}</div>
<div style="margin-top:10px;display:inline-block;padding:4px 10px;background:{ui.SEG_COLORS.get(row.Segment, ui.BLUE)};color:#fff;
font:500 11px var(--mono)">{row.Segment.upper()}</div></div>""")
        with b:
            m = st.columns(3)
            m[0].metric("Total spend", f"${row.Total_Spend:,.0f}", f"rank {int((seg.Total_Spend > row.Total_Spend).sum()) + 1} of {len(seg)}")
            m[1].metric("Purchases", f"{row.Num_Purchases}")
            m[2].metric("Average ticket", f"${row.Avg_Purchase:,.0f}")
            mine = df_all[df_all.User_ID == uid]
            bought = mine.Product_Category_1.value_counts().reset_index()
            bought.columns = ["Category", "Items"]; bought["Category"] = "Cat " + bought.Category.astype(str)
            fig = px.bar(bought, x="Category", y="Items", title="What this customer bought")
            fig.update_traces(marker_color=ui.SEG_COLORS.get(row.Segment, ui.BLUE))
            st.plotly_chart(ui.style_fig(fig, light=True, legend=False, height=300), width="stretch")
    with st.container(key="dark_lookup"):
        rules, _ = basket_rules(df_all, 0.20)
        have = set(bought.Category)
        recs = rules[rules.Antecedent.apply(lambda x: set(x.split(", ")) <= have)
                     & rules.Consequent.apply(lambda c: not set(c.split(", ")) & have)]
        recs = recs[recs.confidence >= 0.5].head(5)
        ui.html('<h2 class="display" style="font-size:32px;color:#f2f0eb;margin:6px 0 18px">Next-best combo offers</h2>')
        if len(recs):
            for _, x in recs.iterrows():
                ui.html(f'<div class="frow" style="grid-template-columns:200px 1fr;border-color:rgba(255,255,255,.1);padding:18px 0">'
                        f'<div style="font-size:20px;color:#fff">{x.Consequent}</div><div style="font-size:13.5px;color:#a3a6ab">Customers who buy '
                        f'{x.Antecedent} also buy it <b style="color:#fff">{x.confidence:.0%}</b> of the time (lift {x.lift:.2f})</div></div>')
        else:
            st.info("This customer already buys every category that the strong rules would suggest.")
        st.dataframe(mine[["Product_ID", "Product_Category_1", "Product_Category_2", "Product_Category_3", "Purchase"]]
                     .sort_values("Purchase", ascending=False), width="stretch", hide_index=True, height=300)
    footer()
