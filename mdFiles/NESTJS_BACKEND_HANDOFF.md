# NestJS Backend Handoff - JWT + React + Road Damage Integration

This document explains how the NestJS auth backend should be configured so it works with the React frontend and the FastAPI road-damage backend.

## Current NestJS Config

You shared this config:

```ts
export default () => ({
  jwt: {
    secret: "SECRET",
  },
  database: {
    connectionString: "mongodb://localhost:27017/vcu_db",
  },
});
```

And this `.env`:

```env
MONGO_URL=mongodb://localhost:27017/vcu_db

MAIL_HOST=smtp.gmail.com
MAIL_PORT=587
EMAIL_USER=rayenbenbechir8@gmail.com
EMAIL_PASS=utdz qxfh upfz bkac

RESET_PASSWORD_URL=http://localhost:5173/reset-password
```

## Goal

The NestJS backend should remain the source of JWT auth for the React app, while the FastAPI road-damage backend verifies those JWTs and uses them to scope every user request.

## Important Secret Requirement

The FastAPI backend now expects the **same JWT signing secret** that NestJS uses.

Use:

- `AUTH_JWT_SECRET=SECRET`
- `AUTH_JWT_ALGORITHM=HS256`

in the FastAPI environment, or make sure the FastAPI backend receives the equivalent shared secret through `JWT_SECRET` or `ACCESS_TOKEN_SECRET`.

If the NestJS backend changes the secret, the FastAPI backend must be updated to match.

## What the JWT Must Contain

The access token should include enough claims for the FastAPI backend to identify the user.

Recommended claims:

- `sub` or `user_id`
- `name`
- `email`
- `role`
- optionally `userId` and `userRole` for compatibility

Example payload:

```json
{
  "sub": "66b1a1234567890abc123456",
  "user_id": "66b1a1234567890abc123456",
  "name": "Rayen Ben Bechir",
  "email": "rayenbenbechir8@gmail.com",
  "role": "admin"
}
```

The FastAPI backend accepts any of these keys for the user id:

- `user_id`
- `userId`
- `sub`
- `id`
- `_id`

## Required NestJS Auth Behavior

The NestJS auth backend should continue to provide:

- signup
- login
- refresh token
- forgot password
- reset password
- change password
- user update/delete
- fetch one user
- fetch all users

If those already exist, keep them. The main requirement is that the issued access token stays compatible with the FastAPI backend.

## FastAPI Backend Expectations

The road-damage backend now protects:

- videos
- frames
- live sessions
- diagnoses
- stats

Protected endpoints require:

- `Authorization: Bearer <access_token>`

The React frontend must pass the same token issued by NestJS.

## WebSocket Requirement

For live camera sessions, the frontend should connect to:

- `new WebSocket('ws://localhost:8000/api/camera/ws', ['jwt', accessToken])`

The FastAPI backend uses that token to attach the live session to the authenticated user.

## Database

NestJS MongoDB connection:

- `mongodb://localhost:27017/vcu_db`

Keep the database name consistent across environments if the auth service stores users there.

## Email / Reset Password

Current mail config:

- host: `smtp.gmail.com`
- port: `587`
- email user: `rayenbenbechir8@gmail.com`
- email pass: Gmail app password

Reset password page:

- `http://localhost:5173/reset-password`

The reset flow should keep working as it already does:

1. user requests password reset
2. NestJS generates reset token
3. email contains a link to the React reset page
4. React submits the reset token and new password back to NestJS

## Frontend Integration Rules

The React app should:

- store the access token after login
- send `Authorization: Bearer <token>` on protected REST requests
- send `['jwt', accessToken]` as WebSocket subprotocols; never put a JWT in a URL
- redirect to login if no token exists
- hide admin views unless the token role is admin

## User Scope Rules

The FastAPI backend now scopes data by JWT user.

That means:

- normal users can only see their own data
- admins can see all users and all user activity

The NestJS backend does not need to duplicate that scoping logic, but it must issue a consistent JWT so the FastAPI backend can enforce it.

## Recommended Acceptance Criteria

The integration is complete when:

- NestJS login returns a JWT signed with the shared secret
- React stores and sends that JWT correctly
- FastAPI accepts the JWT and returns user-scoped data
- live camera WebSocket works with the same JWT
- admin users can see all users and all road-damage data
- password reset continues to work through email

## Summary

Keep the NestJS JWT secret as:

- `SECRET`

and make sure the FastAPI backend is configured with the same signing key and `HS256`.

That is the critical requirement for the two backends to work together.

