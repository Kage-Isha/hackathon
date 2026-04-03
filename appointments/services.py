from django.utils import timezone
from django.core.exceptions import ValidationError
from .models import Appointment, Schedule


class AppointmentService:
    @staticmethod
    def book_appointment(patient, doctor, appointment_date, appointment_time, end_time, symptoms):
        """
        Book an appointment with comprehensive validation
        """
        # Create appointment instance
        appointment = Appointment(
            patient=patient,
            doctor=doctor,
            appointment_date=appointment_date,
            appointment_time=appointment_time,
            end_time=end_time,
            symptoms=symptoms,
            status='SCHEDULED'
        )
        
        # Validate and save
        appointment.full_clean()
        appointment.save()
        
        return appointment
    
    @staticmethod
    def cancel_appointment(appointment, reason=""):
        """
        Cancel an appointment with validation
        """
        if appointment.status in ['COMPLETED', 'CANCELLED']:
            raise ValidationError("Cannot cancel a completed or already cancelled appointment.")
        
        appointment.status = 'CANCELLED'
        if reason:
            appointment.notes = f"Cancellation reason: {reason}"
        appointment.save()
        
        return appointment
    
    @staticmethod
    def reschedule_appointment(appointment, new_date, new_appointment_time, new_end_time):
        """
        Reschedule an appointment
        """
        if appointment.status in ['COMPLETED', 'CANCELLED']:
            raise ValidationError("Cannot reschedule a completed or cancelled appointment.")
        
        # Check if new slot is available
        old_date = appointment.appointment_date
        old_appointment_time = appointment.appointment_time
        old_end_time = appointment.end_time
        
        appointment.appointment_date = new_date
        appointment.appointment_time = new_appointment_time
        appointment.end_time = new_end_time
        
        try:
            appointment.full_clean()
            appointment.save()
        except ValidationError:
            # Revert changes if validation fails
            appointment.appointment_date = old_date
            appointment.appointment_time = old_appointment_time
            appointment.end_time = old_end_time
            raise
        
        return appointment
    
    @staticmethod
    def confirm_appointment(appointment):
        """
        Confirm an appointment
        """
        if appointment.status not in ['SCHEDULED']:
            raise ValidationError("Only scheduled appointments can be confirmed.")
        
        appointment.status = 'CONFIRMED'
        appointment.save()
        
        return appointment
    
    @staticmethod
    def complete_appointment(appointment, diagnosis="", prescription="", tests_recommended=""):
        """
        Complete an appointment and create medical record
        """
        if appointment.status not in ['CONFIRMED', 'IN_PROGRESS']:
            raise ValidationError("Only confirmed or in-progress appointments can be completed.")
        
        appointment.status = 'COMPLETED'
        appointment.save()
        
        # Create medical record
        from .models import MedicalRecord
        medical_record = MedicalRecord.objects.create(
            appointment=appointment,
            diagnosis=diagnosis,
            prescription=prescription,
            tests_recommended=tests_recommended
        )
        
        return medical_record


class DoctorService:
    @staticmethod
    def get_available_doctors(date=None, specialization=None):
        """
        Get available doctors for a specific date and/or specialization
        """
        from users.models import DoctorProfile
        
        doctors = DoctorProfile.objects.filter(is_available=True)
        
        if specialization:
            doctors = doctors.filter(specialization__icontains=specialization)
        
        if date:
            # Filter doctors who have schedule on this day
            day_of_week = date.strftime('%a').upper()
            
            doctors_with_schedule = doctors.filter(
                schedules__day_of_week=day_of_week,
                schedules__is_available=True
            ).distinct()
            
            return doctors_with_schedule
        
        return doctors
    
    @staticmethod
    def get_doctor_schedule(doctor, date):
        """
        Get doctor's available schedule for a specific date
        """
        day_of_week = date.strftime('%a').upper()
        
        schedules = Schedule.objects.filter(
            doctor=doctor,
            day_of_week=day_of_week,
            is_available=True
        )
        
        return schedules
    
    @staticmethod
    def get_available_slots(doctor, date):
        """
        Get available time slots for a doctor on a specific date
        """
        from datetime import datetime, timedelta
        
        # Get the day of week for the given date
        day_of_week_map = {
            0: 'MON', 1: 'TUE', 2: 'WED', 3: 'THU', 
            4: 'FRI', 5: 'SAT', 6: 'SUN'
        }
        day_of_week = day_of_week_map[date.weekday()]
        
        # Get doctor's schedule for this day
        schedules = Schedule.objects.filter(
            doctor=doctor,
            day_of_week=day_of_week,
            is_available=True
        )
        
        if not schedules.exists():
            return []
        
        # Get booked appointments for this date
        booked_appointments = Appointment.objects.filter(
            doctor=doctor,
            appointment_date=date,
            status__in=['SCHEDULED', 'CONFIRMED', 'IN_PROGRESS']
        ).values_list('appointment_time', 'end_time')
        
        available_slots = []
        
        for schedule in schedules:
            # Show each schedule as a single shift (don't break it into smaller slots)
            if not DoctorService.is_slot_booked(schedule.start_time, schedule.end_time, booked_appointments):
                available_slots.append({
                    'start_time': schedule.start_time.strftime('%H:%M'),
                    'end_time': schedule.end_time.strftime('%H:%M')
                })
        
        return available_slots
    
    @staticmethod
    def is_slot_booked(slot_start, slot_end, booked_appointments):
        """Check if a time slot conflicts with any booked appointments"""
        for booked_start, booked_end in booked_appointments:
            # Check for overlap
            if (slot_start < booked_end and slot_end > booked_start):
                return True
        return False


class PatientService:
    @staticmethod
    def get_appointment_history(patient, limit=None):
        """
        Get patient's appointment history
        """
        appointments = Appointment.objects.filter(patient=patient).order_by('-appointment_date', '-appointment_time')
        
        if limit:
            appointments = appointments[:limit]
        
        return appointments
    
    @staticmethod
    def get_upcoming_appointments(patient):
        """
        Get upcoming appointments for a patient
        """
        return Appointment.objects.filter(
            patient=patient,
            appointment_date__gte=timezone.now().date(),
            status__in=['SCHEDULED', 'CONFIRMED']
        ).order_by('appointment_date', 'appointment_time')
    
    @staticmethod
    def can_book_appointment(patient, doctor):
        """
        Check if patient can book appointment with doctor
        """
        # Check if patient has any pending appointments with the same doctor
        pending_appointments = Appointment.objects.filter(
            patient=patient,
            doctor=doctor,
            status__in=['SCHEDULED', 'CONFIRMED', 'IN_PROGRESS'],
            appointment_date__gte=timezone.now().date()
        ).exists()
        
        return not pending_appointments
