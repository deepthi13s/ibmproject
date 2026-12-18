# -*- coding: utf-8 -*-
"""
Google Play Store - Full Data Analysis
Reads CSV, cleans, computes stats, writes self-contained analysis.html
3-panel layout: Left Nav | Center Story | Right Controls
"""

import os, sys, json, warnings
sys.stdout.reconfigure(encoding='utf-8')
warnings.filterwarnings('ignore')

import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, 'googleplaystore.csv')
HTML_OUT = os.path.join(BASE_DIR, 'analysis.html')

# ── STEP 1: READ ──────────────────────────────────────────────────────────────
print("Step 1: Reading CSV...")
df = pd.read_csv(CSV_PATH, encoding='utf-8', on_bad_lines='skip')
raw_count = len(df)
print(f"  Loaded {raw_count:,} rows")

# ── STEP 2: CLEAN (with detailed before/after tracking) ───────────────────────
print("Step 2: Cleaning...")
clean_log = []  # list of dicts describing each issue + fix

# ── Issue 1: Exact duplicate rows ─────────────────────────────────────────────
n_dup_rows = int(df.duplicated().sum())
df.drop_duplicates(keep='first', inplace=True)
clean_log.append({
    "issue": "Exact duplicate rows",
    "column": "All columns",
    "before": int(raw_count),
    "after": int(len(df)),
    "affected": n_dup_rows,
    "action": f"Dropped {n_dup_rows} exact duplicate rows — kept first occurrence",
    "status": "REMOVED" if n_dup_rows > 0 else "CLEAN",
})

# ── Issue 2: Duplicate App names ──────────────────────────────────────────────
n_dup_apps = int(df.duplicated(subset=['App']).sum())
df.drop_duplicates(subset=['App'], keep='first', inplace=True)
clean_log.append({
    "issue": "Duplicate app names",
    "column": "App",
    "before": int(len(df) + n_dup_apps),
    "after": int(len(df)),
    "affected": n_dup_apps,
    "action": f"Removed {n_dup_apps} apps with duplicate names — kept first occurrence per app",
    "status": "REMOVED" if n_dup_apps > 0 else "CLEAN",
})

# ── Issue 3: Missing Rating ────────────────────────────────────────────────────
n_miss_rating = int(df['Rating'].isna().sum())
df['Rating'] = pd.to_numeric(df['Rating'], errors='coerce')
n_bad_rating = int(((df['Rating'] > 5) | (df['Rating'] < 1)).sum())
df.loc[(df['Rating'] > 5) | (df['Rating'] < 1), 'Rating'] = np.nan
clean_log.append({
    "issue": "Missing Rating values",
    "column": "Rating",
    "before": int(raw_count),
    "after": int(len(df)),
    "affected": n_miss_rating,
    "action": f"{n_miss_rating} rows have no rating — kept as NaN (apps may be new or unrated). Not dropped.",
    "status": "NOTED" if n_miss_rating > 0 else "CLEAN",
})
clean_log.append({
    "issue": "Rating out of valid range (>5)",
    "column": "Rating",
    "before": int(raw_count),
    "after": int(len(df)),
    "affected": n_bad_rating,
    "action": f"{n_bad_rating} rating value(s) exceeded 5.0 — set to NaN (likely data entry error)",
    "status": "FIXED" if n_bad_rating > 0 else "CLEAN",
})

# ── Issue 4: Non-numeric Reviews ──────────────────────────────────────────────
n_bad_rev = int(pd.to_numeric(df['Reviews'], errors='coerce').isna().sum())
df['Reviews'] = pd.to_numeric(df['Reviews'], errors='coerce').fillna(0).astype(int)
clean_log.append({
    "issue": "Non-numeric Reviews",
    "column": "Reviews",
    "before": int(raw_count),
    "after": int(len(df)),
    "affected": n_bad_rev,
    "action": f"{n_bad_rev} non-numeric review value(s) coerced to 0",
    "status": "FIXED" if n_bad_rev > 0 else "CLEAN",
})

# ── Issue 5: Installs formatting ──────────────────────────────────────────────
n_bad_inst = int(df['Installs'].astype(str).str.replace(r'[+,]','',regex=True).pipe(pd.to_numeric, errors='coerce').isna().sum())
df['Installs_n'] = df['Installs'].astype(str).str.replace(r'[+,]', '', regex=True).pipe(pd.to_numeric, errors='coerce')
clean_log.append({
    "issue": "Installs stored as string with '+' and ','",
    "column": "Installs",
    "before": int(raw_count),
    "after": int(len(df)),
    "affected": int(raw_count) - n_bad_inst,
    "action": f"Stripped '+' and ',' from all Installs values and cast to integer. {n_bad_inst} unparseable set to NaN.",
    "status": "FIXED",
})

# ── Issue 6: Size formatting ───────────────────────────────────────────────────
n_varies = int((df['Size'] == 'Varies with device').sum())
def parse_size(v):
    v = str(v).strip()
    if v.endswith('M'):
        try: return float(v[:-1])
        except: return np.nan
    if v.lower().endswith('k'):
        try: return float(v[:-1]) / 1024
        except: return np.nan
    return np.nan
df['Size_MB'] = df['Size'].apply(parse_size)
clean_log.append({
    "issue": "Size stored as string (MB/kB mixed units)",
    "column": "Size",
    "before": int(raw_count),
    "after": int(len(df)),
    "affected": int(raw_count),
    "action": f"Converted all sizes to MB (kB divided by 1024). {n_varies} 'Varies with device' entries set to NaN.",
    "status": "FIXED",
})

# ── Issue 7: Price has '$' prefix ─────────────────────────────────────────────
n_has_dollar = int(df['Price'].astype(str).str.startswith('$').sum())
df['Price_n'] = df['Price'].astype(str).str.replace('$', '', regex=False).pipe(pd.to_numeric, errors='coerce').fillna(0)
clean_log.append({
    "issue": "Price stored with '$' currency symbol",
    "column": "Price",
    "before": int(raw_count),
    "after": int(len(df)),
    "affected": n_has_dollar,
    "action": f"Stripped '$' from {n_has_dollar} price values and cast to float. Free apps kept as 0.",
    "status": "FIXED" if n_has_dollar > 0 else "CLEAN",
})

# ── Issue 8: Type column bad values ──────────────────────────────────────────
n_bad_type = int(df[~df['Type'].isin(['Free','Paid'])]['Type'].count())
clean_log.append({
    "issue": "Invalid or missing Type values",
    "column": "Type",
    "before": int(raw_count),
    "after": int(len(df)),
    "affected": n_bad_type,
    "action": f"{n_bad_type} row(s) with Type not in [Free, Paid] — noted as anomaly, kept in dataset",
    "status": "NOTED" if n_bad_type > 0 else "CLEAN",
})

# ── Issue 9: Category has a row value '1.9' (numeric junk row) ───────────────
n_bad_cat = int((~df['Category'].str.match(r'^[A-Z_&]+$', na=False)).sum())
df = df[df['Category'].str.match(r'^[A-Z_&]+$', na=False)]
clean_log.append({
    "issue": "Category column contains numeric/junk values",
    "column": "Category",
    "before": int(len(df) + n_bad_cat),
    "after": int(len(df)),
    "affected": n_bad_cat,
    "action": f"{n_bad_cat} row(s) with non-alphabetic category (e.g. '1.9') removed — likely corrupted/shifted rows",
    "status": "REMOVED" if n_bad_cat > 0 else "CLEAN",
})

# ── Issue 10: Missing Content Rating ─────────────────────────────────────────
n_miss_cr = int(df['Content Rating'].isna().sum())
clean_log.append({
    "issue": "Missing Content Rating",
    "column": "Content Rating",
    "before": int(raw_count),
    "after": int(len(df)),
    "affected": n_miss_cr,
    "action": f"{n_miss_cr} row(s) with missing content rating — kept in dataset with NaN value",
    "status": "NOTED" if n_miss_cr > 0 else "CLEAN",
})

# ── Issue 11: Missing Current Ver / Android Ver ───────────────────────────────
n_miss_ver = int(df['Current Ver'].isna().sum())
n_miss_aver = int(df['Android Ver'].isna().sum())
clean_log.append({
    "issue": "Missing version fields",
    "column": "Current Ver / Android Ver",
    "before": int(raw_count),
    "after": int(len(df)),
    "affected": n_miss_ver + n_miss_aver,
    "action": f"Current Ver: {n_miss_ver} missing, Android Ver: {n_miss_aver} missing — informational fields, kept as NaN",
    "status": "NOTED" if (n_miss_ver + n_miss_aver) > 0 else "CLEAN",
})

# ── Issue 12: Whitespace in App name ─────────────────────────────────────────
n_ws = int((df['App'].astype(str).str.strip() != df['App'].astype(str)).sum())
df['App'] = df['App'].astype(str).str.strip()
clean_log.append({
    "issue": "Leading/trailing whitespace in App name",
    "column": "App",
    "before": int(raw_count),
    "after": int(len(df)),
    "affected": n_ws,
    "action": f"Stripped whitespace from {n_ws} app name(s)",
    "status": "FIXED" if n_ws > 0 else "CLEAN",
})

clean_count = len(df)
removed_dup = raw_count - clean_count  # total rows removed overall
bad_ratings = n_bad_rating  # keep existing var name used elsewhere
print(f"  Clean rows: {clean_count:,}  |  Total removed: {raw_count - clean_count:,}")

# ── STEP 3: STATS ─────────────────────────────────────────────────────────────
print("Step 3: Computing statistics...")
free_n = int((df['Type']=='Free').sum())
paid_n = int((df['Type']=='Paid').sum())
ratings  = df['Rating'].dropna()
installs = df['Installs_n'].dropna()
sizes    = df['Size_MB'].dropna()
paid_prices = df[df['Type']=='Paid']['Price_n']

stats = {
    "raw_count": int(raw_count), "clean_count": int(clean_count),
    "removed_dup": int(removed_dup), "bad_ratings": int(bad_ratings),
    "free_n": free_n, "paid_n": paid_n,
    "rating_mean": round(float(ratings.mean()),4), "rating_median": round(float(ratings.median()),4),
    "rating_min": round(float(ratings.min()),1), "rating_max": round(float(ratings.max()),1),
    "rating_std": round(float(ratings.std()),4), "rating_valid": int(ratings.count()),
    "install_mean": int(installs.mean()), "install_median": int(installs.median()),
    "install_min": int(installs.min()), "install_max": int(installs.max()),
    "install_total": int(installs.sum()), "install_valid": int(installs.count()),
    "size_mean": round(float(sizes.mean()),2), "size_median": round(float(sizes.median()),2),
    "size_min": round(float(sizes.min()),3), "size_max": round(float(sizes.max()),2),
    "size_valid": int(sizes.count()),
    "price_mean": round(float(paid_prices.mean()),2), "price_median": round(float(paid_prices.median()),2),
    "price_min": round(float(paid_prices.min()),2), "price_max": round(float(paid_prices.max()),2),
    "price_count": int(paid_prices.count()),
}

top_cats   = df['Category'].value_counts().head(15)
chart_cats = {"labels": list(top_cats.index), "values": [int(x) for x in top_cats.values]}

bins   = [1,2,3,4,4.5,5.01]
labels = ['1-2','2-3','3-4','4-4.5','4.5-5']
cuts   = pd.cut(ratings, bins=bins, labels=labels, right=False)
rating_dist = {"labels": labels, "values": [int(cuts.value_counts()[l]) for l in labels]}

free_paid = {"labels":['Free','Paid'], "values":[free_n, paid_n]}

cr = df['Content Rating'].value_counts()
content_rating = {"labels": list(cr.index), "values": [int(x) for x in cr.values]}

ci = df.groupby('Category')['Installs_n'].sum().nlargest(10)
cat_installs = {"labels": list(ci.index), "values": [int(x) for x in ci.values]}

ca = df.groupby('Category')['Rating'].mean().nlargest(10)
cat_avg_rating = {"labels": list(ca.index), "values": [round(float(x),2) for x in ca.values]}

avg_fp = df.groupby('Type')['Installs_n'].mean().reindex(['Free','Paid'])
free_paid_installs = {"labels":['Free','Paid'], "values":[int(avg_fp['Free']), int(avg_fp['Paid'])]}

size_bins   = [0,5,10,20,30,50,75,100]
size_labels = ['0-5','5-10','10-20','20-30','30-50','50-75','75-100']
size_cut    = pd.cut(sizes.clip(upper=100), bins=size_bins, labels=size_labels, right=False)
size_dist   = {"labels": size_labels, "values": [int(size_cut.value_counts()[l]) for l in size_labels]}

scatter_df  = df[df['Reviews']<=5_000_000].dropna(subset=['Rating','Reviews']).sample(min(2000,len(df)), random_state=42)
scatter_data = [{"x":int(r['Reviews']),"y":round(float(r['Rating']),1)} for _,r in scatter_df.iterrows()]

# All rows for tables
all_rows = []
for _, r in df.sort_values('Installs_n', ascending=False).iterrows():
    all_rows.append({
        'App': r['App'], 'Category': r['Category'],
        'Rating': None if pd.isna(r['Rating']) else round(float(r['Rating']),1),
        'Installs_n': int(r['Installs_n']) if not pd.isna(r['Installs_n']) else 0,
        'Type': r['Type'], 'Reviews': int(r['Reviews']),
        'Size': str(r['Size']), 'Price': str(r['Price']),
        'Content': r['Content Rating'], 'Genres': str(r['Genres']),
        'LastUpdated': str(r.get('Last Updated', '-')),
        'CurrentVer': str(r.get('Current Ver', '-')),
        'AndroidVer': str(r.get('Android Ver', '-')),
    })

# Category list for filter
cat_list = sorted(df['Category'].unique().tolist())

# ── DISTRIBUTION DATA for Section 4 ──────────────────────────────────────────
def make_hist(series, bins, log_scale=False):
    """Return histogram {labels, values, edges} for a numeric series."""
    s = series.dropna()
    if log_scale:
        import math
        s = s[s > 0]
        s_log = np.log10(s)
        counts, edges = np.histogram(s_log, bins=bins)
        # human-readable labels: 10^edge
        labels = [f"10^{edges[i]:.1f}" for i in range(len(edges)-1)]
    else:
        counts, edges = np.histogram(s, bins=bins)
        labels = [f"{edges[i]:.1f}-{edges[i+1]:.1f}" for i in range(len(edges)-1)]
    return {"labels": labels, "values": [int(c) for c in counts]}

def make_boxplot(series):
    """Return box-plot 5-number summary + outlier sample."""
    s = series.dropna().values
    if len(s) == 0:
        return {}
    q1, q3 = float(np.percentile(s, 25)), float(np.percentile(s, 75))
    iqr = q3 - q1
    lo, hi = q1 - 1.5*iqr, q3 + 1.5*iqr
    whisker_lo = float(s[s >= lo].min())
    whisker_hi = float(s[s <= hi].max())
    outliers_lo = [round(float(x),4) for x in s[s < lo][:30]]
    outliers_hi = [round(float(x),4) for x in s[s > hi][:30]]
    return {
        "min":    round(float(s.min()),4),
        "q1":     round(q1,4),
        "median": round(float(np.median(s)),4),
        "mean":   round(float(s.mean()),4),
        "q3":     round(q3,4),
        "max":    round(float(s.max()),4),
        "whisker_lo": round(whisker_lo,4),
        "whisker_hi": round(whisker_hi,4),
        "outliers_lo": outliers_lo,
        "outliers_hi": outliers_hi,
        "n": int(len(s)),
        "n_outliers": int((s < lo).sum() + (s > hi).sum()),
    }

