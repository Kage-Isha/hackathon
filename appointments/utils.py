from django.core import signing
from django.utils import timezone
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)

# Salt for signing appointment transfer tokens
TRANSFER_SALT = 'appointment-transfer-salt'

def generate_appointment_transfer_token(appointment):
    """
    Generate a signed token for an appointment transfer.
    Contains appointment ID and is signed with a salt.
    """
    data = {
        'appointment_id': appointment.id,
        'created_at': timezone.now().isoformat()
    }
    return signing.dumps(data, salt=TRANSFER_SALT)

def verify_appointment_transfer_token(token, max_age_hours=6):
    """
    Verify a signed appointment transfer token.
    Returns the appointment ID if valid, None otherwise.
    The max_age_hours check is an extra security layer.
    """
    try:
        data = signing.loads(token, salt=TRANSFER_SALT, max_age=max_age_hours * 3600)
        return data.get('appointment_id')
    except signing.SignatureExpired:
        logger.warning("Appointment transfer token has expired.")
        return None
    except signing.BadSignature:
        logger.warning("Invalid appointment transfer token signature.")
        return None
    except Exception as e:
        logger.error(f"Error verifying appointment transfer token: {str(e)}")
        return None
