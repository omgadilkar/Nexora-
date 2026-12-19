# NEXORA — Engineering Development Log

This log tracks architectural decisions, technical specifications, and development milestones across the project lifecycle.

---

## 🗓️ Sprint 1: Requirements, System Architecture & Repository Setup

### Session 1: Project Kickoff, PRD Review & Formal SRS Specification
- **Date**: November 20, 2026
- **Status**: Completed

#### Objectives & Work Completed:
1. **Product Requirements Analysis**:
   - Analyzed core operational workflows for the NEXORA Education ERP system.
   - Defined role boundaries and permissions for four core user groups: Administrators, Faculty/Staff, Students, and Parents.
2. **Software Requirements Specification (SRS)**:
   - Authored the formal IEEE 830-compliant SRS document (`docs/SRS.md`).
   - Defined functional requirements across 8 core modules:
     - Authentication & Role-Based Access Control (RBAC)
     - Institutional & Academic Structure
     - Student & Staff Lifecycle Management
     - Daily Attendance Engine (<75% threshold alerts)
     - Assignments & Submissions
     - Examinations & Gradebook
     - Fee Ledger & Receipt Generation
     - Reporting & Dashboard Analytics
   - Established non-functional requirements (security, latency benchmarks, data integrity).
3. **Repository Architecture**:
   - Structured multi-tier repository layout (`/docs`, `/backend`, `/web`, `/mobile`).
   - Configured `.gitignore` covering Python, Node.js, Flutter, and environment configurations.
   - Initialized Git version control.

#### Key Architectural Decisions:
- **Architecture**: Decoupled Tri-Tier architecture with FastAPI as the centralized API gateway serving both React Web ERP and Flutter Mobile clients.
- **Persistence**: Relational PostgreSQL database managed via SQLAlchemy 2.0 ORM with Alembic migration tracking.

#### Deliverables & Milestones:
- Published IEEE 830 SRS Document (`docs/SRS.md`).
- Clean repository baseline initialized with version control.

#### Next Session:
- Relational Database Schema Design (ER Diagram) with entity relationships, foreign keys, and indexing strategy.

---

### Session 2: Relational Database Schema & Entity-Relationship (ER) Architecture
- **Date**: November 23, 2026
- **Status**: Completed

#### Objectives & Work Completed:
1. **Third Normal Form (3NF) Relational Modeling**:
   - Designed 14 normalized database tables across 6 functional domains:
     - Identity & Access Management: `roles`, `users`
     - Academic Hierarchy: `academic_years`, `classes`, `sections`, `subjects`, `teacher_subject_allocations`
     - Profiles: `student_profiles`, `staff_profiles`
     - Scheduling & Daily Attendance: `timetable_slots`, `attendance_sessions`, `attendance_records`
     - Evaluations: `examinations`, `exam_schedules`, `exam_results`
     - Finance: `fee_structures`, `student_fees`, `fee_payments`
2. **Visual ER Diagram & Data Dictionary**:
   - Built a comprehensive Mermaid Entity-Relationship diagram illustrating table linkages and Crow's foot cardinality (`docs/DATABASE_DESIGN.md`).
   - Documented explicit column data types, nullability, constraints, primary keys, and foreign keys.
3. **Data Integrity & Indexing Strategy**:
   - Implemented cascading rules: `ON DELETE CASCADE` for tightly bound dependent records (attendance records), and `ON DELETE RESTRICT` for financial and historical student entities.
   - Designed composite indexes for high-frequency queries (e.g., student attendance history, fee balances, and timetable schedules) to achieve sub-150ms latency.

#### Key Architectural Decisions:
- **Decoupled Auth & Profiles**: Kept authentication credentials in `users` isolated from demographic data in `student_profiles` and `staff_profiles` to prevent schema bloat and adhere to 3NF.
- **Two-Tier Attendance Model**: Modeled attendance via `attendance_sessions` and `attendance_records` to eliminate data redundancy across class rosters.
- **Financial Audit Safety**: Implemented immutable payment logs (`fee_payments`) with unique alphanumeric receipt numbers.

#### Deliverables & Milestones:
- Published Database Specification & Visual ER Architecture (`docs/DATABASE_DESIGN.md`).
- Updated project documentation index (`README.md`).

#### Next Session (Session 3):
- Backend Foundation: Setup FastAPI application structure, virtual environment, `requirements.txt`, and Pydantic configuration (`.env`).

---

