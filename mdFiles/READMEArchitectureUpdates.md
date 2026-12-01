# Auth Backend

A NestJS and MongoDB API for authentication, user profiles, password reset, email delivery, and file uploads.

## Architecture

This project is a **modular monolith**. It uses NestJS modules for deployment and feature ownership, with Clean Architecture boundaries inside each feature:

```text
HTTP request
  -> presentation (controller + DTO)
  -> application (use case/service)
  -> domain contracts and rules
  -> infrastructure (MongoDB, JWT, email, file storage)
```

It is deliberately not MVC/MVVM. Nest controllers are HTTP adapters, not a place for business logic. A feature should depend on interfaces and domain rules rather than directly coupling every endpoint to Mongoose, Nodemailer, or filesystem code.

### Current module ownership

| Module | Owns | Notes |
| --- | --- | --- |
| `auth` | signup, login, tokens, password recovery | Authentication only; it uses `UsersService` for user persistence. |
| `users` | profile reading, updating, deleting, administration | All responses remove password hashes. |
| `services/email` | outbound email adapter | Internal only; there is intentionally no public email-send API. |
| `services/upload` | upload transport/storage | Needs the migration described below before production. |
| `common` | reusable authorization primitives | `CurrentUser`, `Roles`, and `RolesGuard`. |
| `config` | application configuration and startup validation | Required secrets are environment-only. |

## Source layout and rules

```text
src/
  auth/                 # authentication feature (being migrated)
  users/                # user profile feature
    schemas/             # Mongoose adapter/schema exports
    users.controller.ts  # HTTP adapter
    users.service.ts     # persistence-facing service; never return passwords
  common/auth/           # cross-feature authorization helpers
  config/                # configuration and environment validation
  services/email/        # email infrastructure adapter
  services/upload/       # upload infrastructure adapter
```

For every new feature, use this target layout once its complexity justifies it:

```text
src/modules/<feature>/
  presentation/          # controllers, request/response DTOs
  application/           # one use case per business action
  domain/                # entities, value objects, repository interfaces
  infrastructure/        # Mongoose repositories and external adapters
  <feature>.module.ts
```

Rules for the other AI/team:

1. Controllers validate input and call a use case/service only. They do not query Mongoose or implement business rules.
2. Do not expose a Mongoose document directly. Map it to a response DTO; passwords, refresh tokens, reset tokens, and internal fields never leave the API.
3. Business code must not use `process.env`; obtain settings from `ConfigService`.
4. Do not add new application behavior to `AppModule`; register it in its owning feature module.
5. External integrations (email, files, payment providers) must sit behind an adapter/service, so the use case does not depend on a vendor.
6. New endpoints must have DTO validation, authorization, unit tests, and e2e coverage.

## API and authorization

The legacy `/auth` routes are retained for compatibility. New profile work belongs under `/users`.

| Endpoint | Access | Purpose |
| --- | --- | --- |
| `POST /auth/signup` | public | Creates a `Controleur` account. Public registration never creates Admin users. |
| `POST /auth/login` | public | Returns access and refresh tokens. |
| `POST /auth/refresh` | public with refresh token | Issues replacement tokens. |
| `PUT /auth/change-password` | authenticated | Changes the caller's password. |
| `POST /auth/forgot-password` | public | Sends reset instructions without revealing whether the email exists. |
| `PUT /auth/reset-password` | public with reset token | Sets a new password. |
| `GET /users/me` | authenticated | Current safe user profile. |
| `GET /users` | `Admin` | List safe user profiles. |
| `GET /users/:id` | owner or `Admin` | Read a safe profile. |
| `PUT /users/:id` | owner or `Admin` | Update profile; cannot change role. |
| `DELETE /users/:id` | owner or `Admin` | Delete a profile. |

Send the access token as `Authorization: Bearer <accessToken>`. The guard rejects missing or non-Bearer authorization headers. The JWT payload is available through `@CurrentUser()`.

`@Roles('Admin')` plus `RolesGuard` protects role-only actions. Never trust a role supplied in a request DTO. Administration-role creation and role changes require a dedicated, audited administrator workflow; do not add them to registration/profile updates.

## Setup

Requirements: Node.js 18+ and MongoDB.

```bash
npm install
npm run start:dev
```

Create a local `.env` from this template. Never commit it.

