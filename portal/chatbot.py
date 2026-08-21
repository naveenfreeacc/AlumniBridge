"""Rule-based, multilingual AlumniBridge Assistant responses."""
import re
from django.utils import timezone
from django.urls import reverse
from .models import Event, Job, MentorshipRequest, Notification

def _text(en, ta, tn):
    return {'en': en, 'ta': ta, 'tn': tn}

def _job_count():
    return Job.objects.filter(status='open').count()

def _upcoming_events(limit=3):
    return list(Event.objects.filter(is_published=True, date__gte=timezone.now().date()).order_by('date')[:limit])

def _unread_notifications(user):
    if user and user.is_authenticated:
        return Notification.objects.filter(target=user, is_read=False).count()
    return None

def _get_context(request):
    if not request.session.get('chat_context'):
        request.session['chat_context'] = {}
    return request.session['chat_context']

def _update_context(request, key, value):
    ctx = _get_context(request)
    ctx[key] = value
    request.session['chat_context'] = ctx
    request.session.modified = True

def _project_overview(request):
    return {'reply': _text(
        "AlumniBridge is our premier digital ecosystem built to bridge the gap between current students and successful alumni. The platform is packed with powerful features to boost your career: a dedicated Jobs & Internships portal, 1-on-1 Mentorship requests, an Event Calendar for workshops and webinars, AI-powered Resume Reviews and Career Roadmaps, Mock Interviews, a global Alumni Directory, and interactive Forums for peer discussion! Let me know which feature you want to explore.",
        "AlumniBridge மாணவர்கள், ஊழியர்கள் மற்றும் முன்னாள் மாணவர்களை இணைக்கும் தளம். இதில் வேலைகள், Mentorship, நிகழ்வுகள், Resume Review, Mock Interview, Alumni Directory மற்றும் AI Roadmap உள்ளன.",
        "AlumniBridge students, staff, and alumni connect panra platform. Idhula Jobs, Mentorship, Events, Resume Review, Mock Interview, Directory, AI Roadmap matrum Forums irukku."
    )}

def _registration(request):
    _update_context(request, 'last_intent', 'registration')
    _update_context(request, 'nav_target', reverse('register'))
    return {'reply': _text(
        "Joining our network is easy! First, click \"Join Now\" and select whether you are a Student, Alumni, or Staff member. Then, fill out your profile details (like your batch, degree, and skills), verify your email address, and wait for our admin team to quickly approve your account to ensure a secure community. Say 'Take me there' to start your registration.",
        "பதிவு செய்ய Join Now ஐ அழுத்தி, விவரங்களை நிரப்பி, மின்னஞ்சலை உறுதிப்படுத்தவும். 'Take me there' என்று கூறினால் அந்தப் பக்கத்திற்கு அழைத்துச் செல்கிறேன்.",
        "Register panna Join Now click panni details fill pannunga. 'Take me there' nu sonna andha page-ku poga mudiyum.",
    )}

def _login(request):
    _update_context(request, 'last_intent', 'login')
    _update_context(request, 'nav_target', reverse('login'))
    return {'reply': _text(
        "Open the Login page and use your email or username with your password. Say 'Take me there' to navigate.",
        "Login பக்கத்தில் உங்கள் மின்னஞ்சல் மற்றும் கடவுச்சொல்லை பயன்படுத்தவும். 'Take me there' என்று கூறவும்.",
        "Login page-la email and password use pannunga. 'Take me there' nu sollalam.",
    )}

def _how_many_jobs(request):
    count = _job_count()
    return {'reply': _text(
        f"There are currently {count} open job or internship listings. You can say 'List openings' to see them.",
        f"தற்போது {count} வேலை வாய்ப்புகள் உள்ளன. 'List openings' என்று கூறினால் பட்டியலிடுகிறேன்.",
        f"Ippo {count} open jobs irukku. 'List openings' nu sonna list panren.",
    )}

