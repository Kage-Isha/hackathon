#!/usr/bin/env python
import os
import django
import sys

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hospital_appointment.settings')
django.setup()

from users.models import DoctorProfile
from appointments.models import Schedule
from appointments.services import DoctorService
from datetime import date, timedelta

def test_doctor_schedules():
    # Test Dr. Laxmi Newar (ENT - Specialist)
    specialist = DoctorProfile.objects.filter(user__first_name='Laxmi', user__last_name='Newar').first()
    if specialist:
        print(f'=== SPECIALIST ===')
        print(f'Doctor: {specialist}')
        print(f'Specialization: {specialist.specialization}')
        
        # Check schedules
        schedules = Schedule.objects.filter(doctor=specialist)
        print(f'Total schedules: {schedules.count()}')
        
        # Show some schedules
        for schedule in schedules[:3]:
            print(f'  {schedule.get_day_of_week_display()}: {schedule.start_time} - {schedule.end_time}')
        
        # Check available slots for tomorrow
        tomorrow = date.today() + timedelta(days=1)
        slots = DoctorService.get_available_slots(specialist, tomorrow)
        print(f'Available slots for {tomorrow}: {len(slots)}')
        if slots:
            print('First few slots:')
            for i, slot in enumerate(slots[:5]):
                print(f'  {i+1}. {slot["start_time"]} - {slot["end_time"]}')
        else:
            print('No available slots found')
    
    print('\n=== GENERAL DOCTOR ===')
    # Test a general doctor
    general = DoctorProfile.objects.filter(specialization__icontains='general').first()
    if general:
        print(f'Doctor: {general}')
        print(f'Specialization: {general.specialization}')
        
        # Check schedules
        schedules = Schedule.objects.filter(doctor=general)
        print(f'Total schedules: {schedules.count()}')
        
        # Show some schedules
        for schedule in schedules[:2]:
            print(f'  {schedule.get_day_of_week_display()}: {schedule.start_time} - {schedule.end_time}')
        
        # Check available slots for tomorrow
        tomorrow = date.today() + timedelta(days=1)
        slots = DoctorService.get_available_slots(general, tomorrow)
        print(f'Available slots for {tomorrow}: {len(slots)}')
        if slots:
            print('First few slots:')
            for i, slot in enumerate(slots[:5]):
                print(f'  {i+1}. {slot["start_time"]} - {slot["end_time"]}')
        else:
            print('No available slots found')
    else:
        print('No general doctor found')

if __name__ == '__main__':
    test_doctor_schedules()
