"""Spam protection for public forms.

Layers, cheapest first:
1. Honeypot: a hidden field people never fill in.
2. Time trap: a signed timestamp; bots that post instantly (or replay an old
   form) are dropped.
3. Per-IP rate limit.
4. Optional Cloudflare Turnstile check, switched on by setting the
   TURNSTILE_SITE_KEY and TURNSTILE_SECRET_KEY environment variables.
"""
import json
import logging
import re
import time
import urllib.parse
import urllib.request

from django import forms
from django.conf import settings
from django.core import signing
from django.core.cache import cache

logger = logging.getLogger(__name__)

MIN_FILL_SECONDS = 3
MAX_FORM_AGE_SECONDS = 60 * 60 * 24
_signer = signing.TimestampSigner(salt='home.spam.form_ts')

URL_PATTERN = re.compile(r'(https?://|www\.|\[url|<a\s|\w\.(?:com|net|org|ru|xyz|top|info|biz|io|co)\b)', re.I)


def contains_link(text):
    return bool(URL_PATTERN.search(text or ''))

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

    form_ts = forms.CharField(required=False, widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['form_ts'].initial = _signer.sign(str(int(time.time())))

    def is_bot(self):
        if self.data.get(HONEYPOT_FIELD):
            return True
        try:
            issued = int(_signer.unsign(self.data.get('form_ts', ''), max_age=MAX_FORM_AGE_SECONDS))
        except (signing.BadSignature, ValueError):
            return True
        return time.time() - issued < MIN_FILL_SECONDS


def turnstile_enabled():
    return bool(getattr(settings, 'TURNSTILE_SITE_KEY', '') and getattr(settings, 'TURNSTILE_SECRET_KEY', ''))


def turnstile_passed(request):
    """Verify a Cloudflare Turnstile token. Passes when Turnstile is off.
    Fails open if Cloudflare cannot be reached, so the form keeps working;
    the other layers still apply."""
    if not turnstile_enabled():
        return True
    token = request.POST.get('cf-turnstile-response', '')
    if not token:
        return False
    data = urllib.parse.urlencode({
        'secret': settings.TURNSTILE_SECRET_KEY,
        'response': token,
        'remoteip': client_ip(request),
    }).encode()
    try:
        with urllib.request.urlopen(
            'https://challenges.cloudflare.com/turnstile/v0/siteverify', data=data, timeout=5
        ) as resp:
            return bool(json.load(resp).get('success'))
    except Exception:  # network trouble: don't lock people out
        logger.warning('Turnstile verification unavailable; allowing submission')
        return True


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
