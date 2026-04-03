from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

@shared_task(name='users.tasks.send_verification_email')
def send_verification_email_task(user_email, subject, message, html_message):
    """
    Celery task to send verification email.
    Using email address instead of user ID to keep it simple and avoid DB fetch if not needed,
    but checking user existence is usually safer.
    """
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user_email],
            html_message=html_message,
            fail_silently=False,
        )
        logger.info(f"Verification email sent to {user_email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send verification email to {user_email}: {str(e)}")
        return False