```dotenv
AUTH_JWT_SECRET=<a long random secret>
AUTH_JWT_ALGORITHM=HS256
MONGO_URL=mongodb://localhost:27017/auth_backend

MAIL_HOST=smtp.example.com
MAIL_PORT=587
EMAIL_USER=service@example.com
EMAIL_PASS=<provider app password>
EMAIL_FROM=service@example.com
RESET_PASSWORD_URL=http://localhost:5173/reset-password
```

`AUTH_JWT_SECRET` and `MONGO_URL` are validated at startup. Rotate any credential ever committed, pasted into chat, or exposed in source-control history.

## Commands

```bash
npm run start:dev
npm run build
npm run test
npm run test:e2e
npm run lint
```

## Migration plan for the next implementation phase

1. Move the remaining `auth` DTOs, controller, schemas, and service to `src/modules/auth/{presentation,application,domain,infrastructure}` without changing public routes.
2. Introduce repository interfaces (`UserRepository`, `RefreshTokenRepository`, `PasswordResetTokenRepository`) in the auth domain; implement the interfaces with Mongoose under infrastructure.
3. Split `AuthService` into focused use cases: signup, login, refresh, change password, request reset, reset password. Inject repositories and `PasswordHasher`, `TokenService`, and `NotificationService` interfaces.
4. Hash refresh and password-reset tokens in the database. Implement refresh-token rotation, explicit logout/revocation, and revoke all refresh tokens after password change/reset.
5. Add API versioning (`/api/v1`), Swagger/OpenAPI, response DTOs, a global exception filter, request IDs, and structured logs with secret redaction.
6. Add throttling to signup, login, forgot-password, reset-password, and refresh endpoints.
7. Replace local file handling with a `FileStorage` interface. Validate MIME type by content, enforce a file allow-list/size limit, randomize names, and use object storage (S3/Cloudinary/etc.) in production.
8. Add database indexes/TTL indexes for reset and refresh-token expiration, transactions where a multi-document action needs atomicity, and migrations/seeding for the first administrator.
9. Add unit tests per use case with fake repositories and e2e tests for all authorization paths, invalid token cases, password reset, and refresh-token rotation.
10. Add Docker, a health endpoint, CI checks (format, lint, test, build), production CORS configuration, and deployment documentation.

## Compatibility notes

The `/auth/:userId` update/delete endpoints remain temporarily for existing clients, but now require authentication and owner-or-admin authorization. New clients must use `/users/:id` and `/users/me`.

The former `POST /email/send` endpoint has been removed from the module registration. Sending arbitrary mail from a public API is an abuse/security risk; email is an internal dependency of approved workflows such as password reset.

## Before merging future changes

- Run `npm run build`, `npm run test`, and `npm run test:e2e`.
- Confirm no secret, token, password, or `.env` file is included in a diff.
- Confirm every changed route has correct authentication, authorization, DTO validation, and a safe response shape.
- Keep API-breaking changes versioned or retain an explicitly documented compatibility endpoint during migration.

---

# Road Damage YOLO Backend — Architecture Update and AI Handoff

> This section applies to the Python/FastAPI road-damage backend in this
> repository. It intentionally does **not** modify, replace, or redefine the
> NestJS authentication-backend rules documented above. The two applications
> integrate through the shared JWT contract described below.

## Target architecture

The Road Damage backend is being migrated to a **modular monolith using Clean
Architecture (Ports and Adapters)**. It is not MVVM: MVVM is a presentation
pattern for a client UI, while this is a FastAPI service with long-running
video processing and external infrastructure dependencies.

Each feature follows this dependency direction:

```text
FastAPI route / WebSocket adapter
  -> application use case
  -> domain command and port (Protocol)
  <- infrastructure adapter (MongoDB, filesystem, YOLO, GPS, Gemini)
```

The application/domain code must never import a FastAPI route, raw MongoDB
collection, `UploadFile`, or vendor SDK. Infrastructure implements the ports;
the API composition root selects the production implementations. This keeps
the business workflows testable and lets us replace local storage, MongoDB,
YOLO, GPS, or Gemini without rewriting routes and use cases.

## Current source layout