### Session 3: Backend Application Scaffolding & FastAPI Engine Setup
- **Date**: November 23, 2026
- **Status**: Completed

#### Objectives & Work Completed:
1. **Backend Directory Structure**:
   - Structured decoupled enterprise folder architecture under `/backend`:
     - `app/core/config.py`: Centralized environment loader using Pydantic Settings (`BaseSettings`).
     - `app/api/v1/`: Versioned routing gateway with modular sub-routers.
     - `app/main.py`: ASGI application entrypoint with CORS middleware support.
     - `backend/tests/`: Automated unit testing suite with Pytest and Starlette TestClient.
2. **Environment & Security Configuration**:
   - Implemented `.env.example` template and local `.env` configuration.
   - Configured cross-origin resource sharing (CORS) allowing communication from React Web (`localhost:5173`) and Flutter Mobile clients.
3. **Automated Unit Testing & Verification**:
   - Implemented `test_health.py` validating the root endpoint (`/`) and system status endpoint (`/api/v1/health/`).
   - All tests passing with 100% success rate (0.43s).

#### Key Architectural Decisions:
- **Pydantic v2 Settings Management**: All secrets and environment variables are strictly validated and loaded through `pydantic-settings`.
- **API Versioning**: Enforced `/api/v1` namespace across all domain routers to ensure backward compatibility as the mobile app evolves.

#### Deliverables & Milestones:
- Working FastAPI application skeleton with automatic Swagger (`/docs`) and Redoc (`/redoc`) generation.
- Passing unit test suite (`pytest backend/tests`).

#### Next Session (Session 4):
- Database Connection & Base ORM Model: Setup SQLAlchemy 2.0 database engine, session factory (`get_db`), Alembic migration environment, and base audit model (`created_at`, `updated_at`).

---

### Session 4: Database Connection Engine & SQLAlchemy 2.0 Base Model
- **Date**: November 23, 2026
- **Status**: Completed

#### Objectives & Work Completed:
1. **Database Session Manager (`backend/app/db/session.py`)**:
   - Created SQLAlchemy database engine connected via `DATABASE_URL`.
   - Built session factory (`SessionLocal`) and FastAPI dependency (`get_db`) that provides a transactional database session per request and cleanly closes it afterwards.
2. **Base Declarative Model (`backend/app/db/base_class.py`)**:
   - Defined custom `Base` class using modern SQLAlchemy 2.0 `DeclarativeBase`.
   - Added automatic table naming logic (converts `StudentProfile` class into `student_profiles` table).
   - Added audit columns (`created_at` and `updated_at`) automatically inherited by all future tables.
3. **Automated Testing (`backend/tests/test_db.py`)**:
   - Wrote unit tests verifying engine connectivity, table name generation, and session lifecycle.
   - All 5 test cases passing (100% success rate).

#### Key Architectural Decisions:
- **Automatic Lifecycle Management**: Using FastAPI's `yield` dependency pattern in `get_db()` guarantees zero connection leaks even if an endpoint raises an unhandled exception.
- **Unified Base Class**: Standardized timestamp fields across all tables ensure consistent auditing across academic and financial records.

#### Deliverables & Milestones:
- Working database connection engine and declarative base model.
- 5/5 automated unit tests passing.

#### Next Session (Session 5):
- Alembic Database Migrations: Configure Alembic, generate the initial migration script, and create the database initialization seed script.

---

### Session 5: Alembic Database Migration Framework & Sprint 1 Completion
- **Date**: November 24, 2026
- **Status**: Completed (Sprint 1 Milestone Achieved)

#### Objectives & Work Completed:
1. **Alembic Migration Environment Setup**:
   - Initialized migration tracking engine (`backend/alembic/` and `backend/alembic.ini`).
   - Configured `alembic/env.py` to dynamically load `DATABASE_URL` from application settings and bind to `Base.metadata` for automated schema diffing.
   - Configured SQLite batch mode (`render_as_batch=True`) for cross-database migration compatibility.
2. **Database Initialization Helper (`backend/app/db/init_db.py`)**:
   - Implemented `init_db()` to create and seed initial tables for automated testing and sandbox environments.
3. **Automated Testing & Sprint 1 Verification**:
   - Authored `backend/tests/test_alembic.py` verifying Alembic configuration loading and table creation lifecycle.
   - All 7 test cases across database, migrations, and health endpoints passed successfully (1.38s).

