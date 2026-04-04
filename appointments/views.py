from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.views.generic import ListView, DetailView, CreateView, UpdateView, TemplateView, View
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.utils import timezone
from django.db import models
from django.views.decorators.http import require_GET
from datetime import date, timedelta

from .models import Appointment, Department, MedicalRecord, Review, Invoice
from users.models import DoctorProfile, PatientProfile, CustomUser
from .forms import AppointmentBookingForm, DoctorSearchForm, AppointmentFilterForm, ReviewForm, DoctorProfileForm
from .services import AppointmentService, DoctorService, PatientService
from django.contrib.auth.mixins import UserPassesTestMixin

class PatientRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.user_type == 'PATIENT'
    
    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            if self.request.user.user_type == 'ADMIN':
                messages.error(self.request, 'Access denied. Patients only.')
                return redirect('appointments:admin_dashboard')
            else:
                messages.error(self.request, 'Access denied. Patients only.')
                return redirect('appointments:dashboard')
        return super().handle_no_permission()

class AdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.user_type == 'ADMIN'
    
    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            messages.error(self.request, 'Access denied. Admin privileges required.')
            return redirect('appointments:landing')
        return super().handle_no_permission()

class LandingView(TemplateView):
    template_name = 'appointments/landing.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Add some statistics for the landing page
        context.update({
            'total_doctors': DoctorProfile.objects.filter(is_available=True).count(),
            'total_departments': Department.objects.filter(is_active=True).count(),
            'today_appointments': Appointment.objects.filter(
                appointment_date=date.today()
            ).count(),
        })
        
        return context


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'appointments/dashboard.html'
    
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.user_type == 'PATIENT':
            return redirect('appointments:appointment_history')
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        if user.user_type == 'PATIENT':
            try:
                patient = user.patient_profile
                context['upcoming_appointments'] = PatientService.get_upcoming_appointments(patient)
                context['recent_appointments'] = PatientService.get_appointment_history(patient, limit=5)
                context['total_appointments'] = Appointment.objects.filter(patient=patient).count()
            except PatientProfile.DoesNotExist:
                # Handle case where patient profile doesn't exist
                context['upcoming_appointments'] = []
                context['recent_appointments'] = []
                context['total_appointments'] = 0
                context['profile_error'] = 'Patient profile not found. Please complete your profile.'
            
        elif user.user_type == 'DOCTOR':
            try:
                doctor = user.doctor_profile
                context['upcoming_appointments'] = Appointment.objects.get_upcoming_appointments(doctor)
                context['today_appointments'] = Appointment.objects.filter(
                    doctor=doctor,
                    appointment_date=date.today(),
                    status__in=['SCHEDULED', 'CONFIRMED', 'IN_PROGRESS']
                ).order_by('appointment_time')
                context['total_patients'] = Appointment.objects.filter(doctor=doctor).values('patient').distinct().count()
            except DoctorProfile.DoesNotExist:
                # Handle case where doctor profile doesn't exist
                context['upcoming_appointments'] = []
                context['today_appointments'] = []
                context['total_patients'] = 0
                context['profile_error'] = 'Doctor profile not found. Please complete your profile.'
        
        return context


class AdminDashboardView(AdminRequiredMixin, TemplateView):
    """Custom admin dashboard for hospital management"""
    template_name = 'appointments/admin_dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get overall statistics
        context.update({
            'total_doctors': DoctorProfile.objects.count(),
            'active_doctors': DoctorProfile.objects.filter(is_available=True).count(),
            'total_patients': PatientProfile.objects.count(),
            'total_appointments': Appointment.objects.count(),
            'today_appointments': Appointment.objects.filter(appointment_date=date.today()).count(),
            'upcoming_appointments': Appointment.objects.filter(appointment_date__gt=date.today()).count(),
            'completed_appointments': Appointment.objects.filter(status='COMPLETED').count(),
            'pending_appointments': Appointment.objects.filter(status__in=['SCHEDULED', 'CONFIRMED']).count(),
        })
        
        # Get recent appointments - only those without doctor and department but with symptoms
        context['recent_appointments'] = Appointment.objects.select_related(
            'patient__user', 'doctor__user'
        ).filter(
            doctor__isnull=True,
            department__isnull=True
        ).exclude(symptoms='').order_by('-created_at')[:10]
        
        # Get appointments by status
        context['appointment_stats'] = {
            'scheduled': Appointment.objects.filter(status='SCHEDULED').count(),
            'confirmed': Appointment.objects.filter(status='CONFIRMED').count(),
            'in_progress': Appointment.objects.filter(status='IN_PROGRESS').count(),
            'completed': Appointment.objects.filter(status='COMPLETED').count(),
            'cancelled': Appointment.objects.filter(status='CANCELLED').count(),
            'no_show': Appointment.objects.filter(status='NO_SHOW').count(),
        }
        
        # Get top doctors by appointments
        context['top_doctors'] = DoctorProfile.objects.annotate(
            appointment_count=models.Count('appointments')
        ).order_by('-appointment_count')[:5]
        
        # Get recent registrations
        context['recent_patients'] = CustomUser.objects.filter(
            user_type='PATIENT'
        ).order_by('-date_joined')[:5]
        
        context['recent_doctors'] = CustomUser.objects.filter(
            user_type='DOCTOR'
        ).order_by('-date_joined')[:5]
        
        return context


