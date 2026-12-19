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
    # Career history, skills and credentials, taken from the CV.
    # Contact details are deliberately not shown here.
    experience = [
        {
            'role': 'Business Analyst',
            'org': 'Nationwide Building Society',
            'where': 'Swindon, UK',
            'dates': 'Sep 2024 to present',
            'points': [
                'Lead requirements analysis for Windows Server 2022/2025 CIS Benchmark '
                'compliance, translating complex security controls into clear, buildable '
                'requirements and acceptance criteria.',
                'Analysed and redesigned the patching delivery process for a 3,000-server '
                'estate, reducing manual effort by 35% and moving the team toward automation.',
                'Facilitate workshops and align engineering, operations and security teams '
                'on secure, compliant change in a regulated environment.',
            ],
        },
        {
            'role': 'IT Manager',
            'org': 'Starsight Power Utility Limited',
            'where': 'Lagos, Nigeria',
            'dates': 'Feb 2021 to Jan 2023',
            'points': [
                'Cut incident resolution time from 3 days to 22 hours (about 70%) and '
                'sustained 99.98% uptime, owning critical incident response and root cause analysis.',
                'Managed two cross-functional teams (7 people) across multiple sites, '
                'ensuring adherence to controls, regulatory requirements and policy.',
                'Built and managed web applications supporting Network Operating Centre operations.',
            ],
        },
        {
            'role': 'Independent IT Consultant',
            'org': 'Self-employed',
            'where': '',
            'dates': 'May 2020 to Feb 2021',
            'points': [
                'Built a data analytics solution and advised small businesses on IT to scale operations.',
            ],
        },
        {
            'role': 'IT Manager / Project Manager',
            'org': 'Income Electrix Limited',
            'where': 'Port Harcourt, Nigeria',
            'dates': 'Mar 2015 to May 2020',
            'points': [
                'Took a web-based ERP for a group of 11 companies (120+ users) from design to '
                'implementation across procurement, finance, HR and projects, cutting '
                'inter-company reporting from 80 days to 15.',
                'Project-managed an MPLS network connecting 32 offices across 5 states, delivered on schedule.',
                'Led development and testing of online CRM and accounting systems.',
            ],
        },
        {
            'role': 'Earlier IT roles',
            'org': 'Income Electrix; Vicbol Nigeria',
            'where': '',
            'dates': 'Mar 2010 to Mar 2015',
            'points': [
                'AS-IS and TO-BE process modelling, ERP and accounting system support, '
                'Active Directory, backup and disaster recovery.',
            ],
        },
    ]

    skills = [
        {
            'title': 'Business analysis',
            'icon': 'fa-diagram-project',
            'items': [
                'Discovery, workshops and stakeholder interviews',
                'Functional requirements and acceptance criteria',
                'AS-IS / TO-BE modelling in BPMN 2.0',
                'Root cause analysis, Lean Six Sigma',
            ],
        },
        {
            'title': 'Security and technology change',
            'icon': 'fa-shield-halved',
            'items': [
                'Security control requirements (CIS Benchmarks)',
                'Platform upgrades and infrastructure modernisation',
                'ERP implementation and system integration',
                'Operational readiness and business continuity',
            ],
        },
        {
            'title': 'Delivery and tools',
            'icon': 'fa-screwdriver-wrench',
            'items': [
                'Full project lifecycle, Agile and Waterfall (PMP)',
                'Jira, JSM, Confluence, ServiceNow',
                'Visio, draw.io, Power BI, SQL, Python',
                'UAT and implementation support',
            ],
        },
    ]

    certifications = [
        'BCS International Diploma in Business Analysis',
        'ECBA: Entry Certificate in Business Analysis (IIBA)',
        'Project Management Professional (PMP), PMI',
        'Lean Six Sigma Green Belt',
        'Microsoft Certified: Azure Fundamentals',
        'IBM Data Science Professional Certificate',
        'ITIL Foundation',
    ]

    education = [
        {'degree': 'MSc Embedded Systems and IC Design', 'school': 'Liverpool John Moores University', 'years': '2023 to 2024'},
        {'degree': 'MSc Information Technology', 'school': 'National Open University of Nigeria', 'years': '2012 to 2014'},
        {'degree': 'BTech Computer Engineering', 'school': 'Ladoke Akintola University of Technology', 'years': '2003 to 2008'},
    ]

    context = {
        'experience': experience,
        'skills': skills,
        'certifications': certifications,
        'education': education,
    }
    return render(request, 'home/about.html', context)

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