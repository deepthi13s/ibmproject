# -*- coding: utf-8 -*-
import pandas as pd, numpy as np, sys
sys.stdout.reconfigure(encoding='utf-8')

df = pd.read_csv(r'c:\Users\dell\OneDrive\Desktop\myfinalproject\googleplaystore.csv',
                 encoding='utf-8', on_bad_lines='skip')

print("=== SHAPE ===")
print(f"Rows: {len(df)}, Cols: {len(df.columns)}")
print(f"Columns: {list(df.columns)}")

print("\n=== MISSING VALUES ===")
print(df.isnull().sum().to_string())

print("\n=== DUPLICATES ===")
print(f"Duplicate rows (all cols): {df.duplicated().sum()}")
print(f"Duplicate App names      : {df.duplicated(subset=['App']).sum()}")

print("\n=== RATING ===")
r = pd.to_numeric(df['Rating'], errors='coerce')
print(f"Original NaN             : {df['Rating'].isna().sum()}")
print(f"Non-numeric (coerced NaN): {r.isna().sum() - df['Rating'].isna().sum()}")
print(f"Rating > 5               : {(r > 5).sum()}")
print(f"Rating < 1               : {(r < 1).sum()}")
print(f"Valid ratings            : {r.between(1,5,inclusive='both').sum()}")
print("Sample bad ratings:")
print(df[r.isna() | (r > 5) | (r < 1)][['App','Rating']].head(6).to_string())

print("\n=== REVIEWS ===")
rev = pd.to_numeric(df['Reviews'], errors='coerce')
print(f"Non-numeric reviews: {rev.isna().sum()}")
print(f"Negative reviews   : {(rev < 0).sum()}")

print("\n=== INSTALLS ===")
inst = df['Installs'].astype(str).str.replace(r'[+,]','',regex=True).pipe(pd.to_numeric, errors='coerce')
print(f"Unparseable installs: {inst.isna().sum()}")
print("Top 10 raw values:")
print(df['Installs'].value_counts().head(10).to_string())

print("\n=== SIZE ===")
print(f"'Varies with device': {(df['Size']=='Varies with device').sum()}")
print(f"NaN size            : {df['Size'].isna().sum()}")
print("Top 5 size patterns:")
print(df['Size'].value_counts().head(5).to_string())

print("\n=== TYPE ===")
print(df['Type'].value_counts(dropna=False).to_string())

print("\n=== PRICE ===")
price = df['Price'].astype(str).str.replace('$','',regex=False).pipe(pd.to_numeric, errors='coerce')
print(f"Unparseable price: {price.isna().sum()}")
print("Top 10 price values:")
print(df['Price'].value_counts().head(10).to_string())

print("\n=== CONTENT RATING ===")
print(df['Content Rating'].value_counts(dropna=False).to_string())

print("\n=== CATEGORY ===")
print(f"NaN       : {df['Category'].isna().sum()}")
print(f"Unique    : {df['Category'].nunique()}")
bad_cat = df[~df['Category'].str.match(r'^[A-Z_&]+$', na=False)]
if len(bad_cat):
    print("Suspicious categories:")
    print(bad_cat['Category'].value_counts().head(5).to_string())

print("\n=== WHITESPACE / LEADING-TRAILING SPACES ===")
for col in df.select_dtypes('object').columns:
    n = (df[col].astype(str).str.strip() != df[col].astype(str)).sum()
    if n > 0:
        print(f"  {col}: {n} cells with leading/trailing whitespace")

print("\n=== DONE ===")
