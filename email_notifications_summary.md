# Email Notifications Summary

This document outlines all automated and manual email notifications sent by the Hospital Appointment System.

## 1. Patient Notifications

| Notification Type | Trigger | Purpose |
| :--- | :--- | :--- |
| **Email Verification** | Upon registration | Verifies the patient's email address using a secure 6-digit token. |
| **Appointment Confirmed** | After successful payment | Confirms the booking and provides details (Date, Time, Doctor, Amount Paid). |
| **Doctor Assigned** | Admin assigns a doctor | Notifies the patient which specialist will be seeing them. Also mentions additional fees if applicable. |
| **30-Hour Reminder** | 30h before appointment | A "heads-up" reminder that includes a secure link to **Reschedule or Transfer** the appointment. |
| **24-Hour Final Reminder**| 24h before appointment | Final confirmation of the appointment details and instructions. |
| **Manual Reminder**   | Triggered by Admin | A custom reminder sent by clinic staff if needed. |
| **Follow-up Alert**   | Post-appointment | Sent for medical follow-ups or to request the patient share their experience (Review). |

## 2. Doctor Notifications

| Notification Type | Trigger | Purpose |
| :--- | :--- | :--- |
| **Weekly Summary** | Every Monday morning | Provides a comprehensive report of the previous week's statistics (Total appointments, Earnings, Completion rate). |

## 3. Administrator Notifications

| Notification Type | Trigger | Purpose |
| :--- | :--- | :--- |
| **Daily Report** | Every morning | Summarizes the previous day's activity (Total bookings, Cancellations, New user registrations). |

---

### Technical Details
- **Email Engine**: Django Standard `send_mail` via SMTP.
- **Templates**: All emails are rendered using professional HTML templates located in `templates/*/emails/`.
- **Scheduled Tasks**: Reminders and reports are managed by **Celery** tasks defined in `appointments/tasks.py`.