#### Sprint 1 Summary (Week 1 Achieved):
- ✅ IEEE 830 Software Requirements Specification (`docs/SRS.md`).
- ✅ 3NF Relational Database Schema & Visual ER Diagram (`docs/DATABASE_DESIGN.md`).
- ✅ Modular FastAPI Application Structure with CORS and Live Swagger Documentation.
- ✅ SQLAlchemy 2.0 Database Session Manager with automatic lifecycle closing.
- ✅ Alembic Migration Framework for version-controlled database evolutions.

#### Next Session (Sprint 2, Session 6 - Week 2 Kickoff):
- Identity & User Models: Define SQLAlchemy models for `User` and `Role`, implement password hashing via bcrypt, and create registration/login Pydantic validation schemas.

---

## 🗓️ Sprint 2: Identity, Authentication & Role-Based Access Control

### Session 6: User & Role Database Models + Bcrypt Password Security
- **Date**: November 24, 2026
- **Status**: Completed

#### Objectives & Work Completed:
1. **Password Hashing & Security Engine (`backend/app/core/security.py`)**:
   - Implemented `verify_password()` and `get_password_hash()` utilizing bcrypt algorithm with adaptive work factors.
   - Enforced rule that plaintext passwords must never be stored in the database or exposed via logs.
2. **Database Models for Identity (`backend/app/models/`)**:
   - `Role` model: Defines system roles (`ADMIN`, `TEACHER`, `STUDENT`, `PARENT`).
   - `User` model: Stores credentials, names, contact numbers, active status, and links to `role_id` via foreign key.
   - Mapped bidirectional relationship between `Role` and `User`.
3. **Data Transfer Validation Schemas (`backend/app/schemas/user.py`)**:
   - Implemented Pydantic models for request validation (`UserCreate`) and sanitized output (`UserRead`) that strictly prevents leaking password hashes over the API.
4. **Automated Unit Testing (`backend/tests/test_user_model.py`)**:
   - Wrote unit tests verifying bcrypt hashing, user creation in the database, role relationships, and schema validation.
   - All 9 unit tests passing (100% success rate).

#### Key Architectural Decisions:
- **Zero-Exposure Policy**: Kept `hashed_password` completely excluded from all client-facing Pydantic DTOs (`UserRead`).
- **Normalized Roles**: Standardized system roles into an independent relational table rather than hardcoded string enums to support future custom institutional permissions.

#### Deliverables & Milestones:
- Operational `User` and `Role` database models with bcrypt hashing utilities.
- 9 passing automated unit tests.

#### Next Session (Session 7):
- JWT Security Utilities: Implement JWT Access Token creation with expiration timestamps, token decoding, and signature verification.

---

### Session 7: JWT (JSON Web Token) Security Framework
- **Date**: November 25, 2026
- **Status**: Completed

#### Objectives & Work Completed:
1. **Cryptographic Token Generator (`backend/app/core/security.py`)**:
   - Implemented `create_access_token()` stamping user ID (`sub`), role scope (`role`), issued-at (`iat`), and expiration (`exp`) signed via HS256 algorithm.
   - Implemented `decode_access_token()` providing cryptographic signature validation against application `SECRET_KEY`.
2. **Authentication DTO Schemas (`backend/app/schemas/token.py`)**:
   - Modeled `Token` (Bearer token response model for React/Flutter clients) and `TokenPayload` for internal token inspection.
3. **Automated Unit Testing (`backend/tests/test_jwt.py`)**:
   - Wrote comprehensive test cases covering valid token issuance, decoding integrity, forged/tampered signature rejection, and expired token detection.
   - All 12 unit tests passing (100% success rate).

#### Key Architectural Decisions:
- **Stateless Authentication**: Using self-contained JWT tokens eliminates the need for expensive database lookups on every single authenticated HTTP request.
- **Embedded Role Scopes**: Embedding user role (`ADMIN`, `TEACHER`, etc.) inside the cryptographically signed JWT payload allows instant permission checks without extra database queries.

#### Deliverables & Milestones:
- Operational JWT access token creation and decoding framework.
- 12 passing unit tests across database, models, and authentication security.

#### Next Session (Session 8):
- User Login API Endpoint: Implement `POST /api/v1/auth/login` endpoint accepting credentials, validating password with bcrypt, and issuing JWT tokens.

---

### Session 8: Authentication Endpoint (`/api/v1/auth/login`)
- **Date**: November 26, 2026
- **Status**: Completed

