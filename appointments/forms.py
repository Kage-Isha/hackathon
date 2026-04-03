from django import forms
from django.utils import timezone
from .models import Appointment, Review
from users.models import DoctorProfile, PatientProfile, CustomUser


class DoctorSearchForm(forms.Form):
    """
    Enhanced doctor search form with location, name, and specialization filters
    """
    search_query = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Search by doctor name...',
            'class': 'form-control'
        })
    )
    specialization = forms.ChoiceField(
        choices=[('', 'All Specializations')],
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    location = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Search by location...',
            'class': 'form-control'
        })
    )
    min_rating = forms.ChoiceField(
        choices=[
            ('', 'Any Rating'),
            ('4', '4+ Stars'),
            ('3', '3+ Stars'),
            ('2', '2+ Stars'),
            ('1', '1+ Stars'),
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Get all specializations from doctors
        specializations = DoctorProfile.objects.values_list('specialization', flat=True).distinct()
        specialization_choices = [('', 'All Specializations')]
        specialization_choices.extend([(spec, spec) for spec in specializations if spec])
        self.fields['specialization'].choices = specialization_choices


class ReviewForm(forms.ModelForm):
    """
    Form for patients to rate and review doctors
    """
    class Meta:
        model = Review
        fields = ['rating', 'comment']
        widgets = {
            'rating': forms.Select(
                choices=[(i, f'{i} Star{"s" if i != 1 else ""}') for i in range(1, 6)],
                attrs={'class': 'form-control'}
            ),
            'comment': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Share your experience with this doctor...',
                'class': 'form-control'
            })
        }
    
    def clean_rating(self):
        rating = self.cleaned_data.get('rating')
        if rating < 1 or rating > 5:
            raise forms.ValidationError("Rating must be between 1 and 5.")
        return rating


