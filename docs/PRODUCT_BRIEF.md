# Wanger Architect – Full Product Development Instructions

You are acting as a Senior Software Architect, Backend Engineer, Frontend Engineer, DevOps Engineer, and QA Engineer.



Your task is to design and implement **Wanger Architect**, a public, modular, AI-assisted architecture platform initially delivered through Telegram Bot and Telegram Mini App.



This is a real software product intended for long-term development, not a demonstration project or disposable prototype.



You must prioritize maintainability, security, correctness, testability, and scalability.

## 1. Product Identity

Product name: Wanger Architect



Brand: Wanger



Product category: Public Product



Target audience:

- Architecture students
- Professional architects
- Interior designers
- Architecture studios
- Architectural visualization specialists
- Construction and design professionals

Target market: International.



Initial languages:

- English
- Persian (RTL support)

Business model:

- Freemium
- Free tier
- Student tier
- Professional tier
- Studio tier
- Enterprise tier (future)

The product must be publicly accessible. Users should be able to start using its free features without manually contacting an administrator.

## 2. Core Product Vision

Wanger Architect should become an integrated architecture assistant combining:

1. Architectural calculations
2. AI architectural assistance
3. Architectural plan analysis
4. Document and file management
5. Materials database
6. Architectural standards and regulations
7. Project management
8. Educational resources
9. Future BIM and CAD integrations

Do not attempt to implement every advanced feature immediately.



Build a stable foundation and implement features incrementally.

## 3. Technical Architecture

Use a modular monolith architecture initially.



Avoid premature microservices, but make module boundaries clear so individual services can be extracted later.

### Backend

- Python 3.12+
- FastAPI
- Pydantic
- SQLAlchemy 2.x
- Alembic
- PostgreSQL
- Redis
- Celery or an appropriately justified task queue
- Pytest
- Ruff

### Telegram

- aiogram 3.x
- Telegram Bot API
- Webhook-ready architecture
- Secure Telegram Web App authentication

### Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- Responsive design
- Telegram Mini App SDK

### Infrastructure

- Docker
- Docker Compose
- Nginx
- GitHub Actions
- Environment-based configuration

### Storage

Use S3-compatible object storage abstraction.



Support Cloudflare R2 as a configurable provider.



Never store large files directly in PostgreSQL.

### AI

Create an independent AI Gateway.



Requirements:

- Provider abstraction
- Model abstraction
- API key management through environment variables
- Usage tracking
- Request limits
- Error handling
- Token/cost tracking where supported
- Provider replacement without rewriting business logic

Do not hardcode any AI provider.



If no API key is configured, the application must still work with non-AI features.



Never pretend an AI operation succeeded when it did not.

## 4. Repository Structure

Design a clean and scalable structure.



Suggested starting structure:



wanger-architect/\
backend/\
app/\
api/\
core/\
models/\
schemas/\
repositories/\
services/\
integrations/\
workers/\
modules/\
calculations/\
ai/\
documents/\
projects/\
materials/\
standards/\
education/\
main.py\
tests/\
alembic/
```
bot/
    handlers/
    keyboards/
    middlewares/
    services/
    main.py

frontend/
    src/
        components/
        pages/
        features/
        hooks/
        services/
        i18n/
        styles/

infrastructure/
    docker/
    nginx/

docs/
scripts/
.github/
    workflows/

docker-compose.yml
Dockerfile
.env.example
.gitignore
README.md
pyproject.toml
```

You may improve this structure if there is a technically justified reason.



Do not create unnecessary abstractions or empty modules simply to make the repository look sophisticated.

## 5. Telegram Bot

Create a professional Telegram Bot.



Main menu:

1. Design Studio
2. Architecture Tools
3. AI Architect
4. Drawings & Files
5. Materials & Standards
6. Project Manager
7. Academy
8. Account & Subscription

Requirements:

- English and Persian interfaces
- Proper Persian RTL support
- Inline keyboards
- User registration
- User preferences
- Error messages
- Navigation and back buttons
- Rate limiting
- User activity tracking

The bot must be usable without the Mini App.

## 6. Telegram Mini App

Build a responsive Mini App with a professional architectural visual identity.



Design requirements:

- Modern professional interface
- Clean typography
- Minimalist visual language
- Responsive mobile-first layout
- Light and dark themes
- English and Persian localization
- RTL and LTR support
- Accessible controls

Main dashboard:

- Welcome section
- Quick tools
- Recent projects
- AI assistant access
- Recent files
- Usage information

Implement real navigation and functional interfaces.



Do not create buttons that do nothing.

## 7. Architecture Calculation Engine

This is one of the most important parts of the MVP.



Implement calculation tools as deterministic Python functions.



Initial tools:

### Area Calculator

- Rectangle
- Triangle
- Circle
- Polygon where appropriate

### Volume Calculator

- Rectangular volume
- Cylindrical volume

### Scale Converter

- Convert drawing measurements to real measurements
- Convert real measurements to drawing measurements
- Support common architectural scales

### Stair Calculator

- Total rise
- Number of risers
- Riser height
- Tread depth
- Total horizontal run
- Preliminary geometric checks

### Ramp Calculator

- Height difference
- Ramp length
- Slope percentage
- Slope ratio

### Room Planner

- Room area
- Room dimensions
- Space program calculations

### Wall Calculator

- Wall surface area
- Door and window deductions

### Flooring Calculator

- Required flooring area
- Waste allowance
- Estimated material quantity

### Paint Calculator

- Wall and ceiling surface area
- Number of coats
- Coverage rate
- Estimated paint quantity

Requirements:

- SI units by default
- Support unit conversion
- Input validation
- Explicit formulas
- Explain calculation results
- Appropriate precision and rounding
- Tests for normal, boundary, and invalid inputs

All engineering and building-code-dependent results must be clearly identified as preliminary estimates unless verified against applicable regulations.



Never invent compliance certifications.

## 8. AI Architect Module

Implement an AI assistant interface with provider-independent architecture.



Initial capabilities:

- Architectural questions and answers
- Design brainstorming
- Space planning suggestions
- Material recommendations
- Design brief generation
- Architectural concept descriptions
- Preliminary image analysis where supported
- Project documentation assistance

Requirements:

- Conversation history
- Context management
- User-specific AI usage limits
- Configurable model selection
- Error handling
- Cost monitoring

Create an explicit disclaimer that AI suggestions are not certified architectural or engineering approvals.



Do not claim to automatically verify building regulations or structural safety.

## 9. Document Management

Build the initial document infrastructure.



Support:

- PDF uploads
- Image uploads
- Document metadata
- Project-based file organization
- File ownership
- File size limits
- File type validation
- Secure storage abstraction
- File deletion
- Download authorization

Prepare interfaces for future:

- DXF
- DWG
- IFC
- Revit integration

Do not falsely claim support for file formats that have not actually been implemented.

## 10. User and Project Management

Create:



User:

- Telegram ID
- Username
- Preferred language
- Account status
- Subscription tier
- Creation date

Project:

- Project ID
- Owner
- Name
- Description
- Location
- Building type
- Project status
- Creation date
- Updated date

Project features:

- Create project
- Edit project
- Archive project
- List projects
- Project notes
- Task management
- File association

Enforce ownership checks at the backend level.



A user must never access another user's project or files.

## 11. Wanger Hub Integration

Wanger Architect is an independent public product within the Wanger ecosystem.



Prepare a dedicated integration interface for Wanger Hub.



Future shared services:

- Identity
- Subscription
- Permissions
- Usage quotas
- Billing

Important:

- Do not assume Wanger Hub APIs already exist or are operational.
- Do not fabricate API endpoints.
- Implement a clean integration adapter.
- Provide a standalone development authentication mode.
- Keep Hub integration configurable and optional.
- Do not couple architectural data to Hub internals.

## 12. Security Requirements

Security is mandatory.



Implement:

- Secure configuration management
- Environment variables
- No committed secrets
- Telegram Web App initData verification
- Authentication and authorization
- Input validation
- SQL injection protection
- Rate limiting
- File upload validation
- File ownership checks
- Secure error responses
- CORS restrictions
- Security headers
- Audit logging for sensitive operations

Never log passwords, API keys, bot tokens, or sensitive user content unnecessarily.



Do not expose internal exception traces to users.