#### Objectives & Work Completed:
1. **OAuth2 Password Login Endpoint (`backend/app/api/v1/endpoints/auth.py`)**:
   - Implemented `POST /api/v1/auth/login` accepting OAuth2 standard credentials (`username` as email and `password`).
   - Validated email existence and bcrypt password hash verification.
   - Enforced account status check preventing inactive users from authenticating.
   - Returned signed JWT access token formatted as a standard Bearer token.
2. **API Routing Gateway Integration (`backend/app/api/v1/api.py`)**:
   - Registered `auth.router` under `/api/v1/auth` with OpenAPI tag `"Authentication"`.
3. **Automated Unit Testing (`backend/tests/test_auth_login.py`)**:
   - Tested 4 authentication scenarios: successful login with token verification, incorrect password rejection, non-existent user handling, and inactive account blocking.
   - All 16 unit tests passing (100% success rate).

#### Key Architectural Decisions:
- **Standardized OAuth2 Password Flow**: Utilizing `OAuth2PasswordRequestForm` ensures seamless compatibility with Swagger UI's interactive "Authorize" lock and client HTTP libraries.
- **Ambiguous Error Messages**: Used uniform `"Incorrect email or password"` error message for both non-existent users and wrong passwords to protect against user enumeration attacks.

#### Deliverables & Milestones:
- Operational `/api/v1/auth/login` API endpoint.
- 16 passing automated unit tests across database, models, JWT, and authentication.

#### Next Session (Session 9):
- Role-Based Access Control (RBAC) & Route Protection: Implement `get_current_user` and role-checker dependencies (`require_role(["ADMIN"])`) to secure endpoints.

---

### Session 9: Role-Based Access Control (RBAC) & Route Protection
- **Date**: November 26, 2026
- **Status**: Completed

#### Objectives & Work Completed:
1. **Authentication & Identity Dependency (`backend/app/api/deps.py`)**:
   - Implemented `get_current_user` dependency extracting and cryptographically verifying Bearer JWT tokens from HTTP Authorization headers.
   - Enforced database user existence check and account active state verification.
2. **Role-Based Access Control Factory (`require_role`)**:
   - Implemented higher-order dependency `require_role(allowed_roles)` providing strict authorization gates.
   - Returns HTTP 403 Forbidden if a user attempts to access resources outside their permitted role scopes.
3. **Protected API Endpoints (`backend/app/api/v1/endpoints/auth.py`)**:
   - Implemented `GET /api/v1/auth/me` returning sanitized profile info for the currently logged-in user.
   - Implemented `GET /api/v1/auth/admin-only` demonstrating role restriction.
4. **Automated Unit Testing (`backend/tests/test_rbac.py`)**:
   - Tested 4 security scenarios: authenticated profile retrieval (200), unauthenticated rejection (401), admin access granting (200), and unauthorized role blockage (403 Forbidden).
   - All 20 unit tests passing (100% success rate).

#### Key Architectural Decisions:
- **FastAPI Dependency Injection**: Using reusable dependencies (`Depends(get_current_user)`) ensures route protection is declarative, clean, and impossible to bypass.
- **Principle of Least Privilege**: Users are granted access only to routes matching their explicit role enum, protecting sensitive management and financial data from students/parents.

#### Deliverables & Milestones:
- Operational security dependencies (`get_current_user`, `require_role`) and protected routes.
- 20 passing unit tests across database, models, JWT, login, and RBAC.

#### Next Session (Session 10 - Week 2 Milestone):
- Database Seeding & Week 2 Completion: Create automated database seed script (`seed_data.py`) populating initial Admin, Teacher, and Student accounts, and finalize Week 2 testing.

---

### Session 10: Database Seeding & Sprint 2 Completion
- **Date**: November 26, 2026
- **Status**: Completed (Sprint 2 Milestone Achieved)

#### Objectives & Work Completed:
1. **Automated Database Seeding (`backend/app/db/seed_data.py`)**:
   - Implemented automated seeder creating all 4 system roles: `ADMIN`, `TEACHER`, `STUDENT`, and `PARENT`.
   - Created default starter accounts with pre-hashed bcrypt credentials:
     - Admin: `admin@nexora.internal` / `AdminPassword123!`
     - Teacher: `teacher@nexora.internal` / `TeacherPassword123!`
     - Student: `student@nexora.internal` / `StudentPassword123!`
     - Parent: `parent@nexora.internal` / `ParentPassword123!`
   - Added CLI execution block allowing developers to seed any database with `python -m app.db.seed_data`.
