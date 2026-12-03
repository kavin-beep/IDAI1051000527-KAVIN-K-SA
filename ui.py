"""Visual layer for the Black Friday dashboard: theme CSS, isometric SVG illustrations, animations and HTML blocks."""
import math

import streamlit as st

# ------------------------------------------------------------------ palette and photos
INK, PAPER, PAPER2 = "#141414", "#e6e4df", "#dcd9d3"
BLUE, BLUE_L, BLUE_D = "#2f3cff", "#5561ff", "#1d27c9"
SEG_COLORS = {"Premium Singles": "#2f3cff", "Premium Families": "#f2b632", "Big-Ticket Occasionals": "#ef4b4b",
              "Budget Families": "#8cc152", "Discount Lovers": "#e35fb4"}
COLORWAY = [BLUE, "#f2b632", "#ef4b4b", "#8cc152", "#e35fb4", "#9aa0a6", "#55c6d9", "#b57edc"]

# Free photos from Unsplash (Unsplash License), loaded from Unsplash's CDN
def photo(pid, w=1200):
    return f"https://images.unsplash.com/photo-{pid}?auto=format&fit=crop&w={w}&q=80"

BACKDROP = photo("1441984904996-e0b6ba687e04", 2200)      # clothing boutique interior
STORIES = [
    dict(img="1483985988355-763728e1935b", quote="26–35-year-olds bring 40% of all Black Friday revenue, the single biggest group of shoppers.",
         who="Age insight", role="Revenue by age group · Stage 3"),
    dict(img="1556740738-b6a63e27c4df", quote="Men make 77% of revenue, while women lean to categories 5 and 8. That gap is a bundle opportunity.",
         who="Gender insight", role="Category mix by gender · Stage 3"),
    dict(img="1441986300917-64674bd600d8", quote="Category 1 alone earns 38% of revenue. Categories 5, 1 and 8 make up 74% of every purchase made.",
         who="Category insight", role="Popularity and revenue · Stage 3"),
    dict(img="1522684462852-01b24e76b77d", quote="409 big spenders (6.9% of customers) bring 28% of revenue. They are VIPs, not fraud.",
         who="Anomaly insight", role="IQR on customer spend · Stage 6"),
    dict(img="1526152505827-d2f3b5b4a52a", quote="Customers who buy categories 10 and 11 also buy 15 74% of the time, 1.79x more than chance.",
         who="Combo insight", role="Apriori basket rules · Stage 5"),
]


# ------------------------------------------------------------------ global CSS
def inject_css():
    st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter+Tight:wght@300;400;500;600&family=JetBrains+Mono:wght@400;500&display=swap');
:root {{ --ink:{INK}; --paper:{PAPER}; --paper2:{PAPER2}; --blue:{BLUE}; --line:rgba(255,255,255,.09); --lineL:rgba(0,0,0,.12);
         --sans:'Inter Tight', 'Helvetica Neue', Arial, sans-serif; --mono:'JetBrains Mono', ui-monospace, monospace; }}

/* ---- IRL frame: real store photo behind the floating site ---- */
.stApp {{ background: linear-gradient(rgba(20,18,16,.35), rgba(20,18,16,.55)), url('{BACKDROP}') center/cover fixed; }}
header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], footer, [data-testid="stSidebar"],
[data-testid="collapsedControl"], [data-testid="stSidebarCollapsedControl"] {{ display:none !important; }}
.block-container {{ max-width: 1180px !important; padding: 0 !important; margin: 96px auto 80px !important;
   background: var(--ink); box-shadow: 0 40px 120px rgba(0,0,0,.55); outline: 1px solid rgba(255,255,255,.08); }}
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] {{ gap: 0 !important; }}
html, body, .stApp, p, span, div, label, input, button, textarea {{ font-family: var(--sans); }}
.corner {{ position: fixed; z-index: -1; font: 500 14px/1.65 var(--mono); letter-spacing: .04em; color: #f3f1ec;
   text-transform: uppercase; text-shadow: 0 1px 8px rgba(0,0,0,.35); pointer-events:none; }}
.corner.tl {{ top: 26px; left: 34px; }} .corner.tm {{ top: 26px; left: 15%; }} .corner.tr {{ top: 26px; right: 34px; }}
.corner.bl {{ bottom: 22px; left: 15%; }} .corner.br {{ bottom: 22px; right: 34px; }}
.frame-line {{ position: fixed; z-index: -1; background: rgba(255,255,255,.18); pointer-events:none; }}
@media (max-width: 1300px) {{ .corner.tm, .corner.bl {{ left: 120px; }} }}
@media (max-width: 900px) {{ .corner {{ display:none; }} .block-container {{ margin-top: 0 !important; }} }}
.block-container {{ position: relative; z-index: 2; }}

