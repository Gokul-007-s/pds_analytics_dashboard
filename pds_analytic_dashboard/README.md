# 🌾 PDS Analysis Dashboard

A **production-ready Django web application** for analyzing India's Public Distribution System (PDS) data — identifying inefficiencies, regional disparities, and trends using EDA, correlation analysis, and Matplotlib visualizations.

---

## 📋 Table of Contents

- [Project Overview](#-project-overview)
- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Prerequisites](#-prerequisites)
- [MongoDB Setup Guide](#-mongodb-setup-guide)
- [Installation & Setup](#-installation--setup)
- [Running the Project](#-running-the-project)
- [Using the Dashboard](#-using-the-dashboard)
- [Dataset Format](#-dataset-format)

---

## 🎯 Project Overview

The **PDS Analysis Dashboard** monitors India's food grain distribution network by ingesting CSV data from three sources:

| Dataset | Description |
|---------|-------------|
| `pds_data.csv` | State/district-level allocation and distribution figures |
| `fci_data.csv` | FCI procurement and supply data |
| `census_data.csv` | Population, poverty rate, and literacy indicators |

The system merges these datasets, engineers key features (distribution efficiency, per capita distribution, coverage ratio), classifies regions, and renders an interactive web dashboard with charts and insights.

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| **Data Ingestion** | Load CSV datasets → store in MongoDB |
| **Preprocessing** | Clean, normalize, merge, and engineer features |
| **EDA** | State/district summaries, time-series trends, outlier detection |
| **Correlation Analysis** | Pearson matrix heatmap + scatter plots |
| **Inefficiency Detection** | Rule-based classification (Efficient / Underperforming / Critical) |
| **Dashboard** | Bar charts, line charts, heatmaps, pie charts — all Matplotlib |
| **Filters** | Filter by State, District, Year |
| **Insights Panel** | Best/worst states, inequality flags, trend direction |
| **Report** | Full text report with recommendations, downloadable as `.txt` |

---

## 🛠 Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Django 4.2 |
| Database | MongoDB (via pymongo) |
| Data Processing | Pandas, NumPy |
| Visualization | Matplotlib (Agg backend) |
| Frontend | Plain HTML + Vanilla CSS + minimal JavaScript |

**No Bootstrap. No Tailwind. No Plotly. No ML models.**

---

## 📁 Project Structure

```
pds_analytic_dashboard/
│
├── manage.py
├── requirements.txt
├── README.md
│
├── pds_project/                # Django project config
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── dashboard/                  # Main dashboard app
│   ├── __init__.py
│   ├── urls.py
│   ├── views.py
│   ├── charts.py              # Matplotlib chart generation
│   └── reports.py             # Text report generation
│
├── data_processing/            # Data pipeline app
│   ├── __init__.py
│   ├── urls.py
│   ├── views.py
│   ├── mongo_client.py        # MongoDB connection manager
│   ├── ingestion.py           # CSV → MongoDB
│   ├── preprocessing.py       # Cleaning, merging, feature engineering
│   ├── eda.py                 # EDA functions
│   ├── correlation.py         # Correlation analysis
│   └── inefficiency.py        # Inefficiency detection & insights
│
├── templates/
│   ├── base.html
│   └── dashboard/
│       ├── index.html         # Main dashboard
│       ├── eda.html           # EDA page
│       ├── correlation.html   # Correlation analysis
│       ├── inefficiency.html  # Inefficiency detection
│       ├── report.html        # Text report
│       └── setup.html         # Data pipeline setup
│
├── static/
│   ├── css/style.css
│   └── js/main.js
│
├── datasets/                  # CSV input files
│   ├── pds_data.csv
│   ├── fci_data.csv
│   └── census_data.csv
│
└── media/
    └── charts/                # Generated chart images (auto-created)
```

---

## 🔧 Prerequisites

- Python 3.10 or later
- MongoDB 6.0 or later (Community Edition)
- pip

---

## 🗄️ MongoDB Setup Guide

### Option A — Install MongoDB locally (Windows)

1. Download MongoDB Community Server from:
   https://www.mongodb.com/try/download/community

2. Install with default settings (installs as a Windows Service)

3. Start MongoDB:
   ```powershell
   net start MongoDB
   ```
   Or manually:
   ```powershell
   mongod --dbpath "C:\data\db"
   ```

4. Verify it's running:
   ```powershell
   mongosh
   ```
   You should see the MongoDB shell prompt.

### Option B — MongoDB as Windows Service (automatic on boot)

If installed as a service, MongoDB starts automatically. You can check:
```powershell
Get-Service -Name MongoDB
```

### Connection Details (matches `settings.py`)

| Setting | Value |
|---------|-------|
| Host | `localhost` |
| Port | `27017` |
| Database | `pds_dashboard` |

> No authentication required for local development.

---

## 📦 Installation & Setup

### Step 1 — Create a virtual environment

```powershell
cd d:\pds_analytic_dashboard
python -m venv venv
venv\Scripts\activate
```

### Step 2 — Install dependencies

```powershell
pip install -r requirements.txt
```

### Step 3 — Apply Django migrations (for session/static config)

```powershell
python manage.py migrate
```

### Step 4 — Collect static files (optional for development)

```powershell
python manage.py collectstatic --noinput
```

---

## 🚀 Running the Project

### Start the development server

```powershell
python manage.py runserver
```

Open your browser and go to: **http://127.0.0.1:8000**

---

## 📊 Using the Dashboard

### First Time Setup

1. Navigate to **http://127.0.0.1:8000/setup/**
2. Verify that MongoDB connection shows ✅ OK
3. Click **"Run Data Ingestion"** → waits for CSV files to be loaded into MongoDB
4. Click **"Run Preprocessing"** → cleans, merges, and engineers features
5. Click **"Go to Dashboard"** → your charts and insights are ready!

### Pages

| URL | Description |
|-----|-------------|
| `/` | Main dashboard with charts, KPIs, and insights |
| `/eda/` | Exploratory data analysis with tables and summaries |
| `/correlation/` | Correlation matrix heatmap and scatter plots |
| `/inefficiency/` | Inefficiency detection and inequality analysis |
| `/report/` | Full text analysis report |
| `/setup/` | Data pipeline management |

### Filters

Use the **State**, **District**, and **Year** dropdowns on each page to filter charts and tables dynamically.

---

## 📄 Dataset Format

### pds_data.csv
| Column | Type | Description |
|--------|------|-------------|
| state | string | State name |
| district | string | District name |
| year | integer | Year (e.g., 2022) |
| allocated | float | Food grain allocated (metric tons) |
| distributed | float | Food grain distributed (metric tons) |
| beneficiaries | integer | Number of beneficiary households |

### fci_data.csv
| Column | Type | Description |
|--------|------|-------------|
| state | string | State name |
| year | integer | Year |
| fci_procurement | float | Grain procured by FCI (MT) |
| fci_supply_to_state | float | Grain supplied to state (MT) |
| storage_capacity | float | FCI storage capacity (MT) |
| godown_count | integer | Number of FCI godowns |

### census_data.csv
| Column | Type | Description |
|--------|------|-------------|
| state | string | State name |
| year | integer | Year |
| population | integer | Total state population |
| poverty_rate | float | Poverty rate (%) |
| bpl_households | integer | Below poverty line households |
| literacy_rate | float | Literacy rate (%) |
| rural_population_pct | float | Rural population percentage |

---

## 🔑 Engineered Features

| Feature | Formula | Description |
|---------|---------|-------------|
| `distribution_efficiency` | distributed / allocated | How effectively allocated food is distributed |
| `per_capita_distribution` | distributed / population | Food distributed per person |
| `coverage_ratio` | beneficiaries / population | Share of population covered |
| `efficiency_category` | Rule-based | Efficient / Underperforming / Critical |
| `inequality_flag` | poverty>30% AND dist<median | Regions at food insecurity risk |

---

## 📝 Notes

- Charts are generated as PNG images saved to `media/charts/` and served as static media.
- The dashboard regenerates charts on each page load with current filters applied.
- Sample datasets include 14 Indian states across 2018–2022.
- Replace sample CSVs with real data following the same column schema.

---

*Built with Django · Matplotlib · MongoDB · Pandas*
