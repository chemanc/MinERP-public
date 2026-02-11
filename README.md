# MinERP

**Mining Operations Management System** -- Multi-tenant ERP for payroll, personnel, financial tracking, and operational compliance in Peruvian mining operations.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2-092E20?style=flat-square&logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-MySQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![License](https://img.shields.io/badge/License-Proprietary-red?style=flat-square)
![Status](https://img.shields.io/badge/Status-Production-brightgreen?style=flat-square)

*This repository is the public release of MinERP. The full development history (100+ commits) is maintained in a private repository.*

---

## Overview

MinERP is a purpose-built Enterprise Resource Planning system designed for small and mid-scale mining operations in Peru. It addresses the operational complexity that mining companies face daily: managing rotating field crews across multiple work fronts, calculating payroll under non-standard labor regimes (24x6, 20x10, perpetual schedules), tracking mineral production with geological assay data, and maintaining financial compliance with Peruvian regulatory frameworks including SUNAT documentation requirements and labor law obligations.

This system was built and deployed for actual mining operations, handling real payroll disbursements, real financial transactions, and real regulatory compliance. It is not a prototype or academic exercise. The architecture reflects hard-won lessons from production use -- from the three-level validation system (model, signal, database constraint) to the snapshot-based payroll calculation that prevents retroactive data corruption when labor regimes change mid-cycle.

MinERP differentiates itself through deep domain specialization. Unlike generic ERP platforms that require extensive customization, MinERP ships with mining-specific concepts as first-class entities: mineral veins, work fronts with unlimited recursive hierarchies, crew composition rules (Perforista + Ayudante + 2 Peones), shift rotation tracking, ore grade analysis (Au, Ag, Cu, Pb, Zn), and production dashboards with real-time KPIs. The multi-tenant architecture allows a single deployment to serve multiple mining operations with complete data isolation.

---

## Key Features

### Multi-Tenant Architecture
- Complete data isolation per company via middleware-level query filtering
- Company selector with role-based access control
- Shared infrastructure with independent operational contexts

### Personnel and Payroll
- Complex regime-based payroll: supports 24x6, 20x10, 10x5, and perpetual (20x0) schedules
- Real-time worker status engine: calculates working/resting/pending states dynamically without storing derived dates
- Salary history as single source of truth -- no direct field access, all lookups via `obtener_sueldo_vigente()`
- Eight labor event types: bonuses, promotions, regime changes, deductions, rest-day sales, extra shifts, additional cycles
- Projective dashboard: automatic cycle forecasting when return dates have passed
- Payment alert system: 5-day advance warnings with urgency color coding and direct action links

### Financial Management
- Partner shareholding system with registered (SUNARP) and equipment-based participation tracking
- Dynamic partner state machine: PENDING, ACTIVE, DELINQUENT, SUSPENDED, INACTIVE
- Expense control with four-tier document classification (no-document, sales note, receipt, invoice)
- Automatic overpricing detection: flags purchases exceeding 20% of reference price or 15% of last recorded price
- Quota and fine management with automatic penalty calculation

### Mining Operations
- Recursive hierarchical work front structure: Labor > Front > Sub-fronts (unlimited depth)
- Crew management with mandatory composition rules and shift rotation (DAY/NIGHT, 10-day cycles)
- Daily operation logging: tonnage, linear advance, vein potency, ore grades (Au, Ag, Cu, Pb, Zn)
- Calculated production metrics: mineral-to-waste ratio, advance yield, estimated ore value
- Automatic alert system: incomplete crews, unsupervised fronts, overdue rotations, safety incidents

### Multi-Currency System
- ISO 4217 currency support with configurable decimal precision
- Dual-source exchange rate updates (primary and fallback API)
- Transaction history and exchange house registry

### Granular Permission System
- Model-level CRUD permissions per user per entity
- Read-only mode with automatic permission cascade
- Custom authentication backend overriding Django's `has_perm()`
- Dynamic admin panel filtering: users only see modules they have explicit access to

### Reporting and Visualization
- PDF report generation (daily and monthly production) via ReportLab
- Excel/CSV export via django-import-export
- Interactive dashboards with Chart.js (production trends, crew analytics, vein performance)
- FullCalendar.js timeline for crew-front assignments and operation scheduling
- JSTree hierarchical navigation with real-time search and color-coded status indicators

### Executive Dashboard
- Five KPI cards with gradient styling and live data
- Production trend charts (monthly aggregation)
- Payment proximity alerts with urgency tiers
- Recent operations and active alerts feed

---

## Tech Stack

| Category | Technology | Version |
|---|---|---|
| **Language** | Python | 3.11+ |
| **Framework** | Django | 5.2.6 |
| **Admin Theme** | Django Unfold | 0.68.0 |
| **Database (Dev)** | SQLite | 3.x |
| **Database (Prod)** | MySQL | 8.x |
| **PDF Generation** | ReportLab | 4.2.5 |
| **Excel Processing** | openpyxl | 3.1.5 |
| **Data Import/Export** | django-import-export | 4.3.4 |
| **Image Processing** | Pillow | 11.3.0 |
| **Environment Config** | python-decouple | 3.8 |
| **Charts** | Chart.js | 4.4.0 |
| **Calendar/Timeline** | FullCalendar.js | 6.1.10 |
| **Tree Navigation** | JSTree | 3.3.16 |
| **Icons** | Font Awesome / Material Symbols | 6.5.1 |
| **CSS Framework** | TailwindCSS (via Unfold) + Bootstrap 5 | -- |

---

## Architecture

MinERP follows a modular monolith architecture with Django's app-based separation. Each business domain is encapsulated in its own Django app with independent models, admin configuration, and business logic. Cross-module communication is handled through explicit integration layers rather than tight coupling.

The multi-tenant strategy uses a shared-database approach with middleware-level filtering. Every business model includes an `empresa` foreign key, and `EmpresaMiddleware` injects the active company context into every request. QuerySets are automatically scoped to the current tenant, ensuring complete data isolation without the operational complexity of separate databases.

The permission system operates through a custom authentication backend (`PermisoGranularBackend`) that intercepts Django's permission checks and resolves them against a dedicated `PermisoModulo` model. This provides per-model CRUD granularity independent of Django's built-in group/permission system. An admin mixin (`PermisoGranularAdminMixin`) is injected into all ModelAdmin classes to enforce these permissions at the view layer.

Validation is enforced at three levels: model-level `clean()` methods for business rules, Django signals for cross-model side effects, and database-level constraints (unique, check, index) for data integrity guarantees.

```
                           +---------------------------+
                           |     Django Unfold Admin    |
                           |  (TailwindCSS + Alpine.js) |
                           +-------------+-------------+
                                         |
                    +--------------------+--------------------+
                    |                    |                    |
           +--------+-------+  +--------+-------+  +--------+-------+
           |   Chart.js     |  | FullCalendar   |  |    JSTree      |
           |   Dashboards   |  |   Timeline     |  | Hierarchy Tree |
           +--------+-------+  +--------+-------+  +--------+-------+
                    |                    |                    |
                    +--------------------+--------------------+
                                         |
                           +-------------+-------------+
                           |    EmpresaMiddleware       |
                           |   (Multi-Tenant Filter)    |
                           +-------------+-------------+
                                         |
              +----------+----------+----+----+----------+-----------+
              |          |          |         |          |           |
        +-----+--+ +----+---+ +---+----+ +--+-----+ +-+------+ +--+------+
        |  Core  | | Auth   | |Personal| |Finanzas| |Monetario| |Operacion|
        | Empresa| |Permisos| | Payroll| |Finance | |Currency | | Minera  |
        +-----+--+ +----+---+ +---+----+ +--+-----+ +-+------+ +--+------+
              |          |          |         |          |           |
              +----------+----------+---------+----------+-----------+
                                         |
                           +-------------+-------------+
                           |   MySQL (Production)      |
                           |   SQLite (Development)    |
                           +---------------------------+
```

---

## Project Structure

```
minerp/
├── apps/
│   ├── core/                  # Multi-tenant foundation (Empresa, middleware)
│   ├── autenticacion/         # Granular permissions and authentication
│   ├── personal/              # HR, payroll, labor events, payments
│   ├── finanzas/              # Partners, shares, expenses, quotas
│   ├── monetario/             # Multi-currency and exchange rates
│   └── operacion_minera/      # Mining operations, crews, production
│       ├── models/            # Domain models (7 files)
│       ├── admin/             # Admin configuration (7 files)
│       ├── views.py           # Dashboards and API endpoints
│       ├── reports.py         # PDF report generation
│       ├── integration.py     # Cross-module integration helpers
│       └── templates/         # Dashboard and visualization templates
├── minerp/
│   ├── settings/
│   │   ├── base.py            # Shared configuration (Unfold, middleware)
│   │   ├── development.py     # SQLite, DEBUG=True
│   │   └── production.py      # MySQL, DEBUG=False, .env credentials
│   └── urls.py                # Root URL dispatcher
├── templates/                 # Global templates (admin, unfold overrides)
├── docs/                      # Technical documentation (14 files)
├── deploy.sh                  # Automated production deployment
├── backup.sh.example          # Database backup template (daily, 30-day retention)
├── .htaccess.example          # Apache/Passenger rewrite rules
├── passenger_wsgi.py.example  # WSGI entry point for cPanel
└── requirements.txt           # Python dependencies
```

---

## Database Models

MinERP contains **49 models across 6 modules**, each reflecting a distinct business domain within mining operations.

### Core (2 models)
`Empresa` and `AccesoEmpresa` form the multi-tenant foundation. Every business model references `Empresa` via foreign key, and `AccesoEmpresa` maps users to their authorized companies.

### Authentication (2 models)
`PerfilUsuario` extends Django's User with a read-only mode flag and optional 1:1 link to a financial partner. `PermisoModulo` stores per-model CRUD flags, enabling fine-grained access control across all 43 registered admin models.

### Personnel (9 models)
`Trabajador`, `Cargo`, `HistorialSueldo`, `RegimenLaboral`, `PeriodoPagado`, `Pago`, `RegistroTrabajo`, `EventoLaboral`, `CuentaBancaria`. The salary history model serves as the single source of truth for compensation -- there is no `sueldo_base` field on `Cargo`. Payment periods snapshot the active labor regime to prevent retroactive calculation errors.

### Finance (18 models)
`Socio`, `ParticipacionRegistral`, `ParticipacionNoRegistral`, `Equipo`, `CuentaFinanciera`, `Ingreso`, `DetalleVenta`, `Egreso`, `Proveedor`, `ProductoTipico`, `ProductoEgreso`, `Cuota`, `PagoSocio`, `MultaSocio`, `TipoIngreso`, `TipoEgreso`, `ConfiguracionEmpresa`. Partner states are calculated dynamically based on quota payment history and penalty accumulation.

### Monetary (5 models)
`Moneda`, `TipoCambio`, `MonedaConfiguracion`, `CasaCambio`, `TransaccionCambio`. Supports 100+ ISO 4217 currencies with configurable decimal precision and dual-source exchange rate synchronization.

### Mining Operations (13 models)
`Labor`, `FrenteTrabajo`, `Veta`, `Cuadrilla`, `HistorialIntegrantesCuadrilla`, `HistorialTurnoCuadrilla`, `CalendarioCuadrilla`, `SupervisorFrenteTrabajo`, `CruceVeta`, `OperacionDiaria`, `Alerta`, `ConfiguracionSupervisores`. `FrenteTrabajo` supports unlimited recursive depth via self-referential foreign key. `OperacionDiaria` captures full production data including five mineral assay grades.

---

## Key Modules

### Core (`apps/core`)
Foundation layer implementing multi-tenant isolation. `EmpresaMiddleware` intercepts every request, resolves the active company from the session, and makes it available throughout the request lifecycle. Includes the landing page, company selector, and the executive dashboard callback that aggregates KPIs across all modules.

### Authentication (`apps/autenticacion`)
Custom permission engine that operates independently of Django's built-in permission framework. `MinERPAdminSite` dynamically filters the admin sidebar based on each user's `PermisoModulo` records. Superusers bypass all checks. The `PermisosFilterHorizontalWidget` provides a visual drag-and-drop interface for permission assignment.

### Personnel (`apps/personal`)
Complete HR and payroll management for mining workforces. Handles non-standard labor regimes common in mining (e.g., 24 days on-site / 6 days rest). The projective dashboard calculates future cycle dates without storing them, using `get_ciclo_proyectado()` to forecast return dates. Payment alerts trigger 5 days before projected rest periods begin. Eight types of labor events modify payroll calculations: extra shifts, rest-day sales, bonuses, deductions, promotions, regime changes, return-date modifications, and additional cycles with half-pay logic.

### Finance (`apps/finanzas`)
Financial control system covering partner management, shareholding tracking, expense control with tax document classification, and automated penalty systems. The expense module includes a cost-benefit analyzer for mineral sales (`DetalleVenta`) with profitability categorization. Overpricing detection compares purchase prices against historical reference data and flags anomalies.

### Monetary (`apps/monetario`)
Multi-currency system supporting PEN (Peruvian Sol) and USD as primary operational currencies, with extensibility to any ISO 4217 currency. Exchange rates are sourced from external APIs with automatic failover. `TransaccionCambio` maintains a complete audit trail of currency conversions.

### Mining Operations (`apps/operacion_minera`)
The operational core of the system. Models the physical mining structure (labors, fronts, veins) and daily production activities. Crew management enforces composition rules and tracks shift rotations with automatic alerts when rotation thresholds are exceeded. Daily operations capture granular production data including tonnage, linear advance, vein potency, and five mineral grade measurements. Four specialized dashboards provide real-time analytics. PDF reports generate professional production summaries. The alert system uses Django signals to automatically create and resolve notifications based on operational conditions.

---

## Screenshots

| View | Description |
|------|-------------|
| ![Dashboard](screenshots/dashboard.png) | Executive dashboard with KPIs, production charts, and payment alerts |
| ![Payroll](screenshots/payroll.png) | Mining payroll calculation with regime-based computation |
| ![Personnel](screenshots/personnel.png) | Worker management with real-time status and cycle projection |
| ![Operations](screenshots/operations.png) | Daily mining operation logging with production metrics |
| ![Reports](screenshots/reports.png) | PDF production reports and financial compliance exports |
| ![Alerts](screenshots/alerts.png) | Automatic alert center for operational anomalies |
| ![Timeline](screenshots/timeline.png) | FullCalendar crew-front assignment timeline |
| ![Tree](screenshots/tree.png) | JSTree hierarchical work front navigation |

> Screenshots to be added.

---

## Deployment

MinERP is designed for deployment on Linux VPS environments with cPanel/WHM and Passenger WSGI. The included `deploy.sh` script automates the full deployment pipeline: code synchronization from Git, server-specific file preservation (.env, .htaccess), database migration execution, static file collection, and application restart.

A backup strategy template (`backup.sh.example`) provides automated daily database dumps and media file archival with 30-day rolling retention, suitable for cron scheduling.

Environment separation is handled through Django's settings module system -- `development.py` for local SQLite development, `production.py` for MySQL with credentials loaded from environment variables. No code changes are required between environments.

---

## Development Stats

| Metric | Value |
|---|---|
| Total commits (private repo) | 100+ |
| Languages | Python 87.6%, HTML 10.9%, Shell 1.5% |
| Django apps | 6 |
| Database models | 49 |
| Admin sidebar items | 50 |
| HTML templates | 16 (9 global + 7 module-level) |
| API endpoints | 10 |
| Documentation files | 14 |
| Database indexes | 40+ |
| Deployment scripts | 4 |

---

## License

**Proprietary. All rights reserved 2025 Jose Maria Nunez Cabrera.**

This project is shared as a portfolio showcase. The source code is provided for review purposes only. Commercial use, redistribution, or derivative works are not permitted without explicit written consent from the author.

---

## Contact

**Jose Maria Nunez Cabrera**
Technical Lead & Full-Stack Solutions Architect

| | |
|---|---|
| Company | XMA Corporation |
| Email | josemaria@xmacorporation.com |
| GitHub | [github.com/chemanc](https://github.com/chemanc) |
| LinkedIn | [linkedin.com/in/chemanc](https://linkedin.com/in/chemanc) |
| Location | Arequipa, Peru |

Interested in a custom ERP solution for your mining or industrial operations? Let's talk.
