# StayWise — Data Engineering & AI Guest Support Platform

StayWise is an end-to-end data engineering and AI-powered guest support platform for a fictional vacation rental marketplace.

The project demonstrates how raw marketplace data can be transformed into trusted analytics datasets and used by a policy-grounded guest support copilot.

The implementation runs locally using DuckDB, Python, dbt, FAISS, Sentence Transformers and Streamlit.

## Project Highlights

- End-to-end Bronze, Silver and Gold data pipeline.
- Batch ingestion with unique batch IDs and audit logging.
- Data validation, type conversion, referential integrity checks and quarantine handling.
- Business analytics models using Python SQL transformations and dbt.
- Interactive analytics dashboard with Streamlit and Plotly.
- Policy document retrieval using Sentence Transformers and FAISS.
- Guest support intent detection and policy-grounded responses.
- Read-only booking and payment lookups using DuckDB.
- Supporting evidence and source information for policy responses.
- Automated functional tests using pytest.

## Architecture

```text
                 SYNTHETIC MARKETPLACE DATA
                           |
          Guests | Hosts | Properties | Bookings
             Payments | Reviews | Support Tickets
                           |
                           v
                  BRONZE LAYER (DuckDB)
                 Raw CSV ingestion
                 Batch ID and audit logs
                           |
                           v
                  SILVER LAYER (DuckDB)
                 Type conversion
                 Data quality validation
                 Duplicate detection
                 Referential integrity
                 Quarantine rejected records
                           |
                           v
                   GOLD LAYER (DuckDB)
                 Executive KPIs
                 City performance
                 Monthly booking trends
                 Property performance
                 Payment performance
                 Support issue analytics
                 Guest activity
                           |
                +----------+----------+
                |                     |
                v                     v
          DBT TRANSFORMATIONS    STREAMLIT DASHBOARD
          Staging and marts      Streamlit + Plotly
                |                     |
                +----------+----------+
                           |
                           v
                  GUEST SUPPORT COPILOT
                           |
             +-------------+-------------+
             |                           |
             v                           v
       POLICY RETRIEVAL             DATA LOOKUPS
       PDF policy documents         DuckDB read-only
       Sentence Transformers       Booking information
       FAISS vector index          Payment information
             |                           |
             +-------------+-------------+
                           |
                           v
                EVIDENCE-BASED RESPONSES
```

## Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python, SQL |
| Data processing | Pandas, NumPy, PyArrow |
| Data warehouse | DuckDB |
| Data transformation | Python SQL, dbt-duckdb |
| Data quality | SQL validation, quarantine, pytest |
| AI retrieval | Sentence Transformers, FAISS |
| Document processing | PyPDF |
| Dashboard | Streamlit, Plotly |
| Testing | pytest |

## Data Engineering Pipeline

### 1. Bronze Layer

Raw CSV datasets are ingested into DuckDB.

Datasets:
- Guests
- Hosts
- Properties
- Bookings
- Payments
- Reviews
- Support tickets

Features:
- Batch ID generation.
- Ingestion timestamps.
- Source file tracking.
- Audit ingestion logs.
- Transaction-based ingestion with rollback on failure.

### 2. Silver Layer

The Silver pipeline validates and cleans the ingested data.

Data quality operations include:
- Safe data type conversion.
- Missing primary key detection.
- Duplicate primary key detection.
- Invalid date and numeric value detection.
- Business rule validation.
- Foreign key and referential integrity checks.
- Rejected records stored in quarantine tables.
- Input, accepted and rejected row reconciliation.
- Data quality audit logging.

### 3. Gold Layer

The Gold layer creates business-ready analytical tables.

| Model | Purpose |
|---|---|
| executive_kpis | Overall marketplace performance |
| city_performance | City-level booking analytics |
| monthly_booking_trends | Monthly booking trends |
| property_performance | Property-level performance |
| payment_performance | Payment status and success metrics |
| support_issue_analytics | Support ticket analysis |
| guest_activity | Guest booking activity |

The Python Gold transformation currently builds eight models, including the executive KPI model and the seven analytical models listed above.

### 4. dbt Transformation Layer

The separate dbt project contains:
- 7 staging models.
- 6 mart models.
- Source definitions.
- Schema tests.
- Booking count reconciliation test.

The dbt project is located in `staywise_dbt/`.

## Analytics Dashboard

The Streamlit dashboard contains eight pages:

1. Executive Overview
2. Booking Analytics
3. City Analytics
4. Property Analytics
5. Payment Analytics
6. Support Analytics
7. Guest Support Copilot
8. About Project

The dashboard presents booking performance, revenue metrics, cancellations, payment analytics, property performance and support trends.

## AI Guest Support Copilot

The Guest Support Copilot combines intent detection, policy retrieval and structured data lookups.

### Policy retrieval

Policy documents are processed into searchable chunks and indexed using:
- Sentence Transformers for text embeddings.
- FAISS for vector similarity retrieval.
- PDF documents as the policy knowledge source.

Supported policy categories include:
- Cancellation
- Refund
- Pet policy
- Check-in and check-out
- Payment support
- Property issues