dist_data = {
    "rating": {
        "hist":    make_hist(df['Rating'], bins=20),
        "box":     make_boxplot(df['Rating']),
        "col":     "Rating",
        "unit":    "",
        "note":    "Only valid ratings (1–5) included. 1,474 apps have no rating.",
        "color":   "#1a73e8",
    },
    "reviews": {
        "hist":    make_hist(df['Reviews'], bins=30, log_scale=True),
        "box":     make_boxplot(np.log10(df['Reviews'].replace(0, np.nan).dropna())),
        "col":     "Reviews (log₁₀ scale)",
        "unit":    "",
        "note":    "Log scale used — reviews span from 1 to 78M. Removes extreme right skew.",
        "color":   "#34a853",
    },
    "installs": {
        "hist":    make_hist(df['Installs_n'], bins=30, log_scale=True),
        "box":     make_boxplot(np.log10(df['Installs_n'].replace(0, np.nan).dropna())),
        "col":     "Installs (log₁₀ scale)",
        "unit":    "",
        "note":    "Log scale used — installs span 1 to 1B. Each unit = 10x more installs.",
        "color":   "#fbbc04",
    },
    "size": {
        "hist":    make_hist(df['Size_MB'], bins=25),
        "box":     make_boxplot(df['Size_MB']),
        "col":     "Size (MB)",
        "unit":    " MB",
        "note":    "1,695 apps report 'Varies with device' and are excluded from this chart.",
        "color":   "#ea4335",
    },
    "price": {
        "hist":    make_hist(df[df['Price_n']>0]['Price_n'], bins=25),
        "box":     make_boxplot(df[df['Price_n']>0]['Price_n']),
        "col":     "Price (USD, paid only)",
        "unit":    "$",
        "note":    "Free apps (0) excluded. Only 800 paid apps shown.",
        "color":   "#9c27b0",
    },
}

# ── CORRELATION DATA for Section 5 ───────────────────────────────────────────
# Work on log-transformed installs & reviews to reduce skew
df_corr = df.copy()
df_corr['Log_Installs'] = np.log10(df['Installs_n'].replace(0, np.nan))
df_corr['Log_Reviews']  = np.log10(df['Reviews'].replace(0, np.nan))
df_corr['Is_Free']      = (df['Type'] == 'Free').astype(float)

num_cols = ['Rating', 'Log_Reviews', 'Log_Installs', 'Size_MB', 'Price_n']
col_labels = ['Rating', 'Reviews (log)', 'Installs (log)', 'Size (MB)', 'Price ($)']

# Pearson correlation matrix
corr_matrix = df_corr[num_cols].corr(method='pearson')
corr_data = {
    "labels": col_labels,
    "matrix": [[round(float(v), 4) if not np.isnan(v) else None
                for v in row] for row in corr_matrix.values],
}

# Scatter pairs: the most analytically interesting combos
def make_scatter_pair(xcol, ycol, xlab, ylab, sample=1500):
    sub = df_corr[[xcol, ycol]].dropna()
    if len(sub) > sample:
        sub = sub.sample(sample, random_state=42)
    r = float(df_corr[[xcol, ycol]].dropna().corr().iloc[0,1])
    return {
        "x": xlab, "y": ylab,
        "r": round(r, 4),
        "points": [{"x": round(float(row[xcol]),3), "y": round(float(row[ycol]),3)}
                   for _, row in sub.iterrows()],
    }

scatter_pairs = [
    make_scatter_pair('Log_Reviews', 'Rating',       'Reviews (log)', 'Rating'),
    make_scatter_pair('Log_Installs','Rating',        'Installs (log)','Rating'),
    make_scatter_pair('Log_Reviews', 'Log_Installs',  'Reviews (log)', 'Installs (log)'),
    make_scatter_pair('Size_MB',     'Rating',        'Size (MB)',     'Rating'),
    make_scatter_pair('Price_n',     'Log_Installs',  'Price ($)',     'Installs (log)'),
    make_scatter_pair('Size_MB',     'Log_Installs',  'Size (MB)',     'Installs (log)'),
]

# Type-wise averages for grouped bar (Free vs Paid)
type_comparison = {}
for col, lab in zip(['Rating','Log_Installs','Size_MB'], ['Avg Rating','Avg Installs (log)','Avg Size MB']):
    free_avg = round(float(df_corr[df_corr['Is_Free']==1][col].mean()), 3)
    paid_avg = round(float(df_corr[df_corr['Is_Free']==0][col].mean()), 3)
    type_comparison[lab] = {"Free": free_avg, "Paid": paid_avg}

corr_payload = {
    "matrix": corr_data,
    "pairs":  scatter_pairs,
    "type_comparison": type_comparison,
}

# ── P08 CHART DATA ────────────────────────────────────────────────────────────

# 1. Installs by category — sorted descending, highlight top bar
cat_inst_all = df.groupby('Category')['Installs_n'].sum().sort_values(ascending=False)
p08_cat_installs = {
    "labels": [l.replace('_',' ') for l in cat_inst_all.index.tolist()],
    "values": [int(v) for v in cat_inst_all.values],
    "top_label": cat_inst_all.index[0].replace('_',' '),
}

# 2. Box plot: rating by content rating (5-number summary per group)
def box5(series):
    s = series.dropna().values
    if len(s) < 5: return None
    q1,q3 = float(np.percentile(s,25)), float(np.percentile(s,75))
    iqr = q3-q1
    return {
        "min":    round(float(np.clip(s.min(), q1-1.5*iqr, None)),3),
        "q1":     round(q1,3),
        "median": round(float(np.median(s)),3),
        "mean":   round(float(s.mean()),3),
        "q3":     round(q3,3),
        "max":    round(float(np.clip(s.max(), None, q3+1.5*iqr)),3),
        "n":      int(len(s)),
    }

cr_order = ['Everyone','Everyone 10+','Teen','Mature 17+','Adults only 18+']
p08_box_cr = {}
for cr in cr_order:
    b = box5(df[df['Content Rating']==cr]['Rating'])
    if b:
        p08_box_cr[cr] = b

# 3. Scatter: reviews vs installs (log scale) — 2000 sample
scat_df = df.dropna(subset=['Reviews','Installs_n'])
scat_df = scat_df[(scat_df['Reviews']>0)&(scat_df['Installs_n']>0)]
if len(scat_df) > 2000:
    scat_df = scat_df.sample(2000, random_state=7)
p08_scatter_log = {
    "points": [{"x": round(float(np.log10(r['Reviews'])),3),
                "y": round(float(np.log10(r['Installs_n'])),3),
                "type": r['Type']}
               for _, r in scat_df.iterrows()],
    "r": round(float(scat_df[['Reviews','Installs_n']].apply(np.log10).corr().iloc[0,1]),3),
}

# 4. Free vs Paid donut — only 2 slices
p08_donut = {
    "labels": ["Free", "Paid"],
    "values": [int((df['Type']=='Free').sum()), int((df['Type']=='Paid').sum())],
    "avg_installs": [
        int(df[df['Type']=='Free']['Installs_n'].mean()),
        int(df[df['Type']=='Paid']['Installs_n'].mean()),
    ],
    "avg_rating": [
        round(float(df[df['Type']=='Free']['Rating'].mean()),2),
        round(float(df[df['Type']=='Paid']['Rating'].mean()),2),
    ],
}

# 5. Small multiples: avg installs by category for top 8 cats, split Free vs Paid
top8_cats = cat_inst_all.head(8).index.tolist()
small_mult = {}
for cat in top8_cats:
    sub = df[df['Category']==cat]
    free_inst = sub[sub['Type']=='Free']['Installs_n'].mean()
    paid_inst = sub[sub['Type']=='Paid']['Installs_n'].mean()
    free_rat  = sub[sub['Type']=='Free']['Rating'].mean()
    paid_rat  = sub[sub['Type']=='Paid']['Rating'].mean()
    small_mult[cat.replace('_',' ')] = {
        "free_installs": int(free_inst) if not np.isnan(free_inst) else 0,
        "paid_installs": int(paid_inst) if not np.isnan(paid_inst) else 0,
        "free_rating":   round(float(free_rat),2) if not np.isnan(free_rat) else 0,
        "paid_rating":   round(float(paid_rat),2) if not np.isnan(paid_rat) else 0,
        "n": int(len(sub)),
    }

# 6. Time chart: last updated year → avg rating trend
df['LastUpdated_dt'] = pd.to_datetime(df['Last Updated'], errors='coerce')
df['UpdateYear'] = df['LastUpdated_dt'].dt.year
yearly = df[df['UpdateYear'].between(2010,2018)].groupby('UpdateYear').agg(
    avg_rating=('Rating','mean'), app_count=('App','count')
).reset_index()
p08_time = {
    "years":      [int(r['UpdateYear']) for _,r in yearly.iterrows()],
    "avg_rating": [round(float(r['avg_rating']),3) for _,r in yearly.iterrows()],
    "app_count":  [int(r['app_count']) for _,r in yearly.iterrows()],
}

p08 = {
    "cat_installs":  p08_cat_installs,
    "box_cr":        p08_box_cr,
    "scatter_log":   p08_scatter_log,
    "donut":         p08_donut,
    "small_mult":    small_mult,
    "time":          p08_time,
}

payload = {
    "stats": stats, "chart_cats": chart_cats, "rating_dist": rating_dist,
    "free_paid": free_paid, "content_rating": content_rating,
    "cat_installs": cat_installs, "cat_avg_rating": cat_avg_rating,
    "free_paid_installs": free_paid_installs, "scatter_data": scatter_data,
    "size_dist": size_dist, "all_rows": all_rows, "cat_list": cat_list,
    "clean_log": clean_log, "dist_data": dist_data, "corr": corr_payload,
    "p08": p08,
}

# ── STEP 4: WRITE HTML ────────────────────────────────────────────────────────
print("Step 4: Building HTML dashboard...")
json_blob = json.dumps(payload, ensure_ascii=False)

html = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Google Play Store - Data Analysis Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/plotly.js-dist@2.27.0/plotly.min.js"></script>
<style>
/* ── Reset ── */
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;overflow:hidden}
body{font-family:-apple-system,"Segoe UI",system-ui,sans-serif;background:#f0f2f5;color:#1f2328;font-size:14px;line-height:1.6;display:flex;flex-direction:column}

/* ── Top bar ── */
#topbar{background:#1a73e8;color:#fff;padding:0 24px;height:52px;display:flex;align-items:center;justify-content:space-between;flex-shrink:0;z-index:10}
#topbar h1{font-size:17px;font-weight:700;letter-spacing:-.2px}
#topbar span{font-size:12px;opacity:.8}

/* ── 3-panel shell ── */
#shell{display:flex;flex:1;overflow:hidden}

/* ── LEFT NAV (20%) ── */
#leftnav{width:20%;min-width:180px;background:#fff;border-right:1px solid #e5e7eb;display:flex;flex-direction:column;overflow-y:auto;flex-shrink:0}
#leftnav .nav-logo{padding:16px 16px 8px;font-size:11px;font-weight:700;color:#57606a;text-transform:uppercase;letter-spacing:.6px}
#leftnav .nav-section{padding:6px 16px 2px;font-size:10px;font-weight:700;color:#9ca3af;text-transform:uppercase;letter-spacing:.5px;margin-top:8px}
#leftnav .nav-item{display:flex;align-items:center;gap:9px;padding:9px 16px;cursor:pointer;font-size:13px;color:#374151;border-left:3px solid transparent;transition:all .15s}
#leftnav .nav-item:hover{background:#f3f4f6;color:#1a73e8}
#leftnav .nav-item.active{background:#eff6ff;color:#1a73e8;border-left-color:#1a73e8;font-weight:600}
#leftnav .nav-item .icon{font-size:15px;width:20px;text-align:center}
#leftnav .nav-ch{font-size:9px;font-weight:700;color:#9ca3af;background:#f3f4f6;border-radius:10px;padding:1px 5px;margin-right:1px;flex-shrink:0}
#leftnav .nav-item.active .nav-ch{color:#1a73e8;background:#dbeafe}
#leftnav .nav-divider{margin:8px 16px;border:none;border-top:1px solid #f0f2f5}
#leftnav .nav-progress{padding:12px 16px;margin-top:auto;border-top:1px solid #f0f2f5}
#leftnav .nav-progress .prog-label{font-size:11px;color:#57606a;margin-bottom:6px}
#leftnav .prog-bar-bg{background:#e5e7eb;border-radius:4px;height:6px}
#leftnav .prog-bar-fill{background:#1a73e8;border-radius:4px;height:6px;transition:width .3s}

/* ── CENTER (60%) ── */
#center{flex:1;overflow-y:auto;padding:24px 28px 60px;background:#f0f2f5}
#center::-webkit-scrollbar{width:6px}
#center::-webkit-scrollbar-thumb{background:#d1d5db;border-radius:3px}

/* sections */
.section{display:none}
.section.active{display:block}

/* section header */
.sec-header{margin-bottom:20px}
.sec-header h2{font-size:20px;font-weight:700;color:#1f2328}
.sec-header p{font-size:13px;color:#57606a;margin-top:4px}
.sec-tag{display:inline-block;padding:2px 10px;border-radius:20px;font-size:11px;font-weight:600;background:#eff6ff;color:#1a73e8;margin-bottom:8px}

/* KPI cards */
.kpi-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:22px}
.kpi{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:16px}
.kpi .label{font-size:11px;color:#57606a;text-transform:uppercase;letter-spacing:.5px}
.kpi .value{font-size:24px;font-weight:700;color:#1a73e8;margin-top:2px}
.kpi .sub{font-size:11px;color:#57606a;margin-top:1px}

/* Stats grid */
.stats-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:22px}
.stat-box{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:16px}
.stat-box h3{font-size:12px;color:#57606a;margin-bottom:8px;font-weight:600;text-transform:uppercase;letter-spacing:.4px}
.stat-row{display:flex;justify-content:space-between;padding:4px 0;border-bottom:1px solid #f0f2f5;font-size:12px}
.stat-row:last-child{border-bottom:none}
.stat-row span:last-child{font-weight:600;color:#1a73e8}

/* Chart grid */
.chart-grid-2{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px}
.chart-full{margin-bottom:16px}
.chart-box{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:18px}
.chart-box h3{font-size:12px;font-weight:600;color:#57606a;margin-bottom:12px;text-transform:uppercase;letter-spacing:.3px}
.chart-box canvas{max-height:280px}

/* Cleaning report */
.clean-box{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:16px;margin-bottom:22px}
.clean-box h3{font-size:12px;font-weight:700;margin-bottom:10px;text-transform:uppercase;letter-spacing:.4px;color:#57606a}
.clean-row{display:flex;gap:8px;align-items:flex-start;padding:5px 0;border-bottom:1px solid #f7f8fa;font-size:12px}
.clean-row:last-child{border-bottom:none}
.badge{display:inline-block;padding:1px 8px;border-radius:20px;font-size:10px;font-weight:700;min-width:66px;text-align:center;flex-shrink:0;margin-top:2px}
.rm{background:#fde8e8;color:#c0392b}
.fx{background:#e8f5e9;color:#2e7d32}
.ok{background:#e3f0fb;color:#1a73e8}

/* Table */
.tbl-wrap{background:#fff;border:1px solid #e5e7eb;border-radius:10px;overflow:hidden;margin-bottom:22px}
.tbl-toolbar{display:flex;align-items:center;justify-content:space-between;padding:10px 14px;border-bottom:1px solid #e5e7eb;background:#f7f8fa}
.tbl-toolbar span{font-size:12px;color:#57606a}
.tbl-toolbar input{border:1px solid #e5e7eb;border-radius:6px;padding:4px 10px;font-size:12px;outline:none;width:200px}
.tbl-toolbar input:focus{border-color:#1a73e8}
.tbl-scroll{overflow-y:auto;max-height:420px}
.tbl-scroll::-webkit-scrollbar{width:5px}
.tbl-scroll::-webkit-scrollbar-thumb{background:#d1d5db;border-radius:3px}
table{width:100%;border-collapse:collapse;font-size:12px}
thead th{background:#f7f8fa;padding:9px 12px;text-align:left;font-size:11px;color:#57606a;text-transform:uppercase;letter-spacing:.4px;border-bottom:2px solid #e5e7eb;position:sticky;top:0;z-index:1;cursor:pointer;user-select:none}
thead th:hover{background:#eff6ff;color:#1a73e8}
td{padding:8px 12px;border-bottom:1px solid #f0f2f5;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:200px}
tr:hover td{background:#f7f8fa}
.tbl-footer{padding:7px 14px;font-size:11px;color:#57606a;border-top:1px solid #e5e7eb;background:#f7f8fa}

/* insight cards */
.insight-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:22px}
.insight-card{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:16px}
.insight-card .i-icon{font-size:22px;margin-bottom:6px}
.insight-card h4{font-size:13px;font-weight:700;color:#1f2328;margin-bottom:4px}
.insight-card p{font-size:12px;color:#57606a;line-height:1.5}
.insight-card .i-val{font-size:18px;font-weight:700;color:#1a73e8;margin:6px 0 2px}

/* ── RIGHT PANEL (20%) ── */
#rightpanel{width:20%;min-width:170px;background:#fff;border-left:1px solid #e5e7eb;overflow-y:auto;flex-shrink:0;padding:16px}
#rightpanel::-webkit-scrollbar{width:4px}
#rightpanel::-webkit-scrollbar-thumb{background:#d1d5db;border-radius:3px}
.rp-title{font-size:11px;font-weight:700;color:#57606a;text-transform:uppercase;letter-spacing:.6px;margin-bottom:12px;padding-bottom:8px;border-bottom:1px solid #f0f2f5}
.rp-section{margin-bottom:20px}
.rp-label{font-size:11px;color:#374151;font-weight:600;margin-bottom:5px}
.rp-select{width:100%;border:1px solid #e5e7eb;border-radius:6px;padding:5px 8px;font-size:12px;outline:none;color:#1f2328;background:#fff}
.rp-select:focus{border-color:#1a73e8}
.rp-range{display:flex;gap:6px;align-items:center}
.rp-range input{width:60px;border:1px solid #e5e7eb;border-radius:6px;padding:4px 6px;font-size:12px;outline:none;text-align:center}
.rp-range input:focus{border-color:#1a73e8}
.rp-range span{font-size:11px;color:#9ca3af}
.rp-btn{width:100%;background:#1a73e8;color:#fff;border:none;border-radius:6px;padding:8px;font-size:12px;font-weight:600;cursor:pointer;margin-top:4px}
.rp-btn:hover{background:#1557b0}
.rp-btn.secondary{background:#f3f4f6;color:#374151;margin-top:6px}
.rp-btn.secondary:hover{background:#e5e7eb}
.rp-stat{background:#f7f8fa;border-radius:8px;padding:10px;margin-bottom:8px;font-size:12px}
.rp-stat .rs-label{color:#57606a;font-size:11px}
.rp-stat .rs-val{font-weight:700;color:#1a73e8;font-size:15px;margin-top:1px}
.rp-divider{border:none;border-top:1px solid #f0f2f5;margin:12px 0}

/* Right panel — profile & project cards */
.rp-profile{text-align:center;padding:12px 0 8px}
.rp-avatar{width:44px;height:44px;border-radius:50%;background:#1a73e8;color:#fff;font-size:15px;font-weight:700;display:flex;align-items:center;justify-content:center;margin:0 auto 8px}
.rp-name{font-size:13px;font-weight:700;color:#1f2328;line-height:1.3}
.rp-sub{font-size:11px;color:#57606a;margin-top:2px}
.rp-info-grid{display:flex;flex-direction:column;gap:4px;margin-top:8px}
.rp-info-row{display:flex;justify-content:space-between;align-items:baseline;padding:3px 0;border-bottom:1px solid #f7f8fa;font-size:11px}
.rp-info-row:last-child{border-bottom:none}
.ri-label{color:#9ca3af;font-weight:500}
.ri-val{color:#1f2328;font-weight:600;text-align:right;max-width:110px;word-break:break-word}
.rp-project-title{font-size:12px;font-weight:700;color:#1f2328;line-height:1.4;margin-bottom:7px;border-left:3px solid #1a73e8;padding-left:8px}
.rp-project-desc{font-size:11px;color:#57606a;line-height:1.55}
.rp-link{display:block;margin-top:10px;font-size:11px;color:#1a73e8;text-decoration:none;font-weight:600;padding:6px 10px;border:1px solid #bfdbfe;border-radius:6px;background:#eff6ff;text-align:center;word-break:break-all}
.rp-link:hover{background:#dbeafe}

/* ── AI Chat widget ── */
#ai-toggle{position:fixed;bottom:24px;right:24px;width:52px;height:52px;border-radius:50%;background:#1a73e8;color:#fff;font-size:24px;display:flex;align-items:center;justify-content:center;cursor:pointer;box-shadow:0 4px 16px rgba(26,115,232,.4);z-index:1000;user-select:none;transition:transform .2s}
#ai-toggle:hover{transform:scale(1.08)}
#ai-badge{position:absolute;top:4px;right:4px;width:10px;height:10px;border-radius:50%;background:#ea4335;border:2px solid #fff}
#ai-panel{position:fixed;bottom:86px;right:24px;width:360px;max-height:600px;background:#fff;border:1px solid #e5e7eb;border-radius:14px;box-shadow:0 8px 32px rgba(0,0,0,.14);display:none;flex-direction:column;z-index:999;overflow:hidden;font-size:13px}
#ai-panel.open{display:flex}
#ai-header{background:#1a73e8;color:#fff;padding:12px 14px;display:flex;align-items:center;justify-content:space-between;flex-shrink:0}
#ai-key-section{padding:10px 14px;border-bottom:1px solid #f0f2f5;background:#f7f8fa;flex-shrink:0}
#ai-key-section.hidden{display:none}
#ai-messages{flex:1;overflow-y:auto;padding:12px 14px;display:flex;flex-direction:column;gap:10px;min-height:120px;max-height:300px}
#ai-messages::-webkit-scrollbar{width:4px}
#ai-messages::-webkit-scrollbar-thumb{background:#d1d5db;border-radius:2px}
.ai-msg{max-width:88%;padding:8px 12px;border-radius:12px;line-height:1.5;font-size:12px;word-break:break-word}
.ai-msg.user{background:#1a73e8;color:#fff;align-self:flex-end;border-bottom-right-radius:3px}
.ai-msg.bot{background:#f3f4f6;color:#1f2328;align-self:flex-start;border-bottom-left-radius:3px}
.ai-msg.bot strong{color:#1a73e8}
.ai-msg.thinking{color:#9ca3af;font-style:italic}
.ai-msg.error{background:#fde8e8;color:#c0392b}
#ai-inputbar{display:flex;gap:6px;padding:10px 14px;border-top:1px solid #f0f2f5;flex-shrink:0}
#ai-input{flex:1;border:1px solid #e5e7eb;border-radius:8px;padding:7px 10px;font-size:12px;outline:none;font-family:inherit}
#ai-input:focus{border-color:#1a73e8}
#ai-send{background:#1a73e8;color:#fff;border:none;border-radius:8px;width:34px;height:34px;cursor:pointer;font-size:16px;display:flex;align-items:center;justify-content:center;flex-shrink:0}
#ai-send:hover{background:#1557b0}
#ai-send:disabled{background:#9ca3af;cursor:not-allowed}
#ai-suggestions{padding:0 14px 10px;flex-shrink:0}
.ai-sug{font-size:11px;color:#1a73e8;background:#eff6ff;border:1px solid #bfdbfe;border-radius:6px;padding:4px 9px;margin-bottom:4px;cursor:pointer;display:inline-block;margin-right:4px}
.ai-sug:hover{background:#dbeafe}

/* P08 chart styles */
.p08-finding{font-size:11px;color:#57606a;background:#eff6ff;border:1px solid #bfdbfe;border-radius:6px;padding:6px 11px;margin-bottom:12px;border-left:3px solid #1a73e8}
.p08-finding strong{color:#1e40af}
.small-mult-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:16px}
.sm-card{background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:12px 10px}
.sm-card h4{font-size:11px;font-weight:700;color:#374151;margin-bottom:8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sm-bar-row{display:flex;align-items:center;gap:6px;margin-bottom:5px;font-size:10px}
.sm-bar-label{width:28px;color:#57606a;flex-shrink:0}
.sm-bar-track{flex:1;background:#f3f4f6;border-radius:3px;height:10px;overflow:hidden}
.sm-bar-fill{height:10px;border-radius:3px;transition:width .3s}
.sm-bar-val{font-size:10px;font-weight:600;color:#374151;min-width:34px;text-align:right}
.plotly-box-wrap{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:18px;margin-bottom:16px}
.plotly-box-wrap h3{font-size:12px;font-weight:600;color:#57606a;text-transform:uppercase;letter-spacing:.3px;margin-bottom:10px}

/* Correlation section */
.corr-heatmap-wrap{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:18px;margin-bottom:14px}
.corr-heatmap-wrap table{border-collapse:separate;border-spacing:3px;width:100%}
.corr-heatmap-wrap th{font-size:11px;color:#57606a;padding:4px 6px;text-align:center;font-weight:600;white-space:nowrap}
.corr-heatmap-wrap th.row-label{text-align:right;min-width:90px}
.corr-cell{width:68px;height:48px;border-radius:6px;text-align:center;font-size:12px;font-weight:700;cursor:default;transition:transform .1s}
.corr-cell:hover{transform:scale(1.08);z-index:2;position:relative}
.corr-legend{display:flex;flex-direction:column;gap:4px;margin-top:10px}
.corr-leg-bar{height:12px;border-radius:6px;background:linear-gradient(to right,#c0392b,#e8f5e9,#1a73e8)}
.corr-leg-labels{display:flex;justify-content:space-between;font-size:10px;color:#57606a}
.corr-guide{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:16px}
.cg-item{display:flex;align-items:center;gap:6px;font-size:12px;color:#374151}
.cg-dot{width:10px;height:10px;border-radius:50%;flex-shrink:0}
.corr-findings{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:4px}
.cf-card{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:14px 16px}
.cf-card .cf-pair{font-size:12px;color:#57606a;margin-bottom:4px}
.cf-card .cf-r{font-size:22px;font-weight:700;margin-bottom:4px}
.cf-card .cf-strength{font-size:11px;padding:2px 8px;border-radius:20px;font-weight:600;display:inline-block}
.cf-card p{font-size:12px;color:#57606a;margin-top:6px;line-height:1.5}
.scatter-tabs{display:flex;gap:7px;flex-wrap:wrap;margin-bottom:12px}
.scatter-tab{padding:5px 13px;border:1px solid #e5e7eb;border-radius:20px;background:#fff;font-size:11px;font-weight:600;cursor:pointer;color:#57606a;transition:all .15s}
.scatter-tab:hover{border-color:#1a73e8;color:#1a73e8;background:#eff6ff}
.scatter-tab.active{background:#1a73e8;color:#fff;border-color:#1a73e8}

/* Distribution section */
.dist-tabs{display:flex;gap:8px;margin-bottom:18px;flex-wrap:wrap}
.dist-tab{padding:7px 16px;border:1px solid #e5e7eb;border-radius:20px;background:#fff;font-size:12px;font-weight:600;cursor:pointer;color:#57606a;transition:all .15s}
.dist-tab:hover{border-color:#1a73e8;color:#1a73e8;background:#eff6ff}
.dist-tab.active{background:#1a73e8;color:#fff;border-color:#1a73e8}
.dist-panel{display:none}
.dist-panel.active{display:block}

/* Each column's distribution view */
.dist-col-header{display:flex;align-items:center;gap:10px;margin-bottom:16px}
.dist-color-dot{width:14px;height:14px;border-radius:50%;flex-shrink:0}
.dist-col-header h3{font-size:16px;font-weight:700;color:#1f2328;margin:0}
.dist-col-header p{font-size:12px;color:#57606a;margin:2px 0 0}
.dist-note{font-size:12px;color:#57606a;background:#f7f8fa;border:1px solid #e5e7eb;border-radius:6px;padding:7px 12px;margin-bottom:14px;border-left:3px solid #e5e7eb}

.dist-charts{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px}
.dist-chart-box{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:18px}
.dist-chart-box h4{font-size:12px;font-weight:600;color:#57606a;text-transform:uppercase;letter-spacing:.3px;margin-bottom:12px}
.dist-chart-box canvas{max-height:240px}

/* Box plot SVG */
.boxplot-svg-wrap{padding:20px 10px 10px}

/* 5-number summary */
.five-num{display:grid;grid-template-columns:repeat(7,1fr);gap:8px;margin-bottom:16px}
.fn-card{background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:10px;text-align:center}
.fn-card .fn-label{font-size:10px;color:#57606a;text-transform:uppercase;letter-spacing:.4px;margin-bottom:3px}
.fn-card .fn-val{font-size:14px;font-weight:700;color:#1f2328}
.fn-card.highlight .fn-val{color:#1a73e8}
.fn-card .fn-sub{font-size:10px;color:#9ca3af;margin-top:1px}
.outlier-info{font-size:12px;color:#57606a;background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:10px 14px;margin-top:4px}
.outlier-info strong{color:#ea4335}

/* Cleaning section */
.clean-summary{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:20px}
.clean-kpi{background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:14px 16px;text-align:center}
.clean-kpi .ck-val{font-size:26px;font-weight:700;margin-bottom:2px}
.clean-kpi .ck-label{font-size:11px;color:#57606a;text-transform:uppercase;letter-spacing:.4px}
.clean-kpi.removed .ck-val{color:#c0392b}
.clean-kpi.fixed .ck-val{color:#16a34a}
.clean-kpi.noted .ck-val{color:#ca8a04}
.clean-kpi.total .ck-val{color:#1a73e8}

.issues-table{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;border:1px solid #e5e7eb;font-size:12px;margin-bottom:22px}
.issues-table th{background:#f7f8fa;padding:9px 12px;text-align:left;font-size:11px;color:#57606a;text-transform:uppercase;letter-spacing:.4px;border-bottom:2px solid #e5e7eb}
.issues-table td{padding:9px 12px;border-bottom:1px solid #f0f2f5;vertical-align:top}
.issues-table tr:last-child td{border-bottom:none}
.issues-table tr:hover td{background:#f7f8fa}
.status-pill{display:inline-block;padding:2px 9px;border-radius:20px;font-size:10px;font-weight:700;white-space:nowrap}
.status-pill.REMOVED{background:#fde8e8;color:#c0392b}
.status-pill.FIXED{background:#dcfce7;color:#166534}
.status-pill.NOTED{background:#fef9c3;color:#854d0e}
.status-pill.CLEAN{background:#f0fdf4;color:#166534}

.before-after{display:flex;align-items:center;gap:6px;font-size:11px;white-space:nowrap}
.ba-box{background:#f7f8fa;border:1px solid #e5e7eb;border-radius:5px;padding:3px 8px;font-weight:600}
.ba-arrow{color:#9ca3af;font-size:12px}
.ba-box.after{border-color:#bbf7d0;background:#f0fdf4;color:#166534}

/* About Data section */
.about-legend{display:flex;flex-wrap:wrap;gap:10px;background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:14px 16px;margin-bottom:18px}
.legend-item{display:flex;align-items:center;gap:8px;font-size:12px;color:#374151;min-width:200px;flex:1}
.leg-dot{width:12px;height:12px;border-radius:3px;flex-shrink:0;display:inline-block}
.leg-dot.num{background:#dbeafe;border:2px solid #1a73e8}
.leg-dot.cat{background:#dcfce7;border:2px solid #16a34a}
.leg-dot.txt{background:#fef9c3;border:2px solid #ca8a04}
.leg-dot.dat{background:#fce7f3;border:2px solid #db2777}

/* column-coloured table headers */
.th-num{background:#dbeafe!important;color:#1e40af!important;border-bottom-color:#93c5fd!important}
.th-cat{background:#dcfce7!important;color:#166534!important;border-bottom-color:#86efac!important}
.th-txt{background:#fef9c3!important;color:#854d0e!important;border-bottom-color:#fde047!important}
.th-dat{background:#fce7f3!important;color:#9d174d!important;border-bottom-color:#f9a8d4!important}

/* column dictionary */
.col-dict{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:22px}
.col-card{border-radius:8px;padding:11px 13px;border:1px solid transparent;font-size:12px}
.col-card.num{background:#eff6ff;border-color:#bfdbfe}
.col-card.cat{background:#f0fdf4;border-color:#bbf7d0}
.col-card.txt{background:#fefce8;border-color:#fef08a}
.col-card.dat{background:#fdf2f8;border-color:#fbcfe8}
.col-card .col-name{font-weight:700;font-size:13px;display:flex;align-items:center;gap:6px;margin-bottom:3px}
.col-card .col-type{font-size:10px;padding:1px 7px;border-radius:20px;font-weight:600}
.col-card.num .col-type{background:#bfdbfe;color:#1e40af}
.col-card.cat .col-type{background:#bbf7d0;color:#166534}
.col-card.txt .col-type{background:#fef08a;color:#854d0e}
.col-card.dat .col-type{background:#fbcfe8;color:#9d174d}
.col-card p{color:#57606a;line-height:1.5;margin-top:2px}

/* nav bottom story progress */
.story-step{display:flex;align-items:center;gap:8px;padding:5px 0;font-size:11px;color:#9ca3af}
.story-step.done{color:#34a853}
.story-step.active{color:#1a73e8;font-weight:600}
.story-dot{width:8px;height:8px;border-radius:50%;background:#e5e7eb;flex-shrink:0}
.story-step.done .story-dot{background:#34a853}
.story-step.active .story-dot{background:#1a73e8}
</style>
</head>
<body>

<!-- TOP BAR -->
<div id="topbar">
  <h1>&#128241; Google Play Store &mdash; Data Analysis Dashboard</h1>
  <span id="filter-status">Showing all 9,660 apps</span>
</div>

<!-- 3-PANEL SHELL -->
<div id="shell">

  <!-- LEFT NAV -->
  <nav id="leftnav">
    <div class="nav-logo">Story Navigation</div>

    <div class="nav-section">&#127381; The Data</div>
    <div class="nav-item active" onclick="goTo('s-overview')" id="nav-s-overview">
      <span class="icon">&#128196;</span> <span class="nav-ch">1</span> About Data
    </div>
    <div class="nav-item" onclick="goTo('s-cleaning')" id="nav-s-cleaning">
      <span class="icon">&#129529;</span> <span class="nav-ch">2</span> Data Cleaning
    </div>
    <div class="nav-item" onclick="goTo('s-dataset')" id="nav-s-dataset">
      <span class="icon">&#128202;</span> <span class="nav-ch">3</span> Full Dataset
    </div>

    <hr class="nav-divider">
    <div class="nav-section">&#128200; Visualizations</div>
    <div class="nav-item" onclick="goTo('s-stats')" id="nav-s-stats">
      <span class="icon">&#128200;</span> <span class="nav-ch">4</span> Distribution
    </div>
    <div class="nav-item" onclick="goTo('s-corr')" id="nav-s-corr">
      <span class="icon">&#128257;</span> <span class="nav-ch">5</span> Correlation
    </div>
    <div class="nav-item" onclick="goTo('s-categories')" id="nav-s-categories">
      <span class="icon">&#127968;</span> <span class="nav-ch">6</span> Categories
    </div>
    <div class="nav-item" onclick="goTo('s-ratings')" id="nav-s-ratings">
      <span class="icon">&#11088;</span> <span class="nav-ch">7</span> Ratings
    </div>
    <div class="nav-item" onclick="goTo('s-installs')" id="nav-s-installs">
      <span class="icon">&#11015;</span> <span class="nav-ch">8</span> Installs
    </div>
    <div class="nav-item" onclick="goTo('s-monetization')" id="nav-s-monetization">
      <span class="icon">&#128176;</span> <span class="nav-ch">9</span> Monetization
    </div>

    <hr class="nav-divider">
    <div class="nav-section">&#128161; Summary</div>
    <div class="nav-item" onclick="goTo('s-insights')" id="nav-s-insights">
      <span class="icon">&#128161;</span> <span class="nav-ch">10</span> Key Insights
    </div>

    <div class="nav-progress">
      <div class="prog-label">Story progress</div>
      <div class="prog-bar-bg"><div class="prog-bar-fill" id="prog-fill" style="width:10%"></div></div>
      <div style="font-size:10px;color:#9ca3af;margin-top:4px" id="prog-text">1 / 10 chapters</div>
      <div style="margin-top:12px">
        <div class="story-step active" id="step-s-overview"><div class="story-dot"></div>About Data</div>
        <div class="story-step" id="step-s-cleaning"><div class="story-dot"></div>Cleaning</div>
        <div class="story-step" id="step-s-dataset"><div class="story-dot"></div>Dataset</div>
        <div class="story-step" id="step-s-stats"><div class="story-dot"></div>Distribution</div>
        <div class="story-step" id="step-s-corr"><div class="story-dot"></div>Correlation</div>
        <div class="story-step" id="step-s-categories"><div class="story-dot"></div>Categories</div>
        <div class="story-step" id="step-s-ratings"><div class="story-dot"></div>Ratings</div>
        <div class="story-step" id="step-s-installs"><div class="story-dot"></div>Installs</div>
        <div class="story-step" id="step-s-monetization"><div class="story-dot"></div>Monetization</div>
        <div class="story-step" id="step-s-insights"><div class="story-dot"></div>Insights</div>
      </div>
    </div>
  </nav>

  <!-- CENTER CONTENT -->
  <main id="center">

    <!-- SECTION 1: ABOUT DATA -->
    <div class="section active" id="s-overview">
      <div class="sec-header">
        <div class="sec-tag">Chapter 1</div>
        <h2>About the Data</h2>
        <p>This dataset contains information about <strong>Android applications</strong> listed on the <strong>Google Play Store</strong>, scraped in 2018. It covers app metadata including name, category, user ratings, number of installs, pricing, content suitability, and technical details. The dataset is widely used to study app market trends, pricing strategies, and user engagement patterns.</p>
      </div>

      <!-- dataset meta cards -->
      <div class="kpi-grid" style="grid-template-columns:repeat(4,1fr);margin-bottom:22px">
        <div class="kpi"><div class="label">Source</div><div class="value" style="font-size:15px;margin-top:4px">Kaggle</div><div class="sub">Google Play Store scrape</div></div>
        <div class="kpi"><div class="label">Raw Records</div><div class="value" id="ad-raw"></div><div class="sub">before cleaning</div></div>
        <div class="kpi"><div class="label">Columns</div><div class="value">13</div><div class="sub">original CSV columns</div></div>
        <div class="kpi"><div class="label">Time Period</div><div class="value" style="font-size:15px;margin-top:4px">2018</div><div class="sub">data collection year</div></div>
      </div>

      <!-- colour legend -->
      <div class="about-legend">
        <div class="legend-item"><span class="leg-dot num"></span><strong>Numerical</strong> — Quantitative values (counts, ratings, prices, sizes). Used for statistical analysis and aggregation.</div>
        <div class="legend-item"><span class="leg-dot cat"></span><strong>Categorical</strong> — Labels and groups (category, type, content rating). Used for grouping and filtering.</div>
        <div class="legend-item"><span class="leg-dot txt"></span><strong>Text / ID</strong> — Free-text identifiers (app name, genres, version strings). Used for labelling.</div>
        <div class="legend-item"><span class="leg-dot dat"></span><strong>Date</strong> — Temporal field. Used for time-based analysis.</div>
      </div>

      <!-- data preview table -->
      <div style="font-size:13px;font-weight:600;color:#374151;margin-bottom:8px;margin-top:4px">
        Data Preview &mdash; first 7 rows &nbsp;<span style="font-size:11px;color:#9ca3af;font-weight:400">(scroll to see more)</span>
      </div>
      <div class="tbl-wrap" style="margin-bottom:22px">
        <div class="tbl-scroll" style="max-height:331px"><!-- ~7 rows of 44px each + 2px border -->
          <table id="about-preview-table"></table>
        </div>
        <div class="tbl-footer" id="about-preview-footer"></div>
      </div>

      <!-- column dictionary -->
      <div style="font-size:13px;font-weight:600;color:#374151;margin-bottom:10px">Column Dictionary</div>
      <div class="col-dict" id="col-dict"></div>
    </div>

    <!-- SECTION 2: DATA CLEANING -->
    <div class="section" id="s-cleaning">
      <div class="sec-header">
        <div class="sec-tag">Chapter 2</div>
        <h2>Data Cleaning</h2>
        <p>Python scanned every column for data quality issues before any analysis. Below is a complete log of what was found, what was done, and the before &amp; after row counts. Nothing was hidden — if the data was already clean, that is noted too.</p>
      </div>

      <!-- Summary KPI bar -->
      <div class="clean-summary" id="cl-summary"></div>

      <!-- Full issues log table -->
      <div style="font-size:13px;font-weight:600;color:#374151;margin-bottom:10px">
        Complete Issue Log &mdash; <span style="font-weight:400;color:#57606a;font-size:12px">every column checked, every action recorded</span>
      </div>
      <table class="issues-table">
        <thead>
          <tr>
            <th>#</th>
            <th>Issue Found</th>
            <th>Column</th>
            <th>Rows Affected</th>
            <th>Before &rarr; After</th>
            <th>Status</th>
            <th>Action Taken</th>
          </tr>
        </thead>
        <tbody id="cl-tbody"></tbody>
      </table>

      <!-- Final summary -->
      <div class="stats-grid" style="grid-template-columns:1fr 1fr 1fr">
        <div class="stat-box">
          <h3>Dataset Size</h3>
          <div class="stat-row"><span>Raw rows loaded</span><span id="cl-raw"></span></div>
          <div class="stat-row"><span>Rows after cleaning</span><span id="cl-clean"></span></div>
          <div class="stat-row"><span>Total rows removed</span><span id="cl-removed"></span></div>
          <div class="stat-row"><span>Retention rate</span><span id="cl-rate"></span></div>
        </div>
        <div class="stat-box">
          <h3>Issues by Type</h3>
          <div class="stat-row"><span>Rows removed</span><span id="cl-cnt-removed" style="color:#c0392b"></span></div>
          <div class="stat-row"><span>Values fixed/cast</span><span id="cl-cnt-fixed" style="color:#16a34a"></span></div>
          <div class="stat-row"><span>Noted / NaN kept</span><span id="cl-cnt-noted" style="color:#ca8a04"></span></div>
          <div class="stat-row"><span>Already clean</span><span id="cl-cnt-clean" style="color:#57606a"></span></div>
        </div>
        <div class="stat-box">
          <h3>Key Missing Values</h3>
          <div class="stat-row"><span>Rating (NaN)</span><span id="cl-miss-rating"></span></div>
          <div class="stat-row"><span>Size (Varies)</span><span id="cl-miss-size"></span></div>
          <div class="stat-row"><span>Content Rating</span><span id="cl-miss-cr"></span></div>
          <div class="stat-row"><span>Current Ver</span><span id="cl-miss-ver"></span></div>
          <div class="stat-row"><span>Android Ver</span><span id="cl-miss-aver"></span></div>
        </div>
      </div>
    </div>

    <!-- SECTION 3: FULL DATASET -->
    <div class="section" id="s-dataset">
      <div class="sec-header">
        <div class="sec-tag">Chapter 3</div>
        <h2>Full Dataset Explorer</h2>
        <p>Browse all apps. Use the right panel to filter by category, type, or rating. Click column headers to sort.</p>
      </div>
      <div class="tbl-wrap">
        <div class="tbl-toolbar">
          <span id="tbl-count">Loading...</span>
          <input type="text" id="tbl-search" placeholder="Search app name..." oninput="filterTable()">
        </div>
        <div class="tbl-scroll">
          <table>
            <thead><tr>
              <th onclick="sortTable('i')">#</th>
              <th onclick="sortTable('App')">App</th>
              <th onclick="sortTable('Category')">Category</th>
              <th onclick="sortTable('Rating')">Rating</th>
              <th onclick="sortTable('Installs_n')">Installs</th>
              <th onclick="sortTable('Type')">Type</th>
              <th onclick="sortTable('Reviews')">Reviews</th>
              <th onclick="sortTable('Size')">Size</th>
              <th onclick="sortTable('Price')">Price</th>
              <th onclick="sortTable('Content')">Content</th>
            </tr></thead>
            <tbody id="tbl-body"></tbody>
          </table>
        </div>
        <div class="tbl-footer" id="tbl-footer"></div>
      </div>
    </div>

    <!-- SECTION 4: DATA DISTRIBUTION -->
    <div class="section" id="s-stats">
      <div class="sec-header">
        <div class="sec-tag">Chapter 4</div>
        <h2>Data Distribution</h2>
        <p>How is each numerical column distributed? Each column gets a <strong>histogram</strong> (frequency shape) and a <strong>box plot</strong> (spread &amp; outliers), plus a 5-number summary. Use the tab strip below to switch between columns.</p>
      </div>

      <!-- Column tabs -->
      <div class="dist-tabs" id="dist-tabs">
        <button class="dist-tab active" onclick="showDist('rating',this)">&#11088; Rating</button>
        <button class="dist-tab" onclick="showDist('reviews',this)">&#128172; Reviews</button>
        <button class="dist-tab" onclick="showDist('installs',this)">&#11015; Installs</button>
        <button class="dist-tab" onclick="showDist('size',this)">&#128190; Size</button>
        <button class="dist-tab" onclick="showDist('price',this)">&#128176; Price</button>
      </div>

      <!-- Per-column panels (one shown at a time) -->
      <div id="dist-panels">
        <div class="dist-panel active" id="dp-rating"></div>
        <div class="dist-panel" id="dp-reviews"></div>
        <div class="dist-panel" id="dp-installs"></div>
        <div class="dist-panel" id="dp-size"></div>
        <div class="dist-panel" id="dp-price"></div>
      </div>
    </div>

    <!-- SECTION 5: CORRELATION -->
    <div class="section" id="s-corr">
      <div class="sec-header">
        <div class="sec-tag">Chapter 5</div>
        <h2>Data Correlation</h2>
        <p>How do numerical columns relate to each other? The <strong>heatmap</strong> shows Pearson correlation coefficients for every pair. The <strong>scatter plots</strong> reveal the actual shape of each relationship. Values close to +1 or -1 mean a strong linear relationship; near 0 means little to no linear relationship.</p>
      </div>

      <!-- Heatmap + legend -->
      <div style="font-size:13px;font-weight:600;color:#374151;margin-bottom:10px">
        Correlation Matrix (Pearson r) &nbsp;<span style="font-size:11px;color:#9ca3af;font-weight:400">— Reviews &amp; Installs are log-transformed to reduce skew</span>
      </div>
      <div class="corr-heatmap-wrap">
        <div id="corr-heatmap"></div>
        <div class="corr-legend">
          <div class="corr-leg-bar"></div>
          <div class="corr-leg-labels"><span>-1.0 Strong Negative</span><span>0</span><span>+1.0 Strong Positive</span></div>
        </div>
      </div>

      <!-- Strength guide -->
      <div class="corr-guide">
        <div class="cg-item"><span class="cg-dot" style="background:#1a73e8"></span><strong>|r| &ge; 0.7</strong> — Strong</div>
        <div class="cg-item"><span class="cg-dot" style="background:#34a853"></span><strong>0.4 &le; |r| &lt; 0.7</strong> — Moderate</div>
        <div class="cg-item"><span class="cg-dot" style="background:#fbbc04"></span><strong>0.2 &le; |r| &lt; 0.4</strong> — Weak</div>
        <div class="cg-item"><span class="cg-dot" style="background:#e5e7eb"></span><strong>|r| &lt; 0.2</strong> — Negligible</div>
        <div class="cg-item"><span class="cg-dot" style="background:#ea4335"></span>Negative direction</div>
      </div>

      <!-- Key findings cards -->
      <div style="font-size:13px;font-weight:600;color:#374151;margin:20px 0 10px">Key Correlation Findings</div>
      <div class="corr-findings" id="corr-findings"></div>

      <!-- Scatter pair grid -->
      <div style="font-size:13px;font-weight:600;color:#374151;margin:20px 0 10px">
        Scatter Plots &nbsp;<span style="font-size:11px;color:#9ca3af;font-weight:400">— click any pair to see the relationship</span>
      </div>
      <div class="scatter-tabs" id="scatter-tabs"></div>
      <div class="chart-box" style="margin-bottom:16px">
        <h3 id="scatter-title" style="font-size:12px;font-weight:600;color:#57606a;text-transform:uppercase;letter-spacing:.3px;margin-bottom:12px"></h3>
        <canvas id="scatter-active" style="max-height:300px"></canvas>
      </div>

      <!-- Free vs Paid grouped comparison -->
      <div style="font-size:13px;font-weight:600;color:#374151;margin:20px 0 10px">Free vs Paid — Impact on Key Metrics</div>
      <div class="chart-grid-2">
        <div class="chart-box"><h3>Avg Rating: Free vs Paid</h3><canvas id="fp-rating-bar"></canvas></div>
        <div class="chart-box"><h3>Avg Installs &amp; Size: Free vs Paid</h3><canvas id="fp-multi-bar"></canvas></div>
      </div>
    </div>

    <!-- SECTION 6: CATEGORIES — bar: installs by category + small multiples -->
    <div class="section" id="s-categories">
      <div class="sec-header">
        <div class="sec-tag">Chapter 6</div>
        <h2>Category Analysis</h2>
        <p>Which categories drive the most installs? The bar highlights the #1 category. The small-multiples view compares Free vs Paid installs side-by-side across the top 8 categories.</p>
      </div>

      <!-- Bar: total installs by category, sorted, top highlighted -->
      <div class="p08-finding" id="cat-finding"></div>
      <div class="chart-full chart-box" style="margin-bottom:16px">
        <h3>Total Installs by Category — sorted highest to lowest (hover for exact value)</h3>
        <div id="plotly-cat-installs" style="height:420px"></div>
      </div>

      <!-- Small multiples: Free vs Paid installs per top-8 category -->
      <div style="font-size:13px;font-weight:600;color:#374151;margin-bottom:8px">
        Small Multiples — Free vs Paid avg installs, top 8 categories
        <span style="font-size:11px;color:#9ca3af;font-weight:400">&nbsp;(each card = one category)</span>
      </div>
      <div class="small-mult-grid" id="small-mult-grid"></div>
    </div>

    <!-- SECTION 7: RATINGS — box: rating by content rating + scatter reviews vs installs -->
    <div class="section" id="s-ratings">
      <div class="sec-header">
        <div class="sec-tag">Chapter 7</div>
        <h2>Ratings &amp; Reviews</h2>
        <p>Does content rating affect how well apps are rated? The box plot compares rating distributions across age groups. The scatter shows whether more reviews means more installs.</p>
      </div>

      <!-- Box plot: rating by content rating (Plotly interactive) -->
      <div class="p08-finding">&#128161; <strong>Finding:</strong> "Everyone"-rated apps and Teen apps tend to have the highest median ratings. Mature apps show wider spread.</div>
      <div class="plotly-box-wrap">
        <h3>Rating Distribution by Content Rating — hover to see exact quartiles</h3>
        <div id="plotly-box-cr" style="height:340px"></div>
      </div>

      <!-- Scatter: log(reviews) vs log(installs), coloured by type -->
      <div class="p08-finding" id="scatter-finding"></div>
      <div class="chart-box">
        <h3>More Reviews = More Installs — log(Reviews) vs log(Installs), coloured by Free/Paid</h3>
        <canvas id="ch-scatter-log" style="max-height:300px"></canvas>
      </div>
    </div>

    <!-- SECTION 8: INSTALLS — time trend + top apps bar -->
    <div class="section" id="s-installs">
      <div class="sec-header">
        <div class="sec-tag">Chapter 8</div>
        <h2>Install Patterns &amp; Trends</h2>
        <p>How have app ratings changed year over year? Which apps dominate total installs?</p>
      </div>

      <!-- Time chart: avg rating by last-updated year -->
      <div class="p08-finding">&#128161; <strong>Finding:</strong> Apps updated more recently tend to have higher average ratings — suggesting active maintenance correlates with quality.</div>
      <div class="chart-box" style="margin-bottom:16px">
        <h3>Avg Rating Trend by Last-Updated Year (line) with App Count (bar) — dual axis</h3>
        <canvas id="ch-time" style="max-height:280px"></canvas>
      </div>

      <!-- Bar: top 10 apps, top bar highlighted -->
      <div class="p08-finding" id="topapp-finding"></div>
      <div class="chart-box">
        <h3>Top 10 Apps by Total Installs — #1 app highlighted</h3>
        <canvas id="ch-topinstalls" style="max-height:280px"></canvas>
      </div>
    </div>

    <!-- SECTION 9: MONETIZATION — donut free/paid (2 slices) + comparison bars -->
    <div class="section" id="s-monetization">
      <div class="sec-header">
        <div class="sec-tag">Chapter 9</div>
        <h2>Monetization</h2>
        <p>92% of apps are free. But does free mean more installs and better ratings? The donut and comparison bars answer this directly.</p>
      </div>

      <div class="chart-grid-2">
        <!-- Donut: 2 slices only -->
        <div class="chart-box">
          <h3>Free Apps Dominate — 92% of Play Store is Free (2 slices)</h3>
          <canvas id="ch-fp2"></canvas>
        </div>
        <!-- Bar: avg installs comparison -->
        <div class="chart-box">
          <h3>Free Apps Get 15x More Installs Than Paid</h3>
          <canvas id="ch-fpinstalls2"></canvas>
        </div>
      </div>

      <!-- Stat boxes -->
      <div class="stats-grid">
        <div class="stat-box">
          <h3>Free Apps</h3>
          <div class="stat-row"><span>Count</span><span id="m-free-n"></span></div>
          <div class="stat-row"><span>% of total</span><span id="m-free-pct"></span></div>
          <div class="stat-row"><span>Avg installs</span><span id="m-free-inst"></span></div>
          <div class="stat-row"><span>Avg rating</span><span id="m-free-rat"></span></div>
        </div>
        <div class="stat-box">
          <h3>Paid Apps</h3>
          <div class="stat-row"><span>Count</span><span id="m-paid-n"></span></div>
          <div class="stat-row"><span>% of total</span><span id="m-paid-pct"></span></div>
          <div class="stat-row"><span>Avg installs</span><span id="m-paid-inst"></span></div>
          <div class="stat-row"><span>Avg rating</span><span id="m-paid-rat"></span></div>
          <div class="stat-row"><span>Avg price</span><span id="m-paid-price"></span></div>
          <div class="stat-row"><span>Median price</span><span id="m-paid-med"></span></div>
        </div>
      </div>
    </div>

    <!-- SECTION 10: INSIGHTS -->
    <div class="section" id="s-insights">
      <div class="sec-header">
        <div class="sec-tag">Chapter 10</div>
        <h2>Key Insights</h2>
        <p>The most important takeaways from the entire analysis — what the data tells us about the Google Play Store.</p>
      </div>
      <div class="insight-grid" id="insights-grid"></div>
    </div>

  </main>

  <!-- RIGHT PANEL -->
  <aside id="rightpanel">

    <!-- ── STUDENT PROFILE ── -->
    <div class="rp-title">&#127891; Student</div>
    <div class="rp-profile">
      <div class="rp-avatar">DS</div>
      <div class="rp-name">Deepthi D Suvarna</div>
      <div class="rp-sub">1st Year &bull; MCA</div>
    </div>
    <div class="rp-info-grid">
      <div class="rp-info-row"><span class="ri-label">Roll No.</span><span class="ri-val">26250130</span></div>
      <div class="rp-info-row"><span class="ri-label">Branch</span><span class="ri-val">MCA</span></div>
      <div class="rp-info-row"><span class="ri-label">Year</span><span class="ri-val">1st Year</span></div>
      <div class="rp-info-row"><span class="ri-label">College</span><span class="ri-val">St. Aloysius</span></div>
      <div class="rp-info-row"><span class="ri-label">Date</span><span class="ri-val">19/12/2026</span></div>
    </div>

    <hr class="rp-divider">

    <!-- ── PROJECT DETAILS ── -->
    <div class="rp-title">&#128196; Project</div>
    <div class="rp-project-title">Play Store Apps: What Makes an App Highly Rated?</div>
    <div class="rp-project-desc">An end-to-end data analysis of 9,659 Google Play Store apps — covering data cleaning, distribution analysis, correlation, and category insights to identify the factors that drive high user ratings.</div>
    <div class="rp-info-grid" style="margin-top:10px">
      <div class="rp-info-row"><span class="ri-label">Data Source</span><span class="ri-val">Kaggle</span></div>
      <div class="rp-info-row"><span class="ri-label">Tool</span><span class="ri-val">Python + HTML</span></div>
    </div>
    <a class="rp-link" href="https://www.kaggle.com/datasets/lava18/google-play-store-apps" target="_blank">&#128279; View Dataset on Kaggle</a>

    <hr class="rp-divider">

    <!-- ── FILTERS ── -->
    <div class="rp-title">&#127918; Filters</div>

    <div class="rp-section">
      <div class="rp-label">Filter by Category</div>
      <select class="rp-select" id="rp-cat" onchange="applyFilters()">
        <option value="">All Categories</option>
      </select>
    </div>

    <div class="rp-section">
      <div class="rp-label">App Type</div>
      <select class="rp-select" id="rp-type" onchange="applyFilters()">
        <option value="">All</option>
        <option value="Free">Free only</option>
        <option value="Paid">Paid only</option>
      </select>
    </div>

    <div class="rp-section">
      <div class="rp-label">Rating Range</div>
      <div class="rp-range">
        <input type="number" id="rp-rmin" value="1" min="1" max="5" step="0.1">
        <span>to</span>
        <input type="number" id="rp-rmax" value="5" min="1" max="5" step="0.1">
      </div>
    </div>

    <div class="rp-section">
      <div class="rp-label">Min Reviews</div>
      <select class="rp-select" id="rp-reviews" onchange="applyFilters()">
        <option value="0">Any</option>
        <option value="100">100+</option>
        <option value="1000">1,000+</option>
        <option value="10000">10,000+</option>
        <option value="100000">100,000+</option>
      </select>
    </div>

    <button class="rp-btn" onclick="applyFilters()">Apply Filters</button>
    <button class="rp-btn secondary" onclick="resetFilters()">Reset</button>

    <hr class="rp-divider">

    <!-- ── LIVE STATS ── -->
    <div class="rp-title">&#128202; Live Stats</div>
    <div class="rp-stat"><div class="rs-label">Filtered Apps</div><div class="rs-val" id="rp-count">9,659</div></div>
    <div class="rp-stat"><div class="rs-label">Avg Rating</div><div class="rs-val" id="rp-avgrating">-</div></div>
    <div class="rp-stat"><div class="rs-label">Avg Installs</div><div class="rs-val" id="rp-avginstalls">-</div></div>
    <div class="rp-stat"><div class="rs-label">Free / Paid</div><div class="rs-val" id="rp-fp">-</div></div>

    <hr class="rp-divider">

    <!-- ── CURRENT SECTION ── -->
    <div class="rp-title" style="margin-bottom:8px">&#128214; Current Section</div>
    <div style="font-size:12px;color:#374151" id="rp-section-name">About Data</div>
    <div style="font-size:11px;color:#9ca3af;margin-top:4px" id="rp-section-desc">Dataset overview &amp; column guide</div>
  </aside>

</div><!-- end shell -->

<!-- ── AI ASSISTANT CHAT ── -->
<div id="ai-toggle" onclick="toggleChat()" title="AI Assistant">
  <span id="ai-toggle-icon">&#129302;</span>
  <span id="ai-badge" style="display:none">!</span>
</div>

<div id="ai-panel">
  <div id="ai-header">
    <div style="display:flex;align-items:center;gap:8px">
      <span style="font-size:16px">&#129302;</span>
      <div>
        <div style="font-weight:700;font-size:13px">AI Data Assistant</div>
        <div style="font-size:10px;opacity:.75">Ask anything about this dataset</div>
      </div>
    </div>
    <div style="display:flex;gap:8px;align-items:center">
      <button id="ai-key-btn" onclick="toggleKeyInput()" title="Set Groq API Key" style="background:rgba(255,255,255,0.15);border:none;color:#fff;border-radius:5px;padding:3px 8px;font-size:11px;cursor:pointer">&#128273; API Key</button>
      <button onclick="toggleChat()" style="background:none;border:none;color:#fff;font-size:18px;cursor:pointer;line-height:1">&#215;</button>
    </div>
  </div>

  <!-- API key setup -->
  <div id="ai-key-section">
    <div style="font-size:11px;color:#57606a;margin-bottom:6px">Enter your <strong>Groq API key</strong> to enable AI answers. It is stored only in your browser.</div>
    <div style="display:flex;gap:6px">
      <input type="password" id="ai-key-input" placeholder="gsk_..." style="flex:1;border:1px solid #e5e7eb;border-radius:6px;padding:6px 10px;font-size:12px;outline:none">
      <button onclick="saveKey()" style="background:#1a73e8;color:#fff;border:none;border-radius:6px;padding:6px 12px;font-size:12px;cursor:pointer;font-weight:600">Save</button>
    </div>
    <div style="font-size:10px;color:#9ca3af;margin-top:4px">Get a free key at <a href="https://console.groq.com" target="_blank" style="color:#1a73e8">console.groq.com</a></div>
    <div id="ai-key-status" style="font-size:11px;margin-top:4px"></div>
  </div>

  <!-- Chat messages -->
  <div id="ai-messages"></div>

  <!-- Input bar -->
  <div id="ai-inputbar">
    <input type="text" id="ai-input" placeholder="Ask about the data..." onkeydown="if(event.key==='Enter')sendMsg()">
    <button id="ai-send" onclick="sendMsg()">&#10148;</button>
  </div>

  <!-- Suggested questions -->
  <div id="ai-suggestions">
    <div style="font-size:10px;color:#9ca3af;margin-bottom:4px">Suggested questions:</div>
    <div class="ai-sug" onclick="askSuggestion(this)">Which category has the most installs?</div>
    <div class="ai-sug" onclick="askSuggestion(this)">What factors make an app highly rated?</div>
    <div class="ai-sug" onclick="askSuggestion(this)">How do free and paid apps compare?</div>
    <div class="ai-sug" onclick="askSuggestion(this)">What does the correlation analysis show?</div>
    <div class="ai-sug" onclick="askSuggestion(this)">Which content rating gets the best ratings?</div>
  </div>
</div>

<script>
const RAW = ''' + json_blob + r''';
const S   = RAW.stats;
let filteredRows = [...RAW.all_rows];
let sortKey = 'Installs_n', sortAsc = false;

// ── Helpers ──────────────────────────────────────────────────────────────────
function fmtM(n){if(n==null||isNaN(n))return"-";if(n>=1e9)return(n/1e9).toFixed(1)+"B";if(n>=1e6)return(n/1e6).toFixed(1)+"M";if(n>=1e3)return(n/1e3).toFixed(1)+"K";return String(n);}
function fmt(n,d=1){return n==null||isNaN(n)?"-":Number(n).toLocaleString(undefined,{maximumFractionDigits:d});}
const C=["#1a73e8","#34a853","#fbbc04","#ea4335","#9c27b0","#00acc1","#ff7043","#8d6e63","#546e7a","#43a047","#7cb342","#039be5","#e91e63","#ff9800","#607d8b"];

// ── Navigation ────────────────────────────────────────────────────────────────
const SECTIONS = ['s-overview','s-cleaning','s-dataset','s-stats','s-corr','s-categories','s-ratings','s-installs','s-monetization','s-insights'];
const SECTION_NAMES = {'s-overview':'About Data','s-cleaning':'Data Cleaning','s-dataset':'Full Dataset','s-stats':'Distribution','s-corr':'Correlation','s-categories':'Categories','s-ratings':'Ratings','s-installs':'Installs','s-monetization':'Monetization','s-insights':'Key Insights'};
const SECTION_DESCS = {'s-overview':'Dataset overview & column guide','s-cleaning':'How raw data was prepared','s-dataset':'Browse & filter all apps','s-stats':'Histogram & box plots per column','s-corr':'How columns affect each other','s-categories':'Category breakdown','s-ratings':'Rating patterns','s-installs':'Download volumes','s-monetization':'Free vs paid pricing','s-insights':'Top takeaways'};
let visitedSections = new Set(['s-overview']);

function goTo(id) {
  document.querySelectorAll('.section').forEach(s=>s.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(n=>n.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  document.getElementById('nav-'+id).classList.add('active');
  visitedSections.add(id);
  // progress
  const idx = SECTIONS.indexOf(id)+1;
  const pct = Math.round(idx/SECTIONS.length*100);
  document.getElementById('prog-fill').style.width = pct+'%';
  document.getElementById('prog-text').textContent = idx+' / '+SECTIONS.length+' chapters';
  // story dots
  SECTIONS.forEach((s,i)=>{
    const el = document.getElementById('step-'+s);
    el.className = 'story-step' + (s===id?' active':visitedSections.has(s)?' done':'');
    el.querySelector('.story-dot').style.background = s===id?'#1a73e8':visitedSections.has(s)?'#34a853':'#e5e7eb';
  });
  // right panel context
  document.getElementById('rp-section-name').textContent = SECTION_NAMES[id];
  document.getElementById('rp-section-desc').textContent = SECTION_DESCS[id];
  document.getElementById('center').scrollTop = 0;
}

// ── Filters ───────────────────────────────────────────────────────────────────
function applyFilters(){
  const cat    = document.getElementById('rp-cat').value;
  const type   = document.getElementById('rp-type').value;
  const rMin   = parseFloat(document.getElementById('rp-rmin').value)||1;
  const rMax   = parseFloat(document.getElementById('rp-rmax').value)||5;
  const minRev = parseInt(document.getElementById('rp-reviews').value)||0;
  filteredRows = RAW.all_rows.filter(r=>{
    if(cat  && r.Category!==cat)   return false;
    if(type && r.Type!==type)      return false;
    if(minRev && r.Reviews<minRev) return false;
    if(r.Rating!=null && (r.Rating<rMin||r.Rating>rMax)) return false;
    return true;
  });
  renderTable();
  updateLiveStats();
}
function resetFilters(){
  document.getElementById('rp-cat').value='';
  document.getElementById('rp-type').value='';
  document.getElementById('rp-rmin').value=1;
  document.getElementById('rp-rmax').value=5;
  document.getElementById('rp-reviews').value=0;
  filteredRows=[...RAW.all_rows];
  renderTable();
  updateLiveStats();
}
function updateLiveStats(){
  const n = filteredRows.length;
  const ratings = filteredRows.map(r=>r.Rating).filter(v=>v!=null);
  const installs = filteredRows.map(r=>r.Installs_n).filter(v=>v>0);
  const freeN = filteredRows.filter(r=>r.Type==='Free').length;
  const paidN = filteredRows.filter(r=>r.Type==='Paid').length;
  document.getElementById('rp-count').textContent = n.toLocaleString();
  document.getElementById('rp-avgrating').textContent = ratings.length ? (ratings.reduce((a,b)=>a+b,0)/ratings.length).toFixed(2) : '-';
  document.getElementById('rp-avginstalls').textContent = installs.length ? fmtM(Math.round(installs.reduce((a,b)=>a+b,0)/installs.length)) : '-';
  document.getElementById('rp-fp').textContent = freeN.toLocaleString()+' / '+paidN.toLocaleString();
  document.getElementById('filter-status').textContent = 'Showing '+n.toLocaleString()+' of '+RAW.all_rows.length.toLocaleString()+' apps';
}

// ── Table ─────────────────────────────────────────────────────────────────────
function sortTable(key){
  if(sortKey===key) sortAsc=!sortAsc; else {sortKey=key;sortAsc=key==='App'||key==='Category';}
  renderTable();
}
function filterTable(){
  const q = document.getElementById('tbl-search').value.toLowerCase();
  const rows = q ? filteredRows.filter(r=>r.App.toLowerCase().includes(q)) : filteredRows;
  renderTableRows(rows);
}
function renderTable(){ renderTableRows(filteredRows); }
function renderTableRows(rows){
  const sorted = [...rows].sort((a,b)=>{
    let va=a[sortKey], vb=b[sortKey];
    if(va==null) return 1; if(vb==null) return -1;
    return sortAsc?(va>vb?1:va<vb?-1:0):(va<vb?1:va>vb?-1:0);
  });
  document.getElementById('tbl-count').textContent = rows.length.toLocaleString()+' apps';
  document.getElementById('tbl-footer').textContent = 'Showing '+rows.length.toLocaleString()+' apps — scroll to explore all rows';
  document.getElementById('tbl-body').innerHTML = sorted.map((r,i)=>
    `<tr><td>${i+1}</td><td title="${r.App}">${r.App}</td><td>${r.Category.replace(/_/g,' ')}</td><td>${r.Rating??'-'}</td><td>${fmtM(r.Installs_n)}</td><td>${r.Type}</td><td>${r.Reviews.toLocaleString()}</td><td>${r.Size}</td><td>${r.Price}</td><td>${r.Content}</td></tr>`
  ).join('');
}

// ── Build sections ────────────────────────────────────────────────────────────

// Column metadata: [name, type (num/cat/txt/dat), description]
const COL_META = [
  ['App',           'txt', 'The full name of the application as it appears on the Play Store.'],
  ['Category',      'cat', 'The primary category the app belongs to (e.g. GAME, TOOLS, FAMILY). Used for grouping apps by domain.'],
  ['Rating',        'num', 'Average user rating on a scale of 1.0 to 5.0, based on all submitted reviews.'],
  ['Reviews',       'num', 'Total number of user reviews submitted for the app. Higher values indicate more engagement.'],
  ['Size',          'num', 'Download size of the app (MB or kB). Some apps report "Varies with device".'],
  ['Installs',      'num', 'The install count bracket provided by Google Play (e.g. "1,000,000+"). Represents popularity.'],
  ['Type',          'cat', 'Whether the app is Free or Paid. Drives install volume and monetization strategy.'],
  ['Price',         'num', 'Price of the app in USD. Free apps show 0. Paid apps range from $0.99 to $400.'],
  ['Content Rating','cat', 'Age suitability rating assigned by Google (Everyone, Teen, Mature 17+, etc.).'],
  ['Genres',        'txt', 'One or more genres the app belongs to, separated by semicolons. More specific than Category.'],
  ['Last Updated',  'dat', 'The date the app was last updated on the Play Store. More recent updates suggest active maintenance.'],
  ['Current Ver',   'txt', 'The current version string of the app at time of scraping.'],
  ['Android Ver',   'txt', 'Minimum Android OS version required to run the app (e.g. "4.1 and up").'],
];

// Map column name -> type for header colouring
const COL_TYPE = {};
COL_META.forEach(([n,t])=>{ COL_TYPE[n]=t; });

function buildOverview(){
  // Meta cards
  document.getElementById('ad-raw').textContent = S.raw_count.toLocaleString();

  // Preview table — all rows, 7 visible
  const cols = ['App','Category','Rating','Reviews','Size','Installs','Type','Price','Content Rating','Genres','Last Updated','Current Ver','Android Ver'];
  const typeClass = c => COL_TYPE[c] || 'txt';
  const thead = `<thead><tr>${cols.map(c=>`<th class="th-${typeClass(c)}">${c}</th>`).join('')}</tr></thead>`;
  const tbody = `<tbody>${RAW.all_rows.map((r,i)=>`<tr>
    <td title="${r.App}">${r.App}</td>
    <td>${r.Category.replace(/_/g,' ')}</td>
    <td>${r.Rating??'-'}</td>
    <td>${r.Reviews.toLocaleString()}</td>
    <td>${r.Size}</td>
    <td>${fmtM(r.Installs_n)}</td>
    <td>${r.Type}</td>
    <td>${r.Price}</td>
    <td>${r.Content}</td>
    <td title="${r.Genres}">${r.Genres}</td>
    <td>${r.LastUpdated}</td>
    <td>${r.CurrentVer}</td>
    <td>${r.AndroidVer}</td>
  </tr>`).join('')}</tbody>`;
  document.getElementById('about-preview-table').innerHTML = thead + tbody;
  document.getElementById('about-preview-footer').textContent =
    `Showing ${RAW.all_rows.length.toLocaleString()} rows — 7 visible, scroll for more`;

  // Column dictionary
  document.getElementById('col-dict').innerHTML = COL_META.map(([name, type, desc])=>`
    <div class="col-card ${type}">
      <div class="col-name">
        <span class="leg-dot ${type}"></span>
        ${name}
        <span class="col-type">${type==='num'?'Numerical':type==='cat'?'Categorical':type==='dat'?'Date':'Text'}</span>
      </div>
      <p>${desc}</p>
    </div>
  `).join('');
}

function buildCleaning(){
  const log = RAW.clean_log;

  // Count by status
  const cnt = {REMOVED:0, FIXED:0, NOTED:0, CLEAN:0};
  log.forEach(l => { if(cnt[l.status]!==undefined) cnt[l.status]++; });

  // Summary KPIs
  document.getElementById('cl-summary').innerHTML = `
    <div class="clean-kpi removed"><div class="ck-val">${cnt.REMOVED}</div><div class="ck-label">Issues Removed</div></div>
    <div class="clean-kpi fixed"><div class="ck-val">${cnt.FIXED}</div><div class="ck-label">Issues Fixed</div></div>
    <div class="clean-kpi noted"><div class="ck-val">${cnt.NOTED}</div><div class="ck-label">Issues Noted</div></div>
    <div class="clean-kpi total"><div class="ck-val">${log.length}</div><div class="ck-label">Total Checks Run</div></div>
  `;

  // Issue log table rows
  document.getElementById('cl-tbody').innerHTML = log.map((l,i) => `
    <tr>
      <td style="color:#9ca3af;font-weight:600">${i+1}</td>
      <td style="font-weight:600;color:#1f2328">${l.issue}</td>
      <td><code style="background:#f7f8fa;padding:1px 6px;border-radius:4px;font-size:11px">${l.column}</code></td>
      <td style="font-weight:600;color:${l.affected>0?'#1f2328':'#9ca3af'}">${l.affected.toLocaleString()}</td>
      <td>
        <div class="before-after">
          <span class="ba-box">${l.before.toLocaleString()}</span>
          <span class="ba-arrow">&#8594;</span>
          <span class="ba-box after">${l.after.toLocaleString()}</span>
        </div>
      </td>
      <td><span class="status-pill ${l.status}">${l.status}</span></td>
      <td style="color:#57606a;max-width:280px">${l.action}</td>
    </tr>
  `).join('');

  // Summary stats
  document.getElementById('cl-raw').textContent    = S.raw_count.toLocaleString();
  document.getElementById('cl-clean').textContent  = S.clean_count.toLocaleString();
  document.getElementById('cl-removed').textContent= (S.raw_count - S.clean_count).toLocaleString();
  document.getElementById('cl-rate').textContent   = (S.clean_count/S.raw_count*100).toFixed(1)+'%';
  document.getElementById('cl-cnt-removed').textContent = cnt.REMOVED;
  document.getElementById('cl-cnt-fixed').textContent   = cnt.FIXED;
  document.getElementById('cl-cnt-noted').textContent   = cnt.NOTED;
  document.getElementById('cl-cnt-clean').textContent   = cnt.CLEAN;
  document.getElementById('cl-miss-rating').textContent = (S.clean_count - S.rating_valid).toLocaleString();
  document.getElementById('cl-miss-size').textContent   = (S.clean_count - S.size_valid).toLocaleString();
  document.getElementById('cl-miss-cr').textContent     = '1';
  document.getElementById('cl-miss-ver').textContent    = '8';
  document.getElementById('cl-miss-aver').textContent   = '3';
}

// ── Distribution (histogram + box plot) ─────────────────────────────────────
const distCharts = {};  // cache Chart instances

function fmtVal(v, unit) {
  if (v == null || isNaN(v)) return '-';
  return unit === '$' ? '$' + fmt(v,2) : fmt(v,2) + unit;
}

function drawBoxplotSVG(box, color, unit) {
  if (!box || !box.q1) return '<p style="color:#9ca3af;text-align:center;padding:20px">Not enough data</p>';
  const W=500, H=120, PX=60, PY=40;
  const lo = box.whisker_lo, hi = box.whisker_hi;
  const range = hi - lo || 1;
  const px = v => PX + ((v - lo) / range) * (W - 2*PX);
  const q1x=px(box.q1), q3x=px(box.q3), medx=px(box.median);
  const lox=px(box.whisker_lo), hix=px(box.whisker_hi);
  const midY=PY+20, boxH=36;
  // outlier dots (sample up to 15 each side)
  const oLo = box.outliers_lo.slice(0,15).map(v=>`<circle cx="${px(v)}" cy="${midY+boxH/2}" r="3" fill="${color}" opacity="0.4"/>`).join('');
  const oHi = box.outliers_hi.slice(0,15).map(v=>`<circle cx="${px(v)}" cy="${midY+boxH/2}" r="3" fill="#ea4335" opacity="0.5"/>`).join('');
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" style="overflow:visible">
    <!-- whisker lines -->
    <line x1="${lox}" y1="${midY+boxH/2}" x2="${q1x}" y2="${midY+boxH/2}" stroke="#9ca3af" stroke-width="2"/>
    <line x1="${q3x}" y1="${midY+boxH/2}" x2="${hix}" y2="${midY+boxH/2}" stroke="#9ca3af" stroke-width="2"/>
    <!-- whisker caps -->
    <line x1="${lox}" y1="${midY+boxH/2-10}" x2="${lox}" y2="${midY+boxH/2+10}" stroke="#9ca3af" stroke-width="2"/>
    <line x1="${hix}" y1="${midY+boxH/2-10}" x2="${hix}" y2="${midY+boxH/2+10}" stroke="#9ca3af" stroke-width="2"/>
    <!-- IQR box -->
    <rect x="${q1x}" y="${midY}" width="${q3x-q1x}" height="${boxH}" fill="${color}" opacity="0.25" rx="4"/>
    <rect x="${q1x}" y="${midY}" width="${q3x-q1x}" height="${boxH}" fill="none" stroke="${color}" stroke-width="2" rx="4"/>
    <!-- median line -->
    <line x1="${medx}" y1="${midY}" x2="${medx}" y2="${midY+boxH}" stroke="${color}" stroke-width="3"/>
    <!-- mean diamond -->
    <polygon points="${px(box.mean)},${midY+boxH/2-8} ${px(box.mean)+8},${midY+boxH/2} ${px(box.mean)},${midY+boxH/2+8} ${px(box.mean)-8},${midY+boxH/2}" fill="white" stroke="${color}" stroke-width="2"/>
    <!-- outliers -->
    ${oLo}${oHi}
    <!-- axis labels -->
    <text x="${lox}" y="${midY+boxH+18}" text-anchor="middle" font-size="10" fill="#9ca3af">${fmtVal(box.whisker_lo,unit)}</text>
    <text x="${q1x}" y="${midY+boxH+18}" text-anchor="middle" font-size="10" fill="#57606a">Q1</text>
    <text x="${medx}" y="${midY-8}" text-anchor="middle" font-size="10" fill="${color}" font-weight="bold">Median</text>
    <text x="${px(box.mean)}" y="${midY+boxH+18}" text-anchor="middle" font-size="10" fill="${color}">Mean</text>
    <text x="${q3x}" y="${midY+boxH+18}" text-anchor="middle" font-size="10" fill="#57606a">Q3</text>
    <text x="${hix}" y="${midY+boxH+18}" text-anchor="middle" font-size="10" fill="#9ca3af">${fmtVal(box.whisker_hi,unit)}</text>
  </svg>`;
}

function buildDistPanel(key) {
  const d = RAW.dist_data[key];
  const box = d.box;
  const unit = d.unit;
  const panelEl = document.getElementById('dp-'+key);

  panelEl.innerHTML = `
    <div class="dist-col-header">
      <div class="dist-color-dot" style="background:${d.color}"></div>
      <div>
        <h3>${d.col}</h3>
        <p>n = ${(box.n||0).toLocaleString()} valid values &nbsp;|&nbsp; ${(box.n_outliers||0).toLocaleString()} outliers detected</p>
      </div>
    </div>
    <div class="dist-note">&#128161; ${d.note}</div>

    <!-- 5-number summary -->
    <div class="five-num">
      <div class="fn-card"><div class="fn-label">Min</div><div class="fn-val">${fmtVal(box.min,unit)}</div><div class="fn-sub">minimum</div></div>
      <div class="fn-card"><div class="fn-label">Q1</div><div class="fn-val">${fmtVal(box.q1,unit)}</div><div class="fn-sub">25th pct</div></div>
      <div class="fn-card highlight"><div class="fn-label">Median</div><div class="fn-val">${fmtVal(box.median,unit)}</div><div class="fn-sub">50th pct</div></div>
      <div class="fn-card highlight"><div class="fn-label">Mean</div><div class="fn-val">${fmtVal(box.mean,unit)}</div><div class="fn-sub">average</div></div>
      <div class="fn-card"><div class="fn-label">Q3</div><div class="fn-val">${fmtVal(box.q3,unit)}</div><div class="fn-sub">75th pct</div></div>
      <div class="fn-card"><div class="fn-label">Max</div><div class="fn-val">${fmtVal(box.max,unit)}</div><div class="fn-sub">maximum</div></div>
      <div class="fn-card"><div class="fn-label">IQR</div><div class="fn-val">${fmtVal(box.q3-box.q1,unit)}</div><div class="fn-sub">spread</div></div>
    </div>

    <!-- Charts: histogram + box plot -->
    <div class="dist-charts">
      <div class="dist-chart-box">
        <h4>Histogram &mdash; frequency distribution</h4>
        <canvas id="hist-${key}"></canvas>
      </div>
      <div class="dist-chart-box">
        <h4>Box Plot &mdash; spread &amp; outliers</h4>
        <div class="boxplot-svg-wrap">${drawBoxplotSVG(box, d.color, unit)}</div>
      </div>
    </div>

    <!-- Outlier info -->
    <div class="outlier-info">
      <strong>${(box.n_outliers||0).toLocaleString()} outlier(s)</strong> detected using the 1.5×IQR rule
      (values below ${fmtVal(box.whisker_lo,unit)} or above ${fmtVal(box.whisker_hi,unit)}).
      These are not removed — they are real data points and kept for analysis.
      ${box.outliers_hi && box.outliers_hi.length ? '&nbsp; Highest values: ' + box.outliers_hi.slice(0,5).map(v=>fmtVal(v,unit)).join(', ') + (box.outliers_hi.length>5?'…':'') : ''}
    </div>
  `;

  // Draw histogram
  if (distCharts[key]) { distCharts[key].destroy(); }
  distCharts[key] = new Chart(document.getElementById('hist-'+key), {
    type: 'bar',
    data: {
      labels: d.hist.labels,
      datasets: [{
        data: d.hist.values,
        backgroundColor: d.color + 'cc',
        borderColor: d.color,
        borderWidth: 1,
        borderRadius: 2,
      }]
    },
    options: {
      plugins: { legend: {display:false}, tooltip: { callbacks: { label: c => c.raw.toLocaleString() + ' apps' } } },
      scales: {
        x: { ticks: { maxRotation:45, font:{size:9} } },
        y: { beginAtZero:true, title:{display:true,text:'Apps',font:{size:11}} }
      },
      maintainAspectRatio: true,
    }
  });
}

function showDist(key, btn) {
  document.querySelectorAll('.dist-tab').forEach(b=>b.classList.remove('active'));
  document.querySelectorAll('.dist-panel').forEach(p=>p.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById('dp-'+key).classList.add('active');
  if (!distCharts[key]) buildDistPanel(key);
}

function buildDist() {
  // Build first tab (rating) immediately; others built lazily on click
  buildDistPanel('rating');
}

// ── Correlation ───────────────────────────────────────────────────────────────
let scatterChart = null;

function corrColor(r) {
  if (r === null) return '#f0f2f5';
  const v = Math.abs(r);
  if (r >= 0) {
    // white → blue
    const t = v;
    const R = Math.round(255 - t * (255-26)),  G = Math.round(255 - t * (255-115)), B = Math.round(255 - t * (255-232));
    return `rgb(${R},${G},${B})`;
  } else {
    // white → red
    const t = v;
    const R = 255, G = Math.round(255 - t * (255-57)), B = Math.round(255 - t * (255-57));
    return `rgb(${R},${G},${B})`;
  }
}

function corrStrength(r) {
  if (r === null) return {label:'N/A', color:'#9ca3af', bg:'#f7f8fa'};
  const a = Math.abs(r);
  if (a >= 0.7) return {label:'Strong',    color:'#1e40af', bg:'#dbeafe'};
  if (a >= 0.4) return {label:'Moderate',  color:'#166534', bg:'#dcfce7'};
  if (a >= 0.2) return {label:'Weak',      color:'#854d0e', bg:'#fef9c3'};
  return               {label:'Negligible',color:'#57606a', bg:'#f3f4f6'};
}

function corrInterpret(xlab, ylab, r) {
  if (r === null) return 'Insufficient data.';
  const dir = r > 0 ? 'increases' : 'decreases';
  const a = Math.abs(r);
  const str = a>=0.7?'strongly':a>=0.4?'moderately':a>=0.2?'weakly':'negligibly';
  return `As <strong>${xlab}</strong> goes up, <strong>${ylab}</strong> ${str} ${dir} (r = ${r.toFixed(2)}).`;
}

function buildCorr() {
  const C = RAW.corr;
  const labels = C.matrix.labels;
  const matrix = C.matrix.matrix;

  // ── Heatmap table ──────────────────────────────────────────────────────────
  let html = `<table><thead><tr><th class="row-label"></th>`;
  labels.forEach(l => { html += `<th>${l}</th>`; });
  html += '</tr></thead><tbody>';
  labels.forEach((rowLab, i) => {
    html += `<tr><th class="row-label">${rowLab}</th>`;
    matrix[i].forEach((val, j) => {
      const r = val;
      const bg = corrColor(r);
      const textColor = r !== null && Math.abs(r) > 0.5 ? '#fff' : '#1f2328';
      const diag = i === j;
      const display = diag ? '—' : (r !== null ? r.toFixed(2) : '?');
      html += `<td class="corr-cell" style="background:${diag?'#f7f8fa':bg};color:${diag?'#9ca3af':textColor}" title="${rowLab} vs ${labels[j]}: r=${r}">${display}</td>`;
    });
    html += '</tr>';
  });
  html += '</tbody></table>';
  document.getElementById('corr-heatmap').innerHTML = html;

  // ── Key findings: pick top 4 non-diagonal pairs by |r| ────────────────────
  const pairs = [];
  for (let i=0; i<labels.length; i++) {
    for (let j=i+1; j<labels.length; j++) {
      const r = matrix[i][j];
      if (r !== null) pairs.push({x:labels[i], y:labels[j], r});
    }
  }
  pairs.sort((a,b) => Math.abs(b.r) - Math.abs(a.r));
  const top4 = pairs.slice(0,4);
  document.getElementById('corr-findings').innerHTML = top4.map(p => {
    const s = corrStrength(p.r);
    return `<div class="cf-card">
      <div class="cf-pair">${p.x} &nbsp;↔&nbsp; ${p.y}</div>
      <div class="cf-r" style="color:${p.r>=0?'#1a73e8':'#ea4335'}">${p.r >= 0 ? '+' : ''}${p.r.toFixed(3)}</div>
      <span class="cf-strength" style="background:${s.bg};color:${s.color}">${s.label} ${p.r>=0?'Positive':'Negative'}</span>
      <p>${corrInterpret(p.x, p.y, p.r)}</p>
    </div>`;
  }).join('');

  // ── Scatter pair tabs ──────────────────────────────────────────────────────
  const tabsEl = document.getElementById('scatter-tabs');
  tabsEl.innerHTML = C.pairs.map((p, i) =>
    `<button class="scatter-tab${i===0?' active':''}" onclick="showScatter(${i},this)">${p.x} vs ${p.y}</button>`
  ).join('');
  showScatter(0, tabsEl.querySelector('.scatter-tab'));

  // ── Free vs Paid bars ─────────────────────────────────────────────────────
  const tc = C.type_comparison;
  new Chart(document.getElementById('fp-rating-bar'), {
    type:'bar',
    data:{labels:['Free','Paid'],datasets:[{label:'Avg Rating',data:[tc['Avg Rating'].Free, tc['Avg Rating'].Paid],backgroundColor:['#1a73e8','#ea4335'],borderRadius:4,barThickness:60}]},
    options:{plugins:{legend:{display:false}},scales:{y:{beginAtZero:false,min:3.5,max:5}},maintainAspectRatio:true}
  });
  new Chart(document.getElementById('fp-multi-bar'), {
    type:'bar',
    data:{
      labels:['Avg Installs (log)','Avg Size MB'],
      datasets:[
        {label:'Free',data:[tc['Avg Installs (log)'].Free, tc['Avg Size MB'].Free],backgroundColor:'#1a73e8',borderRadius:4,barThickness:40},
        {label:'Paid',data:[tc['Avg Installs (log)'].Paid, tc['Avg Size MB'].Paid],backgroundColor:'#ea4335',borderRadius:4,barThickness:40},
      ]
    },
    options:{plugins:{legend:{position:'bottom'}},scales:{y:{beginAtZero:true}},maintainAspectRatio:true}
  });
}

function showScatter(idx, btn) {
  document.querySelectorAll('.scatter-tab').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  const p = RAW.corr.pairs[idx];
  const s = corrStrength(p.r);
  document.getElementById('scatter-title').innerHTML =
    `${p.x} &nbsp;vs&nbsp; ${p.y} &nbsp;&mdash;&nbsp; r = ${p.r >= 0 ? '+' : ''}${p.r.toFixed(3)} &nbsp;<span style="background:${s.bg};color:${s.color};padding:1px 8px;border-radius:20px;font-size:10px;font-weight:700">${s.label}</span>`;
  if (scatterChart) scatterChart.destroy();
  const color = p.r >= 0 ? '#1a73e8' : '#ea4335';
  scatterChart = new Chart(document.getElementById('scatter-active'), {
    type:'scatter',
    data:{datasets:[{label:'Apps',data:p.points,backgroundColor:color+'33',pointRadius:3,pointHoverRadius:5,borderColor:color+'88',borderWidth:1}]},
    options:{
      plugins:{legend:{display:false},tooltip:{callbacks:{label:c=>`${p.x}: ${c.parsed.x}, ${p.y}: ${c.parsed.y}`}}},
      scales:{
        x:{title:{display:true,text:p.x,font:{size:11}}},
        y:{title:{display:true,text:p.y,font:{size:11}}}
      },
      maintainAspectRatio:true
    }
  });
}

function buildCategories(){
  const P = RAW.p08;
  const ci = P.cat_installs;
  const topLabel = ci.top_label;
  const maxV = Math.max(...ci.values);

  // Finding banner
  document.getElementById('cat-finding').innerHTML =
    `&#128161; <strong>Finding:</strong> <strong>${topLabel}</strong> leads all categories with ${fmtM(ci.values[0])} total installs — ${(ci.values[0]/ci.values[1]).toFixed(1)}x more than #2 (${ci.labels[1]}).`;

  // Plotly interactive sorted bar — top bar highlighted, rest grey
  const colors = ci.labels.map(l => l===topLabel ? '#1a73e8' : '#d1d5db');
  const textColors = ci.labels.map(l => l===topLabel ? '#fff' : '#374151');
  Plotly.newPlot('plotly-cat-installs', [{
    type: 'bar',
    x: ci.values,
    y: ci.labels,
    orientation: 'h',
    marker: { color: colors },
    text: ci.values.map(v => fmtM(v)),
    textposition: 'outside',
    textfont: { size: 10 },
    hovertemplate: '<b>%{y}</b><br>Total Installs: %{x:,}<extra></extra>',
  }], {
    margin: { l: 130, r: 60, t: 10, b: 40 },
    xaxis: { title: 'Total Installs', tickformat: '~s', zeroline: true },
    yaxis: { autorange: 'reversed' },
    paper_bgcolor: 'rgba(0,0,0,0)',
    plot_bgcolor: 'rgba(0,0,0,0)',
    font: { family: '-apple-system, "Segoe UI", sans-serif', size: 11 },
  }, { responsive: true, displayModeBar: false });

  // Small multiples
  const sm = P.small_mult;
  const cats = Object.keys(sm);
  const maxInst = Math.max(...cats.map(c => Math.max(sm[c].free_installs, sm[c].paid_installs)));
  document.getElementById('small-mult-grid').innerHTML = cats.map(cat => {
    const d = sm[cat];
    const fp = Math.round(d.free_installs/maxInst*100);
    const pp = Math.round(d.paid_installs/maxInst*100);
    return `<div class="sm-card">
      <h4 title="${cat}">${cat}</h4>
      <div class="sm-bar-row">
        <span class="sm-bar-label" style="color:#1a73e8">Free</span>
        <div class="sm-bar-track"><div class="sm-bar-fill" style="width:${fp}%;background:#1a73e8"></div></div>
        <span class="sm-bar-val">${fmtM(d.free_installs)}</span>
      </div>
      <div class="sm-bar-row">
        <span class="sm-bar-label" style="color:#ea4335">Paid</span>
        <div class="sm-bar-track"><div class="sm-bar-fill" style="width:${pp}%;background:#ea4335"></div></div>
        <span class="sm-bar-val">${fmtM(d.paid_installs)}</span>
      </div>
      <div style="font-size:10px;color:#9ca3af;margin-top:4px">${d.n.toLocaleString()} apps</div>
    </div>`;
  }).join('');
}

function buildRatings(){
  const P = RAW.p08;

  // Plotly box plot: rating by content rating
  const crGroups = Object.entries(P.box_cr);
  const boxTraces = crGroups.map(([label, b]) => ({
    type: 'box',
    name: label,
    q1: [b.q1], median: [b.median], q3: [b.q3],
    lowerfence: [b.min], upperfence: [b.max], mean: [b.mean],
    boxmean: 'sd',
    marker: { color: '#1a73e8' },
    hovertemplate: `<b>${label}</b><br>Median: %{median}<br>Q1: %{q1}<br>Q3: %{q3}<br>n=${b.n.toLocaleString()}<extra></extra>`,
  }));
  Plotly.newPlot('plotly-box-cr', boxTraces, {
    margin: { l:50, r:20, t:10, b:80 },
    yaxis: { title: 'Rating', range: [3, 5.1], zeroline: false },
    xaxis: { title: 'Content Rating' },
    showlegend: false,
    paper_bgcolor: 'rgba(0,0,0,0)',
    plot_bgcolor: 'rgba(0,0,0,0)',
    font: { family: '-apple-system, "Segoe UI", sans-serif', size: 11 },
  }, { responsive: true, displayModeBar: false });

  // Scatter: log(reviews) vs log(installs), coloured by type
  const sl = P.scatter_log;
  document.getElementById('scatter-finding').innerHTML =
    `&#128161; <strong>Finding:</strong> Strong positive correlation r = <strong>${sl.r}</strong> — apps with more reviews consistently have more installs (log-log scale).`;
  const freePoints = sl.points.filter(p=>p.type==='Free');
  const paidPoints = sl.points.filter(p=>p.type==='Paid');
  new Chart(document.getElementById('ch-scatter-log'), {
    type: 'scatter',
    data: { datasets: [
      { label:'Free',data:freePoints.map(p=>({x:p.x,y:p.y})),backgroundColor:'rgba(26,115,232,0.2)',pointRadius:3,pointHoverRadius:5,borderColor:'rgba(26,115,232,0.4)',borderWidth:1 },
      { label:'Paid',data:paidPoints.map(p=>({x:p.x,y:p.y})),backgroundColor:'rgba(234,67,53,0.3)',pointRadius:3,pointHoverRadius:5,borderColor:'rgba(234,67,53,0.5)',borderWidth:1 },
    ]},
    options: {
      plugins: { legend:{position:'bottom'}, tooltip:{callbacks:{label:c=>`log(Reviews)=${c.parsed.x}, log(Installs)=${c.parsed.y}`}} },
      scales: {
        x:{ title:{display:true,text:'log₁₀(Reviews + 1)'}, beginAtZero:true },
        y:{ title:{display:true,text:'log₁₀(Installs)'}, beginAtZero:true },
      },
      maintainAspectRatio:true,
    }
  });
}

function buildInstalls(){
  const P = RAW.p08;

  // Time chart: dual axis — bar (app count) + line (avg rating)
  const T = P.time;
  new Chart(document.getElementById('ch-time'), {
    type: 'bar',
    data: {
      labels: T.years,
      datasets: [
        { type:'bar',  label:'App Count',  data:T.app_count,  backgroundColor:'#bfdbfe', yAxisID:'y1', borderRadius:3 },
        { type:'line', label:'Avg Rating', data:T.avg_rating, borderColor:'#1a73e8', backgroundColor:'transparent', yAxisID:'y2', tension:0.3, pointRadius:5, pointBackgroundColor:'#1a73e8', borderWidth:2.5 },
      ]
    },
    options: {
      plugins: { legend:{position:'bottom'}, tooltip:{mode:'index'} },
      scales: {
        y1:{ beginAtZero:true, title:{display:true,text:'App Count'}, grid:{color:'#f0f2f5'} },
        y2:{ position:'right', min:3.8, max:4.5, title:{display:true,text:'Avg Rating'}, grid:{display:false} },
      },
      maintainAspectRatio:true,
    }
  });

  // Top 10 bar — first bar highlighted blue, rest grey
  const top10 = RAW.all_rows.slice(0,10);
  const topApp = top10[0].App;
  document.getElementById('topapp-finding').innerHTML =
    `&#128161; <strong>Finding:</strong> <strong>${topApp}</strong> is the most installed app with ${fmtM(top10[0].Installs_n)} installs — ${(top10[0].Installs_n/top10[1].Installs_n).toFixed(1)}x more than #2 (${top10[1].App}).`;
  new Chart(document.getElementById('ch-topinstalls'), {
    type:'bar',
    data:{
      labels: top10.map(r=>r.App.length>22?r.App.slice(0,22)+'…':r.App),
      datasets:[{ data:top10.map(r=>r.Installs_n), backgroundColor:top10.map((_,i)=>i===0?'#1a73e8':'#d1d5db'), borderRadius:3 }],
    },
    options:{
      indexAxis:'y',
      plugins:{ legend:{display:false}, tooltip:{callbacks:{label:c=>fmtM(c.raw)+' installs'}} },
      scales:{ x:{ beginAtZero:true, title:{display:true,text:'Total Installs'}, ticks:{callback:v=>fmtM(v)} } },
      maintainAspectRatio:true,
    }
  });
}

function buildMonetization(){
  const P = RAW.p08;
  const D = P.donut;
  const ratio = Math.round(D.avg_installs[0]/D.avg_installs[1]);

  // Update heading with real ratio
  document.querySelector('#s-monetization .chart-box h3:last-of-type')
  // donut: exactly 2 slices
  new Chart(document.getElementById('ch-fp2'), {
    type:'doughnut',
    data:{ labels:D.labels, datasets:[{ data:D.values, backgroundColor:['#1a73e8','#ea4335'], borderWidth:3, borderColor:'#fff', hoverOffset:6 }] },
    options:{ plugins:{ legend:{position:'bottom'}, tooltip:{callbacks:{
      label: c=>`${c.label}: ${c.raw.toLocaleString()} (${(c.raw/(D.values[0]+D.values[1])*100).toFixed(1)}%)`
    }}}, maintainAspectRatio:true }
  });

  // Bar: avg installs comparison — free highlighted
  new Chart(document.getElementById('ch-fpinstalls2'), {
    type:'bar',
    data:{ labels:['Free','Paid'], datasets:[{
      data: D.avg_installs,
      backgroundColor:['#1a73e8','#d1d5db'],
      borderRadius:4, barThickness:60,
    }]},
    options:{
      plugins:{ legend:{display:false}, tooltip:{callbacks:{label:c=>fmtM(c.raw)+' avg installs'}} },
      scales:{ y:{ beginAtZero:true, title:{display:true,text:'Avg Installs'}, ticks:{callback:v=>fmtM(v)} } },
      maintainAspectRatio:true,
    }
  });

  document.getElementById('m-free-n').textContent    = S.free_n.toLocaleString();
  document.getElementById('m-free-pct').textContent  = (S.free_n/S.clean_count*100).toFixed(1)+'%';
  document.getElementById('m-free-inst').textContent = fmtM(D.avg_installs[0]);
  document.getElementById('m-free-rat').textContent  = D.avg_rating[0];
  document.getElementById('m-paid-n').textContent    = S.paid_n.toLocaleString();
  document.getElementById('m-paid-pct').textContent  = (S.paid_n/S.clean_count*100).toFixed(1)+'%';
  document.getElementById('m-paid-inst').textContent = fmtM(D.avg_installs[1]);
  document.getElementById('m-paid-rat').textContent  = D.avg_rating[1];
  document.getElementById('m-paid-price').textContent= '$'+fmt(S.price_mean,2);
  document.getElementById('m-paid-med').textContent  = '$'+fmt(S.price_median,2);
}

function buildInsights(){
  document.getElementById('insights-grid').innerHTML = `
    <div class="insight-card"><div class="i-icon">&#127942;</div><h4>Family Category Dominates</h4><div class="i-val">1,832 apps</div><p>FAMILY is the largest category with 1,832 apps — nearly 2x more than GAME (959). Content for children and families drives app volume on the Play Store.</p></div>
    <div class="insight-card"><div class="i-icon">&#128200;</div><h4>High Average Rating</h4><div class="i-val">${fmt(S.rating_mean,2)} / 5</div><p>The average app rating is ${fmt(S.rating_mean,2)} with a median of ${fmt(S.rating_median,2)}. Most apps cluster between 4.0-4.5, suggesting either quality filtering or rating inflation.</p></div>
    <div class="insight-card"><div class="i-icon">&#128176;</div><h4>Free Apps Massively Outperform</h4><div class="i-val">${fmtM(RAW.free_paid_installs.values[0])} avg installs</div><p>Free apps average ${fmtM(RAW.free_paid_installs.values[0])} installs vs ${fmtM(RAW.free_paid_installs.values[1])} for paid apps — a ${Math.round(RAW.free_paid_installs.values[0]/RAW.free_paid_installs.values[1])}x difference. Freemium clearly wins on the Play Store.</p></div>
    <div class="insight-card"><div class="i-icon">&#11088;</div><h4>92% of Apps Are Free</h4><div class="i-val">${(S.free_n/S.clean_count*100).toFixed(1)}%</div><p>Only ${S.paid_n.toLocaleString()} of ${S.clean_count.toLocaleString()} apps (${(S.paid_n/S.clean_count*100).toFixed(1)}%) are paid, with a median price of $${fmt(S.price_median,2)}. The ecosystem is overwhelmingly free-to-use.</p></div>
    <div class="insight-card"><div class="i-icon">&#128241;</div><h4>Median App Has 100K Installs</h4><div class="i-val">${fmtM(S.install_median)}</div><p>While the average is ${fmtM(S.install_mean)} (skewed by mega-apps), the median is ${fmtM(S.install_median)}. The install distribution is extremely right-skewed — a few apps capture most downloads.</p></div>
    <div class="insight-card"><div class="i-icon">&#128190;</div><h4>Average App is 20 MB</h4><div class="i-val">${fmt(S.size_mean,1)} MB</div><p>App sizes range from ${fmt(S.size_min,2)} MB to ${fmt(S.size_max,0)} MB with a median of ${fmt(S.size_median,1)} MB. Most apps are lightweight, keeping install friction low.</p></div>
    <div class="insight-card"><div class="i-icon">&#128106;</div><h4>Everyone-Rated Apps Dominate</h4><div class="i-val">${RAW.content_rating.values[0].toLocaleString()} apps</div><p>"Everyone" is the content rating for ${((RAW.content_rating.values[0]/S.clean_count)*100).toFixed(1)}% of apps. The Play Store is designed for broad, family-safe content.</p></div>
    <div class="insight-card"><div class="i-icon">&#128296;</div><h4>Large Quality Gap Was Cleaned</h4><div class="i-val">${S.removed_dup.toLocaleString()} dupes removed</div><p>${S.removed_dup.toLocaleString()} duplicate entries were removed from ${S.raw_count.toLocaleString()} raw records — a ${(S.removed_dup/S.raw_count*100).toFixed(1)}% duplication rate. Always clean before you analyse.</p></div>
  `;
}

// ── Init ──────────────────────────────────────────────────────────────────────
// Populate category filter
RAW.cat_list.forEach(c=>{
  const o = document.createElement('option');
  o.value=c; o.textContent=c.replace(/_/g,' ');
  document.getElementById('rp-cat').appendChild(o);
});

buildOverview();
buildCleaning();
buildDist();
buildCorr();
buildCategories();
buildRatings();
buildInstalls();
buildMonetization();
buildInsights();
renderTable();
updateLiveStats();
</script>
<footer style="display:none">Made with IBM Bob</footer>

<script>
// ── AI ASSISTANT ──────────────────────────────────────────────────────────────
(function(){
  const S2 = RAW.stats;

  // Build a compact dataset summary to pass as system context
  const SYSTEM_CONTEXT = `You are an AI data analyst assistant for a Google Play Store analysis project.
Here is a summary of the dataset and key findings the student has discovered:

DATASET:
- Source: Kaggle (Google Play Store apps, 2018 scrape)
- Raw records: ${S2.raw_count.toLocaleString()}, after cleaning: ${S2.clean_count.toLocaleString()} apps
- Columns: App, Category, Rating, Reviews, Size, Installs, Type, Price, Content Rating, Genres, Last Updated, Current Ver, Android Ver

KEY STATISTICS:
- Free apps: ${S2.free_n.toLocaleString()} (${(S2.free_n/S2.clean_count*100).toFixed(1)}%), Paid: ${S2.paid_n.toLocaleString()}
- Avg rating: ${S2.rating_mean} / 5, Median: ${S2.rating_median}
- Avg installs per app: ${S2.install_mean.toLocaleString()}, Total installs: ${S2.install_total.toLocaleString()}
- Avg app size: ${S2.size_mean} MB
- Avg paid price: $${S2.price_mean}
- Most popular category by count: ${RAW.chart_cats.labels[0]}
- Top category by installs: ${RAW.p08.cat_installs.labels[0]} (${RAW.p08.cat_installs.values[0].toLocaleString()} installs)
- Correlation: Reviews vs Installs r=${RAW.p08.scatter_log.r} (strong positive)
- Cleaning: removed ${S2.removed_dup} duplicates, fixed ${S2.bad_ratings} invalid ratings

ANALYSIS SECTIONS DONE: About Data, Data Cleaning, Full Dataset Explorer, Distribution (histograms + box plots), Correlation matrix, Category Analysis, Ratings & Reviews, Install Patterns & Trends, Monetization, Key Insights.

PROJECT TITLE: "Play Store Apps: What Makes an App Highly Rated?"
STUDENT: Deepthi D Suvarna, MCA 1st Year, St. Aloysius College, Roll No. 26250130

Answer questions concisely and accurately based on this data. Format numbers clearly. If asked something not covered by the data, say so honestly.`;

  let chatHistory = [];
  let groqKey = localStorage.getItem('groq_api_key') || '';

  // Load saved key on startup
  if(groqKey){
    document.getElementById('ai-key-input').value = groqKey;
    document.getElementById('ai-key-status').innerHTML = '<span style="color:#16a34a">&#10003; API key saved</span>';
    document.getElementById('ai-key-section').classList.add('hidden');
    addBotMsg("Hello! I'm your AI data assistant. I know everything about this Google Play Store analysis. What would you like to know?");
  } else {
    addBotMsg("Hi! To get started, please enter your Groq API key above. It's free at console.groq.com");
    document.getElementById('ai-badge').style.display = 'block';
  }

  window.toggleChat = function(){
    const p = document.getElementById('ai-panel');
    p.classList.toggle('open');
    document.getElementById('ai-badge').style.display = 'none';
    if(p.classList.contains('open')) document.getElementById('ai-input').focus();
  };

  window.toggleKeyInput = function(){
    const ks = document.getElementById('ai-key-section');
    ks.classList.toggle('hidden');
  };

  window.saveKey = function(){
    const val = document.getElementById('ai-key-input').value.trim();
    if(!val.startsWith('gsk_')){
      document.getElementById('ai-key-status').innerHTML = '<span style="color:#c0392b">&#10007; Key must start with gsk_</span>';
      return;
    }
    groqKey = val;
    localStorage.setItem('groq_api_key', val);
    document.getElementById('ai-key-status').innerHTML = '<span style="color:#16a34a">&#10003; Saved! You can now ask questions.</span>';
    document.getElementById('ai-key-section').classList.add('hidden');
    if(chatHistory.length === 0){
      addBotMsg("API key saved! I'm your AI data analyst. Ask me anything about this Google Play Store dataset.");
    }
  };

  window.askSuggestion = function(el){
    document.getElementById('ai-input').value = el.textContent;
    sendMsg();
  };

  window.sendMsg = async function(){
    const input = document.getElementById('ai-input');
    const text  = input.value.trim();
    if(!text) return;
    if(!groqKey){
      document.getElementById('ai-key-section').classList.remove('hidden');
      document.getElementById('ai-key-input').focus();
      addBotMsg('Please save your Groq API key first ↑', 'error');
      return;
    }
    input.value = '';
    document.getElementById('ai-suggestions').style.display = 'none';

    // Show user message
    addUserMsg(text);
    chatHistory.push({ role: 'user', content: text });

    // Thinking indicator
    const thinkEl = addBotMsg('Thinking…', 'thinking');
    document.getElementById('ai-send').disabled = true;

    try {
      const res = await fetch('https://api.groq.com/openai/v1/chat/completions', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer ' + groqKey,
        },
        body: JSON.stringify({
          model: 'llama3-8b-8192',
          messages: [
            { role: 'system', content: SYSTEM_CONTEXT },
            ...chatHistory.slice(-10),  // keep last 10 turns for context
          ],
          max_tokens: 512,
          temperature: 0.4,
        }),
      });

      if(!res.ok){
        const err = await res.json().catch(()=>({error:{message:res.statusText}}));
        const msg = err?.error?.message || res.statusText;
        thinkEl.className = 'ai-msg error';
        thinkEl.textContent = 'Error: ' + msg;
        chatHistory.pop(); // remove failed user message
        return;
      }

      const data  = await res.json();
      const reply = data.choices?.[0]?.message?.content || 'No response received.';
      thinkEl.className = 'ai-msg bot';
      thinkEl.innerHTML = formatBotText(reply);
      chatHistory.push({ role: 'assistant', content: reply });

    } catch(e) {
      thinkEl.className = 'ai-msg error';
      thinkEl.textContent = 'Network error: ' + e.message + '. Check your internet connection.';
      chatHistory.pop();
    } finally {
      document.getElementById('ai-send').disabled = false;
      scrollMessages();
    }
  };

  function addUserMsg(text){
    const el = document.createElement('div');
    el.className = 'ai-msg user';
    el.textContent = text;
    document.getElementById('ai-messages').appendChild(el);
    scrollMessages();
    return el;
  }

  function addBotMsg(text, cls='bot'){
    const el = document.createElement('div');
    el.className = 'ai-msg ' + cls;
    el.innerHTML = formatBotText(text);
    document.getElementById('ai-messages').appendChild(el);
    scrollMessages();
    return el;
  }

  function formatBotText(text){
    // Bold **text**, convert newlines, highlight numbers
    return text
      .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
      .replace(/\*\*(.*?)\*\*/g,'<strong>$1</strong>')
      .replace(/\*(.*?)\*/g,'<em>$1</em>')
      .replace(/\n\n/g,'<br><br>')
      .replace(/\n/g,'<br>');
  }

  function scrollMessages(){
    const m = document.getElementById('ai-messages');
    m.scrollTop = m.scrollHeight;
  }

})();
</script>

<footer style="display:none">Made with IBM Bob</footer>
</body>
</html>'''

with open(HTML_OUT, 'w', encoding='utf-8') as f:
    f.write(html)

print(f"  Done! Open: analysis.html")
print("=" * 60)
