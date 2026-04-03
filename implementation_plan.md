# Implementation Plan - Fix Email Verification and Sending

The goal is to resolve issues with email sending by moving credentials to environment variables, optimizing the registration flow by sending emails in the background using Celery, and enforcing email verification for user access.

## User Review Required

> [!IMPORTANT]
> To actually send emails via Gmail, you will need to:
> 1. Use a real Gmail address.
> 2. Generate an **App Password** from your Google Account settings (Security > 2-Step Verification > App passwords).
> 3. Provide these in a `.env` file which I will help you create.

> [!WARNING]
> Enforcing email verification will prevent users from logging in until they click the link in their email. I will add a way to resend the verification email if they miss it.

## Proposed Changes

### 1. Configuration and Environment Variables
Move sensitive email settings to a `.env` file using `python-decouple`.

#### [MODIFY] [settings.py](file:///c:/Users/Acer/Desktop/hakathon/hospital_appointment/settings.py)
 - Use `config()` from `decouple` for `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, etc.
 - Set `EMAIL_BACKEND` to `django.core.mail.backends.console.EmailBackend` if no credentials are provided, to avoid errors during development.

#### [NEW] [.env](file:///c:/Users/Acer/Desktop/hakathon/.env) [NEW]
 - Create a template `.env` file with placeholders for SMTP settings.

### 2. Background Email Sending
Move the email sending logic to a Celery task to prevent registration timeouts.

#### [MODIFY] [services.py](file:///c:/Users/Acer/Desktop/hakathon/users/services.py)
 - Extract `send_verification_email` logic into a reusable helper or prepare it for a Celery task.

#### [NEW] [tasks.py](file:///c:/Users/Acer/Desktop/hakathon/users/tasks.py) [NEW]
 - Create a new `send_verification_email_task` that handles the actual `send_mail` call.

#### [MODIFY] [views.py](file:///c:/Users/Acer/Desktop/hakathon/users/views.py)
 - Update `PatientRegistrationView` and `DoctorRegistrationView` to call the Celery task instead of sending email synchronously.

### 3. Enforce Email Verification
Prevent unverified users from accessing the system.

#### [MODIFY] [views.py](file:///c:/Users/Acer/Desktop/hakathon/users/views.py)
 - Update `CustomLoginView` to check `user.is_email_verified`.
 - If not verified, log the user out and redirect them to the resend verification page with a helpful message.

### 4. UI/UX Improvements

#### [MODIFY] [login.html](file:///c:/Users/Acer/Desktop/hakathon/templates/users/login.html)
 - Add a "Didn't receive verification email?" link.

## Open Questions

1. Should we completely block login for unverified users, or just show a warning banner until they verify? (Proposed: Block login to ensure email validity).
2. Do you have a Redis or RabbitMQ server running for Celery? If not, I can stick to synchronous sending for now but optimize it.

## Verification Plan

### Automated Tests
 - I will attempt to run a mock test for the email sending task if possible.
 - Verify that `generate_verification_token` creates a valid token in the database.

### Manual Verification
 - Register a new user and check the console/logs for the email output (using `ConsoleBackend`).
 - Attempt to log in with an unverified user and verify the redirect to the resend page.
 - Copy the verification link from the console and visit it to verify the account.
 - Confirm that the user can now log in successfully.