```text
backend/
  api/
    routers/                     # FastAPI HTTP/WebSocket transport adapters
    schemas/                     # request/response DTO compatibility exports
    dependencies.py              # Composition root for migrated modules
  modules/
    videos/
      domain/
        commands.py              # UploadVideoCommand
        contracts.py             # repository/storage/detector/location ports
      application/
        service.py               # video upload, deletion, and processing use cases
      infrastructure/
        adapters.py              # Mongo/local-file/YOLO/GPS implementations
  routes/                        # Legacy implementations behind api/routers bridges
  services/                      # Legacy infrastructure behind module adapters
  database.py                    # Existing Mongo connection and collection helpers
  main.py                        # FastAPI assembly and startup lifecycle
```

## Completed in this update

1. Migrated the complete `/api/videos` vertical slice without changing its
   routes or response schemas:
   - `POST /api/videos/upload`
   - `GET /api/videos`
   - `GET /api/videos/{video_id}`
   - `DELETE /api/videos/{video_id}`
   - `POST /api/videos/{video_id}/process`
2. Moved upload, retrieval, deletion, status transition, and frame-processing
   orchestration to `VideoApplicationService`.
3. Introduced explicit ports for `VideoRepository`, `FrameRepository`,
   `VideoStorage`, `DetectionEngine`, and `LocationProvider`.
4. Added production adapters that preserve existing behavior by delegating to
   MongoDB, the existing storage helpers, YOLO predictor, and GPS service.
5. Added unit tests for the video application service using fakes—no MongoDB,
   local video files, YOLO weights, or GPS provider are required by those tests.
6. Moved MongoDB index creation to the FastAPI lifespan with `ensure_indexes()`.
   The existing collection helpers remain idempotent for compatibility while
   other modules are migrated.
7. Replaced permissive `CORS allow_origins=["*"]` with the explicit local
   development defaults `http://localhost:3000,http://localhost:5173`. Deployments
   must set `CORS_ORIGINS` to their real comma-separated client origins.
8. Added public operational probes: `GET /health` (process liveness) and
   `GET /ready` (MongoDB connectivity).
9. Made `backend/api/routers` the only router package imported by `main.py`.
   The videos, frames, prediction-query, and diagnosis routers now contain
   real transport code and call module application services. Their use cases
   and Mongo/filesystem/YOLO/Gemini adapters are under `backend/modules`.

## Migration integrity rule

Do not create empty directories, one-line re-exports, or “compatibility
bridges” and claim that they are architecture work. A feature is migrated only
when its router calls an application service and that application service uses
explicit infrastructure ports/adapters. Until then, leave the existing feature
in its original implementation and document it as **not migrated**.

## Auth compatibility — do not break

The Road Damage API does not own signup, login, users, refresh tokens, or
password flows. Those belong to the NestJS auth backend documented in the
first part of this file. The FastAPI backend validates the resulting bearer
JWT and supports these identity claims:

```text
user identifier: user_id | userId | sub | id | _id
role:            role | userRole | roles[0]
name:            name | fullName | username
email:            email
```

Continue using `Authorization: Bearer <accessToken>`. Preserve ownership and
admin checks in `backend/services/auth.py`; any identity refactor must retain
the accepted claim aliases or coordinate a versioned contract with the auth
backend. Required configuration remains environment-based:

```dotenv
AUTH_JWT_SECRET=<shared secret for HS algorithms>
# or AUTH_JWT_PUBLIC_KEY=<public key for RS/ES/PS algorithms>
AUTH_JWT_ALGORITHM=HS256
AUTH_JWT_AUDIENCE=<optional>
AUTH_JWT_ISSUER=<optional>
AUTH_ADMIN_ROLES=admin,superadmin
```

## Rules for the next AI / team

1. Preserve public endpoints and Pydantic response shapes while migrating a
   module. Add `/api/v1` before intentionally breaking a contract.
2. Add a feature under `backend/modules/<feature>/` before placing new business
   logic in `routes/` or the legacy global `services/` directory.
3. Routes only parse transport data, call a use case, and translate expected
   application errors to HTTP/WebSocket responses. They must not call
   `*_collection()` directly.
4. Put interfaces/Protocols in `<feature>/domain/contracts.py`; put MongoDB,
   filesystem, network, model, and vendor-SDK code in `infrastructure/`.
5. Wire production adapters only in `backend/api/dependencies.py`. Tests should
   inject fakes instead of requiring MongoDB, YOLO weights, GPS, or Gemini.
6. Keep filesystem paths and database documents inside adapters. Application
   code should operate on commands, domain values, and ports.
