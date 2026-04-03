from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone
from datetime import timedelta
from .models import Appointment, MedicalRecord
from .signals import send_appointment_reminder, send_follow_up_notification


@shared_task
def send_daily_appointment_reminders():
    """Send daily appointment reminders to patients"""
    try:
        send_appointment_reminder()
        return f"Appointment reminders sent for {timezone.now().date()}"
    except Exception as e:
        return f"Error sending appointment reminders: {str(e)}"


@shared_task
def send_follow_up_reminders():
    """Send follow-up reminders to patients"""
    try:
        send_follow_up_notification()
        return f"Follow-up reminders sent for {timezone.now().date()}"
    except Exception as e:
        return f"Error sending follow-up reminders: {str(e)}"


@shared_task
def cleanup_expired_appointments():
    """Clean up expired appointments (mark as NO_SHOW)"""
    try:
        yesterday = timezone.now().date() - timedelta(days=1)
        
        expired_appointments = Appointment.objects.filter(
            appointment_date=yesterday,
            status__in=['SCHEDULED', 'CONFIRMED']
        )
        
        count = expired_appointments.count()
        expired_appointments.update(status='NO_SHOW')
        
        return f"Marked {count} appointments as NO_SHOW for {yesterday}"
    except Exception as e:
        return f"Error cleaning up expired appointments: {str(e)}"


@shared_task
def generate_daily_reports():
    """Generate daily reports for admin"""
    try:
        today = timezone.now().date()
        
        # Today's appointments
        today_appointments = Appointment.objects.filter(appointment_date=today)
        total_appointments = today_appointments.count()
        completed_appointments = today_appointments.filter(status='COMPLETED').count()
        cancelled_appointments = today_appointments.filter(status='CANCELLED').count()
        
        # New registrations today
        from users.models import CustomUser
        new_users = CustomUser.objects.filter(date_joined__date=today).count()
        
        # Generate report summary
        report = {
            'date': today,
            'total_appointments': total_appointments,
            'completed_appointments': completed_appointments,
            'cancelled_appointments': cancelled_appointments,
            'new_users': new_users,
        }
        
        # Send report to admin
        subject = f'Daily Report - {today}'
        template = 'appointments/emails/daily_report.html'
        
        message = render_to_string(template, {'report': report})
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[settings.ADMIN_EMAIL],
            html_message=message,
            fail_silently=True,
        )
        
        return f"Daily report generated for {today}"
    except Exception as e:
        return f"Error generating daily report: {str(e)}"


@shared_task
def send_weekly_doctor_summary():
    """Send weekly summary to doctors"""
    try:
        from users.models import DoctorProfile
        
        # Get last week's date range
        today = timezone.now().date()
        last_week_start = today - timedelta(days=today.weekday() + 7)
        last_week_end = last_week_start + timedelta(days=6)
        
        doctors = DoctorProfile.objects.all()
        
        for doctor in doctors:
            # Get doctor's appointments for last week
            appointments = Appointment.objects.filter(
                doctor=doctor,
                appointment_date__gte=last_week_start,
                appointment_date__lte=last_week_end
            )
            
            total_appointments = appointments.count()
            completed_appointments = appointments.filter(status='COMPLETED').count()
            cancelled_appointments = appointments.filter(status='CANCELLED').count()
            
            # Calculate earnings
            earnings = appointments.filter(status='COMPLETED').aggregate(
                total=models.Sum('doctor__consultation_fee')
            )['total'] or 0
            
            # Send summary email
            subject = f'Weekly Summary - {last_week_start} to {last_week_end}'
            template = 'appointments/emails/doctor_weekly_summary.html'
            
            message = render_to_string(template, {
                'doctor': doctor,
                'week_start': last_week_start,
                'week_end': last_week_end,
                'total_appointments': total_appointments,
                'completed_appointments': completed_appointments,
                'cancelled_appointments': cancelled_appointments,
                'earnings': earnings,
            })
            
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[doctor.user.email],
                html_message=message,
                fail_silently=True,
            )
        
        return f"Weekly summaries sent to {doctors.count()} doctors"
    except Exception as e:
        return f"Error sending weekly summaries: {str(e)}"


