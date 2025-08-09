
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(
    page_title="Commercial Services Explorer — 2024",
    page_icon="📊",
    layout="wide"
)

# ====== THEME / STYLES (CSS) ======
st.markdown("""
<style>
section.main > div {
  padding-top: 0.8rem;
}
h1, h2, h3, h4 {
  letter-spacing: .2px;
}
div[data-testid="stMetric"] {
  background: linear-gradient(180deg, #0B1324, #0F1B33);
  color: #EAEFF7;
  padding: 16px;
  border-radius: 16px;
  border: 1px solid #1F2937;
  box-shadow: 0 6px 24px rgba(2,12,27,.15);
}
section[data-testid="stSidebar"] {
  background: #0A1020;
  color: #EAEFF7;
}
.footer {
  margin-top: 24px;
  padding: 14px 0;
  border-top: 1px solid #1F2937;
  opacity: 0.9;
}
body[data-lang="ar"] * {
  direction: rtl !important;
  text-align: right !important;
  font-family: "Tahoma", "Cairo", "Segoe UI", sans-serif !important;
}
</style>
""", unsafe_allow_html=True)

# ====== I18N ======
def t(key: str, lang: str) -> str:
    AR = {
        "title": "لوحة استكشاف الخدمات التجارية — 2024",
        "subtitle": "لوحة تفاعلية لاستكشاف الخدمات التجارية حسب الفئة والبلدية الفرعية والحي.",
        "uploader": "ارفع ملف CSV (اختياري إن لم يتم اكتشافه تلقائيًا)",
        "warn_miss": "تعذر العثور على الملف. ضع **cleaned_commercial_services_2024.csv** بجانب **app.py** أو ارفعه من هنا.",
        "filters": "عوامل التصفية",
        "sub_muni": "البلدية الفرعية",
        "district": "الحي",
        "category": "الفئة",
        "kpi_total": "إجمالي السجلات",
        "kpi_cats": "عدد الفئات",
        "kpi_subs": "عدد البلديات الفرعية",
        "top_categories": "أعلى الفئات",
        "top_subs": "أعلى البلديات الفرعية",
        "top_dists": "أعلى الأحياء",
        "heat": "الفئة × البلدية الفرعية",
        "raw": "البيانات الخام",
        "lang": "اللغة",
        "rights": "جميع الحقوق محفوظة © 2025 Abdulrahman Mahnashi — X: @Abu_77NSH",
    }
    EN = {
        "title": "Commercial Services Explorer — 2024",
        "subtitle": "Interactive explorer for commercial services by category, sub-municipality, and district.",
        "uploader": "Upload CSV (optional if not auto-detected)",
        "warn_miss": "CSV not found. Place **cleaned_commercial_services_2024.csv** next to **app.py**, or upload it above.",
        "filters": "Filters",
        "sub_muni": "Sub-municipality",
        "district": "District",
        "category": "Category",
        "kpi_total": "Total records",
        "kpi_cats": "Categories",
        "kpi_subs": "Sub-municipalities",
        "top_categories": "Top Categories",
        "top_subs": "Top Sub-municipalities",
        "top_dists": "Top Districts",
        "heat": "Category × Sub-municipality",
        "raw": "Raw Data",
        "lang": "Language",
        "rights": "All rights reserved © 2025 Abdulrahman Mahnashi — X: @Abu_77NSH",
    }
    return (AR if lang == "ar" else EN)[key]

if "lang" not in st.session_state:
    st.session_state.lang = "ar"

# Language switch
col_lang1, col_lang2 = st.columns([8,2])
with col_lang2:
    lang = st.selectbox(t("lang", st.session_state.lang), ["العربية", "English"],
                        index=(0 if st.session_state.lang=="ar" else 1))
    st.session_state.lang = "ar" if lang == "العربية" else "en"

# RTL toggle via body attribute
st.markdown(f"""
<script>
const body = window.parent.document.querySelector('body');
if (body) {{
  body.setAttribute('data-lang', '{st.session_state.lang}');
}}
</script>
""", unsafe_allow_html=True)

# ====== DATA LOADING ======
@st.cache_data(show_spinner=True)
def load_csv(csv_bytes=None):
    if csv_bytes is not None:
        return pd.read_csv(csv_bytes)
    here = Path(__file__).resolve().parent
    candidate = here / "cleaned_commercial_services_2024.csv"
    if candidate.exists():
        return pd.read_csv(candidate)
    if Path("cleaned_commercial_services_2024.csv").exists():
        return pd.read_csv("cleaned_commercial_services_2024.csv")
    return None

st.title(("📊 " + t("title", st.session_state.lang)))
st.write(t("subtitle", st.session_state.lang))

uploaded = st.file_uploader(t("uploader", st.session_state.lang), type=["csv"])
df = load_csv(uploaded)
if df is None:
    st.warning(t("warn_miss", st.session_state.lang))
    st.stop()

# ====== COLUMN DETECTION ======
df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
cols = df.columns.tolist()

