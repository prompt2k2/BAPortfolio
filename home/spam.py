"""Lightweight spam protection for public forms: a honeypot field and a
per-IP rate limit. No third-party services or tracking."""
from django import forms
from django.core.cache import cache

HONEYPOT_FIELD = 'website'


class HoneypotMixin(forms.Form):
    """Adds a hidden field that people never see but bots tend to fill in."""
    website = forms.CharField(
        required=False,
        label='Leave this field empty',
        widget=forms.TextInput(attrs={
            'autocomplete': 'off',
            'tabindex': '-1',
            'class': 'form-control',
        }),
    )

    def is_bot(self):
        return bool(self.data.get(HONEYPOT_FIELD))


def client_ip(request):
    # PythonAnywhere sets X-Real-IP to the visitor's address.
    return request.META.get('HTTP_X_REAL_IP') or request.META.get('REMOTE_ADDR', '')


def rate_limited(request, scope, limit=5, window=600):
    """Return True once an IP has made more than `limit` posts to `scope`
    within `window` seconds."""
    key = f'rl:{scope}:{client_ip(request)}'
    if cache.add(key, 1, window):
        return False
    try:
        count = cache.incr(key)
    except ValueError:
        cache.set(key, 1, window)
        return False
    return count > limit