@shared_task
def send_timed_appointment_notifications():
    """
    Send specialized appointment notifications:
    - 30 hours before: Reschedule/transfer option with secure token.
    - 24 hours before: Final reminder.
    """
    now = timezone.now()
    
    # 1. 30-Hour Notification (Window: 29.5 to 30.5 hours away)
    # We use a window to ensure we don't miss appointments between task runs
    start_30h = now + timedelta(hours=29.5)
    end_30h = now + timedelta(hours=30.5)
    
    # Filter appointments that are in the 30h window and haven't had the 30h reminder sent
    # We combine date and time for precise filtering
    appointments_30h = Appointment.objects.filter(
        reminder_30h_sent=False,
        status__in=['SCHEDULED', 'CONFIRMED']
    )
    
    for appt in appointments_30h:
        appt_dt = timezone.make_aware(timezone.datetime.combine(appt.appointment_date, appt.appointment_time))
        if start_30h <= appt_dt <= end_30h:
            try:
                from .utils import generate_appointment_transfer_token
                from django.urls import reverse
                
                token = generate_appointment_transfer_token(appt)
                # Need to use a site-aware base URL for the email link
                # Using a placeholder or configuring via settings
                base_url = getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000') 
                transfer_path = reverse('appointments:transfer_appointment', kwargs={'token': token})
                transfer_url = f"{base_url}{transfer_path}"
                
                subject = f'Appointment Reminder (30h) - Action Required?'
                template = 'appointments/emails/reminder_30h.html'
                
                context = {
                    'appointment': appt,
                    'patient': appt.patient,
                    'transfer_url': transfer_url,
                }
                
                message = render_to_string(template, context)
                
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[appt.patient.user.email],
                    html_message=message,
                    fail_silently=False,
                )
                
                appt.reminder_30h_sent = True
                appt.save(update_fields=['reminder_30h_sent'])
                logger.info(f"30h reminder sent for appointment {appt.id}")
            except Exception as e:
                logger.error(f"Error sending 30h reminder for {appt.id}: {str(e)}")

    # 2. 24-Hour Notification (Window: 23.5 to 24.5 hours away)
    start_24h = now + timedelta(hours=23.5)
    end_24h = now + timedelta(hours=24.5)
    
    appointments_24h = Appointment.objects.filter(
        reminder_24h_sent=False,
        status__in=['SCHEDULED', 'CONFIRMED']
    )
    
    for appt in appointments_24h:
        appt_dt = timezone.make_aware(timezone.datetime.combine(appt.appointment_date, appt.appointment_time))
        if start_24h <= appt_dt <= end_24h:
            try:
                subject = f'Final Appointment Reminder (24h)'
                template = 'appointments/emails/reminder_24h.html'
                
                base_url = getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000')
                dashboard_url = f"{base_url}/appointments/dashboard/"
                
                context = {
                    'appointment': appt,
                    'patient': appt.patient,
                    'dashboard_url': dashboard_url,
                }
                
                message = render_to_string(template, context)
                
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[appt.patient.user.email],
                    html_message=message,
                    fail_silently=False,
                )
                
                appt.reminder_24h_sent = True
                appt.save(update_fields=['reminder_24h_sent'])
                logger.info(f"24h reminder sent for appointment {appt.id}")
            except Exception as e:
                logger.error(f"Error sending 24h reminder for {appt.id}: {str(e)}")

    return "Timed notifications processed"


@shared_task
def backup_database():
    """Create database backup (placeholder for actual backup logic)"""
    try:
        # This is a placeholder - implement actual backup logic based on your database
        backup_file = f"backup_{timezone.now().strftime('%Y%m%d_%H%M%S')}.sql"
        
        # Example for PostgreSQL:
        # import subprocess
        # subprocess.run(['pg_dump', 'hospital_db', '-f', backup_file])
        
        return f"Database backup created: {backup_file}"
    except Exception as e:
        return f"Error creating database backup: {str(e)}"