2. **Database Initialization Integration (`backend/app/db/init_db.py`)**:
   - Integrated seeder into `init_db()` ensuring all test runners and fresh development sandboxes start with valid accounts.
3. **Automated Unit Testing (`backend/tests/test_seed.py`)**:
   - Verified role seeding, user account creation, and live login authentication for Admin and Student profiles.
   - All 24 unit tests across the entire application passing (100% success rate).

#### Sprint 2 Summary (Week 2 Achieved):
- ✅ User & Role relational models with Foreign Key constraints (`roles`, `users`).
- ✅ Adaptive password hashing using industry-standard bcrypt.
- ✅ Stateless JSON Web Token (JWT) engine with cryptographic signing & validation.
- ✅ OAuth2-compatible User Login API endpoint (`POST /api/v1/auth/login`).
- ✅ Role-Based Access Control dependencies (`get_current_user`, `require_role`) and protected routes.
- ✅ Database seeder creating standard roles and starter credentials.

#### Next Session (Sprint 3, Session 11 - Week 3 Kickoff):
- Institutional Structure APIs: Build database models and CRUD endpoints for Academic Years, Classes, and Sections (`/api/v1/academics/classes`).

---

## 🗓️ Sprint 3: Institutional Structure, Student & Staff Management

### Session 11: Academic Hierarchy Models & Endpoints (Academic Years, Classes, Sections)
- **Date**: December 3, 2026
- **Status**: Completed

#### Objectives & Work Completed:
1. **Academic Hierarchy ORM Models (`backend/app/models/academics.py`)**:
   - Modeled `AcademicYear`, `SchoolClass`, and `Section` with foreign key relationships and `ON DELETE RESTRICT` integrity protection.
   - Enforced composite uniqueness constraints (`uq_class_year_name`, `uq_section_class_name`) preventing duplicate class or section names within the same scope.
   - Registered new models in `app/db/base.py` and `app/models/__init__.py`.
2. **Validation Schemas (`backend/app/schemas/academics.py`)**:
   - Created Pydantic v2 request/response DTOs with model validation ensuring `end_date > start_date` for academic calendars.
3. **RBAC-Protected API Endpoints (`backend/app/api/v1/endpoints/academics.py`)**:
   - Built `POST/GET/PATCH /api/v1/academics/academic-years` (ensuring only one active `is_current` year at a time).
   - Built `POST/GET /api/v1/academics/classes` and `POST/GET /api/v1/academics/sections` with query filters (`academic_year_id`, `class_id`).
   - Enforced `require_role(["ADMIN"])` on creation/updates while permitting authenticated users to read structure.
4. **Automated Unit Testing (`backend/tests/test_academics.py`)**:
   - Tested role enforcement (403 for students on create), full academic hierarchy creation, duplicate prevention, invalid date rejection (422), and filtered queries.
   - All 27 unit tests passing (100% success rate).

#### Key Architectural Decisions:
- **Restrictive Deletion**: Used `ondelete="RESTRICT"` on `academic_years -> classes -> sections` so populated academic tiers cannot be accidentally wiped.
- **Single Active Calendar**: Automatically resets `is_current` on prior academic years when a new active calendar is designated.

#### Deliverables & Milestones:
- Operational Academic Hierarchy APIs under `/api/v1/academics`.
- 27 passing automated unit tests across the application.

#### Next Session (Session 12):
- Subjects & Teacher-Subject Allocations: Implement `Subject` and `TeacherAllocation` models and endpoints linking faculty to class sections and subjects.

---

### Session 12: Subjects & Teacher-Subject Allocations
- **Date**: December 17, 2026
- **Status**: Completed

#### Objectives & Work Completed:
1. **Curriculum & Allocation Models (`backend/app/models/academics.py`)**:
   - Implemented `Subject` model scoped to `SchoolClass` with unique `(class_id, code)` constraint.
   - Implemented `TeacherAllocation` model linking `StaffProfile`, `Subject`, and `Section` with composite uniqueness validation.
2. **Academic APIs (`backend/app/api/v1/endpoints/academics.py`)**:
   - Built `POST/GET /api/v1/academics/subjects` and `POST/GET /api/v1/academics/allocations`.
   - Enforced domain validation verifying that allocated subjects belong to the target section's class.

---

### Sessions 13–14: Student Lifecycle, Search, Filtering & Pagination
- **Date**: December 17, 2026
- **Status**: Completed

