from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import date, timedelta
import uuid

from users.models import CustomUser, DoctorProfile, PatientProfile
from django.contrib.auth import get_user_model

User = get_user_model()


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField()
    floor = models.CharField(max_length=50)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.name


class Schedule(models.Model):
    DAYS_OF_WEEK = [
        ('MON', 'Monday'),
        ('TUE', 'Tuesday'),
        ('WED', 'Wednesday'),
        ('THU', 'Thursday'),
        ('FRI', 'Friday'),
        ('SAT', 'Saturday'),
        ('SUN', 'Sunday'),
    ]
    
    doctor = models.ForeignKey('users.DoctorProfile', on_delete=models.CASCADE, related_name='schedules')
    day_of_week = models.CharField(max_length=3, choices=DAYS_OF_WEEK)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_available = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ['doctor', 'day_of_week', 'start_time', 'end_time']
    
    def __str__(self):
        return f"{self.doctor} - {self.get_day_of_week_display()} ({self.start_time} to {self.end_time})"


class Payment(models.Model):
    PAYMENT_STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
        ('REFUNDED', 'Refunded'),
    ]
    
    PAYMENT_METHOD_CHOICES = [
        ('KHALTI', 'Khalti'),
        ('CASH', 'Cash'),
        ('BANK_TRANSFER', 'Bank Transfer'),
    ]
    
    appointment = models.OneToOneField('Appointment', on_delete=models.CASCADE, related_name='payment')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='KHALTI')
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='PENDING')
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    khalti_token = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Payment {self.id} - {self.appointment} - {self.amount}"
    
    @property
    def is_paid(self):
        return self.status == 'COMPLETED'


class Appointment(models.Model):
    STATUS_CHOICES = [
        ('SCHEDULED', 'Scheduled'),
        ('CONFIRMED', 'Confirmed'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
        ('NO_SHOW', 'No Show'),
    ]
    
    patient = models.ForeignKey('users.PatientProfile', on_delete=models.CASCADE, related_name='appointments')
    doctor = models.ForeignKey('users.DoctorProfile', on_delete=models.CASCADE, related_name='appointments', null=True, blank=True)
    department = models.ForeignKey('Department', on_delete=models.SET_NULL, null=True, blank=True)
    appointment_date = models.DateField(db_index=True)
    appointment_time = models.TimeField(db_index=True)  # Renamed from start_time for clarity
    end_time = models.TimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='SCHEDULED', db_index=True)
    reason_for_visit = models.TextField(help_text="Reason for the appointment", blank=True)
    symptoms = models.TextField(help_text="Describe your symptoms or reason for visit")
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by_admin = models.BooleanField(default=False, help_text="Whether this appointment was created by an admin")
    
    # Notification tracking
    reminder_30h_sent = models.BooleanField(default=False)
    reminder_24h_sent = models.BooleanField(default=False)
    
    @property
    def is_reschedulable(self):
        """Check if appointment can be rescheduled (more than 24 hours before)"""
        if self.status not in ['SCHEDULED', 'CONFIRMED']:
            return False
            
        appointment_datetime = timezone.make_aware(
            timezone.datetime.combine(self.appointment_date, self.appointment_time)
        )
        now = timezone.now()
        
        # Check if current time is more than 24 hours before appointment
        return (appointment_datetime - now).total_seconds() > 86400  # 24 hours
    
    class Meta:
        # Remove unique constraint since doctor can be null initially
        unique_together = ['doctor', 'appointment_date', 'appointment_time']
    
    def __str__(self):
        doctor_info = f"{self.doctor}" if self.doctor else "Unassigned"
        return f"{self.patient} - {doctor_info} on {self.appointment_date} at {self.appointment_time}"
    
    @property
    def calculated_price(self):
        """Calculate the price based on doctor or default price"""
        if self.doctor and self.doctor.consultation_fee:
            return float(self.doctor.consultation_fee)
        # Attempt to get default fee from settings or use a safer fallback
        from django.conf import settings
        return getattr(settings, 'DEFAULT_CONSULTATION_FEE', 500.00)
    
    @property
    def is_paid(self):
        """Check if appointment is paid for"""
        return hasattr(self, 'payment') and self.payment.is_paid
    
    @property
    def needs_payment(self):
        """Check if payment is still needed"""
        return not self.is_paid
    
    def clean(self):
        # Check if appointment is in the future
        if self.appointment_date < timezone.now().date():
            raise ValidationError("Appointment date cannot be in the past.")
        
        # Check if appointment_time is before end_time
        if self.appointment_time >= self.end_time:
            raise ValidationError("Start time must be before end time.")
        
        # Check for double booking only if doctor is assigned
        if self.doctor:
            conflicting_appointments = Appointment.objects.filter(
                doctor=self.doctor,
                appointment_date=self.appointment_date,
                status__in=['SCHEDULED', 'CONFIRMED', 'IN_PROGRESS']
            ).exclude(pk=self.pk).filter(
                models.Q(appointment_time__lt=self.end_time, end_time__gt=self.appointment_time)
            )
            
            if conflicting_appointments.exists():
                raise ValidationError("This time slot is already booked for the doctor.")
    
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
    
    @property
    def duration_minutes(self):
        from datetime import datetime, date
        start = datetime.combine(date.min, self.appointment_time)
        end = datetime.combine(date.min, self.end_time)
        return (end - start).total_seconds() / 60


