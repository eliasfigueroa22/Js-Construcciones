<!-- Spanish translation in README.es.md. When changing one, update the other. -->

**English** | [Español](README.es.md)

# JS Construcciones: from 42 Excel files to one source of truth

A construction company in Paraguay ran 10 to 15 projects at a time and tracked every purchase, payment and collection in **42 separate Excel files**, one per project. Every report needed 30 to 60 minutes of manual cleanup, and nobody could answer simple questions like *"how much cement did we buy across all projects?"*.

**The key decision** was not to pick the most powerful stack, but the one a team that only knew Excel could keep running without me: a clean dimensional model in Airtable for data entry, and Excel + Power Query for the reports they already knew how to read.

| | Before | After |
|---|---|---|
| Time per report | 30–60 min | 1–2 min (**−97%**) |
| Where the data lives | 42 files | 1 database |
| Supplier records | 743, full of duplicates | 336 (**−55%**) |
| Records migrated | 6,800+ | 6,800+, none lost |
| Time to deliver | | 21 days |

Later, the same model fed an analytics layer (dbt + DuckDB) and, when the team outgrew Airtable's interface, **[Obratio](https://eliasfigueroa.vercel.app)**, the web app that now runs the company's day-to-day operations.

![Construction project](Photos/DJI_0047.JPG)
*One of the company's construction projects in progress*

---

## The problem

When I joined the company, not all the data was even loaded, and what existed was too messy to report on. There were no master lists of suppliers, workers or categories, so the same supplier could appear under five different spellings.

- **42 Excel files**, one per project, each with several sheets and its own column names.
- **6,800+ records** from July 2024 to January 2026: purchases, payments, income, budgets, labor costs, loans.
- **743 supplier records**, with heavy duplication and inconsistent naming.
- **No single source of truth.**

That had two costs. Loading data was a daily struggle with no validation, so errors went in unnoticed. And since names and categories weren't normalized, every report needed manual pivot tables and cleanup: **30 to 60 minutes per request**, so reports couldn't be automated.

The people who needed the answers were the architects running the projects: how much each project had spent on materials and labor, by category and by worker, plus worker advances and subcontractor budgets and certificates.

## Decisions and why

### 1. Clean before moving anything

I first appended all similar tables with Power Query, then normalized the fields that matter for reporting: supplier names, categories (*rubros*) and worker names. For the duplicates I used a fuzzy-matching script ([`files/fuzzy_matching.py`](files/fuzzy_matching.py)) that proposes likely pairs, for example *"FERRETERIA SOL"* and *"FERRETERÍA SOL S.A."*.

**I reviewed every proposed match by hand before merging.** A missed duplicate splits a supplier's spend in two, but a wrong merge is worse: it silently mixes two different suppliers, and every report after that is wrong without anyone noticing. Automatic matching found the candidates; the decision stayed manual.

### 2. Choose tools for the people who would use them

The constraints were not technical:

- My coworkers had **basic Excel skills**. Anything they couldn't use on their own would die when I left.
- The volume was about **100 new rows per day**, not enterprise scale.
- The owner **preferred printed reports** to interactive dashboards.
- Purchases came with **paper invoices**, so data entry had to be fast and hard to get wrong.

| Option | Why not, or why |
|---|---|
| Keep Excel for everything | Great for pivot tables, but no validation and no relationships between tables. Data entry was where errors came from. |
| Google Sheets | Same problem: no relational features. |
| A SQL database | Right for the data, wrong for the people: my coworkers couldn't use it directly. |
| SAP or a custom system | Far more expensive, with little immediate impact at this scale. |
| Power BI | The architecture supports it (it reads Airtable the same way Power Query does), but the owner wanted printed reports. Left ready for later. |
| **Airtable + Excel (chosen)** | **Airtable** for data entry: relational tables, validation, permissions per person and an API. **Excel + Power Query** for reports, because nothing matched its pivot tables and everyone already knew it. |

**Python** did the one-off heavy lifting: normalizing columns across the 42 files and finding duplicates. That is repeatable work that would have taken weeks by hand and couldn't be audited.

### 3. A model that answers the questions people actually ask

I used a **star schema**: fact tables hold the transactions, dimension tables give them context (which project, supplier, worker, category). Every fact table has one clear grain. One row in `FactCompra` is one purchase, one row in `FactPago` is one payment, so totals are always predictable.

