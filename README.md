# 📱 Play Store Apps: What Makes an App Highly Rated?

> An end-to-end data analysis project on the Google Play Store dataset, built with Python and HTML/JavaScript.

---

## 👩‍🎓 Student Details

| Field | Details |
|---|---|
| **Name** | Deepthi D Suvarna |
| **Roll Number** | 26250130 |
| **Branch** | MCA |
| **Year** | 1st Year |
| **College** | St. Aloysius College |
| **Date** | 19/12/2026 |

---

## 📌 Project Overview

This project performs a complete data analysis on the **Google Play Store Apps dataset** sourced from Kaggle. The goal is to understand what factors influence an app's user rating — exploring category, install count, pricing strategy, app size, content rating, and review volume.

The final output is a **fully self-contained interactive HTML dashboard** (`analysis.html`) that can be opened in any browser without a server.

---

## 📂 Project Structure

```
myfinalproject/
│
├── googleplaystore.csv      # Raw dataset (from Kaggle)
├── build_dashboard.py       # Main script: reads, cleans, analyses, builds HTML
├── analysis.html            # Final interactive dashboard (generated output)
├── analysis.py              # Standalone Python analysis script (charts as PNGs)
├── check_data.py            # Data quality audit script
├── charts/                  # PNG chart outputs from analysis.py
└── README.md                # This file
```

---

## 🗃️ Dataset

| Property | Details |
|---|---|
| **Source** | Kaggle — Google Play Store Apps |
| **URL** | https://www.kaggle.com/datasets/lava18/google-play-store-apps |
| **Raw Records** | 10,841 apps |
| **Columns** | 13 (App, Category, Rating, Reviews, Size, Installs, Type, Price, Content Rating, Genres, Last Updated, Current Ver, Android Ver) |
| **Year** | 2018 (scrape date) |

---

## 🛠️ Tools & Technologies

| Tool | Purpose |
|---|---|
| **Python 3** | Data reading, cleaning, statistical computation |
| **pandas** | DataFrame operations, groupby, correlations |
| **numpy** | Numerical calculations, percentiles, log transforms |
| **HTML5 + CSS3** | Dashboard layout (3-panel: Nav / Content / Controls) |
| **Chart.js 4** | Interactive bar, scatter, doughnut, line charts |
| **Plotly.js 2** | Interactive box plots and sorted bar charts |
| **Groq API (llama3-8b)** | AI Assistant for data Q&A |

---

## 🚀 How to Run

### Step 1 — Install Python dependencies

```bash
pip install pandas numpy matplotlib seaborn
```

### Step 2 — Place the dataset

Download `googleplaystore.csv` from [Kaggle](https://www.kaggle.com/datasets/lava18/google-play-store-apps) and place it in the project folder.

### Step 3 — Build the dashboard

```bash
python build_dashboard.py
```

This will:
1. Read and clean the CSV
2. Compute all statistics and chart data
3. Generate `analysis.html` with all data embedded

### Step 4 — Open the dashboard

Simply double-click `analysis.html` or open it in any browser. No server required.

---

## 📊 Dashboard Sections

The dashboard is organised as a **10-chapter story**:

| # | Section | Description |
|---|---|---|
| 1 | **About Data** | Dataset overview, colour-coded column dictionary, 7-row preview table |
| 2 | **Data Cleaning** | 12 real issues found and fixed — full before/after log table |
| 3 | **Full Dataset** | Sortable, searchable table of all 9,659 apps with live filters |
| 4 | **Distribution** | Histogram + box plot for Rating, Reviews, Installs, Size, Price |
| 5 | **Correlation** | Pearson heatmap, 6 scatter plots, top-4 finding cards |
| 6 | **Categories** | Plotly sorted bar + small multiples (Free vs Paid, top 8 categories) |
| 7 | **Ratings & Reviews** | Plotly box by content rating + scatter log(Reviews) vs log(Installs) |
| 8 | **Installs & Trends** | Dual-axis time chart + top-10 apps bar (highlighted #1) |
| 9 | **Monetization** | 2-slice donut + avg installs comparison + stat tables |
| 10 | **Key Insights** | 8 insight cards summarising the most important findings |

---

## 🤖 AI Assistant

The dashboard includes a built-in **AI chat assistant** (bottom-right robot button 🤖) powered by the **Groq API**.

**To use it:**
1. Get a free API key at [console.groq.com](https://console.groq.com)
2. Click the 🤖 button → enter your key → start asking questions

The AI is pre-loaded with all dataset statistics, cleaning results, correlation values, and project context. It can answer questions like:
- *"Which category has the most installs?"*
- *"What factors make an app highly rated?"*
- *"How do free and paid apps compare?"*

> **Privacy:** Your API key is stored only in your browser's localStorage. It is never sent anywhere except directly to Groq's API.

---

## 📋 Data Cleaning Summary

| Issue | Action | Count |
|---|---|---|
| Exact duplicate rows | Removed | ~483 |
| Duplicate app names | Removed (kept first) | ~698 |
| Rating > 5 (impossible) | Set to NaN | 1 |
| Installs as string (`"1,000+"`) | Stripped `+` and `,`, cast to int | All |
| Size as mixed MB/kB strings | Converted to float MB | All |
| Price with `$` symbol | Stripped `$`, cast to float | ~800 |
| Category containing `'1.9'` (junk row) | Removed | 1 |
| Leading whitespace in App name | Stripped | 1 |

**Result:** 10,841 raw → **9,659 clean** (89.1% retention)

---

## 📈 Key Findings

- **GAME** category has the highest total installs on the Play Store
- **92.2%** of apps are free; paid apps average only a fraction of free app installs
- Strong positive correlation between reviews and installs (**r ≈ 0.64**)
- Average app rating is **4.17 / 5** — most apps cluster between 4.0–4.5
- Apps updated more recently tend to have **higher average ratings**
- **"Everyone"-rated** apps dominate content, covering ~82% of the store
- Median app has **100,000 installs**; a few mega-apps skew the mean heavily

---

## 📄 License

This project is submitted as an academic assignment. The dataset is publicly available on [Kaggle](https://www.kaggle.com/datasets/lava18/google-play-store-apps) under its original license.

---

*Made with Python + Chart.js + Plotly.js + Groq AI*
