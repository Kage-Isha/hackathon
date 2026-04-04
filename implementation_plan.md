# Restrict Client Dashboard Access and Implement Doctor Discovery

Clients (patients) should not be able to access the generic or admin dashboards. They should be redirected to client-specific pages such as their appointment history or profile. Furthermore, clients should have access to a dedicated 'Find Doctors' page, providing them with a clear path to discover and book doctors directly.

## User Review Required

> [!IMPORTANT]
> - This change will prevent patients from ever seeing the "Dashboard" page. Instead, they will be redirected to their "History" page, which contains their upcoming and past appointments, as well as invoices.
> - The 'Find Doctor' button across the application for clients will be routed to the `DoctorListView` so that users can browse and select doctors.

## Proposed Changes

### Appointments Component

#### [MODIFY] [appointments/views.py](file:///c:/Users/Acer/Desktop/hackathon/appointments/views.py)
- Modify `DashboardView.get` or `dispatch` to redirect `PATIENT` users to `appointments:appointment_history`.
- Update `AppointmentBookingView` success URL to `appointments:appointment_history`.
- Update `AppointmentCancelView` success URL to `appointments:appointment_history`.
- Update `PaymentVerificationView` complete payment redirect to `appointments:appointment_history`.

#### [MODIFY] [users/views.py](file:///c:/Users/Acer/Desktop/hackathon/users/views.py)
- Update `profile_view` to redirect `ADMIN` users to `appointments:admin_dashboard` instead of the generic dashboard if they are not a patient or doctor.

### Doctor Discovery

#### [MODIFY] [templates/base.html](file:///c:/Users/Acer/Desktop/hackathon/templates/base.html) and Client Views
- Ensure no "Dashboard" links are visible to patients.
- Ensure that the "Find Doctor" button is prominently displayed for `PATIENT` users.
- Link the "Find Doctor" button to the `appointments:doctor_list` URL (which renders `templates/appointments/doctor_list.html`). This provides the "doctors page for clients" as requested.

### Admin Dashboard Security

#### [MODIFY] [appointments/views.py](file:///c:/Users/Acer/Desktop/hackathon/appointments/views.py)
- Ensure `AdminDashboardView` and other admin views remain strictly restricted to `ADMIN` user type (already handled by `AdminRequiredMixin`).

## Verification Plan

### Automated Tests
- N/A (Manual verification via browser tool)

### Manual Verification
1. Login as a **Patient**.
2. Try to access `/appointments/dashboard/` manually. Verify redirect to `/appointments/history/`.
3. Try to access `/appointments/admin/` manually. Verify redirect to landing with "Access denied" message.
4. Book an appointment and verify the success redirect goes to the History page.
5. Cancel an appointment and verify the success redirect goes to the History page.
6. Verify the "Find Doctor" button on the user's side successfully redirects to the doctors page.
7. Login as an **Admin**.
8. Verify access to `/appointments/admin/` is still functional.
9. Verify "Dashboard" for admin still works.
