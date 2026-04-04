from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView, TemplateView
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from .models import CustomUser, PatientProfile, DoctorProfile
from .forms import PatientRegistrationForm, DoctorRegistrationForm, UserUpdateForm, PatientProfileForm, DoctorProfileForm
from .services import EmailVerificationService


class CustomLoginView(LoginView):
    template_name = 'users/login.html'
    redirect_authenticated_user = True
    
    def form_valid(self, form):
        """Check if email is verified before completing login"""
        user = form.get_user()
        if not user.is_email_verified and user.user_type != 'ADMIN':
            logout(self.request)
            messages.warning(self.request, 'Your email is not verified. Please check your inbox or resend the verification email.')
            return redirect('users:resend_verification')
        
        return super().form_valid(form)
    
    def get_success_url(self):
        user = self.request.user
        if user.user_type == 'PATIENT':
            return reverse_lazy('appointments:landing')
        elif user.user_type == 'DOCTOR':
            return reverse_lazy('appointments:landing')
        elif user.user_type == 'ADMIN':
            return reverse_lazy('appointments:admin_dashboard')
        return reverse_lazy('appointments:landing')


class PatientRegistrationView(CreateView):
    model = CustomUser
    form_class = PatientRegistrationForm
    template_name = 'users/register_patient.html'
    def get_success_url(self):
        from django.urls import reverse
        return reverse('users:verify_email_manual') + f"?email={self.object.email}"
    
    def form_valid(self, form):
        response = super().form_valid(form)
        user = self.object
        user.user_type = 'PATIENT'
        user.save()
        
        # Send verification email
        success, message = EmailVerificationService.send_verification_email(user, self.request)
        if success:
            messages.success(self.request, 'Registration successful! Please check your email for verification.')
        else:
            messages.warning(self.request, f'Registration successful but email verification failed: {message}')
        
        return response


class DoctorRegistrationView(CreateView):
    model = CustomUser
    form_class = DoctorRegistrationForm
    template_name = 'users/register_doctor.html'
    def get_success_url(self):
        from django.urls import reverse
        return reverse('users:verify_email_manual') + f"?email={self.object.email}"
    
    def form_valid(self, form):
        response = super().form_valid(form)
        user = self.object
        user.user_type = 'DOCTOR'
        user.save()
        
        # Send verification email
        success, message = EmailVerificationService.send_verification_email(user, self.request)
        if success:
            messages.success(self.request, 'Registration successful! Please check your email for verification.')
        else:
            messages.warning(self.request, f'Registration successful but email verification failed: {message}')
        
        return response


class EmailVerificationView(TemplateView):
    template_name = 'users/email_verification.html'
    
    def get(self, request, *args, **kwargs):
        token = kwargs.get('token')
        if token:
            success, message = EmailVerificationService.verify_email(token)
            if success:
                messages.success(self.request, 'Email verified successfully! You can now login.')
                return render(request, self.template_name, {
                    'verification_success': True,
                    'message': message
                })
            else:
                messages.error(self.request, message)
                return render(request, self.template_name, {
                    'verification_success': False,
                    'message': message
                })
        return render(request, self.template_name, {
            'email': request.GET.get('email')
        })
    
    def post(self, request, *args, **kwargs):
        token = request.POST.get('token')
        email = request.POST.get('email')
        
        success, message = EmailVerificationService.verify_email(token, email)
        
        if success:
            messages.success(request, 'Email verified successfully! You can now login.')
            return render(request, self.template_name, {
                'verification_success': True,
                'message': message
            })
        else:
            messages.error(request, message)
            return render(request, self.template_name, {
                'verification_success': False,
                'message': message,
                'token': token,
                'email': email
            })


class ResendVerificationView(TemplateView):
    template_name = 'users/resend_verification.html'
    
    def post(self, request, *args, **kwargs):
        email = request.POST.get('email')
        
        try:
            user = CustomUser.objects.get(email=email)
            if user.is_email_verified:
                messages.info(request, 'Email is already verified.')
            else:
                success, message = EmailVerificationService.resend_verification_email(user, request)
                if success:
                    messages.success(request, 'Verification email sent successfully!')
                else:
                    messages.error(request, message)
        except CustomUser.DoesNotExist:
            messages.error(request, 'No user found with this email address.')
        
        return redirect('users:resend_verification')


@login_required
def profile_view(request):
    """User profile view"""
    user = request.user
    
    if user.user_type == 'PATIENT':
        try:
            profile = user.patient_profile
        except PatientProfile.DoesNotExist:
            profile = None
        
        if request.method == 'POST':
            user_form = UserUpdateForm(request.POST, instance=user)
            profile_form = PatientProfileForm(request.POST, instance=profile)
            
            if user_form.is_valid() and profile_form.is_valid():
                user_form.save()
                profile = profile_form.save(commit=False)
                profile.user = user
                profile.save()
                messages.success(request, 'Profile updated successfully!')
                return redirect('users:profile')
        else:
            user_form = UserUpdateForm(instance=user)
            profile_form = PatientProfileForm(instance=profile)
        
        return render(request, 'users/patient_profile.html', {
            'user_form': user_form,
            'profile_form': profile_form,
        })
    
    elif user.user_type == 'DOCTOR':
        try:
            profile = user.doctor_profile
        except DoctorProfile.DoesNotExist:
            profile = None
        
        if request.method == 'POST':
            user_form = UserUpdateForm(request.POST, instance=user)
            profile_form = DoctorProfileForm(request.POST, instance=profile)
            
            if user_form.is_valid() and profile_form.is_valid():
                user_form.save()
                profile = profile_form.save(commit=False)
                profile.user = user
                profile.save()
                messages.success(request, 'Profile updated successfully!')
                return redirect('users:profile')
        else:
            user_form = UserUpdateForm(instance=user)
            profile_form = DoctorProfileForm(instance=profile)
        
        return render(request, 'users/doctor_profile.html', {
            'user_form': user_form,
            'profile_form': profile_form,
        })
    
    elif user.user_type == 'ADMIN':
        return redirect('appointments:admin_dashboard')
    
    return redirect('appointments:dashboard')


def check_email_availability(request):
    """Check if email is available for registration"""
    if request.method == 'GET':
        email = request.GET.get('email')
        is_available = not CustomUser.objects.filter(email=email).exists()
        return JsonResponse({'available': is_available})
    
    return JsonResponse({'error': 'Invalid request'}, status=400)
