import logging
from django.utils import timezone
from django.http import JsonResponse
from django.conf import settings


logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware:
    """Add security headers to all responses"""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        
        # Add security headers
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-Frame-Options'] = 'DENY'
        response['X-XSS-Protection'] = '1; mode=block'
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        if not settings.DEBUG:
            response['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        
        return response


class AuditLoggingMiddleware:
    """Log important user actions for security auditing"""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Log request details
        if request.method in ['POST', 'PUT', 'DELETE']:
            user = getattr(request, 'user', None)
            user_id = user.id if user and user.is_authenticated else 'anonymous'
            
            log_data = {
                'timestamp': timezone.now().isoformat(),
                'method': request.method,
                'path': request.path,
                'user_id': user_id,
                'ip_address': self.get_client_ip(request),
                'user_agent': request.META.get('HTTP_USER_AGENT', ''),
            }
            
            # Don't log sensitive data
            if request.path not in ['/users/login/', '/users/register_patient/', '/users/register_doctor/']:
                logger.info(f"Security Audit: {log_data}")
        
        return self.get_response(request)
    
    def get_client_ip(self, request):
        """Get client IP address"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class RateLimitMiddleware:
    """Basic rate limiting for API endpoints"""
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.requests = {}
    
    def __call__(self, request):
        # Only apply to API endpoints
        if not request.path.startswith('/api/'):
            return self.get_response(request)
        
        client_ip = self.get_client_ip(request)
        current_time = timezone.now()
        
        # Clean old requests (older than 1 hour)
        self.cleanup_old_requests(current_time)
        
        # Check rate limit
        if client_ip in self.requests:
            request_count = len(self.requests[client_ip])
            if request_count > 1000:  # 1000 requests per hour
                return JsonResponse({'error': 'Rate limit exceeded'}, status=429)
        
        # Add current request
        if client_ip not in self.requests:
            self.requests[client_ip] = []
        self.requests[client_ip].append(current_time)
        
        return self.get_response(request)
    
    def get_client_ip(self, request):
        """Get client IP address"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def cleanup_old_requests(self, current_time):
        """Remove requests older than 1 hour"""
        cutoff_time = current_time - timezone.timedelta(hours=1)
        
        for ip in list(self.requests.keys()):
            self.requests[ip] = [
                req_time for req_time in self.requests[ip] 
                if req_time > cutoff_time
            ]
            
            if not self.requests[ip]:
                del self.requests[ip]


class SessionSecurityMiddleware:
    """Enhanced session security"""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Set session security settings before processing the request
        if hasattr(request, 'user') and request.user.is_authenticated:
            # Regenerate session ID on login
            if hasattr(request, 'session') and request.session.get('_auth_user_id'):
                request.session.set_expiry(3600)  # 1 hour timeout
                request.session.modified = True
        
        response = self.get_response(request)
        return response


class ContentSecurityPolicyMiddleware:
    """Content Security Policy header"""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        
        if not settings.DEBUG:
            csp = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://kit.fontawesome.com; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "img-src 'self' data: https:; "
                "font-src 'self' https://kit.fontawesome.com; "
                "connect-src 'self'; "
                "frame-ancestors 'none';"
            )
            response['Content-Security-Policy'] = csp
        
        return response
