# -*- coding: utf-8 -*-
"""
Google Play Store - Full Data Analysis
========================================
Steps: 1) Read  2) Clean  3) Statistics  4) Charts
Output: charts/ folder with PNG images + printed stats summary
"""

import os
import sys
import warnings
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')          # non-interactive backend (no GUI needed)
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns

warnings.filterwarnings('ignore')

# ── Paths ──────────────────────────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
CSV_PATH   = os.path.join(BASE_DIR, 'googleplaystore.csv')
CHART_DIR  = os.path.join(BASE_DIR, 'charts')
os.makedirs(CHART_DIR, exist_ok=True)

# ── Style ──────────────────────────────────────────────────────────────────────
sns.set_theme(style='whitegrid', palette='Blues_d')
PALETTE = sns.color_palette('tab10', 15)

def save(fig, name):
    path = os.path.join(CHART_DIR, name)
    fig.savefig(path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f'  [OK] Saved: charts/{name}')

# ══════════════════════════════════════════════════════════════════════════════
# STEP 1 — READ
# ══════════════════════════════════════════════════════════════════════════════
print('\n' + '='*60)
print('STEP 1 — READING DATA')
print('='*60)

df = pd.read_csv(CSV_PATH, encoding='utf-8', on_bad_lines='skip')
print(f'  Rows loaded   : {len(df):,}')
print(f'  Columns       : {list(df.columns)}')

# ══════════════════════════════════════════════════════════════════════════════
# STEP 2 — CLEAN
# ══════════════════════════════════════════════════════════════════════════════
print('\n' + '='*60)
print('STEP 2 — CLEANING DATA')
print('='*60)

raw_count = len(df)

# 2a. Remove duplicate apps (keep first occurrence)
df.drop_duplicates(subset='App', keep='first', inplace=True)
print(f'  Duplicates removed     : {raw_count - len(df):,}')

# 2b. Drop rows missing App or Category
df.dropna(subset=['App', 'Category'], inplace=True)
print(f'  Rows after null drop   : {len(df):,}')

# 2c. Rating — numeric, clamp to 1–5
df['Rating'] = pd.to_numeric(df['Rating'], errors='coerce')
bad_ratings = df[(df['Rating'] > 5) | (df['Rating'] < 1)].shape[0]
df.loc[(df['Rating'] > 5) | (df['Rating'] < 1), 'Rating'] = np.nan
print(f'  Invalid ratings fixed  : {bad_ratings}')

# 2d. Reviews — numeric
df['Reviews'] = pd.to_numeric(df['Reviews'], errors='coerce')

# 2e. Installs — strip "+", "," and cast
df['Installs_clean'] = (
    df['Installs']
    .astype(str)
    .str.replace(r'[+,]', '', regex=True)
    .str.strip()
    .pipe(pd.to_numeric, errors='coerce')
)
print(f'  Installs parsed        : {df["Installs_clean"].notna().sum():,} valid')

# 2f. Size — convert to MB
def parse_size(val):
    val = str(val).strip()
    if val.endswith('M'):
        try: return float(val[:-1])
        except: return np.nan
    if val.endswith('k') or val.endswith('K'):
        try: return float(val[:-1]) / 1024
        except: return np.nan
    return np.nan

df['Size_MB'] = df['Size'].apply(parse_size)
print(f'  Size parsed (MB)       : {df["Size_MB"].notna().sum():,} valid')

# 2g. Price — strip "$"
df['Price_clean'] = (
    df['Price']
    .astype(str)
    .str.replace('$', '', regex=False)
    .pipe(pd.to_numeric, errors='coerce')
    .fillna(0)
)

print(f'  Clean dataset size     : {len(df):,} rows')

# ══════════════════════════════════════════════════════════════════════════════
# STEP 3 — STATISTICS
# ══════════════════════════════════════════════════════════════════════════════
print('\n' + '='*60)
print('STEP 3 — DESCRIPTIVE STATISTICS')
print('='*60)

free_apps = (df['Type'] == 'Free').sum()
paid_apps = (df['Type'] == 'Paid').sum()