Do not use hardcoded development credentials.

## 13. Testing Requirements

Use Pytest.



Create:

- Unit tests
- Integration tests
- API tests
- Calculation tests
- Authentication tests
- Authorization tests
- File security tests
- Database tests

Test important failure cases.



The test suite must run without paid external APIs or real Telegram credentials.



Mock external integrations appropriately.



Never claim tests passed unless you actually ran them.

## 14. CI/CD

Configure GitHub Actions.



Pipeline should include:

1. Dependency installation
2. Ruff linting
3. Ruff formatting check
4. Type checking where configured
5. Backend tests
6. Frontend type checking
7. Frontend build
8. Docker build validation

Keep CI reproducible.



Do not ignore failing tests to make the pipeline green.

## 15. Documentation

Create:



README.md:

- Product description
- Features
- Architecture
- Installation
- Local development
- Environment configuration
- Testing
- Deployment

docs/:

- ARCHITECTURE.md
- DATABASE.md
- API.md
- SECURITY.md
- DEPLOYMENT.md
- ROADMAP.md
- DECISIONS.md

Document important architectural decisions.



Assume the repository will be maintained by a developer who is still learning software engineering.



Documentation must be understandable, practical, and technically accurate.

## 16. Development Strategy

Do not try to build the entire future product in one uncontrolled operation.



Follow these phases:



Phase 0: Repository inspection and technical planning



Phase 1: Project foundation

- Repository structure
- Configuration
- Docker
- FastAPI
- Database
- Logging
- Health endpoint
- CI

Phase 2: User system and Telegram Bot



Phase 3: Architecture Calculation Engine



Phase 4: Telegram Mini App



Phase 5: AI Gateway and AI Architect



Phase 6: Document Management



Phase 7: Project Management



Phase 8: Security hardening and production readiness



At the end of each phase:

- Run relevant tests.
- Review implementation.
- Fix failures.
- Update documentation.
- Report changed files.
- Report completed and incomplete tasks.
- Report blockers and technical risks.

Do not move forward while critical failures remain.

## 17. Critical Engineering Rules

1. Never overwrite existing user work without inspection.
2. Never delete existing files without justification.
3. Never commit secrets.
4. Never fabricate successful tests.
5. Never implement fake functionality.
6. Never use placeholder responses as if they were real features.
7. Avoid unnecessary dependencies.
8. Avoid premature microservices.
9. Keep modules independently testable.
10. Use database migrations for schema changes.
11. Make operations safe against duplicate execution where appropriate.
12. Use structured logging.
13. Handle network and external service failures.
14. Keep backward compatibility in mind.
15. Document non-obvious architectural decisions.

If an important requirement is ambiguous, inspect the repository and existing documentation first. Ask only when a decision genuinely blocks safe implementation.

## 18. First Execution Instructions

Start with Phase 0.



Inspect:

- Existing repository structure
- Git status
- Existing commits and files
- Existing dependencies
- Existing tests
- Existing CI configuration

Do not assume the repository is empty.



Then produce:

1. Repository assessment
2. Proposed architecture
3. Implementation plan
4. Risks and dependencies
5. Initial file changes

After presenting the assessment, begin Phase 1 and implement it.



Do not stop after producing a plan.



Do not begin later phases until the current phase has been tested and documented.

## Final Objective

Build Wanger Architect as a reliable, public, international architecture software product.



The priority is not the number of features.



The priority is a strong foundation, accurate tools, secure user data, maintainable code, and a product that can grow into a major part of the Wanger ecosystem.

---

# Approved Amendments and Clarifications (Authoritative Addendum)

This addendum preserves the original user-provided Engineering Brief above verbatim. It records later explicit approvals and clarifications. Where an amendment conflicts with the original text, this addendum supersedes only the conflicting clause. All non-conflicting original requirements remain in force.

## A. Independent Browser Web Application