def _jobs(request):
    _update_context(request, 'last_intent', 'jobs')
    _update_context(request, 'nav_target', reverse('jobs'))
    count = _job_count()
    return {'reply': _text(
        f"The AlumniBridge Jobs Portal is your gateway to career opportunities! Currently, we have {count} active jobs and internships posted by our verified alumni network and trusted partners. You can view full job descriptions, salary details, and apply directly with one click. Say 'List openings' to see a quick preview right here, or say 'Take me there' to open the full Jobs board.",
        f"தற்போது {count} வேலை வாய்ப்புகள் உள்ளன. விண்ணப்பிக்க Jobs பக்கத்தைத் திறக்கவும். 'Take me there' என்று கூறவும்.",
        f"Ippo {count} open jobs irukku. Jobs page open panni apply pannunga. 'Take me there' nu sollalam.",
    )}

def _list_openings(request):
    _update_context(request, 'last_intent', 'list_openings')
    page = request.session.get('chat_context', {}).get('job_page', 0)
    jobs = list(Job.objects.filter(status='open').order_by('-created_at')[page*3:(page+1)*3])
    
    if not jobs:
        if page == 0:
            return {'reply': _text("There are no open jobs right now.", "தற்போது வேலை வாய்ப்புகள் எதுவும் இல்லை.", "Ippo open jobs yedhum illa.")}
        else:
            return {'reply': _text("There are no more jobs to show. Try asking something else.", "மேலும் வேலை வாய்ப்புகள் இல்லை.", "Inimel jobs illa.")}
            
    _update_context(request, 'job_page', page + 1)
    
    html = "<div style='margin-bottom: 8px;'>Here are some openings:</div>"
    for job in jobs:
        html += f"<div style='border:1px solid rgba(255,255,255,0.1); padding:8px; border-radius:8px; margin-bottom:6px;'><strong style='display:block;color:#4f8cff;'>{job.title}</strong><small>{job.company} &bull; {job.location}</small></div>"
    html += "<div style='font-size:11px; margin-top:8px;'>Say <strong>Next</strong> or <strong>More</strong> for others.</div>"
    
    return {'reply': _text(html, html, html)}

def _next_more(request):
    ctx = _get_context(request)
    last = ctx.get('last_intent')
    if last == 'list_openings':
        return _list_openings(request)
    return {'reply': _text(
        "I'm not sure what you want more of. Ask me to list jobs or events.",
        "எதை பற்றி மேலும் வேண்டும் என்று தெரியவில்லை. வேலைகளை பட்டியலிடக் கேளுங்கள்.",
        "Edhu innum venum nu puriyala. Jobs list panna kelunga."
    )}