print(f'\n  Total Apps     : {len(df):,}')
print(f'  Free Apps      : {free_apps:,}  ({free_apps/len(df)*100:.1f}%)')
print(f'  Paid Apps      : {paid_apps:,}  ({paid_apps/len(df)*100:.1f}%)')

print('\n  — Rating —')
print(df['Rating'].describe().to_string())

print('\n  — Installs —')
print(df['Installs_clean'].describe().apply(lambda x: f'{x:,.0f}').to_string())

print('\n  — App Size (MB) —')
print(df['Size_MB'].describe().to_string())

print('\n  — Price (Paid apps only) —')
paid_df = df[df['Type'] == 'Paid']
print(paid_df['Price_clean'].describe().to_string())

print('\n  — Top 10 Categories —')
print(df['Category'].value_counts().head(10).to_string())

print('\n  — Content Rating breakdown —')
print(df['Content Rating'].value_counts().to_string())

# ══════════════════════════════════════════════════════════════════════════════
# STEP 4 — CHARTS
# ══════════════════════════════════════════════════════════════════════════════
print('\n' + '='*60)
print('STEP 4 — GENERATING CHARTS  ->  charts/')
print('='*60)

# ── Chart 1: Top 15 Categories by App Count ───────────────────────────────────
top_cats = df['Category'].value_counts().head(15)
fig, ax = plt.subplots(figsize=(10, 6))
bars = ax.barh(top_cats.index[::-1], top_cats.values[::-1], color=PALETTE)
ax.set_xlabel('Number of Apps')
ax.set_title('Top 15 Categories by Number of Apps', fontsize=14, fontweight='bold')
for bar, val in zip(bars, top_cats.values[::-1]):
    ax.text(bar.get_width() + 10, bar.get_y() + bar.get_height()/2,
            str(val), va='center', fontsize=9)
ax.set_xlim(0, top_cats.values.max() * 1.12)
plt.tight_layout()
save(fig, '01_top_categories.png')

# ── Chart 2: Rating Distribution ─────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(9, 5))
df['Rating'].dropna().hist(bins=30, color='steelblue', edgecolor='white', ax=ax)
ax.axvline(df['Rating'].mean(), color='red', linestyle='--', linewidth=1.5, label=f'Mean = {df["Rating"].mean():.2f}')
ax.axvline(df['Rating'].median(), color='orange', linestyle='--', linewidth=1.5, label=f'Median = {df["Rating"].median():.2f}')
ax.set_xlabel('Rating')
ax.set_ylabel('Number of Apps')
ax.set_title('Distribution of App Ratings', fontsize=14, fontweight='bold')
ax.legend()
plt.tight_layout()
save(fig, '02_rating_distribution.png')

# ── Chart 3: Free vs Paid Pie ─────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(6, 6))
counts = df['Type'].value_counts()
ax.pie(counts, labels=counts.index, autopct='%1.1f%%',
       colors=['#1a73e8', '#ea4335'], startangle=90,
       wedgeprops={'edgecolor': 'white', 'linewidth': 2})
ax.set_title('Free vs Paid Apps', fontsize=14, fontweight='bold')
plt.tight_layout()
save(fig, '03_free_vs_paid.png')

# ── Chart 4: Content Rating Breakdown ────────────────────────────────────────
fig, ax = plt.subplots(figsize=(8, 5))
content = df['Content Rating'].value_counts()
bars = ax.bar(content.index, content.values, color=PALETTE[:len(content)])
ax.set_xlabel('Content Rating')
ax.set_ylabel('Number of Apps')
ax.set_title('Apps by Content Rating', fontsize=14, fontweight='bold')
ax.tick_params(axis='x', rotation=15)
for bar in bars:
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 30,
            str(bar.get_height()), ha='center', fontsize=9)
plt.tight_layout()
save(fig, '04_content_rating.png')

# ── Chart 5: Top 10 Categories by Total Installs ─────────────────────────────
cat_installs = df.groupby('Category')['Installs_clean'].sum().nlargest(10)
fig, ax = plt.subplots(figsize=(10, 6))
bars = ax.barh(cat_installs.index[::-1], cat_installs.values[::-1], color=PALETTE)
ax.set_xlabel('Total Installs')
ax.set_title('Top 10 Categories by Total Installs', fontsize=14, fontweight='bold')
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'{x/1e9:.1f}B' if x >= 1e9 else f'{x/1e6:.0f}M'))
plt.tight_layout()
save(fig, '05_installs_by_category.png')

