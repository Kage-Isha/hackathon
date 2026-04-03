from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import datetime, timedelta
from users.models import DoctorProfile
from appointments.models import Schedule


class Command(BaseCommand):
    help = 'Generate time slots for all doctors based on their specialization'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing schedules before generating new ones',
        )

    def handle(self, *args, **options):
        # Clear existing schedules if requested
        if options['clear']:
            Schedule.objects.all().delete()
            self.stdout.write(self.style.WARNING('Cleared all existing schedules'))

        doctors = DoctorProfile.objects.filter(is_available=True)
        
        if not doctors.exists():
            self.stdout.write(self.style.WARNING('No available doctors found'))
            return

        created_count = 0
        skipped_count = 0

        for doctor in doctors:
            self.stdout.write(f'Processing Dr. {doctor.user.get_full_name()} ({doctor.specialization})')
            
            # Determine if this is a specialist (not general practice)
            is_specialist = self.is_specialist(doctor.specialization)
            
            # Generate schedules for each day of the week
            schedules_created = self.create_doctor_schedule(doctor, is_specialist)
            created_count += schedules_created
            
            if schedules_created == 0:
                skipped_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully generated schedules!\n'
                f'Total doctors processed: {doctors.count()}\n'
                f'Schedules created: {created_count}\n'
                f'Doctors skipped: {skipped_count}'
            )
        )

    def is_specialist(self, specialization):
        """Determine if a doctor is a specialist based on their specialization"""
        general_keywords = ['general', 'gp', 'family', 'primary care', 'general practice']
        specialization_lower = specialization.lower()
        
        return not any(keyword in specialization_lower for keyword in general_keywords)

    def create_doctor_schedule(self, doctor, is_specialist):
        """Create schedule slots for a doctor"""
        days_of_week = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT']
        created_count = 0

        for day in days_of_week:
            if is_specialist:
                # Specialists: 2-hour slots between 9 AM and 5 PM
                slots = self.generate_specialist_slots(day)
            else:
                # General doctors: continuous 9 AM to 5 PM
                slots = self.generate_general_slots(day)

            for slot_data in slots:
                # Check if this schedule already exists
                if not Schedule.objects.filter(
                    doctor=doctor,
                    day_of_week=slot_data['day_of_week'],
                    start_time=slot_data['start_time'],
                    end_time=slot_data['end_time']
                ).exists():
                    Schedule.objects.create(
                        doctor=doctor,
                        **slot_data
                    )
                    created_count += 1

        return created_count

    def generate_specialist_slots(self, day):
        """Generate single 2-hour slot for specialists between 9 AM and 5 PM"""
        # Create only one 2-hour slot per day at 10 AM
        start_time = datetime.strptime('10:00', '%H:%M').time()
        end_time = datetime.strptime('12:00', '%H:%M').time()
        
        return [{
            'day_of_week': day,
            'start_time': start_time,
            'end_time': end_time,
            'is_available': True
        }]

    def generate_general_slots(self, day):
        """Generate continuous 9 AM to 5 PM slot for general doctors"""
        start_time = datetime.strptime('09:00', '%H:%M').time()
        end_time = datetime.strptime('17:00', '%H:%M').time()
        
        return [{
            'day_of_week': day,
            'start_time': start_time,
            'end_time': end_time,
            'is_available': True
        }]


# Helper function to check if a specialization is considered a specialist
def get_specialist_specializations():
    """Return list of specializations that should be treated as specialists"""
    return [
        'cardiology', 'dermatology', 'ent', 'otolaryngology', 'gastroenterology',
        'endocrinology', 'hematology', 'infectious disease', 'nephrology',
        'neurology', 'oncology', 'pulmonology', 'rheumatology', 'urology',
        'orthopedics', 'pediatrics', 'psychiatry', 'radiology', 'surgery',
        'anesthesiology', 'pathology', 'ophthalmology', 'gynecology',
        'obstetrics', 'plastic surgery', 'neurosurgery', 'cardiothoracic surgery'
    ]
