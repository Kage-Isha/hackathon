from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import datetime, timedelta
from django.db import transaction
from users.models import CustomUser, DoctorProfile, PatientProfile
from appointments.models import Department, Schedule, Appointment
import random

class Command(BaseCommand):
    help = 'Create comprehensive dummy data for the hospital appointment system'

    def handle(self, *args, **options):
        self.stdout.write('Creating dummy data...')
        
        with transaction.atomic():
            # Create departments
            self.create_departments()
            
            # Create doctors with specializations
            self.create_doctors()
            
            # Create schedules for doctors
            self.create_schedules()
            
            # Create some sample patients
            self.create_patients()
            
            # Create some sample appointments
            self.create_appointments()
        
        self.stdout.write(self.style.SUCCESS('Dummy data created successfully!'))

    def create_departments(self):
        """Create departments for different medical specializations"""
        departments_data = [
            {'name': 'General Medicine', 'description': 'General medical care and primary healthcare'},
            {'name': 'Cardiology', 'description': 'Heart and cardiovascular system diseases'},
            {'name': 'Neurology', 'description': 'Brain, spinal cord, and nervous system disorders'},
            {'name': 'Orthopedics', 'description': 'Bones, joints, ligaments, and muscles'},
            {'name': 'Pediatrics', 'description': 'Medical care for infants, children, and adolescents'},
            {'name': 'Gynecology & Obstetrics', 'description': 'Female reproductive system and childbirth'},
            {'name': 'Dermatology', 'description': 'Skin, hair, and nail disorders'},
            {'name': 'Psychiatry', 'description': 'Mental health and psychiatric disorders'},
            {'name': 'ENT (Otolaryngology)', 'description': 'Ear, nose, and throat disorders'},
            {'name': 'Ophthalmology', 'description': 'Eye care and vision disorders'},
            {'name': 'Gastroenterology', 'description': 'Digestive system disorders'},
            {'name': 'Pulmonology', 'description': 'Respiratory system and lung diseases'},
            {'name': 'Nephrology', 'description': 'Kidney diseases and disorders'},
            {'name': 'Endocrinology', 'description': 'Hormonal and metabolic disorders'},
            {'name': 'Oncology', 'description': 'Cancer treatment and management'},
            {'name': 'Rheumatology', 'description': 'Autoimmune and inflammatory disorders'},
            {'name': 'Urology', 'description': 'Urinary tract and male reproductive system'},
            {'name': 'Anesthesiology', 'description': 'Anesthesia and pain management'},
            {'name': 'Radiology', 'description': 'Medical imaging and diagnostics'},
            {'name': 'Pathology', 'description': 'Laboratory diagnostics and disease analysis'},
        ]

        for dept_data in departments_data:
            department, created = Department.objects.get_or_create(
                name=dept_data['name'],
                defaults={'description': dept_data['description'], 'is_active': True}
            )
            if created:
                self.stdout.write(f'Created department: {department.name}')

    def create_doctors(self):
        """Create doctors with Nepali specializations and qualifications"""
        
        # Nepali names for doctors
        first_names = ['Ram', 'Sita', 'Gopal', 'Laxmi', 'Bikash', 'Anita', 'Ramesh', 'Pramila', 
                       'Sanjay', 'Mina', 'Kiran', 'Sabita', 'Bishnu', 'Rita', 'Madhav', 'Kamala',
                       'Hari', 'Gita', 'Shyam', 'Saraswati', 'Narayan', 'Devi', 'Mahesh', 'Renu']
        
        last_names = ['Sharma', 'Adhikari', 'Thapa', 'Magar', 'Gurung', 'Rai', 'Limbu', 'Tamang',
                     'Newar', 'Bajgai', 'Khadka', 'Joshi', 'K.C.', 'Poudel', 'Bista', 'Dahal',
                     'Bhattarai', 'Karki', 'Acharya', 'Pandey', 'Shakya', 'Manandhar', 'Malla']

        doctors_data = [
            {
                'specialization': 'General Medicine',
                'qualification': 'MBBS, MD (General Medicine)',
                'experience_years': 8,
                'consultation_fee': 500,
                'bio': 'Experienced general physician providing comprehensive primary healthcare services.',
                'is_available': True,
                'is_general': True,
                'gender': 'M',
            },
            {
                'specialization': 'Cardiology',
                'qualification': 'MBBS, MD (Cardiology), FACC',
                'experience_years': 12,
                'consultation_fee': 1500,
                'bio': 'Specialized in heart diseases, hypertension, and cardiac emergencies.',
                'is_available': True,
                'gender': 'M',
            },
            {
                'specialization': 'Neurology',
                'qualification': 'MBBS, MD (Neurology), DM (Neurology)',
                'experience_years': 10,
                'consultation_fee': 1200,
                'bio': 'Expert in treating brain disorders, epilepsy, and neurological conditions.',
                'is_available': True,
                'gender': 'F',
            },
            {
                'specialization': 'Orthopedics',
                'qualification': 'MBBS, MS (Orthopedics), MCh (Orthopedics)',
                'experience_years': 15,
                'consultation_fee': 1000,
                'bio': 'Specialized in bone fractures, joint replacements, and sports injuries.',
                'is_available': True,
                'gender': 'M',
            },
            {
                'specialization': 'Pediatrics',
                'qualification': 'MBBS, MD (Pediatrics), DCH',
                'experience_years': 7,
                'consultation_fee': 800,
                'bio': 'Dedicated to child healthcare from newborn to adolescent care.',
                'is_available': True,
                'gender': 'F',
            },
            {
                'specialization': 'Gynecology & Obstetrics',
                'qualification': 'MBBS, MS (OBGYN), FOGSI',
                'experience_years': 9,
                'consultation_fee': 900,
                'bio': 'Expert in women\'s health, pregnancy care, and gynecological surgeries.',
                'is_available': True,
                'gender': 'F',
            },
            {
                'specialization': 'Dermatology',
                'qualification': 'MBBS, MD (Dermatology), DVD',
                'experience_years': 6,
                'consultation_fee': 700,
                'bio': 'Specialized in skin diseases, cosmetic dermatology, and hair disorders.',
                'is_available': True,
                'gender': 'F',
            },
            {
                'specialization': 'Psychiatry',
                'qualification': 'MBBS, MD (Psychiatry), DPM',
                'experience_years': 8,
                'consultation_fee': 800,
                'bio': 'Mental health specialist providing treatment for depression, anxiety, and psychiatric disorders.',
                'is_available': True,
                'gender': 'M',
            },
            {
                'specialization': 'ENT (Otolaryngology)',
                'qualification': 'MBBS, MS (ENT), DLO',
                'experience_years': 7,
                'consultation_fee': 600,
                'bio': 'Expert in ear, nose, throat disorders and head & neck surgeries.',
                'is_available': True,
                'gender': 'M',
            },
            {
                'specialization': 'Ophthalmology',
                'qualification': 'MBBS, MS (Ophthalmology), DOMS',
                'experience_years': 9,
                'consultation_fee': 700,
                'bio': 'Eye care specialist providing comprehensive ophthalmic services.',
                'is_available': True,
                'gender': 'F',
            },
            {
                'specialization': 'Gastroenterology',
                'qualification': 'MBBS, MD (Gastroenterology), DM (Gastroenterology)',
                'experience_years': 11,
                'consultation_fee': 1100,
                'bio': 'Specialized in digestive diseases, liver disorders, and endoscopic procedures.',
                'is_available': True,
                'gender': 'M',
            },
            {
                'specialization': 'Pulmonology',
                'qualification': 'MBBS, MD (Pulmonary Medicine), DTCD',
                'experience_years': 8,
                'consultation_fee': 900,
                'bio': 'Expert in respiratory diseases, asthma, COPD, and critical care.',
                'is_available': True,
                'gender': 'M',
            },
            {
                'specialization': 'Nephrology',
                'qualification': 'MBBS, MD (Nephrology), DM (Nephrology)',
                'experience_years': 10,
                'consultation_fee': 1200,
                'bio': 'Kidney specialist providing dialysis and renal care services.',
                'is_available': True,
                'gender': 'F',
            },
            {
                'specialization': 'Endocrinology',
                'qualification': 'MBBS, MD (Endocrinology), DM (Endocrinology)',
                'experience_years': 7,
                'consultation_fee': 1000,
                'bio': 'Specialized in diabetes, thyroid disorders, and hormonal diseases.',
                'is_available': True,
                'gender': 'F',
            },
            {
                'specialization': 'Oncology',
                'qualification': 'MBBS, MD (Oncology), DM (Medical Oncology)',
                'experience_years': 12,
                'consultation_fee': 2000,
                'bio': 'Cancer specialist providing chemotherapy and oncology care.',
                'is_available': True,
                'gender': 'M',
            },
            {
                'specialization': 'Rheumatology',
                'qualification': 'MBBS, MD (Medicine), DM (Rheumatology)',
                'experience_years': 6,
                'consultation_fee': 1000,
                'bio': 'Expert in arthritis, autoimmune diseases, and rheumatic disorders.',
                'is_available': True,
                'gender': 'F',
            },
            {
                'specialization': 'Urology',
                'qualification': 'MBBS, MS (Urology), MCh (Urology)',
                'experience_years': 9,
                'consultation_fee': 1100,
                'bio': 'Specialized in urinary tract diseases and male reproductive health.',
                'is_available': True,
                'gender': 'M',
            },
            {
                'specialization': 'Anesthesiology',
                'qualification': 'MBBS, MD (Anesthesiology), DA',
                'experience_years': 8,
                'consultation_fee': 800,
                'bio': 'Anesthesia specialist for surgical procedures and pain management.',
                'is_available': True,
                'gender': 'M',
            },
            {
                'specialization': 'Radiology',
                'qualification': 'MBBS, MD (Radiology), DMRD',
                'experience_years': 7,
                'consultation_fee': 600,
                'bio': 'Medical imaging expert providing diagnostic radiology services.',
                'is_available': True,
                'gender': 'F',
            },
            {
                'specialization': 'Pathology',
                'qualification': 'MBBS, MD (Pathology), DCPath',
                'experience_years': 6,
                'consultation_fee': 500,
                'bio': 'Laboratory medicine specialist providing diagnostic pathology services.',
                'is_available': True,
                'gender': 'M',
            },
        ]

        for i, doctor_data in enumerate(doctors_data):
            # Create user account
            username = f"dr_{doctor_data['specialization'].lower().replace(' ', '_').replace('&', 'and')}_{i+1}"
            email = f"{username}@hospital.com"
            
            user, created = CustomUser.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'first_name': random.choice(first_names),
                    'last_name': random.choice(last_names),
                    'user_type': 'DOCTOR',
                    'is_email_verified': True,
                    'is_active': True,
                }
            )
            
            if created:
                user.set_password('doctor123')
                user.phone = f"984{random.randint(1000000, 9999999)}"
                user.save()
                
                # Create doctor profile
                doctor_profile = DoctorProfile.objects.create(
                    user=user,
                    license_number=f"NEP-MED-{1000 + i}",
                    specialization=doctor_data['specialization'],
                    qualification=doctor_data['qualification'],
                    experience_years=doctor_data['experience_years'],
                    consultation_fee=doctor_data['consultation_fee'],
                    gender=doctor_data['gender'],
                    bio=doctor_data['bio'],
                    is_available=doctor_data['is_available'],
                    location=random.choice([
                        'Kathmandu Medical Center, Kathmandu',
                        'Patan Hospital, Lalitpur',
                        'BPKIHS, Dharan',
                        'Teaching Hospital, Kathmandu',
                        'Civil Hospital, Kathmandu',
                        'Bir Hospital, Kathmandu',
                        'Manipal Hospital, Pokhara',
                        'Grande Hospital, Kathmandu',
                        'Norvic Hospital, Kathmandu',
                        'Om Hospital, Kathmandu'
                    ]),
                    clinic_address=random.choice([
                        'Maharajgunj, Kathmandu',
                        'Patan Dhoka, Lalitpur',
                        'Dharan, Sunsari',
                        'Maharajgunj, Kathmandu',
                        'Bansbari, Kathmandu',
                        'Lakeside, Pokhara',
                        'Thapathali, Kathmandu',
                        'Balkhu, Kathmandu',
                        'New Baneshwor, Kathmandu'
                    ])
                )
                
                self.stdout.write(f'Created doctor: Dr. {user.get_full_name()} - {doctor_data["specialization"]}')

    def create_schedules(self):
        """Create schedules for doctors with the specified time constraints"""
        
        # Time slots for specialists (2 hours per day, 3-6 times per week)
        specialist_time_slots = [
            ('09:00', '11:00'),  # 9 AM - 11 AM (no 30 min gap before 9 AM shift)
            ('11:30', '13:30'),  # 11:30 AM - 1:30 PM
            ('14:00', '16:00'),  # 2 PM - 4 PM
            ('16:30', '18:30'),  # 4:30 PM - 6:30 PM
        ]
        
        # General doctor works 24 hours with 2 days holiday per week
        general_doctor = DoctorProfile.objects.filter(specialization='General Medicine').first()
        
        if general_doctor:
            # Create 24-hour schedule for general doctor (except 2 days off)
            days_off = ['SUN', 'MON']  # Example: Sunday and Monday off
            days = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']
            
            for day in days:
                if day not in days_off:
                    Schedule.objects.get_or_create(
                        doctor=general_doctor,
                        day_of_week=day,
                        defaults={
                            'start_time': '00:00',
                            'end_time': '23:59',
                            'is_available': True,
                        }
                    )
        
        # Create schedules for specialists
        specialists = DoctorProfile.objects.exclude(specialization='General Medicine')
        
        for doctor in specialists:
            # Randomly select 3-6 days per week
            days = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT']
            num_days = random.randint(3, 6)
            selected_days = random.sample(days, num_days)
            
            for day in selected_days:
                # Assign 1 time slot per day (2 hours)
                time_slot = random.choice(specialist_time_slots)
                
                Schedule.objects.get_or_create(
                    doctor=doctor,
                    day_of_week=day,
                    defaults={
                        'start_time': time_slot[0],
                        'end_time': time_slot[1],
                        'is_available': True,
                    }
                )
        
        self.stdout.write('Created schedules for all doctors')

    def create_patients(self):
        """Create sample patients"""
        
        # Nepali names for patients
        first_names = ['Amit', 'Rina', 'Suman', 'Anjali', 'Rohit', 'Pooja', 'Bikash', 'Sunita', 'Nabin', 'Kriti']
        last_names = ['Shrestha', 'Karki', 'Thapa', 'Magar', 'Gurung', 'Rai', 'Limbu', 'Tamang']
        
        patient_names = [
            ('Amit', 'Shrestha', 'MALE'),
            ('Rina', 'Karki', 'FEMALE'),
            ('Suman', 'Thapa', 'MALE'),
            ('Anjali', 'Magar', 'FEMALE'),
            ('Rohit', 'Gurung', 'MALE'),
            ('Pooja', 'Rai', 'FEMALE'),
            ('Bikash', 'Tamang', 'MALE'),
            ('Sunita', 'Newar', 'FEMALE'),
            ('Nabin', 'Bajgai', 'MALE'),
            ('Kriti', 'Khadka', 'FEMALE'),
        ]
        
        for i, (first_name, last_name, gender) in enumerate(patient_names):
            username = f"patient_{i+1}"
            email = f"{username}@gmail.com"
            
            user, created = CustomUser.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'first_name': first_name,
                    'last_name': last_name,
                    'user_type': 'PATIENT',
                    'is_email_verified': True,
                    'is_active': True,
                }
            )
            
            if created:
                user.set_password('patient123')
                user.phone = f"984{random.randint(1000000, 9999999)}"
                user.save()
                
                # Create patient profile
                PatientProfile.objects.create(
                    user=user,
                    date_of_birth=datetime(1980 + random.randint(18, 60), 
                                         random.randint(1, 12), 
                                         random.randint(1, 28)).date(),
                    gender=gender,
                    address=f"{random.choice(['Kathmandu', 'Pokhara', 'Biratnagar', 'Birgunj', 'Dharan'])}, Nepal",
                    emergency_contact_name=f"{random.choice(first_names)} {random.choice(last_names)}",
                    emergency_contact_phone=f"984{random.randint(1000000, 9999999)}",
                    blood_group=random.choice(['A+', 'A-', 'B+', 'B-', 'O+', 'O-', 'AB+', 'AB-']),
                    medical_history=random.choice(['Hypertension', 'Diabetes', 'Asthma', 'None']),
                    allergies=random.choice(['Penicillin', 'Dust', 'None']),
                )
                
                self.stdout.write(f'Created patient: {user.get_full_name()}')

    def create_appointments(self):
        """Create some sample appointments"""
        
        patients = PatientProfile.objects.all()[:5]
        doctors = DoctorProfile.objects.filter(is_available=True)
        
        for patient in patients:
            # Create 2-3 appointments per patient
            for _ in range(random.randint(2, 3)):
                doctor = random.choice(doctors)
                
                # Find an available date and time
                today = timezone.now().date()
                future_date = today + timedelta(days=random.randint(1, 30))
                
                # Get doctor's schedule for that day
                day_of_week = future_date.strftime('%a').upper()
                if day_of_week == 'MON':
                    day_of_week = 'MON'
                elif day_of_week == 'TUE':
                    day_of_week = 'TUE'
                elif day_of_week == 'WED':
                    day_of_week = 'WED'
                elif day_of_week == 'THU':
                    day_of_week = 'THU'
                elif day_of_week == 'FRI':
                    day_of_week = 'FRI'
                elif day_of_week == 'SAT':
                    day_of_week = 'SAT'
                elif day_of_week == 'SUN':
                    day_of_week = 'SUN'
                
                schedule = Schedule.objects.filter(
                    doctor=doctor,
                    day_of_week=day_of_week,
                    is_available=True
                ).first()
                
                if schedule:
                    # Create appointment
                    status = random.choice(['SCHEDULED', 'COMPLETED', 'CANCELLED'])
                    
                    Appointment.objects.create(
                        patient=patient,
                        doctor=doctor,
                        appointment_date=future_date,
                        start_time=schedule.start_time,
                        end_time=schedule.end_time,
                        symptoms=random.choice([
                            'Fever and headache',
                            'Chest pain',
                            'Joint pain',
                            'Stomach pain',
                            'Skin rash',
                            'Regular checkup'
                        ]),
                        status=status,
                        notes=random.choice(['Patient is stable', 'Requires follow-up', 'Emergency case']),
                    )
        
        self.stdout.write('Created sample appointments')
