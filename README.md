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