One decision worth explaining: **the owner's personal expenses went through the same flow, but in their own tables** (`FactComprasPersonal`, `DimProveedoresPersonal`). Mixing them would have inflated project costs; keeping them apart kept company numbers honest and made supplier cleanup simpler.

### 4. Migrate without losing anything

Once the data was clean, the migration itself was simple: standardize column names across the 42 files, export to CSV, import into Airtable and link the relationships. **No record was discarded.** Everything in the old files made it into the new system, cleaned and structured.

## Results

| Metric | Before | After |
|---|---|---|
| Report generation time | 30–60 min | 1–2 min (~97% less) |
| Data sources | 42 files | 1 database |
| Company supplier records | 743 | 336 (−55%) |
| Owner's personal supplier records | 561 | 270 (−51%) |
| Data entry errors | Manual checking | Blocked by Airtable validation |

In practice: **anyone in the office can generate a project report in two clicks**, and the numbers can be trusted without rechecking them.

![Labor payments report](Photos/Worker%20Report.png)
*Labor payments report: project → sector → category → worker (data redacted)*

![Excel reporting interface](Photos/Interface.png)
*One-click reporting interface with VBA, including PDF export (data redacted)*

The project took **21 days**: 3 for discovery and design, 13 for scripts, Airtable setup and migration, and 5 for reports, automation and testing with users.

### What did not change overnight

The model supports more than what was switched on: budget line items with unit prices, purchase management, inventory per site, cash flow and bank reconciliation. Those stayed off on purpose. **They depend on how the company buys, pays and documents, not on the data.** Turning them on before those habits change would have produced a system nobody kept up to date.

## What I learned

- **Map the whole flow before building.** Next time I'll spend a day or two drawing the process end to end. Ambiguity cost me more time than any technical problem.
- **Watch people work before designing for them.** What I imagined as a good workflow didn't always match how my coworkers handled their day. Asking them small things, like which colors or which layout felt easier, surfaced things I hadn't considered.
- **Read the documentation of a tool before choosing it**, to know exactly what it can't do.
- **Excel is hard to beat for reporting.** I expected to replace it; I ended up building around it.

---

## What came next

### v2.0: an analytics layer for cross-project questions (March 2026)

Airtable and Excel answered the day-to-day questions well: *how much has project X spent?* They didn't answer the cross-cutting ones: **which suppliers take most of the spend, which projects deviate from what was projected, how spending moves month to month.** So I built an analytical warehouse on top of the same model with dbt and DuckDB, with automated data-quality tests.

What it showed:

- **17 of 346 suppliers account for 80% of all spending.**
- **3 projects account for 74% of total spending.**
- The split is roughly **55% materials and 45% labor**.

The team used it mainly to **keep tighter control of each project's general expenses and to reconcile actual spending with what was projected.** That gap between projected and actual is one of the places where the company lost the most money, since about 90% of projects started without a formal budget.

### Obratio: when the interface became the bottleneck

Airtable solved storage and validation, but the friction moved to the interface: **data entry for non-technical staff, and viewing and downloading reports.** That is what led me to build **Obratio**, a web app designed around those two tasks. It replaced Airtable in the company's daily operations and is now offered to other construction companies.

---

## Technical details

### Architecture (v1.0, in production)

```
42 Excel files (one per project)
        │  Power Query append + Python (pandas, rapidfuzz) normalization
        ▼
Airtable: star schema, data entry with validation
        │  Airtable API → Power Query (live connection)
        ▼
Excel + VBA: one-click project, materials, labor, loan and budget reports, PDF export
```

| Layer | Tool | Why |
|-------|------|-----|
| Operational database | Airtable | Relational tables, validation and permissions, usable by non-technical staff |
| Cleaning and migration | Python (pandas, rapidfuzz) | Repeatable normalization and duplicate detection across 42 files |
| Data connection | Power Query (M) | Live connection to the Airtable API ([`files/airtable_connection.m`](files/airtable_connection.m)) |
| Reporting | Excel | Pivot tables everyone already knows |
| Automation | VBA | One-click reports and PDF export |

### Data model

Full documentation in [`files/data-model.md`](files/data-model.md) and [`files/data-dictionary.md`](files/data-dictionary.md).

| Fact table | One row is |
|-------------|-------------|
| FactCompra | A material purchase |
| FactPago | A payment to a worker or contractor |
| FactIngreso | A client payment |
| FactPresupuestoCliente | A client budget line |
| FactPresupuestoSubcontratista | A subcontractor budget |
| FactFacturacionSubcontratista | A subcontractor invoice or certificate |
| FactDeuda | A worker advance or debt |
| FactPagoDeuda | A debt repayment |
| FactComprasPersonal | An owner's personal purchase |

