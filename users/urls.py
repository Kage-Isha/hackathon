from django.urls import path
from django.contrib.auth.views import LogoutView
from .views import (
    CustomLoginView, PatientRegistrationView, DoctorRegistrationView,
    EmailVerificationView, ResendVerificationView, profile_view,
    check_email_availability
)

app_name = 'users'

urlpatterns = [
    path('login/', CustomLoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('register/patient/', PatientRegistrationView.as_view(), name='register_patient'),
    path('register/doctor/', DoctorRegistrationView.as_view(), name='register_doctor'),
    path('verify-email/', EmailVerificationView.as_view(), name='verify_email_manual'),
    path('verify-email/<str:token>/', EmailVerificationView.as_view(), name='verify_email'),
    path('resend-verification/', ResendVerificationView.as_view(), name='resend_verification'),
    path('profile/', profile_view, name='profile'),
    path('check-email/', check_email_availability, name='check_email'),
]
