from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone

import io
import json
import time
from unittest import mock

from blog.models import Comment, Post
from home.spam import _signer
from portfolio import settings as project_settings


def aged_ts(seconds=10):
    return _signer.sign(str(int(time.time()) - seconds))


@override_settings(
    SECURE_SSL_REDIRECT=False,
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    ALLOWED_HOSTS=['testserver'],
)
class SiteTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create(username='author')
        self.post = Post.objects.create(
            title='Post', slug='post', author=self.user, excerpt='Excerpt',
            content='<h2>Intro</h2>', status='published',
            published_date=timezone.now(), tags='erp, featured',
        )

    def contact_data(self, **extra):
        data = {'name': 'A', 'email': 'a@example.com', 'subject': 'Hi', 'message': 'Hello',
                'form_ts': aged_ts()}
        data.update(extra)
        return data

    def test_pages_render_with_csp_header(self):
        for url in ['/', '/about/', '/contact/', '/blog/', '/blog/post/']:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)
            self.assertIn("script-src 'self'", response['Content-Security-Policy'])

    def test_new_and_old_domains_are_served(self):
        hosts = ['www.prosperpopoola.co.uk', 'www.popoola.org.ng']
        with self.settings(ALLOWED_HOSTS=project_settings.ALLOWED_HOSTS):
            for host in hosts:
                response = self.client.get('/robots.txt', HTTP_HOST=host)
                self.assertContains(response, f'Sitemap: http://{host}/sitemap.xml')
                self.assertIn(f'https://{host}', project_settings.CSRF_TRUSTED_ORIGINS)
                self.assertIn(host, project_settings.TURNSTILE_HOSTNAMES)

    def test_homepage_shows_featured_post(self):
        response = self.client.get('/')
        self.assertContains(response, 'Featured articles')

    def test_contact_form_sends_email(self):
        self.client.post('/contact/', self.contact_data())
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['prosper@popoola.org.ng'])

    def test_contact_honeypot_drops_message(self):
        response = self.client.post('/contact/', self.contact_data(website='spam.example'))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 0)

    def test_contact_rate_limit(self):
        for _ in range(3):
            self.client.post('/contact/', self.contact_data())
        response = self.client.post('/contact/', self.contact_data())
        self.assertEqual(response.status_code, 429)
        self.assertEqual(len(mail.outbox), 3)

    def test_comment_honeypot_drops_comment(self):
        self.client.post('/blog/post/', {
            'name': 'Bot', 'email': 'b@example.com', 'comment': 'spam', 'website': 'x',
            'form_ts': aged_ts()})
        self.assertEqual(Comment.objects.count(), 0)

    def test_comment_saved_for_people(self):
        self.client.post('/blog/post/', {
            'name': 'Reader', 'email': 'r@example.com', 'comment': 'Nice post, really helpful.',
            'form_ts': aged_ts()})
        self.assertEqual(Comment.objects.count(), 1)

    def test_post_share_image_uses_featured_image(self):
        self.post.featured_image = 'blog_images/cover.jpg'
        self.post.save()
        response = self.client.get('/blog/post/')
        self.assertContains(response, 'blog_images/cover.jpg')
        self.assertContains(response, 'summary_large_image')

    def test_rate_limit_is_per_visitor_behind_cloudflare(self):
        for _ in range(3):
            self.client.post('/contact/', self.contact_data(), HTTP_CF_CONNECTING_IP='203.0.113.1')
        response = self.client.post('/contact/', self.contact_data(), HTTP_CF_CONNECTING_IP='203.0.113.2')
        self.assertEqual(response.status_code, 302)

    def comment(self, **extra):
        data = {'name': 'Reader', 'email': 'r@example.com', 'comment': 'Nice post, really helpful.', 'form_ts': aged_ts()}
        data.update(extra)
        return self.client.post('/blog/post/', data)

    def test_comment_posted_too_fast_is_dropped(self):
        self.comment(form_ts=aged_ts(0))
        self.assertEqual(Comment.objects.count(), 0)

    def test_comment_without_timestamp_is_dropped(self):
        self.comment(form_ts='')
        self.assertEqual(Comment.objects.count(), 0)

    def test_comment_with_forged_timestamp_is_dropped(self):
        self.comment(form_ts=str(int(time.time()) - 60))
        self.assertEqual(Comment.objects.count(), 0)

    def test_comment_with_link_is_rejected_with_message(self):
        response = self.comment(comment='Great post! Visit http://spam.example')
        self.assertEqual(Comment.objects.count(), 0)
        self.assertContains(response, 'Links aren')

    def test_comment_mentioning_dotnet_is_allowed(self):
        self.comment(comment='I use the .NET framework at work.')
        self.assertEqual(Comment.objects.count(), 1)

    def test_nonsense_comments_are_rejected(self):
        for junk in ('a' * 500, 'ok', 'asd asd asd asd asd', 'nice nice nice nice nice post',
                     'qwertyuiopasdfghjklzxcvbnmqwertyuiopasdfg is here', 'x' * 2001):
            cache.clear()
            response = self.comment(comment=junk)
            self.assertEqual(response.status_code, 200, junk[:20])
        self.assertEqual(Comment.objects.count(), 0)

    def test_real_comments_are_accepted(self):
        for text in ('Great write-up, thanks for sharing this.',
                     'I agree. Clear requirements save so much rework later!!!',
                     'Très bien expliqué, merci beaucoup pour l’article.'):
            cache.clear()
            self.comment(comment=text)
        self.assertEqual(Comment.objects.count(), 3)

    def test_comment_form_renders_timestamp(self):
        response = self.client.get('/blog/post/')
        self.assertContains(response, 'name="form_ts"')

    @override_settings(TURNSTILE_SITE_KEY='site', TURNSTILE_SECRET_KEY='secret')
    def test_turnstile_required_when_enabled(self):
        response = self.client.get('/blog/post/')
        self.assertContains(response, 'cf-turnstile')
        self.comment()  # no Turnstile token
        self.assertEqual(Comment.objects.count(), 0)

    def siteverify(self, **result):
        body = json.dumps({'success': True, 'action': 'comment', 'hostname': 'www.popoola.org.ng', **result})
        return mock.patch('home.spam.urllib.request.urlopen', return_value=io.BytesIO(body.encode()))

    TS_ON = dict(TURNSTILE_SITE_KEY='site', TURNSTILE_SECRET_KEY='secret',
                 TURNSTILE_HOSTNAMES=['popoola.org.ng', 'www.popoola.org.ng'])

    def test_turnstile_widget_carries_action(self):
        with self.settings(**self.TS_ON):
            response = self.client.get('/blog/post/')
        self.assertContains(response, 'data-action="comment"')

    def test_turnstile_valid_token_accepted(self):
        with self.settings(**self.TS_ON), self.siteverify():
            self.comment(**{'cf-turnstile-response': 'tok'})
        self.assertEqual(Comment.objects.count(), 1)

    def test_turnstile_rejects_wrong_action_hostname_or_failure(self):
        for result in ({'action': 'contact'}, {'hostname': 'evil.example'}, {'success': False}):
            with self.settings(**self.TS_ON), self.siteverify(**result):
                self.comment(**{'cf-turnstile-response': 'tok'})
        self.assertEqual(Comment.objects.count(), 0)

    def test_turnstile_rejects_oversized_token_without_calling_cloudflare(self):
        with self.settings(**self.TS_ON), self.siteverify() as urlopen:
            self.comment(**{'cf-turnstile-response': 'x' * 2049})
        urlopen.assert_not_called()
        self.assertEqual(Comment.objects.count(), 0)

    def test_turnstile_fails_closed_when_cloudflare_unreachable(self):
        with self.settings(**self.TS_ON), mock.patch('home.spam.urllib.request.urlopen', side_effect=OSError):
            response = self.comment(**{'cf-turnstile-response': 'tok'})
        self.assertEqual(Comment.objects.count(), 0)
        self.assertContains(response, 'verify you are human')

    def test_theme_toggle_and_nonce_script_present(self):
        response = self.client.get('/')
        self.assertContains(response, 'id="theme-toggle"')
        self.assertIn("'nonce-", response['Content-Security-Policy'])
