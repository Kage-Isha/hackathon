from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.urls import reverse
import logging

logger = logging.getLogger(__name__)


class EmailVerificationService:
    @staticmethod
    def send_verification_email(user, request):
        """Send email verification email to user synchronously"""
        if user.is_email_verified:
            return False, "Email already verified"
        
        token = user.generate_verification_token()
        verification_url = request.build_absolute_uri(
            reverse('users:verify_email', kwargs={'token': token})
        )
        
        subject = 'Verify Your Email Address - Hospital Appointment System'
        context = {
            'user': user,
            'verification_url': verification_url,
        }
        
        message = render_to_string('users/emails/verification_email.html', context)
        
        try:
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                html_message=message,
                fail_silently=False,
            )
            logger.info(f"Verification email sent to {user.email}")
            return True, "Verification email sent successfully"
        except Exception as e:
            logger.error(f"Failed to send email: {str(e)}")
            return False, f"Failed to send email: {str(e)}"
    
    @staticmethod
    def verify_email(token, email=None):
        """Verify email using token and optionally email"""
        from .models import CustomUser
        
        if not token:
            return False, "Invalid verification token"
            
        try:
            if email:
                user = CustomUser.objects.get(email=email, email_verification_token=token)
            else:
                # If no email provided, try to find by token (might fail if not unique)
                users = CustomUser.objects.filter(email_verification_token=token)
                if users.count() == 1:
                    user = users.first()
                elif users.count() > 1:
                    return False, "Multiple users found with this token. Please provide your email."
                else:
                    return False, "Invalid verification token"
        except CustomUser.DoesNotExist:
            return False, "Invalid verification token"
        
        if user.is_verification_token_valid(token):
            user.is_email_verified = True
            user.email_verification_token = ''
            user.email_verification_sent = None
            user.save()
            return True, "Email verified successfully"
        else:
            return False, "Token expired or invalid"
    
    @staticmethod
    def resend_verification_email(user, request):
        """Resend verification email"""
        return EmailVerificationService.send_verification_email(user, request)