/* ---- typography ---- */
h1, h2, h3 {{ font-family: var(--sans) !important; font-weight: 400 !important; letter-spacing: -.035em !important; }}
.eyebrow {{ font: 500 11.5px/1 var(--mono); letter-spacing: .12em; text-transform: uppercase; color: #8b8f96; }}
.display {{ font-weight: 400; letter-spacing: -.045em; line-height: 1.0; margin: 0; }}
.lead {{ font-size: 15.5px; line-height: 1.55; color: #a3a6ab; max-width: 440px; }}
.light .lead, .lead.dark {{ color: #5d5f63; }}

/* ---- sections ---- */
.sec {{ position: relative; padding: 72px 64px; color: #eeece7; overflow: hidden; }}
.sec.light {{ background: var(--paper); color: #141414; }}
.sec.light2 {{ background: var(--paper2); color: #141414; }}
.sec.grid::before {{ content:""; position:absolute; inset:0; pointer-events:none; opacity:.55;
   background-image: repeating-linear-gradient(30deg, var(--line) 0 1px, transparent 1px 64px),
                     repeating-linear-gradient(150deg, var(--line) 0 1px, transparent 1px 64px); }}
.guides::after {{ content:""; position:absolute; inset:0 40px; pointer-events:none;
   border-left: 1px dashed var(--line); border-right: 1px dashed var(--line); }}
.light.guides::after, .light2.guides::after {{ border-color: var(--lineL); }}
.hr-dash {{ border-top: 1px dashed var(--line); margin: 0; }}
.light .hr-dash {{ border-color: var(--lineL); }}

/* keyed Streamlit containers painted as sections */
[class*="st-key-light"] {{ background: var(--paper); color: #141414; padding: 40px 64px 56px !important; }}
[class*="st-key-paper2"] {{ background: var(--paper2); color: #141414; padding: 40px 64px 56px !important; }}
[class*="st-key-dark"] {{ background: var(--ink); color: #eeece7; padding: 40px 64px 56px !important;
   background-image: repeating-linear-gradient(30deg, rgba(255,255,255,.045) 0 1px, transparent 1px 64px),
                     repeating-linear-gradient(150deg, rgba(255,255,255,.045) 0 1px, transparent 1px 64px); }}
[class*="st-key-light"] p, [class*="st-key-light"] li, [class*="st-key-light"] label, [class*="st-key-light"] span,
[class*="st-key-paper2"] p, [class*="st-key-paper2"] label, [class*="st-key-paper2"] span {{ color: #2a2a2a; }}
[class*="st-key-dark"] p, [class*="st-key-dark"] li, [class*="st-key-dark"] label, [class*="st-key-dark"] span {{ color: #d8d6d1; }}

/* ---- nav bar (horizontal radio) ---- */
.st-key-navbar {{ background: var(--ink); padding: 18px 40px 14px !important; border-bottom: 1px solid var(--line);
   position: sticky; top: 0; z-index: 50; }}
.st-key-navbar [data-testid="stHorizontalBlock"] {{ align-items: center; }}
.st-key-navbar [role="radiogroup"] {{ gap: 2px 26px !important; flex-wrap: wrap; }}
.st-key-navbar [role="radiogroup"] label {{ padding: 4px 0 !important; margin: 0 !important; cursor: pointer; }}
.st-key-navbar [role="radiogroup"] label > div:first-child {{ display: none !important; }}
.st-key-navbar [role="radiogroup"] label p {{ font-size: 13.5px !important; color: #8d9096 !important; transition: color .2s; }}
.st-key-navbar [role="radiogroup"] label:hover p {{ color: #fff !important; }}
.st-key-navbar [role="radiogroup"] label:has(input:checked) p {{ color: #fff !important; }}
.st-key-navbar [role="radiogroup"] label:has(input:checked) {{ box-shadow: inset 0 -1px 0 #fff; }}
.st-key-navbar [data-testid="stRadio"] > label {{ display:none; }}

/* ---- vertical module tabs (left column, like the product switcher) ---- */
[class*="st-key-vtabs"] [role="radiogroup"] {{ gap: 0 !important; flex-direction: column; width: 100%; }}
[class*="st-key-vtabs"] [role="radiogroup"] label {{ width: 100%; margin: 0 !important; padding: 26px 22px !important;
   border-bottom: 1px solid var(--line); cursor: pointer; transition: background .25s; }}
[class*="st-key-vtabs"] [role="radiogroup"] label > div:first-child {{ display: none !important; }}
[class*="st-key-vtabs"] [role="radiogroup"] label p {{ font-size: 18px !important; color: #6c6f74 !important; letter-spacing: -.02em; }}
[class*="st-key-vtabs"] [role="radiogroup"] label:hover p {{ color: #c9c9c9 !important; }}
[class*="st-key-vtabs"] [role="radiogroup"] label:has(input:checked) {{ background: rgba(255,255,255,.045); }}
[class*="st-key-vtabs"] [role="radiogroup"] label:has(input:checked) p {{ color: #fff !important; }}
[class*="st-key-vtabs"] [data-testid="stRadio"] > label {{ display:none; }}
[class*="st-key-light"] [class*="st-key-vtabs"] label {{ border-color: var(--lineL); }}
[class*="st-key-light"] [class*="st-key-vtabs"] label:has(input:checked) {{ background: rgba(0,0,0,.05); }}
[class*="st-key-light"] [class*="st-key-vtabs"] label:has(input:checked) p {{ color: #111 !important; }}

/* ---- segmented "industry" tabs (horizontal, underlined) ---- */
[class*="st-key-htabs"] [role="radiogroup"] {{ gap: 0 !important; border-bottom: 1px solid var(--lineL); flex-wrap: nowrap; overflow-x:auto; }}
[class*="st-key-htabs"] [role="radiogroup"] label {{ flex: 1; margin: 0 !important; padding: 10px 6px !important; cursor: pointer;
   border-bottom: 2px solid transparent; justify-content: center; }}
[class*="st-key-htabs"] [role="radiogroup"] label > div:first-child {{ display:none !important; }}
[class*="st-key-htabs"] [role="radiogroup"] label p {{ font-size: 12.5px !important; color: #8a8a8a !important; white-space: nowrap; }}
[class*="st-key-htabs"] [role="radiogroup"] label:has(input:checked) {{ border-bottom-color: #111; }}
[class*="st-key-htabs"] [role="radiogroup"] label:has(input:checked) p {{ color: #111 !important; }}
[class*="st-key-htabs"] [data-testid="stRadio"] > label {{ display:none; }}

/* ---- buttons: flat, square, quiet ---- */
.stButton > button, .stDownloadButton > button, [data-testid="stPopover"] button {{ border-radius: 2px !important; font-size: 13px !important;
   padding: 6px 14px !important; min-height: 0 !important; background: #ecebe6 !important; color: #111 !important;
   border: 1px solid #ecebe6 !important; transition: transform .15s, background .2s; }}
.stButton > button:hover, [data-testid="stPopover"] button:hover {{ background: #fff !important; transform: translateY(-1px); }}
.stButton > button p {{ color: #111 !important; }}
[class*="st-key-ghost"] .stButton > button {{ background: transparent !important; color: #eee !important; border: 1px solid #3a3a3a !important; }}
[class*="st-key-ghost"] .stButton > button p {{ color: #eee !important; }}
[class*="st-key-light"] [class*="st-key-ghost"] .stButton > button, [class*="st-key-paper2"] [class*="st-key-ghost"] .stButton > button
   {{ color: #111 !important; border-color: #bdbab3 !important; }}
[class*="st-key-light"] [class*="st-key-ghost"] .stButton > button p {{ color: #111 !important; }}
[class*="st-key-arrow"] .stButton > button {{ background: transparent !important; border: none !important; font-size: 22px !important; }}
[class*="st-key-arrow"] .stButton > button p {{ font-size: 22px !important; color: #111 !important; }}

/* ---- widgets in dark/light sections ---- */
[data-testid="stSlider"] [role="slider"] {{ background: var(--blue) !important; border-color: var(--blue) !important; }}
[data-baseweb="select"] > div, [data-baseweb="input"] > div {{ border-radius: 2px !important; }}
[data-testid="stMetric"] {{ border-top: 1px solid var(--line); padding-top: 14px; }}
[class*="st-key-light"] [data-testid="stMetric"] {{ border-color: var(--lineL); }}
[data-testid="stMetricValue"] {{ font-weight: 400 !important; letter-spacing: -.03em; }}
[data-testid="stMetricLabel"] p {{ font: 500 11px var(--mono) !important; text-transform: uppercase; letter-spacing: .08em; color:#8b8f96 !important; }}
[data-testid="stDataFrame"] {{ border: 1px solid var(--line); }}
[data-testid="stAlert"] {{ border-radius: 2px; }}
[data-testid="stExpander"] details {{ border-radius: 2px; }}

/* ---- cards ---- */
.cards {{ display:grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }}
.card {{ background: rgba(0,0,0,.035); border: 1px solid rgba(0,0,0,.06); padding: 18px 18px 16px; min-height: 128px;
   display:flex; flex-direction:column; justify-content:space-between; transition: background .25s, transform .25s; }}
.card:hover {{ background: rgba(0,0,0,.07); transform: translateY(-2px); }}
.card .t {{ font-size: 14px; color:#1b1b1b; }} .card .s {{ font: 400 11px/1.4 var(--mono); color:#7a7a7a; margin-top:6px; }}
.card svg {{ width: 40px; height: 40px; }}
.card:hover svg {{ animation: bob 1.2s ease-in-out infinite; }}

/* ---- feature rows (the "why" section) ---- */
.frow {{ display:grid; grid-template-columns: 300px 1fr; gap: 40px; padding: 30px 0; border-top: 1px dashed var(--lineL); }}
.frow .h {{ display:flex; gap: 12px; font-size: 16.5px; line-height:1.25; color:#171717; }}
.frow .h svg {{ flex: 0 0 22px; }}
.frow .b b {{ display:block; font-weight: 500; font-size: 14px; margin-bottom: 8px; color:#202020; }}
.frow .b {{ font-size: 13.5px; line-height: 1.55; color: #6a6a6a; max-width: 460px; }}

/* ---- hero feature strip with progress underline ---- */
.strip {{ display:grid; grid-template-columns: repeat(6, 1fr); gap: 22px; margin-top: 64px; }}
.strip div {{ font-size: 12.5px; line-height: 1.3; color: #7c7f84; padding-bottom: 12px; position: relative; }}
.strip div b {{ display:block; font-weight: 400; color: #e9e9e9; }}
.strip div::after {{ content:""; position:absolute; left:0; right:0; bottom:0; height:1px; background:#2c2c2c; }}
.strip div::before {{ content:""; position:absolute; left:0; bottom:0; height:1px; width:0; background:#fff; z-index:1;
   animation: fill 12s linear infinite; }}
.strip div:nth-child(2)::before {{ animation-delay: 2s; }} .strip div:nth-child(3)::before {{ animation-delay: 4s; }}
.strip div:nth-child(4)::before {{ animation-delay: 6s; }} .strip div:nth-child(5)::before {{ animation-delay: 8s; }}
.strip div:nth-child(6)::before {{ animation-delay: 10s; }}
@keyframes fill {{ 0% {{ width:0 }} 16.6% {{ width:100% }} 16.7%, 100% {{ width:0 }} }}

/* ---- story carousel ---- */
.story {{ display:grid; grid-template-columns: 42% 58%; background: #d6d2cb; min-height: 400px; animation: fadein .6s ease; }}
.story .img {{ background-size: cover; background-position: center; min-height: 400px; }}
.story .q {{ padding: 28px 30px; display:flex; flex-direction:column; justify-content:space-between; }}
.story .q p {{ font-size: 25px !important; line-height: 1.18; letter-spacing: -.03em; color: #161616 !important; margin:0; }}
.story .who {{ font-size: 13.5px; color:#1c1c1c; }} .story .who span {{ display:block; color:#77746f; margin-top: 4px; }}
.story .badge {{ width: 52px; height: 52px; background: #1b1b1b; display:flex; align-items:center; justify-content:center; }}
.stats {{ display:grid; grid-template-columns: repeat(3,1fr); border-top: 1px solid var(--lineL); }}
.stats div {{ padding: 26px 30px; border-right: 1px solid var(--lineL); }}
.stats div:last-child {{ border-right: none; }}
.stats b {{ display:block; font-weight: 400; font-size: 26px; letter-spacing: -.03em; color:#151515; }}
.stats span {{ font-size: 13px; color:#6d6a65; }}
.logos {{ display:flex; justify-content: space-around; align-items:center; padding: 26px 0; border-top: 1px dashed var(--lineL);
   border-bottom: 1px solid var(--lineL); }}
.logos span {{ font-size: 24px; letter-spacing: -.02em; color: #8f8b85; font-weight: 500; }}
.logos span:nth-child(2) {{ font-style: italic; font-weight: 600; letter-spacing: .06em; font-size: 19px; }}
.logos span:nth-child(3) {{ font-family: var(--mono); font-size: 18px; }}
.logos span:nth-child(4) {{ letter-spacing: .25em; font-weight: 600; }}

/* ---- footer ---- */
.foot {{ display:grid; grid-template-columns: 1.4fr 1fr 1fr 1fr; gap: 30px; padding: 56px 64px 30px; background: #161616; color:#ddd; }}
.foot h6 {{ font: 500 12.5px var(--sans); color:#fff; margin: 0 0 12px; }}
.foot a, .foot li {{ display:block; font-size: 12px; color:#7d7f84 !important; line-height: 2; text-decoration:none; list-style:none; }}
.foot a:hover {{ color:#fff !important; }}
.legal {{ display:flex; justify-content:space-between; padding: 16px 64px 22px; background:#161616; border-top:1px solid #262626;
   font: 400 11px var(--mono); color:#5f6166; }}

/* ---- splash (brand intro on first load) ---- */
.splash {{ position: fixed; inset: 0; z-index: 9999; background: #0d0d0d; display:flex; align-items:center; justify-content:center;
   flex-direction: column; gap: 26px; animation: splashout .8s ease 1.9s forwards; overflow:hidden; }}
.splash .ribbon {{ position:absolute; width: 140%; height: 120px; background: linear-gradient(90deg,#1a1a1a,#3a3a3a,#1a1a1a);
   transform: rotate(-38deg); opacity:.55; animation: ribbon 2.4s ease-in-out infinite alternate; }}
.splash .ribbon.r2 {{ transform: rotate(-38deg) translateY(260px); opacity: .35; animation-delay: .4s; }}
.splash .ribbon.r3 {{ transform: rotate(-38deg) translateY(-280px); opacity: .25; animation-delay: .8s; }}
.splash .mark {{ position: relative; display:flex; align-items:center; gap: 18px; color:#fff; font: 600 64px var(--sans);
   letter-spacing: -.02em; animation: rise .9s cubic-bezier(.2,.8,.2,1) both; }}
.splash .tag {{ position: relative; font: 500 12px var(--mono); letter-spacing: .3em; color:#bbb; animation: rise .9s .25s both; }}
@keyframes splashout {{ to {{ opacity: 0; visibility: hidden; }} }}
@keyframes ribbon {{ from {{ margin-left: -40px; }} to {{ margin-left: 40px; }} }}
@keyframes rise {{ from {{ opacity:0; transform: translateY(18px); }} to {{ opacity:1; transform:none; }} }}

/* ---- isometric scene animations ---- */
@keyframes bob {{ 0%,100% {{ transform: translateY(0) }} 50% {{ transform: translateY(-7px) }} }}
@keyframes drop {{ from {{ transform: translateY(-60px); opacity: 0 }} to {{ transform: none; opacity: 1 }} }}
@keyframes dash {{ to {{ stroke-dashoffset: -400 }} }}
@keyframes spin {{ to {{ transform: rotate(360deg) }} }}
@keyframes fadein {{ from {{ opacity: 0; transform: translateY(8px) }} to {{ opacity: 1; transform: none }} }}
@keyframes grow {{ from {{ transform: scaleY(0) }} to {{ transform: scaleY(1) }} }}
@keyframes pulse {{ 0%,100% {{ opacity:.35 }} 50% {{ opacity:1 }} }}
.bob {{ animation: bob 4s ease-in-out infinite; transform-box: fill-box; }}
.drop {{ animation: drop .9s cubic-bezier(.2,.8,.2,1) both; transform-box: fill-box; }}
.orbit {{ stroke-dasharray: 5 6; animation: dash 30s linear infinite; }}
.spin {{ animation: spin 18s linear infinite; transform-box: fill-box; transform-origin: center; }}
.pulse {{ animation: pulse 2.4s ease-in-out infinite; }}
.fade {{ animation: fadein .7s ease both; }}
.iso-tag {{ font: 500 9px var(--mono); letter-spacing: .06em; text-transform: uppercase; }}
.hoverlift g.cube {{ transition: transform .3s; }}
.hoverlift g.cube:hover {{ transform: translateY(-10px); }}

/* ================= cinematic scroll motion ================= */
html, [data-testid="stMain"], [data-testid="stAppScrollToBottomContainer"] {{ scroll-behavior: smooth; }}
@keyframes reveal {{ from {{ opacity: 0; transform: translateY(70px) scale(.97); filter: blur(10px); }}
                     to {{ opacity: 1; transform: none; filter: none; }} }}
@keyframes wipe {{ from {{ clip-path: inset(0 100% 0 0); opacity:.2 }} to {{ clip-path: inset(0 0 0 0); opacity:1 }} }}
@keyframes barup {{ from {{ transform: scaleY(0); opacity:.2 }} to {{ transform: scaleY(1); opacity:1 }} }}
@keyframes draw {{ from {{ stroke-dashoffset: 3000 }} to {{ stroke-dashoffset: 0 }} }}
@keyframes pop {{ from {{ transform: scale(0); opacity:0 }} to {{ transform: scale(1); opacity:1 }} }}
@keyframes progress {{ from {{ transform: scaleX(0) }} to {{ transform: scaleX(1) }} }}
@keyframes glowpulse {{ 0%,100% {{ opacity:.55 }} 50% {{ opacity:1 }} }}

.reveal-me, [class*="st-key-light"], [class*="st-key-dark"], [class*="st-key-paper2"], .sec, .frow, .card, .stats > div,
.story, .foot, [data-testid="stMetric"] {{ animation: reveal 1s cubic-bezier(.16,1,.3,1) both; }}
[data-testid="stPlotlyChart"] {{ animation: wipe 1.3s cubic-bezier(.65,0,.35,1) both; position: relative; }}
/* chart vignette + glow frame */
[class*="st-key-dark"] [data-testid="stPlotlyChart"] {{ background: radial-gradient(120% 90% at 50% 0%, rgba(47,60,255,.10), rgba(0,0,0,0) 60%);
   border: 1px solid rgba(255,255,255,.06); padding: 6px 8px; }}
[class*="st-key-dark"] [data-testid="stPlotlyChart"]::before {{ content:""; position:absolute; left:0; right:0; top:0; height:1px;
   background: linear-gradient(90deg, transparent, {BLUE}, transparent); animation: glowpulse 3.5s ease-in-out infinite; }}
[class*="st-key-dark"] .js-plotly-plot .barlayer, [class*="st-key-dark"] .js-plotly-plot .scatterlayer .js-line {{
   filter: drop-shadow(0 0 7px rgba(47,60,255,.55)); }}
.js-plotly-plot .barlayer .point path {{ transform-box: fill-box; transform-origin: bottom; animation: barup 1.1s cubic-bezier(.2,.9,.2,1) both; }}
.js-plotly-plot .scatterlayer .js-line {{ stroke-dasharray: 3000; animation: draw 2s ease-out both; }}
.js-plotly-plot .scatterlayer .points path {{ transform-box: fill-box; transform-origin: center; animation: pop .8s cubic-bezier(.3,1.6,.5,1) both; }}
.js-plotly-plot .pielayer .slice {{ animation: fadein 1s ease both; }}
.scroll-progress {{ position: fixed; top: 0; left: 0; right: 0; height: 2px; z-index: 10000; background: {BLUE};
   transform-origin: left; transform: scaleX(0); box-shadow: 0 0 10px {BLUE}; }}

/* when the browser supports scroll-driven animations, tie every effect to the scroll position */
@supports (animation-timeline: view()) {{
  .reveal-me, [class*="st-key-light"], [class*="st-key-dark"], [class*="st-key-paper2"], .sec, .frow, .card, .stats > div,
  .story, .foot, [data-testid="stMetric"] {{ animation-timeline: view(); animation-range: entry 0% cover 28%; animation-duration: auto; }}
  [data-testid="stPlotlyChart"] {{ animation-timeline: view(); animation-range: entry 5% cover 35%; animation-duration: auto; }}
  .js-plotly-plot .barlayer .point path, .js-plotly-plot .scatterlayer .js-line, .js-plotly-plot .scatterlayer .points path {{
     animation-timeline: view(); animation-range: entry 10% cover 40%; animation-duration: auto; }}
  .stApp {{ timeline-scope: --page; }} [data-testid="stMain"] {{ scroll-timeline: --page block; }}
  .scroll-progress {{ animation: progress linear both; animation-timeline: --page; }}
}}

/* ================= text motion: plays in when scrolling down, reverses when scrolling up ================= */
@keyframes textin {{ from {{ opacity:0; transform: translateY(.55em) skewY(3deg); clip-path: inset(0 0 100% 0); letter-spacing: .02em; filter: blur(6px); }}
                     to {{ opacity:1; transform: none; clip-path: inset(0 0 -20% 0); filter: none; }} }}
@keyframes textout {{ from {{ opacity:1; transform:none; filter:none; }} to {{ opacity:0; transform: translateY(-.35em); filter: blur(5px); }} }}
@keyframes leadin {{ from {{ opacity:0; transform: translateY(22px); filter: blur(4px); }} to {{ opacity:1; transform:none; filter:none; }} }}
@keyframes eyebrowin {{ from {{ opacity:0; letter-spacing: .6em; }} to {{ opacity:1; letter-spacing: .12em; }} }}
@keyframes underline {{ from {{ background-size: 0% 1px; }} to {{ background-size: 100% 1px; }} }}
@keyframes numberin {{ from {{ opacity:0; transform: translateY(30px) scale(.8); filter: blur(8px); }} to {{ opacity:1; transform:none; filter:none; }} }}
.display, h1.display, h2.display {{ animation: textin 1.1s cubic-bezier(.16,1,.3,1) both; will-change: transform, opacity; }}
.lead, .frow .b, .story .q p, .card .t {{ animation: leadin 1s cubic-bezier(.16,1,.3,1) .12s both; }}
.eyebrow {{ animation: eyebrowin 1.2s cubic-bezier(.16,1,.3,1) both; }}
.stats b, [data-testid="stMetricValue"] {{ display:inline-block; animation: numberin 1s cubic-bezier(.2,1.2,.3,1) both; }}
.frow .h span {{ background: linear-gradient(currentColor,currentColor) left bottom / 0% 1px no-repeat; animation: underline 1.2s ease .3s both; }}
@supports (animation-timeline: view()) {{
  .display, h1.display, h2.display {{ animation: textin both, textout both; animation-timeline: view(), view();
     animation-range: entry 5% cover 32%, exit 25% exit 100%; animation-duration: auto, auto; }}
  .lead, .frow .b, .story .q p, .card .t {{ animation: leadin both, textout both; animation-timeline: view(), view();
     animation-range: entry 10% cover 36%, exit 30% exit 100%; animation-duration: auto, auto; animation-delay: 0s, 0s; }}
  .eyebrow {{ animation: eyebrowin both, textout both; animation-timeline: view(), view();
     animation-range: entry 0% cover 30%, exit 30% exit 100%; animation-duration: auto, auto; }}
  .stats b, [data-testid="stMetricValue"] {{ animation: numberin both; animation-timeline: view(); animation-range: entry 10% cover 30%; animation-duration: auto; }}
  .frow .h span {{ animation: underline both; animation-timeline: view(); animation-range: entry 30% cover 45%; animation-duration: auto; animation-delay: 0s; }}
}}

/* ================= page transitions ================= */
/* old page blurs out while Streamlit builds the new one */
[data-stale="true"] {{ opacity: .15 !important; filter: blur(6px) saturate(.4); transform: scale(.985); transition: all .35s ease; }}
@keyframes curtain {{ 0% {{ transform: translateY(0) }} 38% {{ transform: translateY(0) }} 100% {{ transform: translateY(-101%) }} }}
@keyframes curtain2 {{ 0% {{ transform: translateY(0) }} 48% {{ transform: translateY(0) }} 100% {{ transform: translateY(-101%) }} }}
@keyframes ptitle {{ 0% {{ opacity:0; transform: translateY(40px); clip-path: inset(0 0 100% 0) }} 25%,45% {{ opacity:1; transform:none; clip-path: inset(0 0 -10% 0) }}
                    70%,100% {{ opacity:0; transform: translateY(-50px) }} }}
@keyframes pagein {{ from {{ opacity:0; transform: translateY(60px); filter: blur(8px) }} to {{ opacity:1; transform:none; filter:none }} }}
.pt {{ position: fixed; inset: 0; z-index: 9998; pointer-events: none; }}
.pt .c2 {{ position:absolute; inset:0; background:{BLUE}; animation: curtain2 1.25s cubic-bezier(.77,0,.18,1) both; }}
.pt .c1 {{ position:absolute; inset:0; background:#0e0e0e; animation: curtain 1.15s cubic-bezier(.77,0,.18,1) both;
           display:flex; align-items:center; justify-content:center; flex-direction:column; gap:14px; }}
.pt .c1 b {{ font: 400 64px/1 var(--sans); letter-spacing:-.045em; color:#f3f1ec; animation: ptitle 1.15s cubic-bezier(.16,1,.3,1) both; }}
.pt .c1 i {{ font: 500 11px var(--mono); letter-spacing:.2em; text-transform:uppercase; color:#8b8f96; font-style:normal;
             animation: ptitle 1.15s cubic-bezier(.16,1,.3,1) .05s both; }}
.page-enter ~ div, .page-enter {{ animation: pagein .9s cubic-bezier(.16,1,.3,1) .55s both; }}
@media (prefers-reduced-motion: reduce) {{ *, *::before {{ animation: none !important; transition: none !important; }} }}
</style>
<div class="scroll-progress"></div>
""", unsafe_allow_html=True)


def frame_labels():
    st.markdown("""
<div class="corner tl">InsightMart</div>
<div class="corner tm">Black Friday decoded<br>Retail intelligence platform</div>
<div class="corner tr">Global</div>
<div class="corner bl">550,068 receipts</div>
<div class="corner br">Data Mining · 2026</div>
<div class="frame-line" style="top:134px;left:0;right:0;height:1px"></div>
<div class="frame-line" style="top:0;bottom:0;left:calc(50% - 590px);width:1px"></div>
<div class="frame-line" style="top:0;bottom:0;right:calc(50% - 590px);width:1px"></div>
""", unsafe_allow_html=True)


def logo_svg(size=22, color="#fff"):
    # Brand mark: a cube seen from above, split into a shopping-bag shape
    return f"""<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none">
<path d="M12 2 21 7v10l-9 5-9-5V7z" stroke="{color}" stroke-width="1.6"/>
<path d="M3 7l9 5 9-5M12 12v10" stroke="{color}" stroke-width="1.6"/>
<path d="M8.5 9.6 15.5 5.8" stroke="{color}" stroke-width="1.6"/></svg>"""


def splash():
    if st.session_state.get("_splash_done"):
        return
    st.session_state["_splash_done"] = True
    st.markdown(f"""<div class="splash"><div class="ribbon"></div><div class="ribbon r2"></div><div class="ribbon r3"></div>
<div class="mark">{logo_svg(64)}INSIGHTMART</div><div class="tag">BLACK FRIDAY · DECODED</div></div>""", unsafe_allow_html=True)


# ------------------------------------------------------------------ isometric drawing
C30, S30 = math.cos(math.radians(30)), 0.5

def _shade(hex_color, f):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(c * f))) for c in (r, g, b))


def iso_box(cx, cy, w, d, h, color=BLUE, stroke=None, label="", cls="", delay=0.0, wire=False, label_color="#fff"):
    """Isometric box whose top-front corner sits at (cx, cy). w along +x axis, d along +y axis, h height."""
    ax, ay = w * C30, w * S30           # x-axis direction (right-down)
    bx, by = -d * C30, d * S30          # y-axis direction (left-down)
    top = [(cx, cy - h), (cx + ax, cy + ay - h), (cx + ax + bx, cy + ay + by - h), (cx + bx, cy + by - h)]
    right = [(cx + ax, cy + ay - h), (cx + ax + bx, cy + ay + by - h), (cx + ax + bx, cy + ay + by), (cx + ax, cy + ay)]
    left = [(cx + bx, cy + by - h), (cx + ax + bx, cy + ay + by - h), (cx + ax + bx, cy + ay + by), (cx + bx, cy + by)]
    pts = lambda P: " ".join(f"{x:.1f},{y:.1f}" for x, y in P)
    if wire:
        fills, sw, st_ = ("none", "none", "none"), 1, stroke or "#9a9a9a"
    else:
        fills, sw, st_ = (_shade(color, 1.12), _shade(color, .72), _shade(color, .9)), 1, stroke or _shade(color, 1.45)
    style = f' style="animation-delay:{delay}s"' if delay else ""
    tx, ty = cx + (ax + bx) / 2, cy + (ay + by) / 2 - h
    # Text laid flat on the top face: matrix maps text x to the box's x-axis and text y to its y-axis
    txt = (f'<text x="0" y="3" text-anchor="middle" class="iso-tag" fill="{label_color}" '
           f'transform="matrix({C30:.4f} {S30} {-C30:.4f} {S30} {tx:.1f} {ty:.1f})">{label}</text>') if label else ""
    return (f'<g class="cube {cls}"{style}><polygon points="{pts(left)}" fill="{fills[1]}" stroke="{st_}" stroke-width="{sw}"/>'
            f'<polygon points="{pts(right)}" fill="{fills[2]}" stroke="{st_}" stroke-width="{sw}"/>'
            f'<polygon points="{pts(top)}" fill="{fills[0]}" stroke="{st_}" stroke-width="{sw}"/>{txt}</g>')


def iso_grid(w, h, step=48, color="rgba(255,255,255,.07)"):
    lines = []
    for i in range(-h // step - 4, (w + h) // step + 4):
        x = i * step
        lines.append(f'<line x1="{x}" y1="0" x2="{x - h / math.tan(math.radians(30))}" y2="{h}" stroke="{color}"/>')
        lines.append(f'<line x1="{x - w}" y1="0" x2="{x - w + h / math.tan(math.radians(30))}" y2="{h}" stroke="{color}"/>')
    return "".join(lines)


def hero_scene():
    W, H = 560, 430
    cubes = [
        iso_box(170, 190, 58, 58, 58, label="Shop", cls="bob drop", delay=.1),
        iso_box(372, 112, 62, 62, 62, label="Mine", cls="bob drop", delay=.35),
        iso_box(318, 262, 62, 62, 66, label="Cluster", cls="bob drop", delay=.6),
        iso_box(436, 318, 34, 34, 34, label="Rules", cls="bob drop", delay=.85),
    ]
    globe = """<g class="spin" opacity=".9"><circle cx="280" cy="225" r="17" fill="none" stroke="#bbb"/>
<ellipse cx="280" cy="225" rx="7" ry="17" fill="none" stroke="#bbb"/><ellipse cx="280" cy="225" rx="17" ry="6" fill="none" stroke="#bbb"/></g>"""
    tag = """<g class="fade" style="animation-delay:1.1s"><rect x="372" y="44" width="112" height="16" fill="#e8e8e8" transform="rotate(16 372 44)"/>
<text x="378" y="56" class="iso-tag" fill="#111" transform="rotate(16 372 44)">Retail intelligence</text>
<line x1="380" y1="62" x2="380" y2="118" stroke="#cfcfcf" stroke-width="1"/></g>"""
    return f"""<svg viewBox="0 0 {W} {H}" width="100%" style="max-width:560px;display:block;margin:auto">
<defs><clipPath id="hc"><rect width="{W}" height="{H}"/></clipPath></defs>
<g clip-path="url(#hc)" opacity=".8">{iso_grid(W, H, 46, "rgba(255,255,255,.05)")}</g>
<ellipse cx="290" cy="235" rx="250" ry="150" fill="none" stroke="#bdbdbd" stroke-width="1.2" class="orbit"/>
<line x1="300" y1="70" x2="300" y2="400" stroke="#777" stroke-width="1"/>
{globe}{''.join(cubes)}{tag}
<circle r="3.5" fill="#fff"><animateMotion dur="9s" repeatCount="indefinite" path="M40,235 a250,150 0 1,0 500,0 a250,150 0 1,0 -500,0"/></circle>
</svg>"""


def module_scene(label="Data", color=BLUE, h=24, tall=False):
    """Single blue slab on the isometric floor with a fading list, like the product sections."""
    W, H = 520, 300
    stack = ""
    if tall:
        stack = "".join(iso_box(250, 150 - i * 34, 70, 70, 30, wire=True, stroke="#5a5a5a", cls="drop", delay=i * .15) for i in range(3, 0, -1))
    return f"""<svg viewBox="0 0 {W} {H}" width="100%" style="display:block">
<g opacity=".9">{iso_grid(W, H, 44, "rgba(255,255,255,.06)")}</g>{stack}
{iso_box(250, 168, 78, 78, h, color=color, label=label, cls="bob drop")}
<g class="pulse"><circle cx="372" cy="104" r="3" fill="#fff"/></g></svg>"""


def platform_scene(segments):
    """Coloured cubes on a long isometric platform: one cube per customer segment, height = revenue share."""
    W, H = 820, 330
    plat = iso_box(250, 150, 420, 120, 34, color="#efede8", stroke="#9b978f")
    body, x, y = [], 300, 140
    for i, (name, share, color) in enumerate(segments):
        hgt = 26 + share * 2.0
        cx, cy = x + i * 62 * C30, y + i * 62 * S30 - 50 + 10
        body.append(iso_box(cx, cy, 54, 54, hgt, color=color, stroke=_shade(color, .55), cls="drop", delay=.15 * i))
        tx, ty = cx - 14, cy - hgt - 56 - (i % 2) * 18
        body.append(f'<g class="fade" style="animation-delay:{.6 + .15 * i}s"><line x1="{cx:.0f}" y1="{cy - hgt - 6:.0f}" x2="{cx:.0f}" y2="{ty + 14:.0f}" stroke="#555"/>'
                    f'<rect x="{tx - 40:.0f}" y="{ty:.0f}" width="112" height="28" fill="#2a2a2a"/>'
                    f'<text x="{tx - 34:.0f}" y="{ty + 12:.0f}" class="iso-tag" fill="#fff">{name[:16]}</text>'
                    f'<text x="{tx - 34:.0f}" y="{ty + 23:.0f}" class="iso-tag" fill="#9a9a9a">{share:.1f}% revenue</text></g>')
    # Brand name printed on the platform's long front face (text runs along the x-axis, letters stand upright)
    fx, fy = 250 - 120 * C30 + 22 * C30, 150 + 120 * S30 + 22 * S30
    brand = (f'<text x="0" y="0" fill="#2a2a2a" style="font:600 13px var(--sans);letter-spacing:.04em" '
             f'transform="matrix({C30:.4f} {S30} 0 1 {fx:.1f} {fy - 12:.1f})">◆ INSIGHTMART</text>')
    return f'<svg viewBox="0 0 {W} {H}" width="100%" class="hoverlift" style="display:block">{plat}{brand}{"".join(body)}</svg>'


def wire_corner_scene():
    W, H = 900, 250
    return f"""<svg viewBox="0 0 {W} {H}" width="100%" style="display:block">
{iso_box(140, 120, 110, 110, 110, wire=True, stroke="#b1ada6")}{iso_box(760, 110, 110, 110, 110, wire=True, stroke="#b1ada6")}
<g class="pulse"><circle cx="140" cy="10" r="6" fill="none" stroke="#666"/><circle cx="760" cy="0" r="6" fill="none" stroke="#666"/>
<circle cx="45" cy="170" r="6" fill="none" stroke="#666"/><circle cx="855" cy="160" r="6" fill="none" stroke="#666"/></g></svg>"""


ICON_PATHS = [
    "M12 3 20 7.5v9L12 21l-8-4.5v-9z M4 7.5l8 4.5 8-4.5 M12 12v9",
    "M5 8h14l-1.3 12H6.3z M9 8V6a3 3 0 0 1 6 0v2",
    "M4 18 9 12l4 3 7-8 M15 7h5v5",
    "M6 6h5v5H6z M13 13h5v5h-5z M11 8.5h4.5V13 M8.5 11v4.5H13",
    "M12 4v16 M4 12h16 M7 7l10 10 M17 7 7 17",
    "M10.5 4a6.5 6.5 0 1 1 0 13 6.5 6.5 0 0 1 0-13z M15.5 15.5 20 20",
]

def icon(i, color="#3a3a3a", size=40):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.1" '
            f'stroke-linejoin="round"><path d="{ICON_PATHS[i % len(ICON_PATHS)]}"/></svg>')


def html(s):
    st.markdown(s, unsafe_allow_html=True)


# ------------------------------------------------------------------ plotly styling
def style_fig(fig, light=False, height=None, legend=True):
    fg, grid = ("#2a2a2a", "rgba(0,0,0,.08)") if light else ("#d4d2cd", "rgba(255,255,255,.07)")
    fig.update_layout(template="none", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Inter Tight, Helvetica Neue, Arial", color=fg, size=12.5), colorway=COLORWAY,
                      title=dict(font=dict(size=15, color=fg), x=0, xanchor="left"), margin=dict(l=10, r=10, t=48, b=10),
                      hoverlabel=dict(font_family="JetBrains Mono", bgcolor="#111", font_color="#fff", bordercolor="#333"),
                      legend=dict(orientation="h", y=1.08, x=0, font=dict(size=11)) if legend else None, showlegend=legend)
    axis = dict(gridcolor=grid, griddash="dot", zerolinecolor=grid, linecolor=grid, showspikes=True, spikecolor=BLUE,
                spikethickness=1, spikedash="dot", spikemode="across", tickfont=dict(family="JetBrains Mono", size=10.5),
                title_font=dict(family="JetBrains Mono", size=11))
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    # cinematic finish: bigger editorial title, smooth glowing lines, crisp bars, soft points
    fig.update_layout(title_font=dict(size=19, family="Inter Tight, Helvetica Neue, Arial"), bargap=0.32,
                      hovermode="closest", transition=dict(duration=600, easing="cubic-in-out"))
    edge = "#f4f2ed" if light else "#141414"
    for t in fig.data:
        if t.type == "bar":
            t.update(marker_line_width=0, opacity=0.95)
        elif t.type == "scatter" and t.mode and "lines" in t.mode:
            t.update(line_shape="spline", line_width=3)
        elif t.type == "scatter":
            t.update(marker_line=dict(width=0.6, color=edge))
        elif t.type == "pie":
            t.update(pull=[0.06] + [0] * (len(t.labels) - 1) if t.labels is not None else None, rotation=90)
        elif t.type == "histogram":
            t.update(marker_line=dict(width=0.5, color=edge))
    if height:
        fig.update_layout(height=height)
    return fig


def section_head(num, eyebrow, title, lead, light=False, center=False):
    color = "#151515" if light else "#f2f0eb"
    align = "text-align:center;margin:0 auto;" if center else ""
    lead_cls = "lead dark" if light else "lead"
    html(f"""<div class="fade" style="{align}max-width:{'640px' if center else 'none'}">
<div class="eyebrow">{num} — {eyebrow}</div>
<h2 class="display" style="font-size:44px;color:{color};margin:14px 0 14px;{align}">{title}</h2>
<p class="{lead_cls}" style="{align}">{lead}</p></div>""")


def page_transition(page, num):
    """Cinematic curtain when the user switches page, then scroll back to the top."""
    prev = st.session_state.get("_prev_page")
    st.session_state["_prev_page"] = page
    if prev is None or prev == page:
        return
    st.session_state["_pt_n"] = st.session_state.get("_pt_n", 0) + 1
    n = st.session_state._pt_n
    # Streamlit reuses DOM nodes, so give the keyframes a fresh name every time: a new animation-name always replays
    html(f"""<style>
@keyframes c1_{n} {{ 0%,38% {{ transform: translateY(0) }} 100% {{ transform: translateY(-101%) }} }}
@keyframes c2_{n} {{ 0%,48% {{ transform: translateY(0) }} 100% {{ transform: translateY(-101%) }} }}
@keyframes t_{n} {{ 0% {{ opacity:0; transform: translateY(40px); clip-path: inset(0 0 100% 0) }} 25%,45% {{ opacity:1; transform:none; clip-path: inset(0 0 -10% 0) }}
                   70%,100% {{ opacity:0; transform: translateY(-50px) }} }}
@keyframes in_{n} {{ from {{ opacity:0; transform: translateY(50px); filter: blur(8px) }} to {{ opacity:1; transform:none; filter:none }} }}
.pt .c1 {{ animation-name: c1_{n} !important; }} .pt .c2 {{ animation-name: c2_{n} !important; }}
.pt .c1 b, .pt .c1 i {{ animation-name: t_{n} !important; }}
[class*="st-key-dark_head"] {{ animation: in_{n} .9s cubic-bezier(.16,1,.3,1) .5s both !important; }}
</style><div class="pt"><div class="c2"></div><div class="c1"><i>{num} / InsightMart</i><b>{page}</b></div></div>""")
    import streamlit.components.v1 as components
    components.html(f"""<script>/*{st.session_state._pt_n}*/
const m = window.parent.document.querySelector('[data-testid="stMain"]');
if (m) m.scrollTo({{top: 0, behavior: 'instant'}});</script>""", height=0)