def pick_first(options):
    for c in options:
        if c in cols:
            return c
    return None

cat_col = pick_first(["commercial_category","الفئة_التجارية","category"])
sub_col = pick_first(["sub-municipality_name","اسم_بلدية_فرعية","sub_municipality","submunicipality"])
dist_col = pick_first(["district_name","اسم_الحي","neighborhood_name","district","neighborhood","حي","حى"])

count_candidates = [c for c in cols if any(k in c for k in ["count","number","total","qty","quantity"])]
if not count_candidates:
    df["count"] = 1
    count_col = "count"
else:
    count_col = count_candidates[0]

# Fallbacks
if cat_col is None:
    cat_col = next((c for c in cols if any(k in c for k in ["category","sector","activity","type"])), None)
if sub_col is None:
    sub_col = next((c for c in cols if ("sub" in c and any(k in c for k in ["municipality","munic","baladiya","baladia"]))), None)
    if sub_col is None:
        sub_col = next((c for c in cols if any(k in c for k in ["بلدية","البلدية","فرعية"])), None)
if dist_col is None:
    dist_col = next((c for c in cols if any(k in c for k in ["district","neighborhood","neighbourhood","حي","حى"])), None)

# ====== CATEGORY COLOR MAP ======
palette = px.colors.qualitative.Set3 + px.colors.qualitative.Set2 + px.colors.qualitative.Set1
if cat_col:
    unique_cats = sorted(df[cat_col].dropna().astype(str).unique())
    color_map = {cat: palette[i % len(palette)] for i, cat in enumerate(unique_cats)}
else:
    color_map = {}

# ====== FILTERS ======
with st.sidebar:
    st.header(t("filters", st.session_state.lang))
    sub_choices = st.multiselect(t("sub_muni", st.session_state.lang),
                                 sorted(df[sub_col].dropna().astype(str).unique())) if sub_col else []
    dist_choices = st.multiselect(t("district", st.session_state.lang),
                                  sorted(df[dist_col].dropna().astype(str).unique())) if dist_col else []
    cat_choices = st.multiselect(t("category", st.session_state.lang),
                                 sorted(df[cat_col].dropna().astype(str).unique())) if cat_col else []

df_f = df.copy()
if sub_col and sub_choices:
    df_f = df_f[df_f[sub_col].astype(str).isin(sub_choices)]
if dist_col and dist_choices:
    df_f = df_f[df_f[dist_col].astype(str).isin(dist_choices)]
if cat_col and cat_choices:
    df_f = df_f[df_f[cat_col].astype(str).isin(cat_choices)]

# ====== KPIs ======
k1, k2, k3 = st.columns(3)
k1.metric(t("kpi_total", st.session_state.lang), f"{int(df_f[count_col].sum()):,}")
if cat_col:
    k2.metric(t("kpi_cats", st.session_state.lang), df_f[cat_col].nunique())
if sub_col:
    k3.metric(t("kpi_subs", st.session_state.lang), df_f[sub_col].nunique())

# ====== CHARTS ======
if cat_col:
    top_cat = df_f.groupby(cat_col)[count_col].sum().sort_values(ascending=False).head(20).reset_index()
    fig1 = px.bar(top_cat, x=count_col, y=cat_col, orientation="h",
                  title=t("top_categories", st.session_state.lang),
                  color=cat_col, color_discrete_map=color_map)
    st.plotly_chart(fig1, use_container_width=True)

if sub_col:
    top_sub = df_f.groupby(sub_col)[count_col].sum().sort_values(ascending=False).head(20).reset_index()
    fig2 = px.bar(top_sub, x=count_col, y=sub_col, orientation="h",
                  title=t("top_subs", st.session_state.lang))
    st.plotly_chart(fig2, use_container_width=True)

if dist_col:
    top_dist = df_f.groupby(dist_col)[count_col].sum().sort_values(ascending=False).head(20).reset_index()
    fig3 = px.bar(top_dist, x=count_col, y=dist_col, orientation="h",
                  title=t("top_dists", st.session_state.lang))
    st.plotly_chart(fig3, use_container_width=True)

if cat_col and sub_col:
    heat = df_f.pivot_table(index=cat_col, columns=sub_col, values=count_col, aggfunc="sum", fill_value=0)
    if not heat.empty:
        heat_reset = heat.reset_index().melt(id_vars=cat_col, var_name=sub_col, value_name=count_col)
        fig4 = px.density_heatmap(
            heat_reset, x=sub_col, y=cat_col, z=count_col, histfunc="avg",
            title=t("heat", st.session_state.lang), color_continuous_scale="Tealgrn"
        )
        st.plotly_chart(fig4, use_container_width=True)

# ====== RAW DATA ======
st.subheader(t("raw", st.session_state.lang))
st.dataframe(df_f)

# ====== FOOTER ======
st.markdown(f'''
<div class="footer">
  <small>{t("rights", st.session_state.lang)}</small>
</div>
''', unsafe_allow_html=True)
