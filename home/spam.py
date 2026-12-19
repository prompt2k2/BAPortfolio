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
    # The site sits behind Cloudflare, then PythonAnywhere. Cloudflare passes
    # the visitor's address in CF-Connecting-IP; without it, X-Real-IP from
    # PythonAnywhere would be a Cloudflare edge address shared by many visitors.
    meta = request.META
    return (
        meta.get('HTTP_CF_CONNECTING_IP')
        or meta.get('HTTP_X_REAL_IP')
        or meta.get('REMOTE_ADDR', '')
    )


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
