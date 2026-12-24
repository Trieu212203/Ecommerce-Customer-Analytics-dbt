# E-Commerce Customer Analytics

End-to-end analytics engineering project using **Python**, **PostgreSQL**, **dbt**, and **Power BI**.

## Overview

This project transforms raw e-commerce transaction data into analytics-ready models for reporting and decision-making.

## Objectives

This project is designed to support production-style analytics use cases:
- track revenue, order volume, and average order value over time
- identify high-value customer segments for retention and growth analysis
- measure product performance to support merchandising decisions
- compare country-level sales contribution across markets
- provide reliable, dashboard-ready data for business reporting

Technical goals:

- ingest raw Excel data into PostgreSQL
- clean and standardize data with dbt
- build a star schema for analytics
- create marts for sales, customer, product, and geography analysis
- connect the final models to Power BI


## Dashboard preview
![Overview](bi/visual.jpg)


## Pipeline

```text
XLSX -> Python ingestion -> PostgreSQL raw -> dbt staging -> dbt marts -> Power BI / Streamlit
```

Data flow:

`online_retail_II.xlsx` -> `scripts/ingest.py` -> `raw.online_retail_data` -> `stg_online_retail__orders` -> marts -> Power BI / Streamlit

## Tech Stack

| Layer | Tool |
|---|---|
| Ingestion | Python |
| Warehouse | PostgreSQL |
| Transformation | dbt |
| Metrics | dbt semantic layer (MetricFlow) |
| Visualization | Power BI, Streamlit |
| CI | GitHub Actions |
| Exploration | Jupyter notebooks |

## Core Models

- `base_online_retail__transactions`: types and deduplicates raw rows, and labels why a row is excluded
- `stg_online_retail__orders`: valid sales lines
- `stg_online_retail__rejected`: excluded lines with a `reject_reason`
- `fact_sales`: transaction-level fact table
- `fact_returns`: cancelled product lines
- `customer_segment_history`: snapshot of every segment a customer has held
- `dim_customer`: customer metrics and RFM-based segments
- `dim_product`, `dim_date`, `dim_country`: supporting dimensions

Analytics marts:

- `monthly_sales_performance`
- `customer_segment_metrics`
- `product_performance_metrics`
- `geographic_sales_metrics`
- `customer_cohort_retention`
- `rejected_transactions_summary`: what the sales figures leave out, and why

## Business Questions

- How is revenue trending over time?
- Which customer segments generate the most value?
- Which products drive the most revenue?
- Which countries perform best?
- How do orders, customers, and average order value change together?

## Data Lineage

```mermaid
graph LR
    %% ======================
    %% Bronze Layer
    %% ======================
    subgraph Bronze [RAW Layer]
        A[(raw.online_retail_data)]
    end

    %% ======================
    %% Silver Layer
    %% ======================
    subgraph Silver [STAGING Layer]
        L[[base_online_retail__transactions]]
        B[[stg_online_retail__orders]]
        R[[stg_online_retail__rejected]]
        A --> L
        L --> B
        L --> R
    end

    %% ======================
    %% Gold - Core
    %% ======================
    subgraph Gold_Core [MARTS - Core]
        C[[dim_customer]]
        D[[dim_date]]
        E[[dim_product]]
        F[[dim_country]]
        G[[fact_sales]]
        M[[fact_returns]]

        B --> C
        B --> D
        B --> E
        B --> F
        B --> G
        R --> M
    end

    %% ======================
    %% Gold - Analytics
    %% ======================
    subgraph Gold_Analytics [MARTS - Analytics]
        H[[customer_segment_mtrcs ]]
        I[[monthly_sales_performance ]]
        J[[product_performance_mtrcs]]
        K[[geographic_sales_mtrcs ]]
        N[[customer_cohort_retention]]
        O[[rejected_transactions_summary]]

        %% dependencies
        C --> H
        G --> H

        D --> I
        G --> I

        E --> J
        G --> J

        F --> K
        G --> K

        M --> I
        M --> J
        C --> N
        G --> N
        R --> O
    end

    %% ======================
    %% Styling
    %% ======================
    classDef raw fill:#cd7f32,stroke:#333,stroke-width:2px,color:#fff;
    classDef stg fill:#c0c0c0,stroke:#333,stroke-width:2px,color:#111;
    classDef mart fill:#ffd700,stroke:#333,stroke-width:2px,color:#111;

    class A raw;
    class B,L,R stg;
    class C,D,E,F,G,M mart;
    class H,I,J,K,N,O mart;
```

## How to Run

1. Download [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) and save it as `data/raw/online_retail_II.xlsx`.
2. Create your local config, then set `POSTGRES_PASSWORD` in `.env`. Both files are git-ignored.

```bash
cp .env.example .env
cp profiles.yml.example profiles.yml
```

3. Run the pipeline from the repo root. `dotenv run` passes the values in `.env` to dbt.

```bash
docker compose up -d --wait
pip install -r requirements.txt
python scripts/ingest.py
dotenv run -- dbt build --profiles-dir .
dotenv run -- dbt build --profiles-dir . --target prod
```

The default `dev` target builds `dev_marts`. Check your changes there first. The `prod` target builds `public_marts`, which Power BI and the app read.

No dataset yet? `python scripts/ingest.py --path tests/fixtures/online_retail_sample.xlsx` loads a small sample of real rows. It replaces the raw table.

### App

```bash
pip install -r requirements.txt -r requirements-app.txt
dotenv run -- streamlit run app/dashboard.py
```

### Docs and lineage

```bash
dotenv run -- dbt docs generate --profiles-dir .
dotenv run -- dbt docs serve --profiles-dir .
```

## Definitions

- **Revenue** is `quantity * unit_price` of valid sales, before returns. **Net revenue** subtracts cancelled product lines in the month they were cancelled.
- **Valid sales** have a customer ID, a positive quantity, a price of zero or more and a product code. `rejected_transactions_summary` shows the rest.
- **Exact duplicate rows** count once. The source has no line number, so a genuine repeated line cannot be told apart from a duplicate.
- **Segment rules** live in `seeds/rfm_segments.csv` and **country renames** in `seeds/country_names.csv`.

## Development

```bash
pip install -r requirements-dev.txt
pre-commit install
```

CI runs on every push: lint, ingest of the sample, `dbt build` twice, metric validation and Python tests. It uploads the dbt docs as an artifact.

Marts have enforced contracts, so removing or retyping a column fails the build. Before changing one, check `models/marts/_exposures.yml` for what reads it.

Query a metric:

```bash
DBT_PROFILES_DIR=. dotenv run -- mf query --metrics revenue,net_revenue --group-by metric_time__month
```

## Data

Online Retail II, Daqing Chen, UCI Machine Learning Repository, [doi.org/10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D), CC BY 4.0. `tests/fixtures/online_retail_sample.xlsx` is a sample of the related [Online Retail](https://doi.org/10.24432/C5BW33) dataset.
