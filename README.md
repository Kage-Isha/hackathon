# Hospital Appointment Management System

A comprehensive hospital management system built with Django, featuring automated appointment booking, doctor scheduling, and payment integration.

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- pip (Python package manager)

### Installation (Automatic - Windows)
If you are on Windows, simply run the setup script:
```cmd
./setup_project.bat
```
This will install dependencies, run migrations, and seed initial data.

### Installation (Manual - All Platforms)
1.  **Clone the Repository**:
    ```bash
    git clone <repository_url>
    cd hospital_appointment
    ```
2.  **Environment Setup**:
    Copy `.env.example` to `.env` and configure accordingly. Use `EMAIL_BACKEND_TYPE=console` for local testing.
3.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```
4.  **Database Preparation**:
    ```bash
    python manage.py makemigrations
    python manage.py migrate
    ```
5.  **Initialize Data**:
    Run the seeding command to populate departments and doctors:
    ```bash
    python manage.py seed_data
    ```

## 🛠 Features

### For Patients
- **Registration & Verification**: Secure signup with 6-digit email OTP verification.
- **Appointment Booking**: Book by department or specific doctor.
- **Khalti Integration**: Secure payment for appointments.
- **History & Records**: View past prescriptions and medical history.

### For Doctors
- **Personal Dashboard**: Track today's schedule and upcoming patients.
- **Medical Records**: Update diagnosis and prescriptions for completed appointments.
- **Schedule Management**: Doctors can be marked as available/unavailable.

### For Administrators
- **Admin Dashboard**: Overview of hospital statistics and pending tasks.
- **Doctor Assignment**: Assign specialists to general patient inquiries.
- **Payment Verification**: Verify cash and offline payments easily.

## 🔑 Default Accounts (After Seeding)
- **Admin**: `admin@hospital.com` / `adminpassword123`
- **Doctors**:
    - `ram@hospital.com` / `doctor123` (Cardiology)
    - `sita@hospital.com` / `doctor123` (Neurology)
    - `laxmi@hospital.com` / `doctor123` (ENT)

## 🏗 Project Structure
- `users/`: Handles CustomUser models, profiles, and authentication.
- `appointments/`: Core logic for booking, scheduling, and payments.
- `templates/`: Professional, responsive UI layouts.
- `static/`: Custom CSS and JavaScript for dynamic features.

## 📞 Support
For technical issues or feature requests, contact the hospital IT department at `admin@hospital.com`.
