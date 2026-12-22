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
CSV -> Python ingestion -> PostgreSQL raw -> dbt staging -> dbt marts -> Power BI
```

Data flow:

`online_retail_II.xlsx` -> `scripts/ingest.py` -> `raw.online_retail_data` -> `stg_online_retail__orders` -> marts -> Power BI

## Tech Stack

| Layer | Tool |
|---|---|
| Ingestion | Python |
| Warehouse | PostgreSQL |
| Transformation | dbt |
| Visualization | Power BI |
| Exploration | Jupyter notebooks |

## Core Models

- `base_online_retail__transactions`: types and deduplicates raw rows, and labels why a row is excluded
- `stg_online_retail__orders`: valid sales lines
- `stg_online_retail__rejected`: excluded lines with a `reject_reason`
- `fact_sales`: transaction-level fact table
- `dim_customer`: customer metrics and RFM-based segments
- `dim_product`, `dim_date`, `dim_country`: supporting dimensions

Analytics marts:

- `monthly_sales_performance`
- `customer_segment_metrics`
- `product_performance_metrics`
- `geographic_sales_metrics`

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

        B --> C
        B --> D
        B --> E
        B --> F
        B --> G
    end

    %% ======================
    %% Gold - Analytics
    %% ======================
    subgraph Gold_Analytics [MARTS - Analytics]
        H[[customer_segment_mtrcs ]]
        I[[monthly_sales_performance ]]
        J[[product_performance_mtrcs]]
        K[[geographic_sales_mtrcs ]]

        %% dependencies
        C --> H
        G --> H

        D --> I
        G --> I

        E --> J
        G --> J

        F --> K
        G --> K
    end

    %% ======================
    %% Styling
    %% ======================
    classDef raw fill:#cd7f32,stroke:#333,stroke-width:2px,color:#fff;
    classDef stg fill:#c0c0c0,stroke:#333,stroke-width:2px,color:#111;
    classDef mart fill:#ffd700,stroke:#333,stroke-width:2px,color:#111;

    class A raw;
    class B,L,R stg;
    class C,D,E,F,G mart;
    class H,I,J,K mart;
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
docker compose up -d
pip install -r requirements.txt
python scripts/ingest.py
dotenv run -- dbt debug --profiles-dir .
dotenv run -- dbt build --profiles-dir .
```

`dbt build` loads the seeds, builds the models and runs the tests. Segment rules live in `seeds/rfm_segments.csv` and country renames in `seeds/country_names.csv`.

To browse the model docs and lineage:

```bash
dotenv run -- dbt docs generate --profiles-dir .
dotenv run -- dbt docs serve --profiles-dir .
```
