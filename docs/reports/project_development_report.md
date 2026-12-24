# EMDS World Project Development Report

**Project:** EMDS World  
**Product type:** Computerized Maintenance Management System (CMMS)  
**Report date:** July 2026  

## 1. Executive summary

EMDS World was developed to centralize industrial maintenance activities that are often divided between spreadsheets, paper forms, messaging applications, and disconnected databases. The system gives administrators, maintenance managers, and field technicians one platform for managing equipment, preventive and corrective maintenance, spare parts, suppliers, planning, alerts, reports, and performance indicators.

The project began as **GMAO Connect** and evolved into **EMDS World**. During development, the team built a web application, REST API, mobile application, offline/local operation, cloud synchronization, security controls, reporting tools, IoT simulation, and Windows/Android release workflows. The latest work unified the product under the EMDS World identity, made English the only user-selectable language, improved performance and accessibility, strengthened production configuration, and expanded automated validation.

## 2. Why the project was created

Industrial maintenance teams need accurate information about machines, failures, planned work, spare parts, costs, and technician activity. Without a centralized system, common problems include:

- incomplete equipment histories;
- missed preventive maintenance;
- slow response to breakdowns;
- unavailable or overstocked spare parts;
- unclear technician assignments;
- paper checklists and signatures that are difficult to audit;
- limited visibility into OEE, MTBF, MTTR, downtime, and maintenance costs;
- inconsistent communication between managers and technicians;
- difficulty producing reliable operational reports.

EMDS World was created to solve these problems with a shared, traceable, role-based system that works on desktop browsers, phones, and local Windows installations.

## 3. Main objectives

The principal objectives were to:

1. Create a complete equipment register with technical, organizational, supplier, and lifecycle information.
2. Manage preventive, corrective, predictive, and urgent maintenance work orders.
3. Give technicians practical mobile checklists, measurements, photographs, and digital signatures.
4. Plan maintenance through weekly and annual schedules.
5. Track spare-parts stock and automatically respond to low-stock conditions.
6. Provide dashboards, reports, alerts, audit logs, and equipment history.
7. Support secure access according to user roles.
8. Operate locally when cloud connectivity is unavailable while allowing optional synchronization.
9. Produce deployable web, mobile, Docker, and Windows versions.
10. Establish a maintainable foundation for future AI, IoT, analytics, and multi-site capabilities.

## 4. Development history

### Phase 1: Initial complete CMMS application

The initial version established the core GMAO Connect application. It included the FastAPI backend, React frontend, SQLAlchemy models, authentication, equipment records, work orders, inventory, suppliers, dashboard, calendar, factory map, audit logs, and Docker configuration.

**Why:** A stable functional base was required before advanced automation or mobile features could be added.

### Phase 2: Security and operational hardening

Security and code-quality work added or improved JWT sessions, role-based access control, session revocation, optional two-factor authentication, IoT API keys, equipment health information, and mobile packaging.

**Why:** Maintenance information can affect production operations, so administrative actions, technician permissions, and authenticated sessions need clear controls and traceability.

### Phase 3: Interface customization and workflow refinement

The interface received theme and accent-palette work, clearer priority colors, richer work-order interactions, equipment views, and maintenance feedback.

**Why:** Industrial users need fast visual recognition of machine condition, work priority, and workflow state.

### Phase 4: Offline and cloud synchronization

The project added optional Supabase synchronization while keeping SQLite as the local authoritative database. Mobile user-experience fixes and frontend/backend cleanup were also completed.

**Why:** A factory or workshop must continue operating during unreliable internet access, but cloud replication remains useful for centralized access and recovery.

### Phase 5: Internationalization, followed by English-only simplification

French, English, Spanish, and German translation infrastructure was introduced for the web and mobile clients. The product requirement later changed to English only. The language selectors, browser detection, unused translation loading, and language-detector dependency were removed. English is now explicitly selected in both clients.

**Why:** Supporting one required language reduces interface complexity, translation maintenance, inconsistent labels, and user confusion.

### Phase 6: EMDS World rebranding

The product was renamed from GMAO Connect to **EMDS World**. The supplied company logo was prepared as a transparent application asset and integrated into:

- the web login screen;
- the application sidebar;
- browser and PWA metadata;
- the mobile login screen and Expo configuration;
- API titles and authentication issuer information;
- reports and primary documentation;
- Windows executable, shortcut, and launcher names.

Existing database filenames, environment variables, local-storage keys, and mobile bundle identifiers were intentionally preserved where changing them could break stored data, deployed environments, or application upgrades.

**Why:** Visible branding needed to be consistent without sacrificing backward compatibility.

### Phase 7: Production-readiness improvement

The latest work added:

- lazy loading for major React screens;
- a smaller initial JavaScript bundle;
- accessible loading feedback and control labels;
- reduced-motion support;
- clean frontend linting;
- a database-aware `/api/health` endpoint;
- Docker health checks for the API and PostgreSQL;
- mandatory production secret configuration;
- CI validation for backend tests, frontend lint/build, and Expo configuration;
- an updated branded Windows app-mode package.

**Why:** A functional prototype must be made observable, testable, secure, and efficient before dependable deployment.

## 5. Functional work completed

### Equipment management

- Detailed equipment records and lifecycle dates.
- Categories, departments, locations, production lines, suppliers, status, notes, and documentation.
- QR codes, barcodes, deep links, photography, and OCR simulation.
- Card and list views.
- Equipment history and health/timeline information.
- Bulk data import and annual planning import.

### Maintenance management

- Preventive, corrective, predictive, and urgent work orders.
- Priorities, statuses, assignments, planned dates, duration, and costs.
- Weekly calendar planning and drag-and-drop rescheduling.
- Annual week-based planning.
- Technician checklists with checkbox, numeric, pass/fail, and signature fields.
- Manual breakdown declarations from equipment records.
- Work-order closure reports and digital signatures.

### Inventory and purchasing

- Spare-parts catalogue and compatible-equipment links.
- Minimum/maximum stock levels and storage locations.
- Stock updates and consumption tracking.
- Supplier records and purchase history.
- Purchase orders and automatic low-stock response.

### Monitoring and reporting

- KPI dashboard including availability, OEE, MTBF, MTTR, cost, and maintenance distribution.
- Interactive factory map.
- IoT telemetry simulation and automatic urgent-work creation.
- In-app notifications and optional email notifications.
- Administrative audit log.
- Excel, CSV, and PDF reports for equipment, maintenance, technicians, parts, downtime, costs, and failures.

### Mobile capabilities

- Role-based mobile session.
- Work-order execution in the field.
- QR scanning and camera permission.
- Touch signature support.
- Mobile access to equipment, inventory, suppliers, factory map, and audit information.
- EMDS World branding and English-only configuration.

## 6. Technology used and why

| Layer | Technology | Reason for selection |
|---|---|---|
| Web client | React 19 and TypeScript | Component-based UI, strong typing, maintainability, and modern browser support. |
| Web build | Vite | Fast development server and optimized production builds. |
| Styling | Vanilla CSS with design tokens | Full visual control without a heavy UI framework. |
| Translation | i18next/react-i18next | Structured interface copy; retained for clean English resource management. |
| Mobile | React Native with Expo | Shared JavaScript skills, Android/iOS support, QR scanning, and practical build tooling. |
| Backend | FastAPI | Typed Python APIs, automatic OpenAPI/Swagger documentation, and strong performance. |
| Validation | Pydantic | Reliable request/response schemas and API validation. |
| Database access | SQLAlchemy | Supports both SQLite and PostgreSQL through one ORM layer. |
| Local database | SQLite | Simple offline-first deployment and Windows portability. |
| Production database | PostgreSQL | Better concurrency, reliability, and centralized deployment. |
| Cloud mirror | Supabase | Optional remote synchronization without making internet access mandatory. |
| Authentication | OAuth2/JWT, PBKDF2, optional TOTP 2FA | Stateless API authentication, secure password hashing, sessions, and additional protection. |
| Reports | OpenPyXL and ReportLab | Native Excel and PDF generation. |
| Packaging | Docker, PyInstaller, Expo/EAS | Web/server containers, standalone Windows use, and Android/iOS releases. |
| Quality | Pytest, oxlint, TypeScript, GitHub Actions | Automated regression detection and repeatable builds. |

## 7. Architecture and implementation approach

The system uses a client-server architecture:

```text
Web browser / Mobile app
          |
       REST/JWT
          |
   FastAPI backend
          |
 SQLAlchemy data layer
      /          \
 SQLite        PostgreSQL
 local-first   centralized
          |
 Optional Supabase mirror
```

The backend is divided into models, Pydantic schemas, CRUD/business logic, routers, and core services. This separation makes domain features easier to test and change. The frontend is divided into domain screens and shared services. Major screens are dynamically imported so users download them only when needed.

The application also supports two important deployment modes:

- **Connected mode:** clients call the FastAPI REST API and use centralized data.
- **Local/offline-friendly mode:** SQLite and local mock behavior allow demonstrations and essential local operation without permanent internet access.

## 8. How the work was performed

The project was improved iteratively rather than rewritten. Each stage followed the same practical process:

1. Inspect the existing repository, data model, UI, and release configuration.
2. Identify the highest-risk compatibility constraints.
3. Make scoped code and asset changes.
4. Preserve existing user data and deployment identifiers.
5. Run linting, compilation, tests, configuration validation, and production builds.
6. Update release tooling and documentation.

The rebranding used the supplied EMDS World logo as the authoritative design. An application-ready transparent PNG was created and copied into both web and mobile asset directories. Code references replaced the previous generic gear and letter icons.