7. Do not expose local absolute paths, raw MongoDB documents, internal tokens,
   or third-party error details in future response DTOs.

## Remaining migration plan (perform in this order)

1. **Camera:** split the WebSocket adapter from a `ProcessLiveFrame` use case,
   live-session repository, frame writer, and WebSocket event presenter.
   Do not run model/database/disk work inline in the WebSocket receive loop.
2. **Analytics:** introduce query/read-model services for dashboard and admin
   reports. Analytics can use optimized Mongo aggregation adapters and does not
   need to share write-model repositories.
3. **Identity:** move the shared-JWT implementation from `backend/services/auth.py`
   into `modules/identity/infrastructure` without changing accepted claims or
   auth-backend compatibility.
4. **Configuration:** replace remaining module constants with a typed settings
   object sourced from environment variables. Validate production requirements
   at startup; never commit `.env`.
5. **Durable processing:** replace `asyncio.create_task` in the video route
   with a Redis-backed Celery, RQ, or Dramatiq worker. The current
   `VideoApplicationService.process()` is queue-agnostic specifically so the
   worker can call it. Persist job ID, progress, retry count, timestamps, and
   failure reason. Do not claim a FastAPI in-process task survives restarts.
6. **Storage:** replace the local adapter with an S3/MinIO implementation in
   production. Store storage keys rather than host-specific paths; add MIME
   signature, extension, size, duration, and upload-count validation.
7. **Operations:** add structured logging with request IDs and secret
   redaction, `/health` and `/ready` endpoints, Docker Compose (API, Mongo,
   Redis, worker), CI checks, rate limits, and backup/retention policy.
8. **Tests:** retain unit tests with fakes; add Mongo integration tests and API
   authorization/e2e tests for every route and worker lifecycle state.

## Verification status for this handoff

The intended verification commands are:

```powershell
.\.venv-1\Scripts\python.exe -m unittest discover -s backend/tests -v
.\.venv-1\Scripts\python.exe -m compileall -q backend
```

They could not execute in the current workspace because `.venv-1` was created
against the missing Windows Store Python executable
`PythonSoftwareFoundation.Python.3.11...\python.exe`. Recreate the virtual
environment with an installed Python 3.10+ interpreter, install
`requirements.txt`, then run the commands above before merging or deploying.

---

## Architecture audit and handoff update (2026-11-29)

### Architecture decision

Use a **modular monolith with Clean Architecture (also called Hexagonal
Architecture / Ports and Adapters) inside each feature** for both backends.
This is the target already selected by this document and remains the correct
choice. It is not MVC and it is not MVVM.

- **MVC** is useful for small request/response applications, but its model
  layer commonly becomes coupled to the ORM, controllers accumulate workflow
  logic, and it does not give this project a clean boundary around YOLO,
  MongoDB, Gemini, filesystem storage, GPS, or background workers.
- **MVVM** is a UI-client pattern. It is appropriate in a frontend application
  when the chosen framework benefits from view models; it is not a backend
  architecture for FastAPI, NestJS, WebSockets, workers, and external services.
- A **modular monolith** is the appropriate deployment shape now: the product
  can be deployed and tested as a small number of applications without the
  operational cost and distributed-data problems of microservices. Features
  remain independently owned and can be extracted later only if scale or team
  boundaries justify it.
- Clean/Hexagonal boundaries make the core workflows testable with fakes and
  make external providers replaceable. FastAPI/NestJS controllers and
  WebSockets are presentation adapters; MongoDB, local/S3 storage, YOLO,
  Gemini, JWT verification, email, and GPS are infrastructure adapters.

For read-heavy endpoints, use a pragmatic **CQRS-lite** convention inside this
architecture: command/use-case services own changes, while query services use
optimized read-model ports and Mongo aggregation adapters. This is not a
separate CQRS/event-sourcing system and does not require a message broker for
ordinary reads.

The NestJS authentication backend and the FastAPI road-damage backend remain
separate deployables. The NestJS backend owns identities, passwords, refresh
tokens, roles, and user administration. The FastAPI backend owns road-damage
data and validates access JWTs only. Do not share Mongo collections or make
the FastAPI service implement login, signup, refresh, or password flows.

### Required feature shape

Every non-trivial feature should follow this layout, while preserving existing
public endpoint paths and response contracts:

```text
modules/<feature>/
  presentation/       # optional feature-local transport helpers / DTO mapping
  application/        # use cases and query services; no FastAPI, PyMongo, SDKs
  domain/             # commands, values, policies, Protocol ports, domain errors
  infrastructure/     # Mongo, filesystem, YOLO, Gemini, JWT, GPS implementations
api/routers/          # FastAPI route and WebSocket adapters only
api/dependencies.py   # production composition root
shared/               # truly cross-feature primitives and infrastructure
```

Routes must validate/parse transport input, resolve the authenticated user,
call one application service, and map expected errors to transport responses.
They must not access Mongo collections, invoke a model, write a file, or run
an aggregation pipeline. Application services must depend on domain ports,
not concrete infrastructure. Only the composition root may construct concrete
production adapters; tests inject fakes.

### Audit findings: current Python backend

The repository has made useful progress, but it is **not architecture-complete
yet**. Do not describe all modules as migrated until the items below are
resolved.

| Area | Current state | Required correction |
| --- | --- | --- |
| Videos | `VideoApplicationService` and ports exist, but the application service imports global filtering, GPX, visualization, and identity helpers from legacy/global locations. Processing is started with `asyncio.create_task` in the HTTP route. | Move those operations behind video domain ports/adapters; replace the in-process task with a durable worker before production. |
| Frames and prediction queries | These have application services and Mongo adapters. Composition is still created in individual routers. | Move factories to `api/dependencies.py`; keep routers transport-only. |
| Diagnoses | A service and ports exist, but `GeminiDiagnosisProvider` delegates to the large legacy `backend/services/diagnosis.py` implementation. | Move the Gemini SDK implementation and its persistence operations into diagnosis infrastructure adapters, leaving the application service vendor-independent. |
| Camera | Migrated into a thin API WebSocket/HTTP adapter, `CameraService` session/frame use cases, camera ports, and Mongo/OpenCV-YOLO/storage/GPS infrastructure adapters. CPU-bound frame processing is dispatched away from the WebSocket receive loop. | Add fake-port unit tests, Mongo integration tests, and replace the in-memory active-session registry with a distributed session coordinator when horizontally scaling. |
| Analytics | Migrated to `AnalyticsQueryService`, an `AnalyticsReadModel` port, and `MongoAnalyticsReadModel`; the API router is transport-only. | Add focused unit tests with a fake read model and Mongo integration tests for aggregation pipelines. |
| Identity | JWT code now resides under `modules/identity/infrastructure/jwt.py`; compatibility exports remain at `services/auth.py`. | Preserve all accepted claim aliases and the NestJS JWT contract. Split pure token decoding/claim mapping from FastAPI `Depends` and WebSocket extraction so application code does not import FastAPI. |
| Shared infrastructure | MongoDB, filesystem storage, and GPS implementations are now under `shared/infrastructure`, with legacy import shims. | Keep shims temporary and remove them only after all internal imports have been moved. Do not put feature business rules in `shared`. |
| Settings | `backend/shared/settings.py` is only a re-export of `backend.config`; configuration remains global constants with import-time directory creation. | Introduce a typed settings object, validate required production values at startup, and inject configuration where appropriate. |

### Security and correctness conflicts to address first

1. `require_admin` is fail-closed: a missing role no longer grants access, and
   configured administrator roles plus the trusted `admin` claim remain
   accepted. Keep regression tests for missing role, ordinary role, configured
   admin role, and the `admin` claim.
2. Video/frame/diagnosis response models expose `filepath` and `image_path`.
   These can disclose host filesystem layout. Return stable storage keys or
   authenticated resource URLs instead.
3. Query-string JWT transport has been removed because URLs can be logged by
   proxies and browsers. Browser WebSocket clients now use
   `Sec-WebSocket-Protocol: jwt, <token>`; non-browser clients may use an
   Authorization header. Frame images require the Authorization header too,
   so frontend clients fetch them and render Blob URLs rather than appending a
   token to an image URL.
4. CPU-bound YOLO/OpenCV work and synchronous PyMongo calls run from async
   endpoints. Isolate CPU work in a worker/process and use a non-blocking
   database strategy or controlled thread execution; otherwise a few requests
   can block the event loop.
