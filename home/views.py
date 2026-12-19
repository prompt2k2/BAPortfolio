from django.shortcuts import render, redirect
from django.core.mail import send_mail
from django.contrib import messages
from django.conf import settings
from blog.models import Post
from .forms import ContactForm
from .spam import rate_limited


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
            'A business analyst with 16 years of combined experience in IT, '
            'across business analysis, IT management and project delivery. '
            'I connect risk, process and technology: turning security and '
            'regulatory requirements into clear, testable work that '
            'architects, risk teams and suppliers can act on.'
        ),
    }

    focus_areas = [
        {
            'icon': 'fa-shield-halved',
            'title': 'PQC & AI security',
            'current': True,
            'text': 'Post-quantum readiness (cryptographic '
                    'discovery, inventories, migration roadmaps) and AI security '
                    'governance for financial services.',
        },
        {
            'icon': 'fa-list-check',
            'title': 'Security requirements',
            'text': 'Translating Windows Server CIS Benchmark controls into '
                    'clear, buildable requirements and acceptance criteria in a '
                    'regulated financial institution.',
        },
        {
            'icon': 'fa-diagram-project',
            'title': 'Process improvement',
            'text': 'AS-IS and TO-BE modelling in BPMN 2.0, root-cause analysis '
                    'and Lean Six Sigma to take manual effort out of operations.',
        },
        {
            'icon': 'fa-server',
            'title': 'IT delivery',
            'text': 'Incident response, ITIL service delivery, and ERP and '
                    'network programmes delivered end to end as IT manager '
                    'and project manager.',
        },
    ]

    # Headline numbers shown under the hero. All from the CV.
    proof = [
        {'num': '16 yrs', 'label': 'Combined experience in IT'},
        {'num': '3,000', 'label': 'Servers in a patching process I redesigned, cutting manual effort by 35%'},
        {'num': '3d → 22h', 'label': 'Incident resolution time, with 99.98% uptime'},
        {'num': '80 → 15', 'label': 'Days for group reporting after an ERP rollout across 11 companies'},
    ]

    # "Learning in public": what is being studied now. Update as it changes.
    learning_now = [
        'NCSC post-quantum migration timelines',
        'NIST IR 8547 and the FIPS 203, 204 and 205 PQC standards',
        'Microsoft Learn: Responsible AI and Azure security',
    ]

    context = {
        'intro': intro,
        'focus_areas': focus_areas,
        'learning_now': learning_now,
        'proof': proof,
        'latest_posts': latest_posts,
        'posts_are_featured': bool(featured_posts),
    }
    return render(request, 'home/index.html', context)

def about(request):
    professional_summary = {
        'title': 'Business Analyst',
        'summary': 'Business Analyst with 16 years of combined experience in IT.',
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
        if form.is_bot():
            # Quietly accept so bots get no signal.
            messages.success(request, 'Your message has been sent successfully! I\'ll get back to you soon.')
            return redirect('contact')
        if rate_limited(request, 'contact', limit=3, window=600):
            messages.error(request, 'Too many messages in a short time. Please try again in a few minutes.')
            return render(request, 'home/contact.html', {'form': form}, status=429)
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