def _take_me_there(request):
    ctx = _get_context(request)
    msg = ctx.get('current_message', '')
    
    if 'job' in msg or 'intern' in msg: return {'reply': _text("Navigating to Jobs...", "வேலைகள் பக்கத்திற்கு செல்கிறேன்...", "Jobs-ku porom..."), 'navigate': reverse('jobs')}
    if 'event' in msg: return {'reply': _text("Navigating to Events...", "நிகழ்வுகள் பக்கத்திற்கு செல்கிறேன்...", "Events-ku porom..."), 'navigate': reverse('events')}
    if 'mentor' in msg: return {'reply': _text("Navigating to Mentorship...", "Mentorship பக்கத்திற்கு செல்கிறேன்...", "Mentorship-ku porom..."), 'navigate': reverse('mentorship')}
    if 'resume' in msg: return {'reply': _text("Navigating to Resume Review...", "Resume Review பக்கத்திற்கு செல்கிறேன்...", "Resume Review-ku porom..."), 'navigate': reverse('resume_review')}
    if 'interview' in msg: return {'reply': _text("Navigating to Mock Interviews...", "Mock Interview பக்கத்திற்கு செல்கிறேன்...", "Mock Interview-ku porom..."), 'navigate': reverse('mock_interview')}
    if 'forum' in msg: return {'reply': _text("Navigating to Forum...", "Forum பக்கத்திற்கு செல்கிறேன்...", "Forum-ku porom..."), 'navigate': reverse('forum')}
    if 'dashboard' in msg or 'home' in msg or 'admin' in msg: return {'reply': _text("Navigating to Dashboard...", "Dashboard பக்கத்திற்கு செல்கிறேன்...", "Dashboard-ku porom..."), 'navigate': reverse('dashboard')}
    if 'directory' in msg or 'alumni' in msg or 'student' in msg: return {'reply': _text("Navigating to Directory...", "Directory பக்கத்திற்கு செல்கிறேன்...", "Directory-ku porom..."), 'navigate': reverse('student_directory')}
    if 'profile' in msg or 'edit' in msg: return {'reply': _text("Navigating to Profile...", "Profile பக்கத்திற்கு செல்கிறேன்...", "Profile-ku porom..."), 'navigate': reverse('profile_edit')}
    if 'connection' in msg or 'network' in msg: return {'reply': _text("Navigating to Connections...", "Connections பக்கத்திற்கு செல்கிறேன்...", "Connections-ku porom..."), 'navigate': reverse('connection_requests')}
    if 'achievement' in msg: return {'reply': _text("Navigating to Achievements...", "Achievements பக்கத்திற்கு செல்கிறேன்...", "Achievements-ku porom..."), 'navigate': reverse('achievements')}
    if 'company' in msg: return {'reply': _text("Navigating to Company Network...", "Company Network பக்கத்திற்கு செல்கிறேன்...", "Company Network-ku porom..."), 'navigate': reverse('company_network')}
    if 'setting' in msg or 'password' in msg: return {'reply': _text("Navigating to Settings...", "Settings பக்கத்திற்கு செல்கிறேன்...", "Settings-ku porom..."), 'navigate': reverse('settings')}
    if 'report' in msg: return {'reply': _text("Navigating to Reports...", "Reports பக்கத்திற்கு செல்கிறேன்...", "Reports-ku porom..."), 'navigate': reverse('reports')}
    if 'approval' in msg: return {'reply': _text("Navigating to Approvals...", "Approvals பக்கத்திற்கு செல்கிறேன்...", "Approvals-ku porom..."), 'navigate': reverse('approvals')}
    if 'manage user' in msg or 'import user' in msg: return {'reply': _text("Navigating to Manage Users...", "Manage Users பக்கத்திற்கு செல்கிறேன்...", "Manage Users-ku porom..."), 'navigate': reverse('users_admin')}

    url = ctx.get('nav_target')
    if url:
        return {'reply': _text("Navigating now...", "தற்போது செல்கிறேன்...", "Ippo porom..."), 'navigate': url}
    return {'reply': _text(
        "I don't know where to take you. Please ask about a specific feature first.",
        "எங்கு செல்ல வேண்டும் என்று தெரியவில்லை. ஒரு அம்சத்தைப் பற்றி முதலில் கேளுங்கள்.",
        "Enga poga venum nu puriyala. First oru feature pathi kelunga."
    )}

def _stop(request):
    return {'reply': _text("Okay, stopped. Let me know if you need anything else!", "சரி, நிறுத்திவிட்டேன்.", "Sari, stop panniten. Vera edhavadhu venuma?")}

def _mentorship(request):
    _update_context(request, 'last_intent', 'mentorship')
    _update_context(request, 'nav_target', reverse('mentorship'))
    user = request.user if request.user.is_authenticated else None
    pending = MentorshipRequest.objects.filter(student=user, status='pending').count() if user else 0
    suffix = f" You have {pending} pending request(s)." if pending else ''
    return {'reply': _text(
        "Our Mentorship program connects students directly with experienced alumni for 1-on-1 guidance! You can request specialized help for Placement Preparation, Resume Reviews, Project Guidance, or general Career advice. Once an alumnus accepts your request, a private chat room will unlock so you can speak directly. Say 'Take me there' to browse available mentors." + suffix,
        "வழிகாட்டுதலுக்கு Mentorship பக்கத்தைத் திறக்கவும். 'Take me there' என்று கூறவும்.",
        "Guidance-ku Mentorship page-la alumni mentor request pannunga. 'Take me there' nu sollalam.",
    )}

