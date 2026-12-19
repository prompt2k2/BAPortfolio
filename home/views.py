from django.shortcuts import render, redirect
from django.core.mail import send_mail
from django.contrib import messages
from django.conf import settings
from blog.models import Post
from .forms import ContactForm


def error_404(request, exception):
    return render(request, '404.html', status=404)

def error_500(request):
    return render(request, '500.html', status=500)

def home(request):
    published = Post.objects.filter(status='published').order_by('-published_date')

    # Pin posts on the homepage by adding the tag "featured" in the admin.
    # If nothing is pinned, the three most recent posts are shown instead.
    featured_posts = [
        p for p in published.filter(tags__icontains='featured')
        if 'featured' in [t.strip().lower() for t in p.tags.split(',')]
    ][:3]
    latest_posts = featured_posts or list(published[:3])

    intro = {
        'name': 'Prosper O. Popoola',
        'role': 'Business Analyst · Technology Security Risk',
        'tagline': (
            'I help financial institutions understand, assess and prepare for '
            'emerging technology security risk, with a focus on post-quantum '
            'cryptography migration and AI security governance.'
        ),
        'description': (
            'A business analyst with a background in IT management and service '
            'delivery. I connect risk, process and technology: turning security '
            'and regulatory requirements into clear, testable work that '
            'architects, risk teams and suppliers can act on.'
        ),
        # Optional: set to a file in static/, e.g. 'cv/Prosper-Popoola-CV.pdf',
        # to show a "Download CV" button. Left empty until a CV is uploaded.
        'cv_static_path': '',
    }

    focus_areas = [
        {
            'icon': 'fa-key',
            'title': 'Post-quantum readiness',
            'text': 'Cryptographic discovery, inventories and migration '
                    'roadmaps aligned to the NCSC 2028, 2031 and 2035 milestones.',
        },
        {
            'icon': 'fa-robot',
            'title': 'AI security & governance',
            'text': 'AI use-case risk tiering, threat modelling and control '
                    'mapping against NIST AI RMF, ISO/IEC 42001 and OWASP.',
        },
        {
            'icon': 'fa-diagram-project',
            'title': 'Business analysis',
            'text': 'Requirements engineering, BPMN process mapping, gap and '
                    'impact analysis, and user stories with clear acceptance criteria.',
        },
        {
            'icon': 'fa-server',
            'title': 'IT service management',
            'text': 'ITIL 4 service delivery, SLA and KPI management, change '
                    'advisory and incident response.',
        },
    ]

    # "Learning in public": what is being studied now and what comes next.
    # Update as items are completed.
    learning = {
        'now': [
            'NCSC post-quantum migration timelines',
            'NIST IR 8547 and the FIPS 203, 204 and 205 PQC standards',
            'Microsoft Learn: Responsible AI and Azure security',
        ],
        'next': [
            'IIBA Certificate in Cybersecurity Analysis (IIBA-CCA), 2027',
            'IAPP AI Governance Professional (AIGP), 2027',
        ],
    }

    context = {
        'intro': intro,
        'focus_areas': focus_areas,
        'learning': learning,
        'latest_posts': latest_posts,
        'posts_are_featured': bool(featured_posts),
    }
    return render(request, 'home/index.html', context)

def about(request):
    professional_summary = {
        'title': 'Business Analyst',
        'summary': 'Results-driven Business Analyst with 5+ years of experience in...',
        'skills': [
            'Requirements Gathering & Analysis',
            'Process Modeling & Optimization',
            'Stakeholder Management',
            'Agile/Scrum Methodologies',
            'Data Analysis & Visualization',
            'UML & BPMN',
            'JIRA, Confluence, Visio',
            'IT Operation, Network Design and Management',
        ],

    }
    return render(request, 'home/about.html' , {'summary':professional_summary})

def contact(request):
    """Contact page with form"""
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            # Send email
            name = form.cleaned_data['name']
            email = form.cleaned_data['email']
            subject = form.cleaned_data['subject']
            message = form.cleaned_data['message']

            # Format the email
            email_message = f"""
            Name: {name}
            Email: {email}
            Subject: {subject}

            Message:
            {message}
            """

            # Send email (for now, just print to console)
            try:
                send_mail(
                    subject=f'Portfolio Contact: {subject}',
                    message=email_message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=['email@popoola.org.ng'],  # Change to your email
                    fail_silently=False,
                )
                messages.success(request, 'Your message has been sent successfully! I\'ll get back to you soon.')
                return redirect('contact')
            except Exception as e:
                print(f"Email error:{e}")
                messages.error(request, "There was an error sending your message, try again later")

    else:
        form = ContactForm()

    return render(request, 'home/contact.html', {'form': form})