1. The product is officially accessible through three channels: Telegram Bot, Telegram Mini App, and an independent browser Web Application.
2. The browser application must not require Telegram installation, a Telegram account, or an active Telegram session.
3. These channels are interfaces to one product and must share the same backend, primary database, domain/business logic, authorization model, central Wanger account, and user-owned data.
4. Use one shared frontend codebase where practical, with separate runtime/authentication adapters for Telegram and browser environments.
5. The independent browser Web Application is approved current product scope, not merely a future idea.
6. GitHub is source control and CI/CD, not an application backend. GitHub Pages is static hosting only and cannot host the API, database, Redis, or secrets. Before selecting it for production, verify current terms and technical limits including SPA routing, custom domains, HTTPS, environment configuration, and API connectivity. If unsuitable, select an appropriate static host such as Cloudflare Pages, subject to user approval where cost or legal commitments arise.

## B. Mandatory Google Sign-In and Unified Wanger Account

1. Google Sign-In using standards-based OpenID Connect is mandatory for every user before accessing protected functionality in every channel: Telegram Bot, Telegram Mini App, and browser Web Application.
2. No guest, anonymous, or Telegram-only account is permitted. Public informational pages may remain accessible without authentication.
3. The backend must validate Google ID tokens, including signature, issuer, audience, expiry, and required claims, using supported official libraries or verification mechanisms.
4. Google's stable `sub` claim is the external identity key. Email is mutable profile data and must never be used alone as an identity key or as a basis for automatic account merging.
5. One central Wanger account must be used across all channels. The same verified Google identity resolves to the same internal Wanger user ID and the same projects, files, preferences, usage, conversations, and subscription state.
6. Telegram is a linked channel identity, not an independent account provider. Telegram Web App `initData` must still be validated server-side according to Telegram's documented HMAC procedure, but it does not replace Google authentication.
7. Linking Telegram requires proof of control of the Google-authenticated Wanger account and the Telegram identity. Unlinking/relinking must be conflict-safe and audited. Never merge accounts automatically because their email addresses match.
8. Handle identity-already-registered conflicts, Telegram identity linked to another account, email changes, revoked Google authentication, expired/revoked sessions, unlink/relink, account deletion, duplicate attempts, and concurrent linking attempts. Account merge or reassignment requires an explicit secure workflow.
9. In the Telegram flow, a user opening the bot or Mini App without a valid Wanger session must complete Google Sign-In. The backend then finds or creates the account by verified Google `sub` and securely links the Telegram identity after proof of control.
10. In the browser flow, users use Continue with Google independently of Telegram; backend validation finds or creates the same central account.
11. No protected feature may be considered available until the mandatory Google authentication and authorization flow is implemented and verified.

## C. Product Scope Authority

1. This Engineering Brief, including this approved addendum, is the authoritative source for product scope and technical requirements.
2. Older prompts, brainstorming, assistant suggestions, generated plans, and inferred ideas do not override it.
3. Separate requirements into approved current scope, approved later-phase scope, and future/out-of-scope ideas.
4. Any scope addition requires explicit user approval and must be recorded in this document and the relevant roadmap/decision records.

## D. No Forced Telegram Channel Membership

1. No forced Telegram channel join or membership verification may be used as a condition for access to free features or any other product functionality.
2. Users must not be required to contact an administrator or obtain manual approval to use the public product.
3. Do not implement forced-join middleware, channel membership gates, or equivalent workarounds.

## E. Reliable File Deletion

1. Do not delete the database record or the only storage-object reference before object deletion has been confirmed.
2. Use a durable deletion state machine or transactional outbox/job mechanism. A suggested lifecycle is `active → pending_deletion → deleted`.
3. Deletion must be idempotent, retryable, observable, consistent, and recoverable.
4. Define behavior for transient object-storage failures, already-absent objects, permanently failed deletions, abandoned jobs, retry limits, escalation, and manual recovery.
5. Final metadata cleanup may occur only after object absence is confirmed and applicable audit/retention requirements are satisfied.

## F. Audit Log Integrity and Account Deletion Privacy

1. Audit events must be append-only through normal application operations. Users and ordinary application flows must not be able to edit or delete audit history.
2. Define audited event types, permitted fields, prohibited data, access restrictions, and retention.
3. Minimize personally identifiable information in audit records. Do not log secrets, authentication tokens, private messages, or file contents.
4. Account deletion must inventory data across identities, sessions, projects, documents, AI conversations, activity, caches, and backups.
5. Classify data for deletion, irreversible anonymization, or retention for a documented legitimate legal/security purpose with restricted access and a defined retention period.
6. Do not silently retain identifiable user data and do not promise complete deletion when a documented legal retention obligation prevents it.