5. The FastAPI service must continue to validate the shared JWT issuer,
   audience, algorithm, key type, and role mapping exactly as agreed with the
   NestJS backend. Any claim-name or signing-key change requires coordinated,
   versioned rollout; never silently broaden accepted algorithms.

### NestJS auth-backend compatibility constraints

No NestJS source tree is present in this repository snapshot, so this audit
verified the documented contract rather than modifying or building that
application. The first part of this README remains authoritative for NestJS.
Future work in this repository must preserve:

- bearer access tokens in `Authorization: Bearer <token>`;
- user-id aliases `user_id`, `userId`, `sub`, `id`, and `_id`;
- role aliases `role`, `userRole`, and `roles[0]`;
- ownership and admin checks on every road-damage resource;
- the NestJS ownership of signup, login, refresh, password-reset, user-profile,
  and administrator workflows.

Do not alter `AUTH_JWT_*` behavior, add FastAPI-owned user records, or couple
the road-damage Mongo database to the authentication database without an
explicit, versioned integration design.

### Incident response: exposed bearer token

On 2026-11-30 an access token was pasted into an external conversation. The
FastAPI service is a JWT verifier and cannot revoke one already-issued,
stateless NestJS access token. The NestJS authentication service owner must
invalidate the affected session/refresh token (or rotate the shared signing
key if individual-token revocation is unavailable), then the user must sign in
again. Rotating the shared key requires updating the NestJS issuer and the
FastAPI `AUTH_JWT_SECRET`/public-key configuration together and restarting
both services; do not rotate only one side.

The FastAPI transport no longer accepts tokens in query strings for frame
images or camera WebSockets. Any frontend still using those URLs must move to
the documented Authorization-header image fetch and WebSocket-subprotocol
flow before deployment.

### Frontend authentication transport migration

This is an intentional security improvement and a small, required frontend
breaking change. Do not restore `?token=<JWT>` support for convenience.
Tokens in URLs are exposed through application/server logs, browser history,
proxy logs, analytics, copied links, and screenshots. Use these patterns
instead:

| Feature | Removed pattern | Required pattern |
| --- | --- | --- |
| Protected REST endpoints | JWT in a query string | `Authorization: Bearer <accessToken>` |
| Frame image | `<img src="/api/frames/{id}/image?token=...">` | `fetch` with the Authorization header, then `URL.createObjectURL(await response.blob())` for the `<img>` source |
| Camera WebSocket in a browser | `ws://host/api/camera/ws?token=...` | `new WebSocket("ws://host/api/camera/ws", ["jwt", accessToken])` |
| Camera WebSocket outside a browser | JWT query string | `Authorization: Bearer <accessToken>` where the client supports headers |

Blob URLs are temporary browser-local references, not credentials. Revoke a
Blob URL with `URL.revokeObjectURL(url)` when its image component unmounts or
is replaced. The frontend handoff documents contain working examples.

Existing clients that still send `?token=...` receive `401 Unauthorized` by
design. Update them rather than weakening the backend. If an access token is
ever pasted into chat, committed, or visible in logs, revoke that session or
refresh token in the NestJS auth backend, sign in again, and remove/redact the
logs where practical.

### Diagnosis-provider availability

Gemini `503 UNAVAILABLE` means the provider is temporarily at capacity; it is
not an authentication, MongoDB, or architecture error. The diagnosis adapter
uses `GEMINI_MODEL` as its primary model and automatically tries
`GEMINI_FALLBACK_MODEL` only after a primary 5xx response. Defaults are
`gemini-3.6-flash` and `gemini-3.5-flash-lite`. Set either value explicitly in
the deployment environment after confirming its availability for the relevant
Google project. A final 503 remains retryable and returns `Retry-After: 30`.

### Recommended implementation order for the next AI

1. Move the remaining legacy helper implementations used by videos and
   diagnoses behind feature ports; then remove compatibility shims one feature
   at a time.
2. Centralize all production adapter wiring in `api/dependencies.py` and add
   unit tests that use fakes for each use case.
3. Add a durable job worker, typed configuration, safe storage references,
   request logging/redaction, integration tests, and CI before production.

### Verification requirements

Before claiming a migration complete, run the backend test suite, static
compile/type/lint checks, and endpoint authorization tests using a working
Python environment. Also run the NestJS build, unit tests, e2e tests, and lint
in the separate auth-backend repository. A physical file move or compatibility
re-export alone is not a completed Clean Architecture migration.