Responses include supporting document evidence and source information.

### Intent detection

The agent recognizes intents such as:

- `booking_lookup`
- `payment_lookup`
- `payment_policy`
- `cancellation`
- `refund`
- `pet`
- `checkin_checkout`
- `property_issue`
- `urgent_support`
- `general_policy`

### Structured booking and payment lookup

The agent uses read-only DuckDB queries against Silver tables.

Booking and payment lookup require both a booking reference and a verified guest ID.

**Security note:** The current dashboard uses synthetic demonstration records. Selecting a demo guest is not real authentication. In production, guest verification must come from a trusted authentication system.

### Emergency handling

Urgent support requests are detected separately and receive an emergency-oriented response without performing policy retrieval.

The copilot is a deterministic intent-detection and retrieval system. It does not claim to generate free-form LLM responses.

## Project Structure

```text
StayWise/
|
|-- agent/
|   |-- guest_support_agent.py
|
|-- app/
|   |-- streamlit_app.py
|
|-- data/
|   |-- raw/
|   |-- warehouse/
|   |-- search/
|   |-- documents/
|
|-- dbt/
|
|-- documents/
|   |-- policies/
|
|-- scripts/
|   |-- generate_data.py
|   |-- ingest_bronze.py
|   |-- verify_bronze.py
|   |-- transform_silver.py
|   |-- verify_silver.py
|   |-- transform_gold.py
|   |-- verify_gold.py
|   |-- generate_policy_documents.py
|   |-- build_policy_index.py
|
|-- src/
|   |-- rag/
|
|-- staywise_dbt/
|   |-- models/
|   |   |-- staging/
|   |   |-- marts/
|   |-- tests/
|   |-- dbt_project.yml
|
|-- tests/
|   |-- test_guest_support_agent.py
|
|-- requirements.txt
|-- .gitignore
|-- README.md
```

## Installation and Setup

### Prerequisites

- Python 3.11 recommended.
- Git.
- Windows PowerShell or a compatible terminal.

### 1. Clone the repository

```powershell
git clone https://github.com/YOUR_USERNAME/StayWise.git
cd StayWise
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Generate synthetic data

```powershell
python scripts/generate_data.py
```

### 5. Run the Bronze ingestion

```powershell
python scripts/ingest_bronze.py
python scripts/verify_bronze.py
```

### 6. Run the Silver transformation

```powershell
python scripts/transform_silver.py
python scripts/verify_silver.py
```

### 7. Run the Gold transformation

```powershell
python scripts/transform_gold.py
python scripts/verify_gold.py
```

### 8. Generate policy documents and build the search index

```powershell
python scripts/generate_policy_documents.py
python scripts/build_policy_index.py
```

### 9. Run dbt transformations

Configure the dbt profile for your local DuckDB warehouse, then run:

```powershell
cd staywise_dbt
dbt debug
dbt build
cd ..
```

### 10. Launch the dashboard

```powershell
python -m streamlit run app/streamlit_app.py
```

Open the local URL displayed by Streamlit, usually:

```text
http://localhost:8501
```

## Testing

Run the automated tests:

```powershell
python -m pytest tests/ -v
```

The Guest Support Agent tests cover:
- Intent detection.
- Booking and payment verification requirements.
- Empty question handling.
- Policy evidence filtering.
- Missing policy evidence.
- Property issue escalation.
- Emergency support handling.

## Data and Security Notes

- The project uses synthetic marketplace data.
- The DuckDB warehouse and generated datasets are local artifacts.
- Raw data, warehouse files, FAISS indexes and virtual environments are excluded from Git through `.gitignore`.
- Booking and payment queries use read-only DuckDB connections.
- Guest identity verification is demonstrated using synthetic IDs, not production authentication.
- No live customer or payment information is used.

## Future Enhancements

- Deploy the pipeline to AWS using S3, Glue and Athena.
- Add Apache Airflow orchestration.
- Implement incremental ingestion and CDC.
- Add production authentication and authorization.
- Introduce monitoring and data observability.
- Add an LLM-based response generation layer with grounded citations.
- Deploy the dashboard and copilot to a cloud environment.

## Dashboard Screenshots

### 1. Executive Overview
![Executive Overview](screenshots/01-executive-overview.png)

### 2. Booking Analytics
![Booking Analytics](screenshots/02-booking-analytics.png)

### 3. City and Property Analytics
![City and Property Analytics](screenshots/03-city-property-analytics.png)

### 4. Payment Analytics
![Payment Analytics](screenshots/04-payment-analytics.png)

### 5. Support Analytics
![Support Analytics](screenshots/05-support-analytics.png)

### 6. Guest Support Copilot
![Guest Support Copilot](screenshots/06-guest-support-copilot.png)

## Author

**Sushanth Gundati**

AI Data Engineering Portfolio Project

GitHub: https://github.com/sushanthg2205

LinkedIn: https://www.linkedin.com/in/sushanth-reddy114703276/

---

*StayWise is an educational portfolio project built with synthetic data to demonstrate modern data engineering, analytics and retrieval-based AI application development.*
