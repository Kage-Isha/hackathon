from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from decimal import Decimal
import json
import uuid

from .models import Appointment, Payment


class KhaltiService:
    """Dummy Khalti payment service for demonstration"""
    
    @staticmethod
    def initiate_payment(appointment, amount):
        """Initiate Khalti payment (dummy implementation)"""
        # In real implementation, this would call Khalti API
        payment_token = str(uuid.uuid4())
        
        # Create payment record
        payment = Payment.objects.create(
            appointment=appointment,
            amount=amount,
            payment_method='KHALTI',
            status='PENDING',
            khalti_token=payment_token
        )
        
        # Return dummy Khalti response
        return {
            'success': True,
            'payment_token': payment_token,
            'payment_url': f"https://dummy-khalti.com/pay/{payment_token}",
            'amount': amount,
            'message': 'Payment initiated successfully'
        }
    
    @staticmethod
    def verify_payment(payment_token):
        """Verify Khalti payment (dummy implementation)"""
        try:
            payment = Payment.objects.get(khalti_token=payment_token)
            
            # In real implementation, this would verify with Khalti API
            # For demo, we'll mark it as completed
            payment.status = 'COMPLETED'
            payment.transaction_id = f"KTX{uuid.uuid4().hex[:8].upper()}"
            payment.save()
            
            return {
                'success': True,
                'payment': payment,
                'message': 'Payment verified successfully'
            }
        except Payment.DoesNotExist:
            return {
                'success': False,
                'message': 'Payment not found'
            }


class EmailService:
    """Email service for appointment notifications"""
    
    @staticmethod
    def send_appointment_confirmation(appointment):
        """Send appointment confirmation email after payment"""
        if not appointment.is_paid:
            return False
        
        patient_email = appointment.patient.user.email
        subject = f'Appointment Confirmed - {appointment.appointment_date} at {appointment.appointment_time}'
        
        # Prepare context
        context = {
            'appointment': appointment,
            'patient': appointment.patient,
            'doctor': appointment.doctor,
            'department': appointment.department,
            'amount': appointment.payment.amount,
            'transaction_id': appointment.payment.transaction_id,
        }
        
        # Render email content
        html_message = render_to_string('appointments/emails/appointment_confirmation.html', context)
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
    
    @staticmethod
    def send_doctor_assignment_notification(appointment):
        """Send email when doctor is assigned"""
        if not appointment.doctor:
            return False
        
        patient_email = appointment.patient.user.email
        subject = f'Doctor Assigned - Your Appointment on {appointment.appointment_date}'
        
        # Check if there's additional payment needed
        additional_amount = 0
        if appointment.doctor.consultation_fee > 500:
            additional_amount = appointment.doctor.consultation_fee - 500
        
        context = {
            'appointment': appointment,
            'patient': appointment.patient,
            'doctor': appointment.doctor,
            'department': appointment.department,
            'original_amount': 500,
            'doctor_fee': appointment.doctor.consultation_fee,
            'additional_amount': additional_amount,
            'total_amount': appointment.calculated_price,
        }
        
        # Render email content
        html_message = render_to_string('appointments/emails/doctor_assignment.html', context)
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


class PaymentService:
    """Main payment service"""
    
    @staticmethod
    def process_appointment_payment(appointment):
        """Process payment for appointment"""
        if appointment.is_paid:
            return {'success': False, 'message': 'Appointment already paid'}
        
        # Calculate amount
        amount = appointment.calculated_price
        
        # Initiate Khalti payment
        khalti_response = KhaltiService.initiate_payment(appointment, amount)
        
        if khalti_response['success']:
            return {
                'success': True,
                'payment_token': khalti_response['payment_token'],
                'payment_url': khalti_response['payment_url'],
                'amount': amount,
                'message': 'Payment initiated successfully'
            }
        else:
            return {
                'success': False,
                'message': 'Failed to initiate payment'
            }
    
    @staticmethod
    def complete_payment(payment_token):
        """Complete payment process"""
        # Verify payment with Khalti
        khalti_response = KhaltiService.verify_payment(payment_token)
        
        if khalti_response['success']:
            payment = khalti_response['payment']
            appointment = payment.appointment
            
            # Send confirmation email
            EmailService.send_appointment_confirmation(appointment)
            
            # Update appointment status
            appointment.status = 'CONFIRMED'
            appointment.save()
            
            return {
                'success': True,
                'appointment': appointment,
                'payment': payment,
                'message': 'Payment completed successfully'
            }
        else:
            return {
                'success': False,
                'message': 'Payment verification failed'
            }
