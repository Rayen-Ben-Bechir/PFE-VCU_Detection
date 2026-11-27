# React Frontend Integration Guide for NestJS Auth Backend

Use this document as a handoff prompt for another AI or a frontend developer. It describes the current backend and what the React frontend must implement to integrate correctly.

## Project Summary

This backend is a NestJS + MongoDB authentication API with:

- user signup
- login with JWT access token + refresh token
- protected routes with Bearer token auth
- password change
- forgot password
- reset password via emailed link token
- user update/delete
- direct email testing endpoint
- file upload endpoint

The frontend to build is a React app that consumes these endpoints.

## Backend Stack

- NestJS
- MongoDB with Mongoose
- JWT authentication
- Nodemailer email sending
- ValidationPipe enabled globally
- CORS enabled globally

## Current Environment Variables

The backend expects the following values in `.env`:

```env
MONGO_URL=mongodb://localhost:27017/testauth

MAIL_HOST=smtp.gmail.com
MAIL_PORT=587
EMAIL_USER=your_gmail_address@gmail.com
EMAIL_PASS=your_gmail_app_password

RESET_PASSWORD_URL=http://localhost:5173/reset-password
```

Notes:
- `EMAIL_PASS` should be a Gmail app password, not the normal Gmail login password.
- `RESET_PASSWORD_URL` should point to the React reset password page.
- The backend currently uses `MAIL_HOST`, `MAIL_PORT`, `EMAIL_USER`, and `EMAIL_PASS`.
- The password reset email will use `RESET_PASSWORD_URL` if present.

## Important Backend Routes

### Auth Routes

#### `POST /auth/signup`
Creates a new user.

Body example:

```json
{
  "name": "John Doe",
  "email": "john@example.com",
  "password": "Pass123",
  "phoneNumber": "12345678",
  "region": "Tunis",
  "role": "Client",
  "image": "https://example.com/profile.jpg"
}
```

#### `POST /auth/login`
Logs a user in and returns tokens.

Body example:

```json
{
  "email": "john@example.com",
  "password": "Pass123"
}
```

Expected response shape:

```json
{
  "accessToken": "...",
  "refreshToken": "...",
  "userId": "...",
  "name": "..."
}
```

#### `PUT /auth/change-password`
Protected route.

Headers:

```http
Authorization: Bearer ACCESS_TOKEN
```

Body example:

```json
{
  "oldPassword": "Pass123",
  "newPassword": "Newpass123"
}
```

#### `POST /auth/forgot-password`
Generates a reset token and sends an email to the user if the email exists in MongoDB.

Body example:

```json
{
  "email": "john@example.com"
}
```

Important:
- If the email does not exist in the database, the backend still returns a generic success message.
- The frontend should not expect the reset email to be sent unless the user already exists.

Expected response:

```json
{
  "message": "If this user exists, they will receive an email"
}
```

#### `PUT /auth/reset-password`
Resets password using the token from the email link.

Body example:

```json
{
  "resetToken": "TOKEN_FROM_EMAIL",
  "newPassword": "Newpass123"
}
```

#### `POST /auth/refresh`
Refreshes tokens.

Body example:

```json
{
  "refreshToken": "REFRESH_TOKEN_HERE"
}
```

#### `GET /auth/connect/:id`
Protected route to fetch one user.

Headers:

```http
Authorization: Bearer ACCESS_TOKEN
```

#### `GET /auth/connect2`
Protected route to fetch all users.

Headers:

```http
Authorization: Bearer ACCESS_TOKEN
```

#### `PUT /auth/:userId`
Updates a user by ID.

Body example:

```json
{
  "name": "Updated Name",
  "email": "newemail@example.com",
  "password": "Newpass123",
  "phoneNumber": "87654321",
  "region": "Sousse",
  "role": "Mechanical",
  "image": "https://example.com/new-image.jpg"
}
```

#### `DELETE /auth/:userId`
Deletes a user by ID.

### Email Route

#### `POST /email/send`
Direct email test route.

Body example:

```json
{
  "recipients": ["rayenbenbechir.7@gmail.com"],
  "subject": "Test email",
  "html": "hello"
}
```

This route is useful to verify SMTP independently from auth.

### Upload Route

#### `POST /upload`
Multipart form-data file upload.

Form-data example:
- key: `photo`
- type: `File`

Response shape:

```json
{
  "message": "File uploaded successfully!",
  "filename": "...",
  "url": "http://localhost:3000/uploads/..."
}
```

## Password Reset Flow

The backend currently sends a reset link by email.

Flow:

1. User enters email in React forgot-password page.
2. React calls `POST /auth/forgot-password`.
3. Backend checks whether the user exists.
4. If yes, backend creates a reset token and sends an email.
5. Email contains a link like:

```text
http://localhost:5173/reset-password?token=RESET_TOKEN
```

6. React reset-password page reads the `token` from the URL.
7. React submits `resetToken` + `newPassword` to `PUT /auth/reset-password`.

## Frontend Requirements

Build a React frontend with these pages or components:

- Login page
- Signup page
- Forgot password page
- Reset password page
- Protected dashboard or home page
- Profile update page

## Frontend Integration Rules

### Authentication Storage

Store `accessToken` securely in browser storage for now.

Suggested approach:
- `localStorage` for quick integration
- later move to httpOnly cookies if needed

### HTTP Client

Use a reusable API client such as Axios.

Required behavior:
- attach `Authorization: Bearer <accessToken>` for protected requests
- handle 401 responses
- optionally call refresh token endpoint when access token expires

### Protected Route Handling

React should protect routes like:
- dashboard
- profile page
- change password page
- users list page

If no token exists, redirect to `/login`.

### Forgot Password Page

The page should:
- accept email input
- call `POST /auth/forgot-password`
- show a message after submission
- tell the user to check email

### Reset Password Page

The page should:
- read `token` from URL query string
- let the user enter new password
- submit `resetToken` and `newPassword` to the backend
- show success or error feedback

## Suggested React Environment Variables

Example `.env` for the frontend:

```env
VITE_API_URL=http://localhost:3000
VITE_RESET_PASSWORD_URL=http://localhost:5173/reset-password
```

If using Create React App instead of Vite, use:

```env
REACT_APP_API_URL=http://localhost:3000
REACT_APP_RESET_PASSWORD_URL=http://localhost:5173/reset-password
```

## UI/UX Notes

Keep the UI simple and clear:

- login form
- signup form
- forgot password form
- reset password form
- clear success/error messages
- loading state on submission
- redirect user after login

## Acceptance Criteria

The integration is complete when:

- a user can sign up from React
- a user can log in and receive tokens
- protected pages send the Bearer token correctly
- forgot password sends an email link
- reset password page can read the token and update the password
- direct email testing still works through `/email/send`

## Recommended Final Task for Another AI

Implement a React frontend that connects to this NestJS backend, with clean form handling, auth token storage, protected routes, forgot-password/reset-password flow, and API client wiring.

If needed, keep the reset-password email flow link-based, not OTP-based.