#### Objectives & Work Completed:
1. **Student Profile Registry (`backend/app/models/profiles.py`, `backend/app/schemas/profiles.py`)**:
   - Implemented `StudentProfile` linking authentication identity (`users`) to academic enrollment (`sections`) with guardian contacts and unique enrollment numbers.
2. **Student Management Endpoints (`backend/app/api/v1/endpoints/students.py`)**:
   - Atomic enrollment (`POST /api/v1/students/`) creating both user credentials and student profile in a single database transaction.
   - Paginated search (`GET /api/v1/students/?search=&class_id=&section_id=&skip=&limit=`) filtering across names, emails, and roll numbers.
   - Self-service profile access (`GET /api/v1/students/{id}`) and soft-deactivation (`DELETE /api/v1/students/{id}`).

---

### Session 15: Staff / Faculty Directory & Sprint 3 Completion
- **Date**: December 17, 2026
- **Status**: Completed (Sprint 3 Milestone Achieved)

#### Objectives & Work Completed:
1. **Staff Profile Registry & APIs (`backend/app/api/v1/endpoints/staff.py`)**:
   - Built `StaffProfile` model and `/api/v1/staff` endpoints with department filtering, search, pagination, and Admin-restricted onboarding.
2. **Expanded Database Seeder (`backend/app/db/seed_data.py`)**:
   - Extended seeder to provision default Academic Year (`2026-2027`), `Grade 10 - A`, `Physics (PHY-101)`, default teacher & student profiles, and initial faculty allocation.
3. **Automated Testing (`backend/tests/test_profiles_and_subjects.py`)**:
   - Verified subjects, teacher allocations, student enrollment, search, pagination, RBAC boundaries, and staff directory filters.

#### Sprint 3 Summary (Week 3 Achieved):
- ✅ Full Institutional Hierarchy (`AcademicYear` -> `SchoolClass` -> `Section` -> `Subject`).
- ✅ Faculty Directory (`StaffProfile`) & Teacher-Subject-Section Allocations.
- ✅ Student Enrollment, Search, Filtering, Pagination & Self-Profile RBAC.

#### Next Sprint (Sprint 4, Sessions 16–20 - Week 4):
- Class Timetable & Daily Attendance Engine (`timetable_slots`, `attendance_sessions`, `attendance_records`, percentage calculation, and <75% At-Risk alerts).

---

## 🗓️ Sprint 4: Class Timetable & Daily Attendance Engine

### Sessions 16–17: Weekly Class Timetable & Conflict Detection
- **Date**: December 18, 2026
- **Status**: Completed

#### Objectives & Work Completed:
1. **Timetable ORM & Validation (`backend/app/models/operations.py`, `backend/app/schemas/operations.py`)**:
   - Modeled `TimetableSlot` connecting `Section`, `Subject`, `StaffProfile`, `day_of_week`, `start_time`, `end_time`, and `room_number`.
   - Enforced `end_time > start_time` validation in Pydantic schemas.
2. **Conflict-Free Scheduling API (`backend/app/api/v1/endpoints/timetable.py`)**:
   - Implemented `POST /api/v1/timetable/` with automatic double-booking checks for both class sections and teachers.
   - Built `GET /api/v1/timetable/section/{section_id}` and `GET /api/v1/timetable/teacher/{staff_id}` ordered chronologically by weekday and period time.

---

### Sessions 18–20: Daily Attendance Engine, Analytics & Sprint 4 Completion
- **Date**: December 18, 2026
- **Status**: Completed (Sprint 4 Milestone Achieved)

#### Objectives & Work Completed:
1. **Two-Tier Attendance Models (`backend/app/models/operations.py`)**:
   - Implemented `AttendanceSession` (unique per section, date, and period) and `AttendanceRecord` (`PRESENT`, `ABSENT`, `LATE`, `EXCUSED`) with `ON DELETE CASCADE`.
2. **Batch Attendance & Analytics APIs (`backend/app/api/v1/endpoints/attendance.py`)**:
   - Built `POST /api/v1/attendance/mark` for atomic class-wide roll call submission with duplicate-session and section-membership validation.
   - Built `GET /api/v1/attendance/sessions` with section and date-range filters.
   - Built `GET /api/v1/attendance/student-summary/{student_id}` computing cumulative attendance percentages and automatic at-risk status.
   - Built `GET /api/v1/attendance/at-risk` surfacing students falling below the 75% attendance threshold.
3. **Automated Testing (`backend/tests/test_week4_operations.py`)**:
   - Verified timetable conflict rejection, batch attendance logging, duplicate roll-call rejection, percentage calculation, and at-risk flagging.

