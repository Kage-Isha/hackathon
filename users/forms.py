from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from .models import CustomUser, PatientProfile, DoctorProfile
from datetime import date
import re
from django.db import transaction


class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control'}))
    phone = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    first_name = forms.CharField(max_length=30, widget=forms.TextInput(attrs={'class': 'form-control'}))
    last_name = forms.CharField(max_length=30, widget=forms.TextInput(attrs={'class': 'form-control'}))
    
    class Meta:
        model = CustomUser
        fields = ('first_name', 'last_name', 'email', 'phone', 'password1', 'password2')
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Remove username field as it will be auto-generated
        if 'username' in self.fields:
            del self.fields['username']
        
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'form-control'
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if CustomUser.objects.filter(email=email).exists():
            raise ValidationError('A user with that email already exists.')
        return email
    
    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if phone:
            # Remove any non-digit characters
            phone_digits = re.sub(r'\D', '', phone)
            
            # Check if exactly 10 digits and starts with 98 or 97
            if not re.match(r'^(98|97)\d{8}$', phone_digits):
                raise ValidationError('Phone number must be exactly 10 digits and start with 98 or 97.')
            
            return phone_digits
        return phone
    
    def generate_username(self, first_name, last_name):
        """Generate username from first letters of first and last name with incremental number"""
        if not first_name or not last_name:
            return None
            
        # Get first letters and convert to uppercase
        prefix = (first_name[0] + last_name[0]).upper()
        
        # Find existing usernames with this prefix
        existing_usernames = CustomUser.objects.filter(
            username__startswith=prefix
        ).values_list('username', flat=True)
        
        # Extract numbers from existing usernames
        numbers = []
        for username in existing_usernames:
            try:
                number = int(username[2:])  # Get number part after prefix
                numbers.append(number)
            except (ValueError, IndexError):
                continue
        
        # Generate next number
        next_number = max(numbers, default=0) + 1
        
        # Format with leading zeros (4 digits)
        return f"{prefix}{next_number:04d}"
    
    def save(self, commit=True):
        with transaction.atomic():
            # Generate username
            first_name = self.cleaned_data.get('first_name', '')
            last_name = self.cleaned_data.get('last_name', '')
            username = self.generate_username(first_name, last_name)
            
            # Save user with generated username
            user = super().save(commit=False)
            user.username = username
            
            if commit:
                user.save()
            
            return user


class PatientRegistrationForm(CustomUserCreationForm):
    date_of_birth = forms.DateField(
        widget=forms.DateInput(attrs={
            'type': 'date', 
            'class': 'form-control',
            'max': date.today().strftime('%Y-%m-%d')
        })
    )
    gender = forms.ChoiceField(choices=PatientProfile.GENDER_CHOICES, widget=forms.Select(attrs={'class': 'form-control'}))
    address = forms.CharField(widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}))
    emergency_contact_name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control'}))
    emergency_contact_phone = forms.CharField(
        max_length=20, 
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '98xxxxxxxx or 97xxxxxxxx',
            'pattern': '[98|97][0-9]{8}',
            'maxlength': '10'
        })
    )
    medical_history = forms.CharField(widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}), required=False)
    allergies = forms.CharField(widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}), required=False)
    blood_group = forms.CharField(max_length=10, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    
    class Meta(CustomUserCreationForm.Meta):
        fields = ('first_name', 'last_name', 'email', 'phone', 
                 'date_of_birth', 'gender', 'address', 'emergency_contact_name', 
                 'emergency_contact_phone', 'medical_history', 'allergies', 
                 'blood_group', 'password1', 'password2')
    
    def clean_date_of_birth(self):
        date_of_birth = self.cleaned_data.get('date_of_birth')
        if date_of_birth and date_of_birth > date.today():
            raise ValidationError('Date of birth cannot be in the future.')
        return date_of_birth
    
    def save(self, commit=True):
        user = super().save(commit=False)
        if commit:
            user.save()
            PatientProfile.objects.create(
                user=user,
                date_of_birth=self.cleaned_data['date_of_birth'],
                gender=self.cleaned_data['gender'],
                address=self.cleaned_data['address'],
                emergency_contact_name=self.cleaned_data['emergency_contact_name'],
                emergency_contact_phone=self.cleaned_data['emergency_contact_phone'],
                medical_history=self.cleaned_data['medical_history'],
                allergies=self.cleaned_data['allergies'],
                blood_group=self.cleaned_data['blood_group'],
            )
        return user


class DoctorRegistrationForm(CustomUserCreationForm):
    license_number = forms.CharField(max_length=50)
    specialization = forms.CharField(max_length=100)
    qualification = forms.CharField(widget=forms.Textarea)
    experience_years = forms.IntegerField(min_value=0)
    consultation_fee = forms.DecimalField(min_value=0, decimal_places=2)
    gender = forms.ChoiceField(choices=DoctorProfile.GENDER_CHOICES)
    bio = forms.CharField(widget=forms.Textarea, required=False)
    
    class Meta(CustomUserCreationForm.Meta):
        fields = ('username', 'email', 'first_name', 'last_name', 'phone',
                 'license_number', 'specialization', 'qualification', 
                 'experience_years', 'consultation_fee', 'gender', 'bio',
                 'password1', 'password2')
    
    def save(self, commit=True):
        user = super().save(commit=False)
        if commit:
            user.save()
            DoctorProfile.objects.create(
                user=user,
                license_number=self.cleaned_data['license_number'],
                specialization=self.cleaned_data['specialization'],
                qualification=self.cleaned_data['qualification'],
                experience_years=self.cleaned_data['experience_years'],
                consultation_fee=self.cleaned_data['consultation_fee'],
                gender=self.cleaned_data['gender'],
                bio=self.cleaned_data['bio'],
            )
        return user


class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ('first_name', 'last_name', 'phone')


class PatientProfileForm(forms.ModelForm):
    class Meta:
        model = PatientProfile
        fields = ('date_of_birth', 'gender', 'address', 'emergency_contact_name', 
                 'emergency_contact_phone', 'medical_history', 'allergies', 'blood_group')
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'address': forms.Textarea,
            'medical_history': forms.Textarea,
            'allergies': forms.Textarea,
        }


class DoctorProfileForm(forms.ModelForm):
    class Meta:
        model = DoctorProfile
        fields = ('license_number', 'specialization', 'qualification', 
                 'experience_years', 'consultation_fee', 'gender', 'bio', 'is_available')
        widgets = {
            'qualification': forms.Textarea,
            'bio': forms.Textarea,
        }