def _events(request):
    _update_context(request, 'last_intent', 'events')
    _update_context(request, 'nav_target', reverse('events'))
    events = _upcoming_events()
    if events:
        names = '; '.join(f'{event.title} ({event.date.strftime("%d %b")})' for event in events)
        return {'reply': _text(f"We have exciting events coming up: {names}. Our Events calendar features exclusive workshops, webinars, guest lectures, and hackathons hosted by industry experts. Registering for an event ensures you receive updates and a participation certificate! Say 'Take me there' to view the full calendar and register.", f"வரவிருக்கும் நிகழ்வுகள்: {names}. 'Take me there' என்று கூறவும்.", f"Upcoming events: {names}. Register panna 'Take me there' nu sollunga.")}
    return {'reply': _text("No upcoming events are published right now. Check the Events page again soon.", "தற்போது வரவிருக்கும் நிகழ்வுகள் எதுவும் வெளியிடப்படவில்லை.", "Ippo upcoming events publish pannala.")}

def _resume(request):
    _update_context(request, 'nav_target', reverse('resume_review') if request.user.is_authenticated else reverse('login'))
    return {'reply': _text("The Resume Review module uses advanced AI to analyze your CV against industry standards! Simply upload your PDF resume, and the system will instantly generate an ATS compatibility score, highlight missing keywords, and suggest actionable improvements to help you land your dream job. Say 'Take me there' to try it out.", "Resume Review பக்கத்தில் உங்கள் resume-ஐ பதிவேற்றவும். 'Take me there' என்று கூறவும்.", "Resume Review page-la upload pannunga. 'Take me there' nu sollunga.")}

def _mock_interview(request):
    _update_context(request, 'nav_target', reverse('mock_interview') if request.user.is_authenticated else reverse('login'))
    return {'reply': _text("Practice makes perfect! Our Mock Interview tool lets you book simulated interview sessions tailored to your target role—whether it's HR, Technical, Data Structures & Algorithms, or Full Stack Development. You'll receive constructive feedback to build your confidence before real company placements. Say 'Take me there' to book your session.", "Mock Interview பக்கத்தில் பயிற்சியை பதிவு செய்யலாம்.", "Mock Interview page-la practice book pannunga.")}

def _forum(request):
    _update_context(request, 'nav_target', reverse('forum'))
    return {'reply': _text("The Community Forum is the best place to ask questions and share knowledge! You can start discussions about placement strategies, challenging subjects, project ideas, or general technology trends. Other students, staff, and alumni can upvote your posts and provide answers. Say 'Take me there' to join the conversation.", "கேள்விகள் கேட்க Forum-ஐ பயன்படுத்தவும்.", "Questions kekka Forum use pannunga.")}

def _chat(request):
    _update_context(request, 'nav_target', reverse('dashboard'))
    return {'reply': _text("Connect with another member first; after acceptance, a private chat room becomes available.", "உறுப்பினருடன் இணையவும்; தனிப்பட்ட chat அறை கிடைக்கும்.", "Member-oda connect pannunga; private chat room open aagum.")}

def _roadmap(request):
    _update_context(request, 'nav_target', reverse('career_ai'))
    return {'reply': _text("Feeling lost about your career path? The AI Career Roadmap tool generates a personalized, step-by-step learning plan tailored to your dream job! Just enter your target role (like 'Data Scientist' or 'Frontend Developer'), and the AI will create a comprehensive 30/60/90-day syllabus of skills you need to master. Say 'Take me there' to generate your roadmap.", "AI Roadmap மூலம் 30/60/90 நாள் திட்டத்தைப் பெறலாம்.", "AI Roadmap-la 30/60/90-day career plan get pannunga.")}

def _digital_id(request):
    _update_context(request, 'nav_target', reverse('digital_id', kwargs={'username': request.user.username}) if request.user.is_authenticated else reverse('login'))
    return {'reply': _text("Your Digital ID is your official, verifiable platform identity card! It automatically generates a secure, unique QR code containing your profile details and connection status. You can use it at in-person college events for quick attendance scanning and networking. Say 'Take me there' to view your ID card.", "உங்கள் Digital ID அடையாள சரிபார்ப்புக்கான QR குறியீட்டைக் கொண்டுள்ளது.", "Digital ID-la identity verify panna QR code irukku.")}