#### Sprint 4 Summary (Week 4 Achieved):
- ✅ Conflict-aware Weekly Class & Teacher Timetable APIs.
- ✅ Batch Attendance Engine with duplicate-session protection.
- ✅ Real-time Attendance Percentage & `<75%` At-Risk Student Analytics.

#### Next Sprint (Sprint 5, Sessions 21–25 - Week 5):
- Examinations, Report Card Generator & Student Fee Ledger (`examinations`, `exam_schedules`, `exam_results`, `fee_structures`, `student_fees`, `fee_payments`).

---

## 🗓️ Sprint 5: Examinations, Report Cards & Financial Fee Ledger

### Sessions 21–23: Examination Scheduling, Batch Grading & Report Cards
- **Date**: December 18, 2026
- **Status**: Completed

#### Objectives & Work Completed:
1. **Examination Models & Validation (`backend/app/models/exams.py`, `backend/app/schemas/exams.py`)**:
   - Modeled `Examination`, `ExamSchedule` (with `maximum_marks` and `passing_marks` boundaries), and `ExamResult`.
2. **Grading & Report Card APIs (`backend/app/api/v1/endpoints/exams.py`)**:
   - Implemented `POST/GET /api/v1/exams/` and `POST/GET /api/v1/exams/schedules`.
   - Implemented `POST /api/v1/exams/marks/batch` enabling teachers to enter/upsert scores while preventing marks exceeding `maximum_marks` and auto-computing letter grades (`A+` through `F`).
   - Built `GET /api/v1/exams/report-card/{student_id}` dynamically calculating total marks, percentage, 4.0-scale GPA, and PASS/FAIL evaluation.

---

### Sessions 24–25: Fee Invoicing, Payment Receipts & Month 1 Backend Milestone
- **Date**: December 18, 2026
- **Status**: Completed (Sprint 5 & Backend Core Milestone Achieved)

#### Objectives & Work Completed:
1. **Financial Ledger Models (`backend/app/models/fees.py`, `backend/app/schemas/fees.py`)**:
   - Implemented `FeeStructure`, `StudentFee` (tracking discounts, net payable, and `PENDING`/`PARTIAL`/`PAID` states), and `FeePayment`.
2. **Fee Operations & Receipt Engine (`backend/app/api/v1/endpoints/fees.py`)**:
   - Built `POST/GET /api/v1/fees/structures` and bulk/single `POST /api/v1/fees/assign`.
   - Built `POST /api/v1/fees/payments` validating against remaining balances, updating invoice status (`PARTIAL`/`PAID`), and issuing sequential receipts (`REC-YYYY-XXXX`).
   - Built `GET /api/v1/fees/student-dues/{student_id}` and `GET /api/v1/fees/summary`.
3. **Executive KPI Aggregator (`backend/app/api/v1/endpoints/reports.py`)**:
   - Built `GET /api/v1/reports/dashboard-metrics` consolidating total students, staff, classes, attendance rate, at-risk count, and fee collections for the upcoming Web Dashboard.
4. **Automated Testing (`backend/tests/test_week5_exams_fees.py`)**:
   - Verified examination boundaries, report card GPA computation, partial/full fee payments, overpayment rejection, and executive KPI aggregation.

#### Sprint 5 Summary (Week 5 & Backend Core Achieved):
- ✅ Complete Examination Engine & Automated Report Card Generator.
- ✅ Complete Student Fee Ledger, Scholarship Discounts & Receipt Generator.
- ✅ Real-Time Dashboard KPI Endpoint powering Frontend Clients.

#### Next Sprint (Sprint 6, Sessions 26–30 - Week 6):
- Web ERP Dashboard (React + TypeScript + Vite + Tailwind CSS): Scaffold web frontend, JWT Auth context, Executive Admin Dashboard, and Student Directory UI.

---

## 🗓️ Sprint 6: Web ERP Administrative Dashboard (React + TypeScript)

### Sessions 26–28: Vite + React 19 Scaffolding, Auth Context & Dashboard Shell
- **Date**: December 18, 2026
- **Status**: Completed

#### Objectives & Work Completed:
1. **Frontend Project Setup (`web/`)**:
   - Initialized Vite + React 19 + TypeScript + Tailwind CSS v4 application (`web/package.json`, `vite.config.ts`).
   - Configured Axios HTTP client (`web/src/services/api.ts`) with automatic Bearer JWT token attachment and 401 session cleanup.