class AdminDoctorListView(AdminRequiredMixin, ListView):
    model = DoctorProfile
    template_name = 'appointments/doctor_list.html'
    context_object_name = 'doctors'
    paginate_by = 10
    
    def get_queryset(self):
        queryset = DoctorProfile.objects.filter(is_available=True)
        
        # Apply search filters
        search_form = DoctorSearchForm(self.request.GET)
        if search_form.is_valid():
            cd = search_form.cleaned_data
            
            # Search by doctor name
            if cd.get('search_query'):
                query = cd['search_query']
                queryset = queryset.filter(
                    models.Q(user__first_name__icontains=query) |
                    models.Q(user__last_name__icontains=query)
                )
            
            # Filter by specialization
            if cd.get('specialization'):
                queryset = queryset.filter(
                    specialization__icontains=cd['specialization']
                )
            
            # Filter by location
            if cd.get('location'):
                queryset = queryset.filter(
                    models.Q(location__icontains=cd['location']) |
                    models.Q(clinic_address__icontains=cd['location'])
                )
            
            # Filter by minimum rating
            min_rating = cd.get('min_rating')
            if min_rating:
                queryset = queryset.annotate(
                    avg_rating=models.Avg('reviews__rating')
                ).filter(avg_rating__gte=float(min_rating))
        
        # Select related user and annotate with average rating and review count
        return queryset.select_related('user').annotate(
            avg_rating=models.Avg('reviews__rating'),
            review_count=models.Count('reviews')
        )
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_form'] = DoctorSearchForm(self.request.GET)
        context['departments'] = Department.objects.filter(is_active=True)
        return context

class ClientDoctorListView(PatientRequiredMixin, ListView):
    model = DoctorProfile
    template_name = 'appointments/client_doctor_list.html'
    context_object_name = 'doctors'
    paginate_by = 10
    
    def get_queryset(self):
        queryset = DoctorProfile.objects.filter(is_available=True)
        
        # Apply search filters
        search_form = DoctorSearchForm(self.request.GET)
        if search_form.is_valid():
            cd = search_form.cleaned_data
            if cd.get('search_query'):
                query = cd['search_query']
                queryset = queryset.filter(
                    models.Q(user__first_name__icontains=query) |
                    models.Q(user__last_name__icontains=query)
                )
            if cd.get('specialization'):
                queryset = queryset.filter(specialization__icontains=cd['specialization'])
            if cd.get('location'):
                queryset = queryset.filter(
                    models.Q(location__icontains=cd['location']) |
                    models.Q(clinic_address__icontains=cd['location'])
                )
            min_rating = cd.get('min_rating')
            if min_rating:
                queryset = queryset.annotate(
                    avg_rating=models.Avg('reviews__rating')
                ).filter(avg_rating__gte=float(min_rating))
        
        return queryset.select_related('user').annotate(
            avg_rating=models.Avg('reviews__rating'),
            review_count=models.Count('reviews')
        )
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_form'] = DoctorSearchForm(self.request.GET)
        context['departments'] = Department.objects.filter(is_active=True)
        return context


class AdminDoctorDetailView(AdminRequiredMixin, DetailView):
    model = DoctorProfile
    template_name = 'appointments/doctor_detail.html'
    context_object_name = 'doctor'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        doctor = self.get_object()
        
        # Get available slots for today and next 7 days
        available_dates = []
        for i in range(7):
            check_date = date.today() + timedelta(days=i)
            slots = DoctorService.get_available_slots(doctor, check_date)
            if slots:
                available_dates.append({
                    'date': check_date,
                    'slots': slots[:5]  # Show first 5 slots
                })
        
        context['available_dates'] = available_dates
        
        # Get doctor's reviews
        reviews = Review.objects.filter(doctor=doctor).order_by('-created_at')[:5]
        context['reviews'] = reviews
        return context

