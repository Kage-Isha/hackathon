from django.db.models.signals import post_save, pre_save, post_delete
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone
from .models import Appointment, MedicalRecord


@receiver(post_save, sender=Appointment)
def appointment_created(sender, instance, created, **kwargs):
    """Send notification when appointment is created"""
    if created:
        # Send email to patient
        send_appointment_notification_email(instance, 'created')
        
        # Send email to doctor
        send_doctor_notification_email(instance, 'new_appointment')


@receiver(pre_save, sender=Appointment)
def appointment_status_changed(sender, instance, **kwargs):
    """Send notification when appointment status changes"""
    if instance.pk:
        try:
            old_instance = Appointment.objects.get(pk=instance.pk)
            if old_instance.status != instance.status:
                # Status has changed
                send_appointment_status_notification(instance, old_instance.status, instance.status)
        except Appointment.DoesNotExist:
            pass


@receiver(post_save, sender=MedicalRecord)
def medical_record_created(sender, instance, created, **kwargs):
    """Send notification when medical record is created"""
    if created:
        send_medical_record_notification(instance)


def send_appointment_notification_email(appointment, action):
    """Send appointment notification email to patient"""
    subject = ''
    template = ''
    
    if action == 'created':
        subject = f'Appointment Confirmed - {appointment.appointment_date}'
        template = 'appointments/emails/appointment_created.html'
    elif action == 'cancelled':
        subject = f'Appointment Cancelled - {appointment.appointment_date}'
        template = 'appointments/emails/appointment_cancelled.html'
    
    if template:
        message = render_to_string(template, {
            'appointment': appointment,
            'patient': appointment.patient,
            'doctor': appointment.doctor,
        })
        
        try:
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[appointment.patient.user.email],
                html_message=message,
                fail_silently=True,
            )
        except Exception as e:
            print(f"Failed to send appointment email: {e}")


def send_doctor_notification_email(appointment, action):
    """Send notification email to doctor"""
    subject = ''
    template = ''
    
    if action == 'new_appointment':
        subject = f'New Appointment Scheduled - {appointment.appointment_date}'
        template = 'appointments/emails/doctor_new_appointment.html'
    
    if template:
        message = render_to_string(template, {
            'appointment': appointment,
            'patient': appointment.patient,
            'doctor': appointment.doctor,
        })
        
        try:
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[appointment.doctor.user.email],
                html_message=message,
                fail_silently=True,
            )
        except Exception as e:
            print(f"Failed to send doctor notification email: {e}")


def send_appointment_status_notification(appointment, old_status, new_status):
    """Send notification when appointment status changes"""
    status_messages = {
        'CONFIRMED': 'Your appointment has been confirmed',
        'CANCELLED': 'Your appointment has been cancelled',
        'COMPLETED': 'Your appointment has been completed',
        'IN_PROGRESS': 'Your appointment is in progress',
        'NO_SHOW': 'You missed your appointment',
    }
    
    if new_status in status_messages:
        subject = f'Appointment Status Update - {new_status}'
        template = 'appointments/emails/appointment_status_update.html'
        
        message = render_to_string(template, {
            'appointment': appointment,
            'patient': appointment.patient,
            'doctor': appointment.doctor,
            'old_status': old_status,
            'new_status': new_status,
            'status_message': status_messages[new_status],
        })
        
        try:
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[appointment.patient.user.email],
                html_message=message,
                fail_silently=True,
            )
        except Exception as e:
            print(f"Failed to send status update email: {e}")


def send_medical_record_notification(medical_record):
    """Send notification when medical record is created"""
    appointment = medical_record.appointment
    
    subject = f'Medical Record Available - {appointment.appointment_date}'
    template = 'appointments/emails/medical_record_available.html'
    
    message = render_to_string(template, {
        'appointment': appointment,
        'patient': appointment.patient,
        'doctor': appointment.doctor,
        'medical_record': medical_record,
    })
    
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[appointment.patient.user.email],
            html_message=message,
            fail_silently=True,
        )
    except Exception as e:
        print(f"Failed to send medical record email: {e}")


def send_appointment_reminder():
    """Send appointment reminders (to be called by Celery task)"""
    tomorrow = timezone.now().date() + timezone.timedelta(days=1)
    
    appointments = Appointment.objects.filter(
        appointment_date=tomorrow,
        status__in=['SCHEDULED', 'CONFIRMED']
    )
    
    for appointment in appointments:
        subject = f'Appointment Reminder - {appointment.appointment_date}'
        template = 'appointments/emails/appointment_reminder.html'
        
        message = render_to_string(template, {
            'appointment': appointment,
            'patient': appointment.patient,
            'doctor': appointment.doctor,
        })
        
        try:
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[appointment.patient.user.email],
                html_message=message,
                fail_silently=True,
            )
        except Exception as e:
            print(f"Failed to send reminder email: {e}")


def send_follow_up_notification():
    """Send follow-up notifications (to be called by Celery task)"""
    from datetime import timedelta
    
    # Check for appointments that were completed 3 days ago
    follow_up_date = timezone.now().date() - timedelta(days=3)
    
    medical_records = MedicalRecord.objects.filter(
        appointment__appointment_date=follow_up_date,
        follow_up_date__isnull=False
    )
    
    for record in medical_records:
        if record.follow_up_date == timezone.now().date():
            subject = f'Follow-up Appointment Reminder - {record.follow_up_date}'
            template = 'appointments/emails/follow_up_reminder.html'
            
            message = render_to_string(template, {
                'medical_record': record,
                'appointment': record.appointment,
                'patient': record.appointment.patient,
                'doctor': record.appointment.doctor,
            })
            
            try:
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[record.appointment.patient.user.email],
                    html_message=message,
                    fail_silently=True,
                )
            except Exception as e:
                print(f"Failed to send follow-up email: {e}")