class MedicalRecord(models.Model):
    appointment = models.OneToOneField(Appointment, on_delete=models.CASCADE, related_name='medical_record')
    diagnosis = models.TextField()
    prescription = models.TextField(blank=True)
    tests_recommended = models.TextField(blank=True)
    follow_up_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Medical Record for {self.appointment}"


class AppointmentManager(models.Manager):
    def get_available_slots(self, doctor, date):
        """Get available time slots for a doctor on a specific date"""
        from datetime import datetime, timedelta
        
        # Get doctor's schedule for that day
        day_of_week = date.strftime('%a').upper()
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
        
        schedules = Schedule.objects.filter(
            doctor=doctor,
            day_of_week=day_of_week,
            is_available=True
        )
        
        available_slots = []
        
        for schedule in schedules:
            # Get existing appointments for this schedule
            existing_appointments = self.filter(
                doctor=doctor,
                appointment_date=date,
                status__in=['SCHEDULED', 'CONFIRMED', 'IN_PROGRESS']
            )
            
            # Generate time slots (30-minute intervals)
            current_time = datetime.combine(date, schedule.start_time)
            end_time = datetime.combine(date, schedule.end_time)
            
            while current_time + timedelta(minutes=30) <= end_time:
                slot_end = current_time + timedelta(minutes=30)
                
                # Check if slot is available
                is_available = not existing_appointments.filter(
                    appointment_time__lt=slot_end.time(),
                    end_time__gt=current_time.time()
                ).exists()
                
                if is_available:
                    available_slots.append({
                        'appointment_time': current_time.time(),
                        'end_time': slot_end.time()
                    })
                
                current_time = slot_end
        
        return available_slots
    
    def get_patient_history(self, patient):
        """Get appointment history for a patient"""
        return self.filter(patient=patient).order_by('-appointment_date')
    
    def get_upcoming_appointments(self, doctor):
        """Get upcoming appointments for a doctor"""
        return self.filter(
            doctor=doctor,
            appointment_date__gte=timezone.now().date(),
            status__in=['SCHEDULED', 'CONFIRMED']
        ).order_by('appointment_date', 'appointment_time')


# Add custom manager to Appointment model
Appointment.add_to_class('objects', AppointmentManager())


class Review(models.Model):
    """
    Patient reviews and ratings for doctors
    """
    doctor = models.ForeignKey('users.DoctorProfile', on_delete=models.CASCADE, related_name='reviews')
    patient = models.ForeignKey('users.PatientProfile', on_delete=models.CASCADE, related_name='reviews')
    appointment = models.ForeignKey(Appointment, on_delete=models.CASCADE, related_name='review')
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Rate from 1 to 5 stars"
    )
    comment = models.TextField(blank=True, help_text="Share your experience with this doctor")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['appointment', 'patient']  # One review per appointment
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Review by {self.patient} for Dr. {self.doctor} - {self.rating} stars"
    
    @property
    def star_display(self):
        return "⭐" * self.rating


class Invoice(models.Model):
    """
    Invoice for completed appointments
    """
    appointment = models.OneToOneField(Appointment, on_delete=models.CASCADE, related_name='invoice')
    invoice_number = models.CharField(max_length=50, unique=True)
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=2)
    additional_charges = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_status = models.CharField(
        max_length=20,
        choices=[
            ('PENDING', 'Pending'),
            ('PAID', 'Paid'),
            ('CANCELLED', 'Cancelled'),
        ],
        default='PENDING'
    )
    payment_method = models.CharField(
        max_length=20,
        choices=[
            ('CASH', 'Cash'),
            ('CARD', 'Card'),
            ('ONLINE', 'Online'),
            ('INSURANCE', 'Insurance'),
        ],
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"Invoice {self.invoice_number} for {self.appointment}"
    
    def save(self, *args, **kwargs):
        if not self.invoice_number:
            # Generate unique invoice number
            from datetime import datetime
            timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
            self.invoice_number = f"INV-{timestamp}-{self.appointment.id}"
        
        # Calculate total amount
        self.total_amount = self.consultation_fee + self.additional_charges - self.discount_amount
        super().save(*args, **kwargs)
