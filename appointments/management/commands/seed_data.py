from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from appointments.models import Department, Schedule, Appointment
from users.models import DoctorProfile, PatientProfile
from django.utils import timezone
from datetime import time
import random

User = get_user_model()

class Command(BaseCommand):
    help = 'Seeds the database with initial departments, doctors, and schedules.'

    def handle(self, *args, **kwargs):
        self.stdout.write('Seeding data...')

        # 1. Create Departments
        departments_data = [
            {'name': 'Cardiology', 'description': 'Heart and vascular diseases', 'floor': '1st Floor'},
            {'name': 'Neurology', 'description': 'Brain and nervous system', 'floor': '2nd Floor'},
            {'name': 'Gastroenterology', 'description': 'Digestive system diseases', 'floor': '1st Floor'},
            {'name': 'ENT', 'description': 'Ear, Nose, and Throat', 'floor': '3rd Floor'},
            {'name': 'Pediatrics', 'description': 'Children health', 'floor': 'Ground Floor'},
        ]

        departments = []
        for dep_data in departments_data:
            dep, created = Department.objects.get_or_create(name=dep_data['name'], defaults=dep_data)
            departments.append(dep)
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created department: {dep.name}'))

        # 2. Create Doctors
        doctors_info = [
            {'first_name': 'Ram', 'last_name': 'Sharma', 'email': 'ram@hospital.com', 'specialization': 'Cardiology', 'dep_idx': 0},
            {'first_name': 'Sita', 'last_name': 'Adhikari', 'email': 'sita@hospital.com', 'specialization': 'Neurology', 'dep_idx': 1},
            {'first_name': 'Laxmi', 'last_name': 'Newar', 'email': 'laxmi@hospital.com', 'specialization': 'ENT', 'dep_idx': 3},
            {'first_name': 'Hari', 'last_name': 'Pandey', 'email': 'hari@hospital.com', 'specialization': 'Pediatrics', 'dep_idx': 4},
        ]

        for doc_info in doctors_info:
            email = doc_info['email']
            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    'username': email.split('@')[0],
                    'user_type': 'DOCTOR',
                    'first_name': doc_info['first_name'],
                    'last_name': doc_info['last_name'],
                    'is_email_verified': True
                }
            )
            if created:
                user.set_password('doctor123')
                user.save()
            
            # Create/Update Doctor Profile
            profile, _ = DoctorProfile.objects.get_or_create(
                user=user,
                defaults={
                    'license_number': f'MC-{random.randint(1000, 9999)}',
                    'specialization': doc_info['specialization'],
                    'qualification': 'MBBS, MD',
                    'experience_years': random.randint(5, 20),
                    'consultation_fee': 1000.00 if doc_info['dep_idx'] < 3 else 800.00,
                    'gender': 'M' if doc_info['first_name'] in ['Ram', 'Hari'] else 'F',
                    'department': departments[doc_info['dep_idx']]
                }
            )

            # 3. Create Schedules
            days = ['MON', 'TUE', 'WED', 'THU', 'FRI']
            for day in days:
                Schedule.objects.get_or_create(
                    doctor=profile,
                    day_of_week=day,
                    start_time=time(9, 0),
                    end_time=time(17, 0),
                    defaults={'is_available': True}
                )
            
            self.stdout.write(self.style.SUCCESS(f'Setup doctor: {user.get_full_name()}'))

        # 4. Create a default Admin if none exists
        admin_email = 'admin@hospital.com'
        if not User.objects.filter(email=admin_email).exists():
            User.objects.create_superuser(
                username='hospital_admin',
                email=admin_email,
                password='adminpassword123',
                first_name='Hospital',
                last_name='Admin',
                user_type='ADMIN'
            )
            self.stdout.write(self.style.SUCCESS(f'Created admin: {admin_email} (Pass: adminpassword123)'))

        self.stdout.write(self.style.SUCCESS('Database seeding completed successfully!'))
