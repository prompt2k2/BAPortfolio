"""Spam protection for public forms.

Layers, cheapest first:
1. Honeypot: a hidden field people never fill in.
2. Time trap: a signed timestamp; bots that post instantly (or replay an old
   form) are dropped.
3. Per-IP rate limit.
4. Cloudflare Turnstile, switched on once TURNSTILE_SECRET_KEY is set in the
   environment (the public site key has a default in settings).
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

COMMENT_MIN_CHARS = 15
COMMENT_MAX_CHARS = 2000
_WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")
_REPEATED_CHAR = re.compile(r'(\w)\1{4,}')


def low_quality_reason(text):
    """Return a short, polite reason when a comment looks like filler or
    keyboard mashing, or None when it reads like real writing."""
    text = (text or '').strip()
    if len(text) < COMMENT_MIN_CHARS:
        return f'Please write at least {COMMENT_MIN_CHARS} characters.'
    if len(text) > COMMENT_MAX_CHARS:
        return f'Please keep comments under {COMMENT_MAX_CHARS} characters.'
    if _REPEATED_CHAR.search(text):
        return 'Please avoid repeating the same character over and over.'
    words = [w.lower() for w in _WORD.findall(text)]
    if len(words) < 3:
        return 'Please write a sentence or two.'
    if any(len(w) > 35 for w in words):
        return 'That looks like a very long word. Please check your comment.'
    if len({c for w in words for c in w}) < 6:
        return 'That doesn\'t look like a real comment. Please write a sentence or two.'
    if len(words) >= 4 and max(words.count(w) for w in set(words)) > len(words) / 2:
        return 'Please avoid repeating the same word over and over.'
    return None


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


TURNSTILE_VERIFY_URL = 'https://challenges.cloudflare.com/turnstile/v0/siteverify'
MAX_TOKEN_LENGTH = 2048


def turnstile_enabled():
    return bool(getattr(settings, 'TURNSTILE_SITE_KEY', '') and getattr(settings, 'TURNSTILE_SECRET_KEY', ''))


def turnstile_passed(request, action):
    """Verify a Cloudflare Turnstile token for one form (`action`).

    Passes when Turnstile is off (no secret configured). Otherwise the token
    must be present, at most 2048 characters, and Siteverify must report
    success for the same action and one of our own hostnames. Tokens are
    single-use, so Cloudflare rejects a replayed one. If Cloudflare can't be
    reached the check fails closed and the visitor is asked to try again.
    """
    if not turnstile_enabled():
        return True
    token = request.POST.get('cf-turnstile-response', '')
    if not token or len(token) > MAX_TOKEN_LENGTH:
        return False
    data = urllib.parse.urlencode({
        'secret': settings.TURNSTILE_SECRET_KEY,
        'response': token,
        'remoteip': client_ip(request),
    }).encode()
    try:
        with urllib.request.urlopen(TURNSTILE_VERIFY_URL, data=data, timeout=5) as resp:
            result = json.load(resp)
    except Exception:
        logger.warning('Turnstile verification unavailable; rejecting submission')
        return False
    if result.get('success') is not True:
        logger.info('Turnstile rejected token: %s', result.get('error-codes'))
        return False
    if result.get('action') != action:
        logger.warning('Turnstile action mismatch: expected %s', action)
        return False
    allowed = {h.lower() for h in getattr(settings, 'TURNSTILE_HOSTNAMES', [])}
    if (result.get('hostname') or '').lower() not in allowed:
        logger.warning('Turnstile hostname not allowed: %s', result.get('hostname'))
        return False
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
