import os
import django
import sys

# Set up Django environment
sys.path.append(os.getcwd())
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hospital_appointment.settings')
django.setup()

from users.models import CustomUser
from users.services import EmailVerificationService
from django.utils import timezone

def test_verification():
    print("Starting verification test...")
    
    # 1. Create a test user
    email = "test_verify@example.com"
    username = "test_verify"
    
    # Cleanup if exists
    CustomUser.objects.filter(email=email).delete()
    
    user = CustomUser.objects.create_user(
        username=username,
        email=email,
        password="testpassword123"
    )
    print(f"Created user: {user.email}")
    
    # 2. Generate token
    token = user.generate_verification_token()
    print(f"Generated token: {token}")
    
    # Verify token is 6 digits
    if len(token) == 6 and token.isdigit():
        print("PASS: Token is 6 digits and numeric.")
    else:
        print(f"FAIL: Token is {token} (expected 6 digits)")
        return
    
    # 3. Test verification via service (no email provided)
    print("Testing verification without email...")
    success, message = EmailVerificationService.verify_email(token)
    print(f"Result: {success}, {message}")
    
    user.refresh_from_db()
    if success and user.is_email_verified:
        print("PASS: User verified successfully without email.")
    else:
        print("FAIL: User not verified.")
        return

    # Reset for second test
    user.is_email_verified = False
    token = user.generate_verification_token()
    user.save()
    
    # 4. Test verification via service (with email)
    print(f"Testing verification with email: {email} and token: {token}")
    success, message = EmailVerificationService.verify_email(token, email=email)
    print(f"Result: {success}, {message}")
    
    user.refresh_from_db()
    if success and user.is_email_verified:
        print("PASS: User verified successfully with email.")
    else:
        print("FAIL: User not verified with email.")
        return

    # 5. Test expired token (fake expiration)
    token = user.generate_verification_token()
    user.email_verification_sent = timezone.now() - timezone.timedelta(hours=25)
    user.save()
    
    print("Testing expired token...")
    success, message = EmailVerificationService.verify_email(token)
    print(f"Result: {success}, {message}")
    if not success:
        print("PASS: Expired token rejected.")
    else:
        print("FAIL: Expired token accepted.")
        
    # Cleanup
    # user.delete()
    print("Test completed successfully!")

if __name__ == "__main__":
    test_verification()
