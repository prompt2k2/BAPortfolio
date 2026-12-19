from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone

from blog.models import Comment, Post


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
        data = {'name': 'A', 'email': 'a@example.com', 'subject': 'Hi', 'message': 'Hello'}
        data.update(extra)
        return data

    def test_pages_render_with_csp_header(self):
        for url in ['/', '/about/', '/contact/', '/blog/', '/blog/post/']:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)
            self.assertIn("script-src 'self'", response['Content-Security-Policy'])

    def test_homepage_shows_featured_post(self):
        response = self.client.get('/')
        self.assertContains(response, 'Featured articles')

    def test_contact_form_sends_email(self):
        self.client.post('/contact/', self.contact_data())
        self.assertEqual(len(mail.outbox), 1)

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
            'name': 'Bot', 'email': 'b@example.com', 'comment': 'spam', 'website': 'x'})
        self.assertEqual(Comment.objects.count(), 0)

    def test_comment_saved_for_people(self):
        self.client.post('/blog/post/', {
            'name': 'Reader', 'email': 'r@example.com', 'comment': 'Nice post'})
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
