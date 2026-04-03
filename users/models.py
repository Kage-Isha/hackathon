from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import RegexValidator
import uuid
from django.utils import timezone


class CustomUser(AbstractUser):
    USER_TYPES = (
        ('PATIENT', 'Patient'),
        ('DOCTOR', 'Doctor'),
        ('ADMIN', 'Admin'),
    )
    
    
    phone_validator = RegexValidator(
        regex=r'^(98|97)\d{8}$',
        message="Phone number must be 10 digits and start with 98 or 97."
    )
    
    email = models.EmailField(unique=True)
    user_type = models.CharField(max_length=10, choices=USER_TYPES, default='PATIENT')
    phone = models.CharField(max_length=20, blank=True, validators=[phone_validator])
    is_email_verified = models.BooleanField(default=False)
    email_verification_token = models.CharField(max_length=100, blank=True)
    email_verification_sent = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']
    
    def __str__(self):
        return f"{self.email} ({self.user_type})"
    
    def generate_verification_token(self):
        import secrets
        import string
        self.email_verification_token = ''.join(secrets.choice(string.digits) for i in range(6))
        self.email_verification_sent = timezone.now()
        self.save()
        return self.email_verification_token
    
    def is_verification_token_valid(self, token):
        if not self.email_verification_token or not self.email_verification_sent:
            return False
        
        # Check if token matches and is not expired (24 hours)
        token_age = timezone.now() - self.email_verification_sent
        if token_age.total_seconds() > 86400:  # 24 hours
            return False
            
        return self.email_verification_token == token


class PatientProfile(models.Model):
    GENDER_CHOICES = (
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    )
    
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='patient_profile')
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    address = models.TextField()
    emergency_contact_name = models.CharField(max_length=100)
    emergency_contact_phone = models.CharField(max_length=20, validators=[CustomUser.phone_validator])
    medical_history = models.TextField(blank=True)
    allergies = models.TextField(blank=True)
    blood_group = models.CharField(max_length=10, blank=True)
    
    def __str__(self):
        return f"Patient: {self.user.get_full_name()}"
    
    @property
    def age(self):
        from datetime import date
        today = date.today()
        return today.year - self.date_of_birth.year - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))


class DoctorProfile(models.Model):
    GENDER_CHOICES = (
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    )
    
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='doctor_profile')
    profile_picture = models.ImageField(upload_to='doctor_profiles/', blank=True, null=True, help_text="Upload a professional profile picture")
    license_number = models.CharField(max_length=50, unique=True)
    specialization = models.CharField(max_length=100)
    qualification = models.TextField()
    experience_years = models.PositiveIntegerField(default=0)
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=2)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    bio = models.TextField(blank=True)
    is_available = models.BooleanField(default=True)
    location = models.CharField(max_length=200, blank=True, help_text="Hospital/Clinic location")
    clinic_address = models.TextField(blank=True, help_text="Full clinic address")
    department = models.ForeignKey('appointments.Department', on_delete=models.SET_NULL, null=True, blank=True, related_name='doctors')
    
    def __str__(self):
        return f"Dr. {self.user.get_full_name()} ({self.specialization})"
    
    @property
    def average_rating(self):
        """Calculate average rating for this doctor"""
        from appointments.models import Review
        reviews = Review.objects.filter(doctor=self)
        if reviews.exists():
            return sum(review.rating for review in reviews) / reviews.count()
        return 0
    
    @property
    def total_reviews(self):
        """Get total number of reviews for this doctor"""
        from appointments.models import Review
        return Review.objects.filter(doctor=self).count()