class ClientDoctorDetailView(PatientRequiredMixin, DetailView):
    model = DoctorProfile
    template_name = 'appointments/client_doctor_detail.html'
    context_object_name = 'doctor'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        doctor = self.get_object()
        
        # Get available slots for today and next 7 days
        available_dates = []
        for i in range(7):
            check_date = date.today() + timedelta(days=i)
            slots = DoctorService.get_available_slots(doctor, check_date)
            if slots:
                available_dates.append({
                    'date': check_date,
                    'slots': slots[:5]  # Show first 5 slots
                })
        
        context['available_dates'] = available_dates
        
        # Get doctor's reviews
        reviews = Review.objects.filter(doctor=doctor).order_by('-created_at')[:5]
        context['reviews'] = reviews
        
        # Check if current patient can review this doctor
        if self.request.user.is_authenticated and self.request.user.user_type == 'PATIENT':
            patient = self.request.user.patient_profile
            # Check if patient has completed appointments with this doctor
            completed_appointments = Appointment.objects.filter(
                patient=patient,
                doctor=doctor,
                status='COMPLETED'
            ).exclude(review__patient=patient)  # Exclude already reviewed appointments
            context['can_review'] = completed_appointments.exists()
            context['pending_review_appointments'] = completed_appointments
        
        return context


class DoctorEditView(AdminRequiredMixin, UpdateView):
    """Custom view for editing doctor profiles"""
    model = DoctorProfile
    form_class = DoctorProfileForm
    template_name = 'appointments/doctor_edit.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return context
    
    def get_success_url(self):
        messages.success(self.request, 'Doctor profile updated successfully!')
        return reverse_lazy('appointments:doctor_detail', kwargs={'pk': self.object.pk})
    
    def form_valid(self, form):
        # Debug: Check if profile picture is being processed
        if 'profile_picture' in form.cleaned_data:
            profile_pic = form.cleaned_data['profile_picture']
            if profile_pic:
                print(f"Profile picture uploaded: {profile_pic.name}")
                print(f"Profile picture size: {profile_pic.size} bytes")
            else:
                print("No profile picture uploaded or cleared")
        
        # Add any additional processing here if needed
        return super().form_valid(form)


class AppointmentBookingView(PatientRequiredMixin, CreateView):
    model = Appointment
    form_class = AppointmentBookingForm
    template_name = 'appointments/book_appointment.html'
    success_url = reverse_lazy('appointments:appointment_history')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        doctor_id = self.request.GET.get('doctor')
        if doctor_id:
            context['doctor'] = get_object_or_404(DoctorProfile, id=doctor_id)
        
        # Add today's date for min date validation
        from datetime import date
        context['today_date'] = date.today().strftime('%Y-%m-%d')
        
        return context
    
    def form_valid(self, form):
        try:
            # Handle admin appointment creation
            is_admin = self.request.user.user_type == 'ADMIN'
            
            doctor = form.cleaned_data.get('doctor')
            department = form.cleaned_data.get('department')
            appointment_date = form.cleaned_data.get('appointment_date')
            appointment_time = form.cleaned_data.get('appointment_time')
            end_time = form.cleaned_data.get('end_time')
            symptoms = form.cleaned_data.get('symptoms')
            
            if is_admin:
                patient = form.cleaned_data.get('patient_username')
                if not patient:
                    form.add_error('patient_username', 'Patient is required for admin bookings.')
                    return self.form_invalid(form)
            else:
                patient = self.request.user.patient_profile

            # Create appointment
            appointment = Appointment.objects.create(
                patient=patient,
                doctor=doctor,
                department=department,
                appointment_date=appointment_date,
                appointment_time=appointment_time,
                end_time=end_time,
                reason_for_visit=form.cleaned_data.get('reason_for_visit', ''),
                symptoms=symptoms,
                status='SCHEDULED',
                created_by_admin=is_admin
            )
            
            # Special handling for admin-created appointments
            if is_admin:
                # Create a completed payment record automatically for admin bookings
                from .models import Payment
                Payment.objects.create(
                    appointment=appointment,
                    amount=appointment.calculated_price,
                    payment_method='CASH',
                    status='COMPLETED',
                    transaction_id=f"ADMIN-{appointment.id}"
                )
                
                messages.success(self.request, f'Appointment recorded successfully for {patient.user.get_full_name()}.')
                return redirect('appointments:appointment_detail', pk=appointment.id)
            
            # Normal patient flow: Initiate payment
            from .payment_service import PaymentService
            payment_response = PaymentService.process_appointment_payment(appointment)
            
            if payment_response['success']:
                # Store payment info in session for redirect
                self.request.session['payment_info'] = {
                    'payment_token': payment_response['payment_token'],
                    'payment_url': payment_response['payment_url'],
                    'amount': float(payment_response['amount']),
                    'appointment_id': appointment.id
                }
                
                # Redirect to payment page
                return redirect('appointments:payment')
            else:
                # Delete appointment if payment initiation fails
                appointment.delete()
                form.add_error(None, 'Failed to initiate payment. Please try again.')
                return self.form_invalid(form)
                
        except Exception as e:
            messages.error(self.request, f'Error creating appointment: {str(e)}')
            return self.form_invalid(form)
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs


class PaymentView(PatientRequiredMixin, TemplateView):
    template_name = 'appointments/payment.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get payment info from session
        payment_info = self.request.session.get('payment_info')
        
        if not payment_info:
            messages.error(self.request, 'No payment information found. Please book an appointment first.')
            return redirect('appointments:book_appointment')
        
        # Get appointment details
        try:
            appointment = Appointment.objects.get(id=payment_info['appointment_id'])
            context.update({
                'appointment': appointment,
                'payment_token': payment_info['payment_token'],
                'payment_url': payment_info['payment_url'],
                'amount': payment_info['amount'],
            })
        except Appointment.DoesNotExist:
            messages.error(self.request, 'Appointment not found.')
            return redirect('appointments:dashboard')
        
        return context


class PaymentVerificationView(PatientRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        """Handle payment verification callback"""
        payment_token = request.GET.get('token')
        
        if not payment_token:
            messages.error(request, 'Invalid payment token.')
            return redirect('appointments:dashboard')
        
        # Verify payment session info
        payment_info = request.session.get('payment_info')
        if not payment_info or payment_info.get('payment_token') != payment_token:
            messages.error(request, 'Payment session mismatch or expired.')
            return redirect('appointments:dashboard')
            
        # Complete payment
        from .payment_service import PaymentService
        payment_response = PaymentService.complete_payment(payment_token)
        
        if payment_response['success']:
            # Clear payment info from session
            if 'payment_info' in request.session:
                del request.session['payment_info']
            
            messages.success(request, 'Payment completed successfully! Appointment confirmed.')
            return redirect('appointments:appointment_history')  # Redirect to history page
        else:
            messages.error(request, 'Payment verification failed. Please try again.')
            return redirect('appointments:payment')


class AdminAppointmentListView(AdminRequiredMixin, ListView):
    model = Appointment
    template_name = 'appointments/admin_appointment_list.html'
    context_object_name = 'appointments'
    paginate_by = 10
    
    def get_queryset(self):
        user = self.request.user
        queryset = Appointment.objects.all()
        
        # Apply filters
        status_filter = self.request.GET.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        date_filter = self.request.GET.get('date')
        if date_filter:
            queryset = queryset.filter(appointment_date=date_filter)
        
        # New: Unassigned filter (for admin to find appointments needing assignment)
        unassigned_filter = self.request.GET.get('unassigned')
        if unassigned_filter and user.user_type == 'ADMIN':
            queryset = queryset.filter(doctor__isnull=True)
        
        return queryset.select_related(
            'patient__user', 
            'doctor__user', 
            'department'
        ).prefetch_related(
            'payment'
        ).order_by('-appointment_date', '-appointment_time')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = AppointmentFilterForm(self.request.GET)
        
        # Add quick appointment form for patients
        if self.request.user.is_authenticated and self.request.user.user_type == 'PATIENT':
            from .forms import QuickAppointmentForm
            if self.request.method == 'POST':
                context['quick_form'] = QuickAppointmentForm(self.request.POST, user=self.request.user)
            else:
                context['quick_form'] = QuickAppointmentForm(user=self.request.user)
        
        return context
    
    def post(self, request, *args, **kwargs):
        # Handle quick appointment form submission for both admins and patients
        user_type = request.user.user_type if request.user.is_authenticated else None
        
        if user_type in ['PATIENT', 'ADMIN']:
            from .forms import QuickAppointmentForm
            form = QuickAppointmentForm(request.POST, user=request.user)
            
            if form.is_valid():
                appointment = form.save()
                
                # Special handling for admin-created appointments via quick form
                if user_type == 'ADMIN':
                    from .models import Payment
                    Payment.objects.create(
                        appointment=appointment,
                        amount=appointment.calculated_price,
                        payment_method='CASH',
                        status='COMPLETED',
                        transaction_id=f"ADMIN-QUICK-{appointment.id}"
                    )
                    messages.success(request, f'Appointment recorded successfully for {appointment.patient.user.get_full_name()}!')
                else:
                    # In this specific project's quick form implementation, it seems to save and redirect
                    # But we might need to handle payment if it's a patient?
                    # The current implementation of QuickAppointmentForm.save() (lines 173-204) doesn't handle payment.
                    # It just sets status to 'SCHEDULED'.
                    messages.success(request, f'Appointment booked successfully with Dr. {appointment.doctor.user.get_full_name()}!')
                
                return redirect('appointments:appointment_detail', pk=appointment.pk)
            else:
                # If form is invalid, re-render the page with errors
                self.object_list = self.get_queryset()
                context = self.get_context_data(**kwargs)
                context['quick_form'] = form
                return self.render_to_response(context)
        
        # If not a patient/admin or POST doesn't contain form data, continue with normal GET
        return self.get(request, *args, **kwargs)


class AdminAppointmentDetailView(AdminRequiredMixin, DetailView):
    model = Appointment
    template_name = 'appointments/admin_appointment_detail.html'
    context_object_name = 'appointment'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        appointment = self.get_object()
        try:
            context['medical_record'] = appointment.medical_record
        except MedicalRecord.DoesNotExist:
            context['medical_record'] = None
        return context

class ClientAppointmentDetailView(PatientRequiredMixin, DetailView):
    model = Appointment
    template_name = 'appointments/appointment_detail.html'
    context_object_name = 'appointment'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        appointment = self.get_object()
        try:
            context['medical_record'] = appointment.medical_record
        except MedicalRecord.DoesNotExist:
            context['medical_record'] = None
        return context

class AdminAppointmentCancelView(AdminRequiredMixin, UpdateView):
    model = Appointment
    template_name = 'appointments/admin_cancel_appointment.html'
    fields = ['notes']
    success_url = reverse_lazy('appointments:appointment_list')
    
    def form_valid(self, form):
        appointment = form.save(commit=False)
        appointment.status = 'CANCELLED'
        appointment.save()
        messages.success(self.request, 'Appointment cancelled successfully.')
        return super().form_valid(form)


class ClientAppointmentCancelView(PatientRequiredMixin, UpdateView):
    model = Appointment
    template_name = 'appointments/client_cancel_appointment.html'
    fields = ['notes']
    success_url = reverse_lazy('appointments:appointment_history')
    
    def get_queryset(self):
        return Appointment.objects.filter(patient=self.request.user.patient_profile)
        
    def form_valid(self, form):
        appointment = self.get_object()
        reason = form.cleaned_data.get('notes', '')
        
        try:
            AppointmentService.cancel_appointment(appointment, reason)
            messages.success(self.request, 'Appointment cancelled successfully.')
        except ValidationError as e:
            messages.error(self.request, str(e))
        
        return redirect(self.get_success_url())


def get_available_slots(request):
    """AJAX endpoint to get available slots for a doctor on a specific date"""
    if request.method == 'GET':
        doctor_id = request.GET.get('doctor_id')
        appointment_date = request.GET.get('date')
        
        if not doctor_id or not appointment_date:
            return JsonResponse({'error': 'Missing parameters'}, status=400)
        
        try:
            doctor = DoctorProfile.objects.get(id=doctor_id)
            date_obj = timezone.datetime.strptime(appointment_date, '%Y-%m-%d').date()
            
            slots = DoctorService.get_available_slots(doctor, date_obj)
            
            # Convert time objects to strings
            slot_list = []
            for slot in slots:
                slot_list.append({
                    'appointment_time': slot['appointment_time'].strftime('%H:%M'),
                    'end_time': slot['end_time'].strftime('%H:%M')
                })
            
            return JsonResponse({'slots': slot_list})
        
        except (DoctorProfile.DoesNotExist, ValueError) as e:
            return JsonResponse({'error': str(e)}, status=400)
    
    return JsonResponse({'error': 'Invalid request'}, status=400)


@login_required
def create_review(request, doctor_id):
    """Create a review for a doctor"""
    if request.user.user_type != 'PATIENT':
        messages.error(request, 'Only patients can submit reviews.')
        return redirect('appointments:client_doctor_list')
    
    doctor = get_object_or_404(DoctorProfile, pk=doctor_id)
    patient = request.user.patient_profile
    
    # Check if patient has completed appointments with this doctor
    completed_appointments = Appointment.objects.filter(
        patient=patient,
        doctor=doctor,
        status='COMPLETED'
    ).exclude(review__patient=patient)
    
    if not completed_appointments.exists():
        messages.error(request, 'You can only review doctors after completing an appointment.')
        return redirect('appointments:client_doctor_detail', pk=doctor_id)
    
    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.doctor = doctor
            review.patient = patient
            review.appointment = completed_appointments.first()  # Use the first completed appointment
            review.save()
            
            messages.success(request, 'Thank you for your review!')
            return redirect('appointments:client_doctor_detail', pk=doctor_id)
    else:
        form = ReviewForm()
    
    return render(request, 'appointments/create_review.html', {
        'form': form,
        'doctor': doctor,
        'pending_appointments': completed_appointments
    })


@login_required
def appointment_history(request):
    """View appointment history and invoices"""
    if request.user.user_type != 'PATIENT':
        messages.error(request, 'This page is only for patients.')
        return redirect('appointments:admin_dashboard')
    
    patient = request.user.patient_profile
    
    # Get all appointments
    appointments = Appointment.objects.filter(patient=patient).order_by('-appointment_date')
    
    # Get invoices
    invoices = Invoice.objects.filter(appointment__patient=patient).order_by('-created_at')
    
    return render(request, 'appointments/appointment_history.html', {
        'appointments': appointments,
        'invoices': invoices
    })


class AppointmentRescheduleView(PatientRequiredMixin, UpdateView):
    model = Appointment
    form_class = AppointmentBookingForm
    template_name = 'appointments/reschedule_appointment.html'
    success_url = reverse_lazy('appointments:appointment_history')
    
    def dispatch(self, request, *args, **kwargs):
        appointment = self.get_object()
        
        # Check if user is the owner of the appointment
        if appointment.patient.user != request.user:
            messages.error(request, "You are not authorized to reschedule this appointment.")
            return redirect('appointments:appointment_history')
            
        # Check if appointment is reschedulable (> 24 hours)
        if not appointment.is_reschedulable:
            messages.error(request, "Appointments can only be rescheduled more than 24 hours in advance.")
            return redirect('appointments:appointment_history')
            
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['today_date'] = timezone.now().date().strftime('%Y-%m-%d')
        context['is_rescheduling'] = True
        return context
    
    def form_valid(self, form):
        messages.success(self.request, "Your appointment has been successfully rescheduled.")
        return super().form_valid(form)
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs


@login_required
def assign_doctor_to_appointment(request, appointment_id):
    """Assign doctor and department to an appointment"""
    if request.user.user_type != 'ADMIN':
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('appointments:admin_dashboard')
    
    appointment = get_object_or_404(Appointment, id=appointment_id)
    
    if request.method == 'POST':
        doctor_id = request.POST.get('doctor')
        department_id = request.POST.get('department')
        
        # Get doctor and department
        doctor = get_object_or_404(DoctorProfile, id=doctor_id) if doctor_id else None
        department = get_object_or_404(Department, id=department_id) if department_id else None
        
        # Update appointment
        appointment.doctor = doctor
        appointment.department = department
        appointment.save()
        
        # Send email notification to patient
        from .payment_service import EmailService
        EmailService.send_doctor_assignment_notification(appointment)
        
        # Handle additional payment if needed
        if doctor and doctor.consultation_fee > 500:
            # Check if additional payment is needed
            try:
                original_payment = appointment.payment
                if original_payment and original_payment.amount < doctor.consultation_fee:
                    additional_amount = doctor.consultation_fee - 500
                    messages.info(request, f'Doctor assigned successfully. Additional payment of Rs. {additional_amount} required. Patient has been notified.')
                else:
                    messages.success(request, 'Doctor assigned successfully. Patient has been notified.')
            except Appointment.payment.RelatedObjectDoesNotExist:
                # No payment record exists yet, so nothing to compare against
                messages.success(request, 'Doctor assigned successfully. Patient has been notified.')
        else:
            messages.success(request, 'Doctor assigned successfully. Patient has been notified.')
        
        return redirect('appointments:admin_dashboard')
    
    # Get available doctors and departments
    doctors = DoctorProfile.objects.filter(is_available=True)
    departments = Department.objects.filter(is_active=True)
    
    return render(request, 'appointments/admin/assign_doctor.html', {
        'appointment': appointment,
        'doctors': doctors,
        'departments': departments,
    })


@login_required
def redirect_patient_and_notify(request, appointment_id):
    """Redirect patient and send email notification"""
    if request.user.user_type != 'ADMIN':
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('appointments:admin_dashboard')
    
    appointment = get_object_or_404(Appointment, id=appointment_id)
    
    if request.method == 'POST':
        # Send appointment reminder email to patient
        from .payment_service import EmailService
        
        # Check if doctor is assigned, if not, send general notification
        if appointment.doctor:
            # Send doctor assignment notification if not already sent
            email_sent = EmailService.send_doctor_assignment_notification(appointment)
            if email_sent:
                messages.success(request, 'Doctor assignment notification sent to patient successfully.')
            else:
                messages.warning(request, 'Failed to send email notification. Please check email configuration.')
        else:
            # Send general appointment reminder
            email_sent = send_appointment_reminder(appointment)
            if email_sent:
                messages.success(request, 'Appointment reminder sent to patient successfully.')
            else:
                messages.warning(request, 'Failed to send email notification. Please check email configuration.')
        
        return redirect('appointments:admin_dashboard')
    
    return render(request, 'appointments/admin/redirect_patient.html', {
        'appointment': appointment,
    })


def send_appointment_reminder(appointment):
    """Send appointment reminder email to patient"""
    from django.core.mail import send_mail
    from django.template.loader import render_to_string
    from django.utils.html import strip_tags
    from django.conf import settings
    
    patient_email = appointment.patient.user.email
    subject = f'Appointment Reminder - {appointment.appointment_date} at {appointment.appointment_time}'
    
    context = {
        'appointment': appointment,
        'patient': appointment.patient,
    }
    
    # Render email content
    html_message = render_to_string('appointments/emails/appointment_reminder.html', context)
    plain_message = strip_tags(html_message)
    
    try:
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[patient_email],
            html_message=html_message,
            fail_silently=False
        )
        return True
    except Exception as e:
        print(f"Email sending failed: {e}")
        return False


