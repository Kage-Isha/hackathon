from django.urls import path
from .views import (
    LandingView, DashboardView, AdminDashboardView, AdminDoctorListView, ClientDoctorListView, AdminDoctorDetailView, ClientDoctorDetailView, DoctorEditView, AppointmentBookingView,
    AdminAppointmentListView, AdminAppointmentDetailView, ClientAppointmentDetailView, AdminAppointmentCancelView, ClientAppointmentCancelView, AppointmentRescheduleView, PaymentView, PaymentVerificationView,
    get_available_slots, create_review, appointment_history, search_doctors_api, assign_doctor_to_appointment, redirect_patient_and_notify, get_doctor_details, admin_create_appointment, AppointmentTransferView
)

app_name = 'appointments'

urlpatterns = [
    path('', LandingView.as_view(), name='landing'),
    path('dashboard/', DashboardView.as_view(), name='dashboard'),
    path('admin/', AdminDashboardView.as_view(), name='admin_dashboard'),
    path('admin/create-appointment/', admin_create_appointment, name='admin_create_appointment'),
    path('admin/assign-doctor/<int:appointment_id>/', assign_doctor_to_appointment, name='assign_doctor'),
    path('admin/redirect-patient/<int:appointment_id>/', redirect_patient_and_notify, name='redirect_patient'),
    
    # Doctor URLs - Separated for Admin and Client
    path('admin/doctors/', AdminDoctorListView.as_view(), name='doctor_list'),
    path('admin/doctors/<int:pk>/', AdminDoctorDetailView.as_view(), name='doctor_detail'),
    path('doctors/find/', ClientDoctorListView.as_view(), name='client_doctor_list'),
    path('doctors/<int:pk>/', ClientDoctorDetailView.as_view(), name='client_doctor_detail'),
    
    path('doctors/<int:pk>/edit/', DoctorEditView.as_view(), name='doctor_edit'),
    path('doctors/<int:doctor_id>/review/', create_review, name='create_review'),
    path('book/', AppointmentBookingView.as_view(), name='book_appointment'),
    path('payment/', PaymentView.as_view(), name='payment'),
    path('payment/verify/', PaymentVerificationView.as_view(), name='payment_verification'),
    
    # Appointment Management
    path('admin/appointments/', AdminAppointmentListView.as_view(), name='appointment_list'),
    path('admin/appointments/<int:pk>/', AdminAppointmentDetailView.as_view(), name='admin_appointment_detail'),
    path('admin/appointments/<int:pk>/cancel/', AdminAppointmentCancelView.as_view(), name='admin_cancel_appointment'),
    
    path('appointments/<int:pk>/', ClientAppointmentDetailView.as_view(), name='appointment_detail'),
    path('appointments/<int:pk>/cancel/', ClientAppointmentCancelView.as_view(), name='cancel_appointment'),
    path('appointments/<int:pk>/reschedule/', AppointmentRescheduleView.as_view(), name='reschedule_appointment'),
    path('appointments/transfer/<str:token>/', AppointmentTransferView.as_view(), name='transfer_appointment'),
    
    # Patient History
    path('history/', appointment_history, name='appointment_history'),
    
    # APIs
    path('api/available-slots/', get_available_slots, name='get_available_slots'),
    path('api/search-doctors/', search_doctors_api, name='search_doctors_api'),
    path('api/doctor-details/', get_doctor_details, name='get_doctor_details'),
]