def _notifications(request):
    _update_context(request, 'nav_target', reverse('notifications'))
    user = request.user if request.user.is_authenticated else None
    unread = _unread_notifications(user)
    if unread is None:
        return {'reply': _text("Log in to see your personal notifications and alerts.", "உங்கள் தனிப்பட்ட அறிவிப்புகளைப் பார்க்க login செய்யவும்.", "Personal notifications paakka login pannunga.")}
    return {'reply': _text(f"You have {unread} unread notification(s). Check the bell icon or say 'Take me there'.", f"உங்களுக்கு {unread} படிக்காத அறிவிப்புகள் உள்ளன.", f"Unga account-la {unread} unread notifications irukku.")}

def _complaint(request):
    _update_context(request, 'nav_target', reverse('complaint_report'))
    return {'reply': _text("We take your feedback seriously. If you encounter any bugs, inappropriate behavior, or have general suggestions for improving the platform, you can file a ticket on the Reports page. Our admin team reviews all tickets promptly to ensure a safe and smooth experience for everyone. Say 'Take me there' to submit a report.", "Report பக்கத்தில் புகாரை சமர்ப்பிக்கலாம்.", "Report page-la issue submit pannunga.")}

def _directory(request):
    _update_context(request, 'nav_target', reverse('student_directory')) # Or any directory
    return {'reply': _text("The robust Member Directories allow you to search and filter our entire user base! Looking for alumni working at Google? Or students skilled in Python? You can easily filter the Alumni, Staff, or Student directories by name, graduation batch, company, and technical skills to expand your network. Say 'Take me there' to start searching.", "Alumni, Staff அல்லது Student directory-களில் தேடலாம்.", "Alumni, Staff, Student directories-la search pannunga.")}

def _dashboard(request):
    _update_context(request, 'nav_target', reverse('dashboard'))
    return {'reply': _text("Going to your dashboard now. Say 'Take me there' to confirm.", "Dashboard பக்கத்திற்கு செல்கிறேன்.", "Dashboard-ku porom. 'Take me there' nu sollunga.")}

def _greeting(request):
    _update_context(request, 'last_intent', 'greeting')
    return {'reply': _text("Hi! I am the AlumniBridge Assistant. Ask me about registration, jobs, mentorship, events, resumes, interviews, or directories.", "வணக்கம்! நான் AlumniBridge Assistant.", "Vanakkam! Naan AlumniBridge Assistant.")}

def _profile(request):
    _update_context(request, 'nav_target', reverse('profile_edit') if request.user.is_authenticated else reverse('login'))
    return {'reply': _text("Your Profile is your digital portfolio! It showcases your bio, skills, education history, current company, and social links to the rest of the network. Keeping it updated with a professional profile picture and your latest achievements significantly increases your chances of connecting with mentors and recruiters. Say 'Take me there' to edit your profile.", "Profile பக்கத்தில் உங்கள் விவரங்களை மாற்றலாம்.", "Profile page-la details update pannunga.")}

def _connections(request):
    _update_context(request, 'nav_target', reverse('connection_requests') if request.user.is_authenticated else reverse('login'))
    return {'reply': _text("Send connection requests from a user's profile, and view your pending requests in Connections. Say 'Take me there'.", "Connections பக்கத்தில் உங்கள் கோரிக்கைகளை பார்க்கலாம்.", "Connections page-la requests paakkalam.")}

def _achievements(request):
    _update_context(request, 'nav_target', reverse('achievements'))
    return {'reply': _text("The Achievements page highlights success stories and placements of our students. Say 'Take me there'.", "Achievements பக்கத்தில் வெற்றிகளை பார்க்கலாம்.", "Achievements page-la success stories paakkalam.")}

def _company_network(request):
    _update_context(request, 'nav_target', reverse('company_network'))
    return {'reply': _text("The Company Network shows which companies our alumni are working in. Say 'Take me there'.", "Company Network பக்கத்தில் alumni வேலை செய்யும் நிறுவனங்களை பார்க்கலாம்.", "Company Network page-la alumni companies paakkalam.")}