2. **Authentication & Protected Routing (`web/src/context/AuthContext.tsx`, `LoginPage.tsx`, `ProtectedRoute.tsx`)**:
   - Built JWT login workflow connecting directly to `POST /api/v1/auth/login` and `GET /api/v1/auth/me`.
   - Added responsive `DashboardLayout` shell with sidebar navigation, live API status indicator, and user role badge.

---

### Sessions 29–30: Executive Dashboard, Student Directory & Enrollment UI
- **Date**: December 18, 2026
- **Status**: Completed (Sprint 6 Milestone Achieved)

#### Objectives & Work Completed:
1. **Executive Admin Dashboard (`web/src/pages/DashboardPage.tsx`)**:
   - Displays live KPI cards (Total Students, Attendance Rate %, Fees Collected/Pending, Faculty Count) via `GET /api/v1/reports/dashboard-metrics`.
   - Surfaces real-time `<75%` Attendance Alert table via `GET /api/v1/attendance/at-risk`.
2. **Student & Staff Directories (`web/src/pages/StudentsPage.tsx`, `StaffPage.tsx`, `AcademicsPage.tsx`)**:
   - Implemented live debounced search, section dropdown filtering, pagination, and interactive **"Enroll New Student"** modal calling `POST /api/v1/students/`.
   - Added Faculty Directory and Academic Structure views.
3. **Production Build Verification**:
   - Verified zero TypeScript or Vite bundling errors via `npm run build`.

#### Sprint 6 Summary (Week 6 Achieved):
- ✅ Full React + TypeScript + Tailwind CSS Web ERP Application.
- ✅ Live JWT Login & Role-Aware Dashboard Shell.
- ✅ Real-Time Executive KPI Dashboard & Student Directory with Enrollment Modal.

#### Next Sprint (Sprint 7, Sessions 31–35 - Week 7):
- Interactive Web Attendance Register, Web Fee Ledger & Receipt Printing UI, and Flutter Mobile App Scaffolding (`mobile/`).

---

## 🗓️ Sprint 7: Interactive Web Operations & Flutter Mobile Client

### Sessions 31–32: Interactive Web Attendance Register & Printable Fee Receipts
- **Date**: December 18, 2026
- **Status**: Completed

#### Objectives & Work Completed:
1. **Interactive Web Attendance Register (`web/src/pages/AttendancePage.tsx`)**:
   - Built class section, date, and period selector with automatic roster loading.
   - Added 1-click **"Mark All Present"** action, per-student `PRESENT`/`LATE`/`EXCUSED`/`ABSENT` toggles, remarks input, and `<75%` At-Risk alert banner.
2. **Web Fee Ledger & Official Receipt Printer (`web/src/pages/FeesPage.tsx`)**:
   - Built institutional fee summary cards, student fee account selector, and payment recording modal (`CASH`/`ONLINE`/`CARD`/`BANK_TRANSFER`).
   - Built printable official fee receipt modal (`window.print()`) displaying unique receipt numbers (`REC-YYYY-XXXX`).

---

### Sessions 33–35: Flutter Mobile App Scaffolding & Student Home Dashboard
- **Date**: December 18, 2026
- **Status**: Completed (Sprint 7 Milestone Achieved)

#### Objectives & Work Completed:
1. **Flutter Application Architecture (`mobile/`)**:
   - Scaffolded cross-platform Flutter app (`com.nexora.nexora_mobile`) with `http` API integration (`mobile/lib/core/api_service.dart`, `config.dart`).
2. **Mobile Login & Student Dashboard (`login_screen.dart`, `student_home_screen.dart`)**:
   - Built JWT-authenticated mobile login screen with Student/Teacher demo fill shortcuts.
   - Built Student Home screen featuring a live Attendance Health circular progress gauge, weekly timetable list, and outstanding fee balance card.
3. **Automated Verification**:
   - Verified React production bundle (`npm run build`) and Flutter widget tests (`flutter test`).

#### Sprint 7 Summary (Week 7 Achieved):
- ✅ Full Interactive Web ERP (Dashboard, Students, Staff, Academics, Attendance Register, Fee Receipts).
- ✅ Flutter Mobile App Scaffolded with JWT Auth & Student Portal.

#### Next Sprint (Sprint 8, Sessions 36–40 - Week 8 - Final Sprint):
- Teacher Mobile Attendance Flow, Docker & Docker Compose Orchestration, Full End-to-End Verification, and Final Project Documentation.