# ── Chart 6: Top 10 Categories by Average Rating ─────────────────────────────
cat_rating = df.groupby('Category')['Rating'].mean().nlargest(10)
fig, ax = plt.subplots(figsize=(10, 6))
bars = ax.barh(cat_rating.index[::-1], cat_rating.values[::-1], color=PALETTE)
ax.set_xlabel('Average Rating')
ax.set_xlim(3.5, 5.0)
ax.set_title('Top 10 Categories by Average Rating', fontsize=14, fontweight='bold')
for bar, val in zip(bars, cat_rating.values[::-1]):
    ax.text(bar.get_width() + 0.01, bar.get_y() + bar.get_height()/2,
            f'{val:.2f}', va='center', fontsize=9)
plt.tight_layout()
save(fig, '06_avg_rating_by_category.png')

# ── Chart 7: Avg Installs — Free vs Paid ─────────────────────────────────────
avg_installs = df.groupby('Type')['Installs_clean'].mean().reindex(['Free', 'Paid'])
fig, ax = plt.subplots(figsize=(6, 5))
bars = ax.bar(avg_installs.index, avg_installs.values, color=['#1a73e8', '#ea4335'],
              width=0.4, edgecolor='white')
ax.set_ylabel('Average Installs')
ax.set_title('Average Installs: Free vs Paid Apps', fontsize=14, fontweight='bold')
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'{x/1e6:.1f}M' if x >= 1e6 else f'{x/1e3:.0f}K'))
for bar in bars:
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() * 1.01,
            f'{bar.get_height()/1e6:.1f}M', ha='center', fontsize=11, fontweight='bold')
plt.tight_layout()
save(fig, '07_avg_installs_free_vs_paid.png')

# ── Chart 8: Top 10 Apps by Installs ─────────────────────────────────────────
top_apps = df.nlargest(10, 'Installs_clean')[['App', 'Installs_clean', 'Category']]
fig, ax = plt.subplots(figsize=(11, 6))
bars = ax.barh(top_apps['App'][::-1], top_apps['Installs_clean'][::-1], color=PALETTE)
ax.set_xlabel('Installs')
ax.set_title('Top 10 Apps by Number of Installs', fontsize=14, fontweight='bold')
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'{x/1e9:.1f}B' if x >= 1e9 else f'{x/1e6:.0f}M'))
plt.tight_layout()
save(fig, '08_top_apps_by_installs.png')

# ── Chart 9: Rating vs Reviews (scatter) ─────────────────────────────────────
scatter_df = df[df['Reviews'] <= 5_000_000].dropna(subset=['Rating', 'Reviews'])
fig, ax = plt.subplots(figsize=(9, 5))
ax.scatter(scatter_df['Reviews'], scatter_df['Rating'],
           alpha=0.15, s=8, color='steelblue')
ax.set_xlabel('Number of Reviews')
ax.set_ylabel('Rating')
ax.set_title('Rating vs Number of Reviews', fontsize=14, fontweight='bold')
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'{int(x/1e3)}K' if x >= 1000 else str(int(x))))
plt.tight_layout()
save(fig, '09_rating_vs_reviews.png')

# ── Chart 10: App Size Distribution ──────────────────────────────────────────
fig, ax = plt.subplots(figsize=(9, 5))
df['Size_MB'].dropna().clip(upper=100).hist(bins=40, color='mediumseagreen', edgecolor='white', ax=ax)
ax.set_xlabel('App Size (MB)')
ax.set_ylabel('Number of Apps')
ax.set_title('Distribution of App Sizes (capped at 100 MB)', fontsize=14, fontweight='bold')
plt.tight_layout()
save(fig, '10_app_size_distribution.png')

# ══════════════════════════════════════════════════════════════════════════════
print('\n' + '='*60)
print('ANALYSIS COMPLETE')
print(f'  10 charts saved in: {CHART_DIR}')
print('='*60 + '\n')