@require_GET
def get_doctor_details(request):
    """API endpoint to get doctor details including department and shift times"""
    doctor_id = request.GET.get('doctor_id')
    
    if not doctor_id:
        return JsonResponse({'error': 'Doctor ID is required'}, status=400)
    
    try:
        doctor = DoctorProfile.objects.get(id=doctor_id)
        
        # Get doctor's department
        department = doctor.department
        
        # Get doctor's schedules
        schedules = doctor.schedules.filter(is_available=True)
        
        # Format schedule data
        schedule_data = []
        for schedule in schedules:
            schedule_data.append({
                'day_of_week': schedule.get_day_of_week_display(),
                'start_time': schedule.start_time.strftime('%H:%M'),
                'end_time': schedule.end_time.strftime('%H:%M'),
            })
        
        # Get doctor's consultation fee
        consultation_fee = doctor.consultation_fee
        
        return JsonResponse({
            'success': True,
            'doctor': {
                'id': doctor.id,
                'name': doctor.user.get_full_name(),
                'specialization': doctor.specialization,
                'consultation_fee': str(consultation_fee),
                'department': {
                    'id': department.id if department else None,
                    'name': department.name if department else None,
                } if department else None,
                'schedules': schedule_data,
            }
        })
        
    except DoctorProfile.DoesNotExist:
        return JsonResponse({'error': 'Doctor not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def admin_create_appointment(request):
    """Allow admin to create appointments on behalf of patients"""
    if request.user.user_type != 'ADMIN':
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('appointments:admin_dashboard')
    
    if request.method == 'POST':
        form = AppointmentBookingForm(request.POST)
        
        if form.is_valid():
            patient = form.cleaned_data['patient']
            doctor = form.cleaned_data['doctor']
            department = form.cleaned_data['department']
            appointment_date = form.cleaned_data['appointment_date']
            appointment_time = form.cleaned_data['appointment_time']
            end_time = form.cleaned_data['end_time']
            symptoms = form.cleaned_data['symptoms']
            
            try:
                # Create appointment with admin flag
                appointment = Appointment.objects.create(
                    patient=patient,
                    doctor=doctor,  # Can be None
                    department=department,  # Can be None
                    appointment_date=appointment_date,
                    appointment_time=appointment_time,
                    end_time=end_time,
                    reason_for_visit=form.cleaned_data.get('reason_for_visit', ''),
                    symptoms=symptoms,
                    status='SCHEDULED',
                    created_by_admin=True  # Mark as admin-created
                )
                
                # If doctor is assigned, immediately confirm the appointment
                if doctor:
                    appointment.status = 'CONFIRMED'
                    appointment.save()
                
                messages.success(request, f'Appointment created successfully for {patient.user.get_full_name()}')
                return redirect('appointments:admin_dashboard')
                
            except Exception as e:
                messages.error(request, f'Error creating appointment: {str(e)}')
        
        else:
            # Pre-select patient if provided in GET
            patient_id = request.GET.get('patient_id')
            if patient_id:
                try:
                    patient = PatientProfile.objects.get(id=patient_id)
                    form.fields['patient'].initial = patient
                except PatientProfile.DoesNotExist:
                    messages.error(request, 'Patient not found.')
        
        return render(request, 'appointments/admin/create_appointment.html', {
            'form': form,
            'doctors': DoctorProfile.objects.filter(is_available=True),
            'departments': Department.objects.filter(is_active=True),
            'patients': PatientProfile.objects.all(),
        })

    else:
        form = AppointmentBookingForm()
        # Pre-select patient if provided in GET
        patient_id = request.GET.get('patient_id')
        if patient_id:
            try:
                patient = PatientProfile.objects.get(id=patient_id)
                form.fields['patient'].initial = patient
            except PatientProfile.DoesNotExist:
                messages.error(request, 'Patient not found.')
        
        return render(request, 'appointments/admin/create_appointment.html', {
            'form': form,
            'doctors': DoctorProfile.objects.filter(is_available=True),
            'departments': Department.objects.filter(is_active=True),
            'patients': PatientProfile.objects.all(),
        })


class AppointmentTransferView(View):
    """
    Secure view for transferring (rescheduling) an appointment using a token.
    Only accessible via the signed link sent in the 30-hour email.
    Lockout applies if the appointment is less than 24 hours away.
    """
    template_name = 'appointments/transfer_appointment.html'

    def get_appointment(self, token):
        from .utils import verify_appointment_transfer_token
        appointment_id = verify_appointment_transfer_token(token)
        if not appointment_id:
            return None
        return Appointment.objects.filter(id=appointment_id).first()

    def get(self, request, token, *args, **kwargs):
        appointment = self.get_appointment(token)
        if not appointment:
            messages.error(request, "Invalid or expired transfer link.")
            return redirect('appointments:landing')

        # 24-hour lockout check
        appointment_datetime = timezone.datetime.combine(
            appointment.appointment_date, 
            appointment.appointment_time
        )
        appointment_datetime = timezone.make_aware(appointment_datetime)
        
        if timezone.now() > (appointment_datetime - timedelta(hours=24)):
            messages.error(request, "Rescheduling is no longer available as the appointment is less than 24 hours away.")
            return redirect('appointments:appointment_detail', pk=appointment.pk)

        # Pre-fill form with current appointment data
        form = AppointmentBookingForm(initial={
            'doctor': appointment.doctor,
            'department': appointment.department,
            'reason_for_visit': appointment.reason_for_visit,
            'symptoms': appointment.symptoms,
        }, user=appointment.patient.user)

        return render(request, self.template_name, {
            'form': form,
            'appointment': appointment,
            'token': token,
            'today_date': date.today().strftime('%Y-%m-%d')
        })

    def post(self, request, token, *args, **kwargs):
        appointment = self.get_appointment(token)
        if not appointment:
            messages.error(request, "Invalid or expired transfer link.")
            return redirect('appointments:landing')

        # 24-hour lockout check again for security
        appointment_datetime = timezone.datetime.combine(
            appointment.appointment_date, 
            appointment.appointment_time
        )
        appointment_datetime = timezone.make_aware(appointment_datetime)
        
        if timezone.now() > (appointment_datetime - timedelta(hours=24)):
            messages.error(request, "Rescheduling is no longer available.")
            return redirect('appointments:appointment_detail', pk=appointment.pk)

        form = AppointmentBookingForm(request.POST, user=appointment.patient.user)
        if form.is_valid():
            # Update the appointment with new details
            appointment.doctor = form.cleaned_data['doctor']
            appointment.department = form.cleaned_data['department']
            appointment.appointment_date = form.cleaned_data['appointment_date']
            appointment.appointment_time = form.cleaned_data['appointment_time']
            appointment.end_time = form.cleaned_data['end_time']
            appointment.status = 'SCHEDULED'  # Reset status if it was confirmed
            
            # Reset reminder flags so they can be sent for the new time
            appointment.reminder_30h_sent = False
            appointment.reminder_24h_sent = False
            
            try:
                appointment.save()
                messages.success(request, f"Appointment successfully rescheduled to {appointment.appointment_date} at {appointment.appointment_time}.")
                return redirect('appointments:appointment_detail', pk=appointment.pk)
            except Exception as e:
                messages.error(request, f"Error rescheduling appointment: {str(e)}")
        
        return render(request, self.template_name, {
            'form': form,
            'appointment': appointment,
            'token': token,
            'today_date': date.today().strftime('%Y-%m-%d')
        })


@require_GET
def search_doctors_api(request):
    """
    API endpoint for doctor autocomplete search
    Returns JSON response with doctor suggestions
    """
    query = request.GET.get('q', '').strip()
    
    if len(query) < 2:
        return JsonResponse({'doctors': []})
    
    # Search doctors by name
    doctors = DoctorProfile.objects.filter(
        is_available=True
    ).filter(
        models.Q(user__first_name__icontains=query) |
        models.Q(user__last_name__icontains=query)
    ).select_related('user').annotate(
        avg_rating=models.Avg('reviews__rating')
    )[:10]  # Limit to 10 results
    
    # Format response
    results = []
    for doctor in doctors:
        profile_picture = None
        if hasattr(doctor, 'profile_picture') and doctor.profile_picture:
            profile_picture = doctor.profile_picture.url
        
        results.append({
            'id': doctor.pk,
            'full_name': doctor.user.get_full_name(),
            'specialization': doctor.specialization,
            'rating': doctor.avg_rating or 0,
            'experience_years': doctor.experience_years,
            'consultation_fee': str(doctor.consultation_fee),
            'profile_picture': profile_picture
        })
    
    return JsonResponse({'doctors': results})