class QuickAppointmentForm(forms.ModelForm):
    """Simplified form for quick appointment booking from appointments list"""
    class Meta:
        model = Appointment
        fields = ['doctor', 'appointment_date', 'appointment_time', 'reason_for_visit']
        widgets = {
            'appointment_date': forms.DateInput(attrs={'type': 'date', 'min': timezone.now().date(), 'class': 'form-control'}),
            'appointment_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'reason_for_visit': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Brief reason for visit...', 'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Make doctor optional (admin will assign them)
        self.fields['doctor'].required = False
        
        # Add empty choice for optional selection
        self.fields['doctor'].choices = [('', '----------')] + [
            (obj.pk, f"Dr. {obj.user.get_full_name()} - {obj.specialization}")
            for obj in DoctorProfile.objects.filter(is_available=True)
        ]
        
        # Filter available doctors
        self.fields['doctor'].queryset = DoctorProfile.objects.filter(is_available=True)
        self.fields['doctor'].label_from_instance = lambda obj: f"Dr. {obj.user.get_full_name()} - {obj.specialization}"
        self.fields['doctor'].widget.attrs.update({'class': 'form-control'})
        
        # Set labels
        self.fields['doctor'].label = 'Select Doctor (Optional - Admin will assign if not selected)'
        self.fields['appointment_date'].label = 'Date'
        self.fields['appointment_time'].label = 'Time'
        self.fields['reason_for_visit'].label = 'Reason'

        # Admin-specific fields
        if self.user and self.user.user_type == 'ADMIN':
            self.fields['patient_username'] = forms.CharField(
                max_length=150,
                required=True,
                label="Patient Username/Email",
                widget=forms.TextInput(attrs={'placeholder': 'Enter patient username or email', 'class': 'form-control'})
            )
            # Reorder fields to put patient_username at the top
            field_order = ['patient_username', 'doctor', 'appointment_date', 'appointment_time', 'reason_for_visit']
            self.order_fields(field_order)

    def clean_patient_username(self):
        username = self.cleaned_data.get('patient_username')
        if self.user and self.user.user_type == 'ADMIN' and username:
            try:
                # Search by username or email
                user = CustomUser.objects.filter(
                    models.Q(username=username) | models.Q(email=username)
                ).first()
                
                if not user:
                    raise forms.ValidationError(f"User with username/email '{username}' not found.")
                
                if not hasattr(user, 'patient_profile'):
                    raise forms.ValidationError(f"User '{username}' does not have a patient profile.")
                
                return user.patient_profile
            except Exception as e:
                if isinstance(e, forms.ValidationError):
                    raise e
                raise forms.ValidationError(f"Error validating user: {str(e)}")
        return None
    
    def clean_appointment_date(self):
        appointment_date = self.cleaned_data.get('appointment_date')
        if appointment_date and appointment_date < timezone.now().date():
            raise forms.ValidationError("Appointment date cannot be in the past.")
        return appointment_date
    
        if doctor and appointment_date and appointment_time:
            # Check if doctor has schedule for this day and time
            from .models import Schedule
            day_of_week_map = {
                0: 'MON', 1: 'TUE', 2: 'WED', 3: 'THU', 
                4: 'FRI', 5: 'SAT', 6: 'SUN'
            }
            day_of_week = day_of_week_map[appointment_date.weekday()]
            
            doctor_schedules = Schedule.objects.filter(
                doctor=doctor,
                day_of_week=day_of_week,
                is_available=True
            )
            
            if not doctor_schedules.exists():
                raise forms.ValidationError(f"Dr. {doctor.user.get_full_name()} does not work on {appointment_date.strftime('%A')}s.")
            
            time_in_schedule = False
            for schedule in doctor_schedules:
                if schedule.start_time <= appointment_time < schedule.end_time:
                    time_in_schedule = True
                    break
            
            if not time_in_schedule:
                shift_info = ", ".join([f"{s.start_time.strftime('%H:%M')}-{s.end_time.strftime('%H:%M')}" for s in doctor_schedules])
                raise forms.ValidationError(f"Selected time is outside the doctor's working hours for this day ({shift_info}).")
        
        return cleaned_data
    
    def save(self, commit=True):
        appointment = super().save(commit=False)
        
        # Set additional fields
        if self.user:
            if self.user.user_type == 'PATIENT':
                appointment.patient = self.user.patient_profile
            elif self.user.user_type == 'ADMIN':
                appointment.patient = self.cleaned_data.get('patient_username')
                appointment.created_by_admin = True
        
        # Set end_time to 2 hours after start_time, but not after 5 PM
        if appointment.appointment_time:
            from datetime import datetime, timedelta
            start_dt = datetime.combine(appointment.appointment_date, appointment.appointment_time)
            end_dt = start_dt + timedelta(hours=2)
            
            # Check if end time would be beyond 5 PM (17:00)
            five_pm = datetime.strptime('17:00', '%H:%M').time()
            if end_dt.time() > five_pm:
                # If start time is after 3 PM, set end time to 5 PM
                three_pm = datetime.strptime('15:00', '%H:%M').time()
                if appointment.appointment_time > three_pm:
                    appointment.end_time = five_pm
                else:
                    # This shouldn't happen if validation is working, but handle it gracefully
                    appointment.end_time = five_pm
            else:
                appointment.end_time = end_dt.time()
        
        # Set default values
        appointment.status = 'SCHEDULED'
        
        if commit:
            appointment.save()
        return appointment


class AppointmentBookingForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['doctor', 'department', 'appointment_date', 'appointment_time', 'end_time', 'reason_for_visit', 'symptoms']
        widgets = {
            'appointment_date': forms.DateInput(attrs={'type': 'date', 'min': timezone.now().date()}),
            'appointment_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
            'reason_for_visit': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Reason for appointment...'}),
            'symptoms': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Describe your symptoms or reason for visit...'}),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Make doctor and department optional (admin will assign them)
        self.fields['doctor'].required = False
        self.fields['department'].required = False
        
        # Add empty choice for optional selection
        self.fields['doctor'].choices = [('', '----------')] + [
            (obj.pk, f"Dr. {obj.user.get_full_name()} - {obj.specialization}")
            for obj in DoctorProfile.objects.filter(is_available=True)
        ]
        
        # Filter available doctors
        self.fields['doctor'].queryset = DoctorProfile.objects.filter(is_available=True)
        self.fields['doctor'].label_from_instance = lambda obj: f"Dr. {obj.user.get_full_name()} - {obj.specialization}"

        # Admin-specific fields
        if self.user and self.user.user_type == 'ADMIN':
            self.fields['patient_username'] = forms.CharField(
                max_length=150,
                required=True,
                label="Patient Username/Email",
                widget=forms.TextInput(attrs={'placeholder': 'Enter patient username or email'})
            )
            # Reorder fields to put patient_username at the top
            field_order = ['patient_username', 'doctor', 'department', 'appointment_date', 'appointment_time', 'end_time', 'reason_for_visit', 'symptoms']
            self.order_fields(field_order)

    def clean_patient_username(self):
        username = self.cleaned_data.get('patient_username')
        if self.user and self.user.user_type == 'ADMIN' and username:
            try:
                from users.models import CustomUser
                # Search by username or email
                from django.db.models import Q
                user = CustomUser.objects.filter(
                    Q(username=username) | Q(email=username)
                ).first()
                
                if not user:
                    raise forms.ValidationError(f"User with username/email '{username}' not found.")
                
                if not hasattr(user, 'patient_profile'):
                    raise forms.ValidationError(f"User '{username}' does not have a patient profile.")
                
                return user.patient_profile
            except Exception as e:
                if isinstance(e, forms.ValidationError):
                    raise e
                raise forms.ValidationError(f"Error validating user: {str(e)}")
        return None
    
    def clean_appointment_date(self):
        appointment_date = self.cleaned_data.get('appointment_date')
        if appointment_date and appointment_date < timezone.now().date():
            raise forms.ValidationError("Appointment date cannot be in the past.")
        return appointment_date
    
    def clean(self):
        cleaned_data = super().clean()
        appointment_time = cleaned_data.get('appointment_time')
        end_time = cleaned_data.get('end_time')
        doctor = cleaned_data.get('doctor')
        appointment_date = cleaned_data.get('appointment_date')
        
        # Validate start time falls within doctor's schedule
        if doctor and appointment_date and appointment_time:
            from .models import Schedule
            day_of_week_map = {
                0: 'MON', 1: 'TUE', 2: 'WED', 3: 'THU', 
                4: 'FRI', 5: 'SAT', 6: 'SUN'
            }
            day_of_week = day_of_week_map[appointment_date.weekday()]
            
            # Check if doctor has any schedule for this day
            doctor_schedules = Schedule.objects.filter(
                doctor=doctor,
                day_of_week=day_of_week,
                is_available=True
            )
            
            if not doctor_schedules.exists():
                raise forms.ValidationError(f"Dr. {doctor.user.get_full_name()} does not work on {appointment_date.strftime('%A')}s.")
            
            # Check if requested time falls within any of the doctor's shifts for that day
            time_in_schedule = False
            for schedule in doctor_schedules:
                if schedule.start_time <= appointment_time < schedule.end_time:
                    time_in_schedule = True
                    break
            
            if not time_in_schedule:
                shift_info = ", ".join([f"{s.start_time.strftime('%H:%M')}-{s.end_time.strftime('%H:%M')}" for s in doctor_schedules])
                raise forms.ValidationError(f"Selected time is outside the doctor's working hours for this day ({shift_info}).")
        
        # Auto-calculate end time if only start time is provided
        from datetime import datetime, timedelta
        if appointment_time and not end_time:
            start_dt = datetime.combine(datetime.now().date(), appointment_time)
            end_dt = start_dt + timedelta(hours=2)
            
            # Check if end time would be beyond 5 PM (17:00)
            if end_dt.time() > datetime.strptime('17:00', '%H:%M').time():
                # If start time is after 3 PM, set end time to 5 PM
                if appointment_time > datetime.strptime('15:00', '%H:%M').time():
                    cleaned_data['end_time'] = datetime.strptime('17:00', '%H:%M').time()
                else:
                    raise forms.ValidationError("Start time must be before 3 PM to allow for a 2-hour appointment.")
            else:
                cleaned_data['end_time'] = end_dt.time()
        
        # Get the potentially updated end_time
        end_time = cleaned_data.get('end_time')
        
        # Validate time range
        if appointment_time and end_time:
            if appointment_time >= end_time:
                raise forms.ValidationError("Start time must be before end time.")
            
            # Ensure end time does not exceed 5 PM
            if end_time > datetime.strptime('17:00', '%H:%M').time():
                raise forms.ValidationError("End time cannot be later than 5:00 PM.")
        
        # Check for double booking
        if all([doctor, appointment_date, appointment_time, end_time]):
            conflicting_appointments = Appointment.objects.filter(
                doctor=doctor,
                appointment_date=appointment_date,
                status__in=['SCHEDULED', 'CONFIRMED', 'IN_PROGRESS']
            ).exclude(pk=self.instance.pk).filter(
                appointment_time__lt=end_time,
                end_time__gt=appointment_time
            )
            
            if conflicting_appointments.exists():
                raise forms.ValidationError("This time slot is already booked for the selected doctor.")
        
        return cleaned_data





class AppointmentFilterForm(forms.Form):
    STATUS_CHOICES = [
        ('', 'All Status'),
        ('SCHEDULED', 'Scheduled'),
        ('CONFIRMED', 'Confirmed'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
        ('NO_SHOW', 'No Show'),
    ]
    
    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['status'].label = 'Status'
        self.fields['date'].label = 'Date'


class DoctorProfileForm(forms.ModelForm):
    """Form for editing doctor profiles"""
    class Meta:
        model = DoctorProfile
        fields = [
            'profile_picture', 'license_number', 'specialization', 'qualification', 'experience_years',
            'consultation_fee', 'gender', 'bio', 'is_available', 'location', 'clinic_address'
        ]
        widgets = {
            'profile_picture': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'license_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter medical license number'
            }),
            'specialization': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Cardiology, Neurology'
            }),
            'qualification': forms.Textarea(attrs={
                'rows': 3,
                'class': 'form-control',
                'placeholder': 'Medical qualifications and degrees'
            }),
            'experience_years': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0,
                'max': 50
            }),
            'consultation_fee': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0,
                'step': '0.01'
            }),
            'gender': forms.Select(attrs={'class': 'form-control'}),
            'bio': forms.Textarea(attrs={
                'rows': 4,
                'class': 'form-control',
                'placeholder': 'Brief professional biography'
            }),
            'is_available': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'location': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Hospital or clinic name'
            }),
            'clinic_address': forms.Textarea(attrs={
                'rows': 3,
                'class': 'form-control',
                'placeholder': 'Full clinic address'
            })
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set labels
        self.fields['profile_picture'].label = 'Profile Picture'
        self.fields['license_number'].label = 'Medical License Number'
        self.fields['specialization'].label = 'Specialization'
        self.fields['qualification'].label = 'Qualifications'
        self.fields['experience_years'].label = 'Experience (Years)'
        self.fields['consultation_fee'].label = 'Consultation Fee (Rs.)'
        self.fields['gender'].label = 'Gender'
        self.fields['bio'].label = 'Professional Biography'
        self.fields['is_available'].label = 'Available for Appointments'
        self.fields['location'].label = 'Hospital/Clinic Name'
        self.fields['clinic_address'].label = 'Clinic Address'
    
    def clean_license_number(self):
        license_number = self.cleaned_data.get('license_number')
        if license_number:
            # Check if license number already exists (excluding current instance)
            existing = DoctorProfile.objects.filter(
                license_number=license_number
            ).exclude(pk=self.instance.pk)
            if existing.exists():
                raise forms.ValidationError("This license number is already registered.")
        return license_number
    
    def clean_consultation_fee(self):
        fee = self.cleaned_data.get('consultation_fee')
        if fee is not None and fee <= 0:
            raise forms.ValidationError("Consultation fee must be greater than 0.")
        return fee
    
    def clean_experience_years(self):
        years = self.cleaned_data.get('experience_years')
        if years is not None and (years < 0 or years > 50):
            raise forms.ValidationError("Experience years must be between 0 and 50.")
        return years
    
    def clean_profile_picture(self):
        profile_picture = self.cleaned_data.get('profile_picture')
        
        # Check if it's a new file upload (not an existing ImageFieldFile)
        if profile_picture and hasattr(profile_picture, 'content_type'):
            # Check file size (max 5MB)
            if profile_picture.size > 5 * 1024 * 1024:
                raise forms.ValidationError("Profile picture must be less than 5MB.")
            
            # Check file type
            allowed_types = ['image/jpeg', 'image/png', 'image/gif']
            if profile_picture.content_type not in allowed_types:
                raise forms.ValidationError("Only JPEG, PNG, and GIF images are allowed.")
        elif profile_picture and not hasattr(profile_picture, 'content_type'):
            # This is an existing file, no validation needed
            pass
            
        return profile_picture
