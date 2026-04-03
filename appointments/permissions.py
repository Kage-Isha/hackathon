from django.core.exceptions import PermissionDenied
from django.contrib.auth.mixins import UserPassesTestMixin
from functools import wraps


def patient_required(view_func):
    """Decorator to ensure user is a patient"""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            raise PermissionDenied("Authentication required")
        
        if request.user.user_type != 'PATIENT':
            raise PermissionDenied("Patient access required")
        
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def doctor_required(view_func):
    """Decorator to ensure user is a doctor"""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            raise PermissionDenied("Authentication required")
        
        if request.user.user_type != 'DOCTOR':
            raise PermissionDenied("Doctor access required")
        
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def admin_required(view_func):
    """Decorator to ensure user is an admin"""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            raise PermissionDenied("Authentication required")
        
        if not (request.user.user_type == 'ADMIN' or request.user.is_superuser):
            raise PermissionDenied("Admin access required")
        
        return view_func(request, *args, **kwargs)
    return _wrapped_view


class PatientRequiredMixin(UserPassesTestMixin):
    """Mixin to ensure user is a patient"""
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.user_type == 'PATIENT'
    
    def handle_no_permission(self):
        raise PermissionDenied("Patient access required")


class DoctorRequiredMixin(UserPassesTestMixin):
    """Mixin to ensure user is a doctor"""
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.user_type == 'DOCTOR'
    
    def handle_no_permission(self):
        raise PermissionDenied("Doctor access required")


class AdminRequiredMixin(UserPassesTestMixin):
    """Mixin to ensure user is an admin"""
    def test_func(self):
        return self.request.user.is_authenticated and (
            self.request.user.user_type == 'ADMIN' or self.request.user.is_superuser
        )
    
    def handle_no_permission(self):
        raise PermissionDenied("Admin access required")


class EmailVerifiedRequiredMixin(UserPassesTestMixin):
    """Mixin to ensure user's email is verified"""
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.is_email_verified
    
    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            raise PermissionDenied("Authentication required")
        else:
            raise PermissionDenied("Email verification required. Please verify your email address.")


class IsPatientOwnerMixin(UserPassesTestMixin):
    """Mixin to ensure user owns the patient profile"""
    def test_func(self):
        if not self.request.user.is_authenticated:
            return False
        
        if self.request.user.user_type != 'PATIENT':
            return False
        
        # Check if user owns the patient profile
        try:
            patient_id = self.kwargs.get('patient_id') or self.kwargs.get('pk')
            return self.request.user.patient_profile.id == int(patient_id)
        except (ValueError, AttributeError):
            return False
    
    def handle_no_permission(self):
        raise PermissionDenied("Access denied: You can only access your own profile.")


class IsDoctorOrAdminMixin(UserPassesTestMixin):
    """Mixin to ensure user is a doctor or admin"""
    def test_func(self):
        return self.request.user.is_authenticated and (
            self.request.user.user_type in ['DOCTOR', 'ADMIN'] or
            self.request.user.is_superuser
        )
    
    def handle_no_permission(self):
        raise PermissionDenied("Doctor or admin access required")


class CanAccessMedicalRecordMixin(UserPassesTestMixin):
    """Mixin to ensure user can access medical records"""
    def test_func(self):
        if not self.request.user.is_authenticated:
            return False
        
        # Admin can access all medical records
        if self.request.user.user_type == 'ADMIN' or self.request.user.is_superuser:
            return True
        
        # Doctor can access medical records of their own patients
        if self.request.user.user_type == 'DOCTOR':
            try:
                from .models import MedicalRecord
                medical_record_id = self.kwargs.get('pk')
                medical_record = MedicalRecord.objects.get(id=medical_record_id)
                return medical_record.appointment.doctor.user == self.request.user
            except (MedicalRecord.DoesNotExist, ValueError):
                return False
        
        # Patient can access their own medical records
        if self.request.user.user_type == 'PATIENT':
            try:
                from .models import MedicalRecord
                medical_record_id = self.kwargs.get('pk')
                medical_record = MedicalRecord.objects.get(id=medical_record_id)
                return medical_record.appointment.patient.user == self.request.user
            except (MedicalRecord.DoesNotExist, ValueError):
                return False
        
        return False
    
    def handle_no_permission(self):
        raise PermissionDenied("Access denied: You cannot access this medical record.")


class CanManageAppointmentMixin(UserPassesTestMixin):
    """Mixin to ensure user can manage appointments"""
    def test_func(self):
        if not self.request.user.is_authenticated:
            return False
        
        # Admin can manage all appointments
        if self.request.user.user_type == 'ADMIN' or self.request.user.is_superuser:
            return True
        
        try:
            from .models import Appointment
            appointment_id = self.kwargs.get('pk')
            appointment = Appointment.objects.get(id=appointment_id)
            
            # Doctor can manage their own appointments
            if self.request.user.user_type == 'DOCTOR':
                return appointment.doctor.user == self.request.user
            
            # Patient can manage their own appointments
            if self.request.user.user_type == 'PATIENT':
                return appointment.patient.user == self.request.user
            
        except (Appointment.DoesNotExist, ValueError):
            return False
        
        return False
    
    def handle_no_permission(self):
        raise PermissionDenied("Access denied: You cannot manage this appointment.")


def check_email_verification(view_func):
    """Decorator to check email verification"""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            raise PermissionDenied("Authentication required")
        
        if not request.user.is_email_verified:
            raise PermissionDenied("Email verification required. Please verify your email address.")
        
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def check_appointment_ownership(view_func):
    """Decorator to check appointment ownership"""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            raise PermissionDenied("Authentication required")
        
        try:
            from .models import Appointment
            appointment_id = kwargs.get('pk')
            appointment = Appointment.objects.get(id=appointment_id)
            
            # Check ownership based on user type
            if request.user.user_type == 'PATIENT':
                if appointment.patient.user != request.user:
                    raise PermissionDenied("Access denied: You can only access your own appointments.")
            elif request.user.user_type == 'DOCTOR':
                if appointment.doctor.user != request.user:
                    raise PermissionDenied("Access denied: You can only access your own appointments.")
            elif not (request.user.user_type == 'ADMIN' or request.user.is_superuser):
                raise PermissionDenied("Access denied")
            
        except Appointment.DoesNotExist:
            raise PermissionDenied("Appointment not found")
        
        return view_func(request, *args, **kwargs)
    return _wrapped_view