## 9. Verification performed

The latest validation produced the following results:

- Frontend lint: passed with no warnings.
- TypeScript and Vite production build: passed.
- Frontend code splitting: confirmed through separate screen bundles.
- Backend test suite: 2 tests passed, including API root and database health checks.
- Expo configuration: validated successfully for EMDS World.
- Docker Compose configuration: validated successfully.
- Windows app-mode release: generated successfully as `EMDS World.lnk`.

## 10. Current strengths

- Broad CMMS functional coverage in one repository.
- Web, mobile, local Windows, and container deployment options.
- Local-first database design with optional cloud synchronization.
- Real role-based access and auditable actions.
- Rich equipment and maintenance workflows.
- Useful reporting and industrial KPI coverage.
- Consistent EMDS World identity.
- Automated build and test checks.
- Compatibility-conscious upgrade strategy.

## 11. Current limitations and technical debt

The system is substantially developed, but several areas should continue to improve:

- Some seeded business data and internal canonical workflow values remain in French for compatibility. The interface translates known values, but a future database migration could standardize canonical codes independently of display text.
- Backend test coverage is still small compared with the number of endpoints.
- FastAPI startup currently uses the deprecated `on_event` mechanism and should migrate to lifespan handlers.
- Expo SDK 48 and React Native 0.71 are old and should be upgraded carefully.
- Real OCR, predictive maintenance, and AI analysis are simulated or optional rather than production machine-learning services.
- Email requires production SMTP configuration.
- Supabase synchronization needs deployment-specific credentials, monitoring, and conflict-resolution policy.
- PostgreSQL backup and disaster-recovery procedures depend on the target infrastructure.
- The mobile bundle identifiers retain the previous `gmao` identifier to protect update compatibility.
- A formal Alembic migration process should replace lightweight runtime schema patches.

## 12. Recommended future additions

### Highest priority

1. **Expand automated testing**
   - Authentication and permissions tests.
   - Equipment/work-order CRUD tests.
   - Stock and purchasing workflow tests.
   - End-to-end browser tests for login, planning, execution, and closure.
   - Mobile component and navigation tests.

2. **Formal database migrations**
   - Adopt Alembic for every schema change.
   - Introduce language-neutral status and type codes.
   - Provide tested SQLite-to-PostgreSQL migration procedures.

3. **Upgrade the mobile platform**
   - Move to a supported Expo SDK and React Native version.
   - Add proper adaptive Android and iOS icon variants.
   - Add offline action queues and synchronization conflict handling.

4. **Production operations**
   - HTTPS and final domain configuration.
   - Secret manager integration.
   - SMTP delivery.
   - Sentry alerts and structured log collection.
   - Automated PostgreSQL backups and restore drills.

### Functional extensions

- Multi-site and multi-company support.
- Supplier portal for quotations and delivery status.
- Approval workflows for expensive repairs and purchases.
- NFC equipment identification.
- GPS/geofenced field interventions.
- SMS, WhatsApp, Teams, or email escalation rules.
- Real-time WebSocket notification center across all screens.
- Custom dashboard and report builder.
- Labor timesheets and technician workload optimization.
- Warranty claim tracking.
- Calibration and regulatory-compliance modules.
- Energy monitoring and environmental reporting.

### Advanced intelligence

- Real OCR for equipment plates, invoices, and maintenance documents.
- Failure prediction trained on telemetry and work-order history.
- Automatic diagnosis suggestions based on symptoms and past repairs.
- Intelligent spare-parts demand forecasting.
- Natural-language search and report generation.
- An EMDS World maintenance assistant using approved company manuals and equipment documents.

## 13. Proposed roadmap

### Short term

- Increase backend and end-to-end test coverage.
- Upgrade documentation to consistent English and UTF-8 encoding.
- Configure real SMTP, HTTPS, secrets, and monitoring.
- Standardize database migrations.

### Medium term

- Upgrade Expo/React Native.
- Implement robust native offline synchronization.
- Deploy PostgreSQL and validate backup/restore.
- Add multi-site support and advanced approvals.

### Long term

- Connect real industrial sensors and gateways.
- Introduce predictive analytics and AI assistance.
- Add supplier/customer portals and enterprise integrations.
- Establish formal SLA, disaster recovery, security review, and compliance processes.

## 14. Conclusion

EMDS World has progressed from a complete CMMS prototype into a multi-platform, branded, local-first maintenance management product with security, reporting, mobile workflows, optional cloud synchronization, and repeatable release validation. The project already covers the main operational lifecycle from equipment registration and planning to execution, inventory, reporting, and audit.

The next stage should focus less on adding isolated screens and more on reliability at scale: broader automated testing, formal migrations, supported mobile dependencies, production monitoring, resilient synchronization, and real integrations. Those improvements would position EMDS World for dependable factory deployment and future intelligent maintenance capabilities.