def _settings(request):
    _update_context(request, 'nav_target', reverse('settings') if request.user.is_authenticated else reverse('login'))
    return {'reply': _text("You can change your password and update your preferences from the Settings page. Say 'Take me there'.", "Settings பக்கத்தில் கடவுச்சொல்லை மாற்றலாம்.", "Settings page-la password change pannunga.")}

def _certificates(request):
    return {'reply': _text("After attending an event and being marked 'Present' by staff, you can download your participation certificate from the Events page.", "நிகழ்வுக்குப் பிறகு Events பக்கத்தில் சான்றிதழைப் பெறலாம்.", "Event mudinja piragu certificate download pannalam.")}

def _apply_job(request):
    _update_context(request, 'nav_target', reverse('jobs'))
    return {'reply': _text("Students can apply for jobs by clicking 'Apply' on any open listing in the Jobs page. Say 'Take me there'.", "Jobs பக்கத்தில் வேலைக்கு விண்ணப்பிக்கலாம்.", "Jobs page-la apply pannunga.")}

def _post_job(request):
    _update_context(request, 'nav_target', reverse('job_create') if request.user.is_authenticated else reverse('login'))
    return {'reply': _text("Alumni and Staff can post new jobs or internships using the 'Post Job' button on the Jobs page. Say 'Take me there'.", "Alumni மற்றும் Staff வேலைகளை பதிவேற்றலாம்.", "Alumni and Staff puthu jobs post pannalam.")}

def _approvals(request):
    _update_context(request, 'nav_target', reverse('approvals') if request.user.is_authenticated else reverse('login'))
    return {'reply': _text("Staff and Admins can approve or reject new user registrations from the Approvals page. Say 'Take me there'.", "Approvals பக்கத்தில் புதிய பயனர்களை அங்கீகரிக்கலாம்.", "Approvals page-la users approve pannalam.")}

def _manage_users(request):
    _update_context(request, 'nav_target', reverse('users_admin') if request.user.is_authenticated else reverse('login'))
    return {'reply': _text("Admins can manage roles, delete users, and bulk import users via CSV from the Manage Users page. Say 'Take me there'.", "பயனர்களை Manage Users பக்கத்தில் நிர்வகிக்கலாம்.", "Manage Users page-la users manage pannalam.")}

def _reports(request):
    _update_context(request, 'nav_target', reverse('reports') if request.user.is_authenticated else reverse('login'))
    return {'reply': _text("Admins can view analytics and export data to CSV from the Reports page. Say 'Take me there'.", "Reports பக்கத்தில் தரவுகளை ஏற்றுமதி செய்யலாம்.", "Reports page-la CSV data export pannalam.")}

def _normalize(value):
    value = (value or '').casefold().strip()
    value = re.sub(r"[^\w\s]", ' ', value, flags=re.UNICODE)
    return re.sub(r'\s+', ' ', value).strip()