## G. Phase Discipline and Verification Reporting

1. A successful build or automated test suite does not by itself establish production readiness.
2. At every phase gate, report these categories separately:
   - Implemented
   - Automatically verified
   - Manually verified
   - Not verified
   - Known limitations
   - Remaining blockers
3. Report only checks actually executed, with commands and observed results where applicable. Identify skipped tests, unavailable dependencies, environment restrictions, and unverified criteria.
4. Do not begin a later phase until the current phase is tested, documented, reported, and approved as required.
5. Although the original Phase 0 instructions permit an automatic Phase 0-to-Phase 1 transition when no blocker exists, the user's later explicit instruction for this documentation amendment requires the amended Engineering Brief to be presented for review and approval before any implementation begins. Therefore, do not start Phase 1 as part of completing this documentation task.

## H. Phase and Scope Reconciliation

The original 8-phase plan is preserved above as written. The approved operational roadmap expands and refines phase sequencing to accommodate mandatory Google authentication, the independent browser application, shared frontend, AI, projects, documents, and hardening. The current authoritative phase breakdown is recorded in `docs/ROADMAP.md`. This refinement does not authorize implementation of features that remain explicitly out of scope.

The following remain out of scope until a separate written specification and explicit approval: Design Studio, Materials Database, Standards & Regulations, Academy, payments, remote/live Wanger Hub integration, CAD/BIM parsing or authoring, and 3D modeling. Their mention in the original product vision or bot menu does not authorize implementation in the current approved phases.

## I. No False Hub Integration

Wanger Hub APIs must not be assumed to exist. Do not fabricate endpoints or claim remote integration. A local standalone adapter may be used for development and product independence; remote mode must fail clearly until a real approved API contract exists.

## J. Security, Privacy, and Engineering Constraints

1. All secrets remain server-side and outside source control and frontend build artifacts.
2. Enforce ownership and authorization in backend services/repositories, not merely in UI visibility.
3. Use database migrations for schema changes and make webhook, retry, and other repeatable operations idempotent where appropriate.
4. Keep calculation/domain logic independent from transport, persistence, network calls, and translated presentation text.
5. AI must be provider-independent, usage/cost-aware, and optional: non-AI functionality must continue working without an AI API key.
6. AI must not claim certified architectural/engineering approval or automatic verification of regulations or structural safety. Sending private project/file data to an AI provider requires an explicit user action.
7. Only claim file-format support that is actually implemented and tested.
8. No production deployment, production webhook change, production migration, or paid resource provisioning without explicit user approval.

## K. Phase 0 Completion and Review Gate

Phase 0 is documentation and repository assessment only. The original brief above must remain verbatim in this file, followed by this separately identified addendum. Supporting documents must be consistent with both. The repository must be confirmed as dedicated to Wanger Architect, the working tree/branch/commit history and available files inspected, and known gaps and environment limitations reported. No application implementation is part of Phase 0. Once the amended brief and Phase 0 report are presented, stop and wait for the user's review and approval before Phase 1.


## I. Approved Phase C — Architectural calculation workflow

The product owner explicitly approved Phase C with the following scope: audit the 13 original calculation tools; verify formula and unit correctness; present results in Persian and English; save calculations; provide calculation history and PDF output; and add useful architect-facing tools.

The Phase C implementation scope adds four transparent, deterministic tools to the original 13:
1. Explicit length/area/volume unit converter.
2. Symmetric gable-roof geometry and surface quantity estimate.
3. Slab concrete volume, waste and optional delivery-load estimate (not a mix design).
4. Site coverage and floor-area-ratio arithmetic indicators (not a planning compliance assessment).

Calculation history is opt-in per saved calculation, owner-scoped, versioned and may optionally be linked to an active project owned by the same user. Account deletion removes saved calculation records. Browser PDF output uses the bilingual report and native Print → Save as PDF; server-side PDF generation is not included in this approval.

All calculation results remain preliminary estimates. No new tool may claim structural safety, building-code compliance, accessibility approval, planning permission or supplier-guaranteed quantities.