| Dimension | Records at migration | Description |
|------------------|---------|-------------|
| DimProveedores | 336 | Company suppliers |
| DimProveedoresPersonal | 270 | Owner's personal vendors |
| DimObras | 45 | Construction projects |
| DimClientes | 9 | Clients |
| DimTrabajador | 112 | Workers and contractors |
| DimRubro | 39 | Expense categories |
| DimSector | 54 | Areas within a project |

![Airtable](Photos/Airtable.png)
*Airtable data view for FactCompra (data redacted)*

![Power Pivot Diagram View](Photos/image.png)
*The model in Power Pivot*

### v2.0: dbt + DuckDB

```
Airtable (production)
    │  Python extract (pyairtable)
    ▼
DuckDB (raw) ──► dbt: staging (16) → intermediate (4) → marts (7)
                       │
                       ├── 105 data-quality tests
                       ├── 5 analytical SQL queries
                       └── Jupyter exploratory notebook
```

| Mart | Question it answers |
|------|------|
| `fct_gasto_por_obra` | How much has each project spent, and how does it rank? |
| `fct_costo_por_rubro` | Where does the money go inside each project? |
| `fct_proveedor_analytics` | Which suppliers concentrate the spend (Pareto 80/20)? |
| `fct_desviacion_presupuesto` | Which categories deviate from what was projected? |
| `fct_tendencia_mensual` | How does spending move month to month? |
| `fct_trabajador_analytics` | How much has each worker been paid, and how much is owed? |
| `dim_obras_enriched` | One row per project with all its totals |

The 105 tests check uniqueness, missing values, relationships between tables and accepted values, plus three custom rules: no negative amounts, valid date ranges and no purchases pointing to a missing project.

Analytical queries in [`v2_analytics/analytics/queries/`](v2_analytics/analytics/queries/): supplier Pareto, monthly trend with month-over-month change, profitability per project, spend concentration by category, and worker payments and debts.

![dbt DAG overview](Photos/dbt_dag_overview.png)
*Model lineage: 16 staging → 4 intermediate → 7 marts*

![fct_gasto_por_obra lineage](Photos/dbt_dag_fct_gasto_por_obra.png)
*Example: raw sources → staging → int_obra_gastos_totales → fct_gasto_por_obra*

### Run it yourself

The repo includes an **anonymized sample database**, so no credentials are needed:

```bash
pip install -r requirements.txt
cd v2_analytics/dbt_project
dbt deps
dbt run
dbt test
jupyter notebook ../analytics/notebooks/eda_js_construcciones.ipynb
```

About the sample data:
- Client, project, supplier and worker names are fictional.
- Free-text notes are removed.
- All amounts are scaled by one undisclosed factor, so percentages, rankings and trends are real, but absolute amounts are not.
- Client budgets, part of the income, worker debts and subcontractor records were too sparse in the real data, so they were generated synthetically. Budget deviation results are illustrative, not real findings.

See [`generate_sample_db.py`](v2_analytics/sample/generate_sample_db.py) and [`anonymize_sample.py`](v2_analytics/sample/anonymize_sample.py).

With Airtable credentials, the full pipeline runs from extraction:

```bash
cp .env.example .env   # add your Airtable token and base ID
python -m v2_analytics.extract.airtable_to_duckdb
cd v2_analytics/dbt_project && dbt deps && dbt run && dbt test
```

### Repository structure

```
├── README.md                       # This file
├── README.es.md                    # Spanish version
├── requirements.txt
├── .env.example
├── Photos/                         # Screenshots and project photo
├── files/
│   ├── data-model.md               # Dimensional model
│   ├── data-dictionary.md          # Field-level dictionary
│   ├── fuzzy_matching.py           # v1.0 duplicate detection
│   ├── airtable_connection.m       # Power Query connection
│   └── schema_example.json         # Airtable schema reference
└── v2_analytics/
    ├── extract/                    # Airtable → DuckDB
    ├── sample/                     # Anonymized sample DB and its scripts
    ├── dbt_project/                # staging, intermediate, marts, tests
    └── analytics/                  # SQL queries, notebook, Looker CSVs
```

---

## Contact

Elias Figueroa · [eliasfigueroa.vercel.app](https://eliasfigueroa.vercel.app) · [LinkedIn](https://www.linkedin.com/in/eliasfigueroar) · eliasfigueroa52@gmail.com