# Ordered from specific to generic; score breaks ties between overlapping phrases.
INTENTS = [
    ('dashboard', ['move to admin page', 'admin page', 'admin dashboard', 'go to dashboard', 'dashboard', 'home page', 'home'], 130, _dashboard),
    ('how_many_jobs', ['how many jobs', 'openings count', 'count jobs', 'how many openings', 'how many internship'], 120, _how_many_jobs),
    ('list_openings', ['list openings', 'list jobs', 'show me jobs', 'show jobs', 'list internship'], 110, _list_openings),
    ('take_me_there', ['take me there', 'take me', 'navigate to', 'go there', 'open that page', 'open page', 'take me to'], 110, _take_me_there),
    ('next_more', ['next', 'more', 'show more', 'next page', 'another', 'more jobs'], 110, _next_more),
    ('stop', ['stop', 'cancel', 'exit', 'quit', 'nevermind'], 105, _stop),
    ('mock_interview', ['mock interview', 'mock interviews', 'interview practice', 'practice interview'], 100, _mock_interview),
    ('roadmap', ['career roadmap', 'career plan', 'career path', 'roadmap'], 95, _roadmap),
    ('resume', ['resume review', 'cv review', 'resume check', 'resume', 'cv'], 90, _resume),
    ('registration', ['how to register', 'எப்படி பதிவு செய்வது', 'create account', 'join now', 'registration', 'register', 'sign up', 'signup', 'join'], 80, _registration),
    ('login', ['forgot password', 'login problem', 'how to login', 'log in', 'login', 'sign in', 'password'], 80, _login),
    ('jobs', ['career opportunities', 'placement jobs', 'internships', 'internship', 'vacancies', 'vacancy', 'jobs', 'job', 'work'], 70, _jobs),
    ('mentorship', ['mentor help', 'mentorship', 'mentoring', 'guidance', 'mentor'], 70, _mentorship),
    ('events', ['webinar', 'workshop', 'seminar', 'hackathon', 'events', 'event'], 70, _events),
    ('digital_id', ['digital id', 'id card', 'qr code', 'qr'], 70, _digital_id),
    ('notifications', ['notifications', 'notification', 'alerts'], 70, _notifications),
    ('complaint', ['report issue', 'complaints', 'complaint', 'issue'], 70, _complaint),
    ('directory', ['alumni list', 'student list', 'staff list', 'directories', 'directory'], 70, _directory),
    ('forum', ['questions', 'question', 'discussion', 'forum'], 60, _forum),
    ('chat', ['connection', 'connect', 'message', 'chat'], 60, _chat),
    ('project_overview', ['what is this project', 'what is alumnibridge', 'about alumnibridge', 'what can you do', 'features', 'tell me about the project'], 50, _project_overview),
    
    ('profile', ['edit profile', 'change profile', 'upload photo', 'profile picture', 'my profile', 'profile image', 'update details'], 100, _profile),
    ('connections', ['connection requests', 'my connections', 'pending requests', 'network requests'], 95, _connections),
    ('achievements', ['success stories', 'achievements', 'student placements'], 95, _achievements),
    ('company_network', ['company network', 'where alumni work', 'alumni companies'], 95, _company_network),
    ('settings', ['change password', 'settings', 'preferences', 'reset password'], 95, _settings),
    ('certificates', ['download certificate', 'event certificate', 'my certificate', 'certificates'], 95, _certificates),
    ('apply_job', ['how to apply for job', 'apply for internship', 'apply job'], 95, _apply_job),
    ('post_job', ['post a job', 'add new job', 'create job', 'post internship'], 95, _post_job),
    ('approvals', ['approve users', 'pending approvals', 'approve user', 'user approvals'], 95, _approvals),
    ('manage_users', ['manage users', 'import users', 'import csv', 'delete users', 'change roles'], 95, _manage_users),
    ('reports', ['export csv', 'export data', 'download reports', 'analytics', 'reports'], 95, _reports),
    ('greeting', ['vanakkam', 'hello', 'hi', 'hey', 'start'], 20, _greeting),
]

FALLBACK = _text(
    "I did not understand that. Try asking about jobs, mentorship, events, resume review, mock interviews, or say 'What is AlumniBridge?'",
    "எனக்குப் புரியவில்லை.",
    "Puriyala. Jobs, mentorship pathi kelunga.",
)

def _match_intent(message):
    text = _normalize(message)
    if not text:
        return None
    matches = []
    for name, phrases, weight, responder in INTENTS:
        for phrase in phrases:
            normalized = _normalize(phrase)
            if normalized and re.search(r'(?<!\w)' + re.escape(normalized) + r'(?!\w)', text):
                matches.append((weight + len(normalized), responder))
    return max(matches, key=lambda item: item[0])[1] if matches else None

def reply(message, request=None, lang='en'):
    if request:
        _update_context(request, 'current_message', _normalize(message))
    responder = _match_intent(message)
    if responder:
        result = responder(request)
    else:
        result = {'reply': FALLBACK}
        
    reply_text = result['reply'].get(lang, result['reply']['en'])
    result['reply'] = reply_text
    return result
