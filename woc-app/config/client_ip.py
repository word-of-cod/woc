"""Client IP lookup for django-axes lockouts."""
from django.conf import settings


def client_ip(request):
    """Return the visitor's IP address.

    When TRUST_X_FORWARDED_FOR is on, use the right-most X-Forwarded-For entry:
    that is the one our proxy appended. Entries to its left come from the
    client and can be forged, so they're never used.
    """
    if settings.TRUST_X_FORWARDED_FOR:
        forwarded = [
            hop.strip()
            for hop in request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')
            if hop.strip()
        ]
        if forwarded:
            return forwarded[-1]
    return request.META.get('REMOTE_ADDR')
