"""
seed_demo -- full demo dataset for AlumniBridge.

Creates 2 admins, 25 staff, 25 alumni, 25 students (77 accounts total),
each with a complete profile, plus ~90 days of backdated, spread-out
activity across every module (logins, jobs, events, mentorship, forum,
resumes, mock interviews, chat, notifications, etc).

Idempotent by design:
  - Member accounts are created with `User.objects.get_or_create(username=...)`,
    so re-running this command never duplicates the 25/25/25/2 set.
  - The ~90 days of "history" (jobs, events, forum threads, chat messages,
    ...) is only generated once, gated behind a SiteSetting flag
    (`demo_history_seeded`). Re-running the command without any flag is a
    safe no-op for history once that flag is set.
  - Pass --reset-history to wipe and regenerate just the history for the
    already-seeded members (accounts themselves are left alone).

Every account password is set with `user.set_password(...)` -- Django
hashes it (PBKDF2-SHA256 by default, see settings.PASSWORD_HASHERS)
before it ever touches the database. Nothing here stores a raw password.

Login pattern for every seeded account:
    firstname.lastname.role<N>@alumnibridge.local / role@12345
e.g. arun.kumar.alumni1@alumnibridge.local / alumni@12345
"""
import random
from datetime import date, time, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile

from portal.models import (
    Achievement, ActivityLog, Announcement, Batch, ChatRoom, CompanyNetwork,
    ComplaintReport, ConnectionRequest, Department, Event, EventCertificate,
    EventRegistration, ForumAnswer, ForumPost, Job, JobApplication, LoginLog,
    MentorshipRequest, Message, MockInterview, Notification, PlacementProgress,
    ReferralRequest, Resource, ResumeReview, ResumeUpload, Skill, SiteSetting,
    UserProfile,
)

RNG_SEED = 20260819  # fixed seed -> reruns generate the same-shaped dataset
HISTORY_FLAG_KEY = 'demo_history_seeded'
HISTORY_DAYS = 365

FIRST_NAMES = [
    'Arun', 'Divya', 'Kavin', 'Meena', 'Karthik', 'Priya', 'Sanjay', 'Lakshmi',
    'Vignesh', 'Anitha', 'Suresh', 'Deepa', 'Ramesh', 'Swathi', 'Praveen', 'Nithya',
    'Gokul', 'Kavya', 'Balaji', 'Revathi', 'Dinesh', 'Preethi', 'Manoj', 'Shalini',
    'Vijay', 'Bhavani', 'Ashwin', 'Keerthana', 'Naveen', 'Sowmya', 'Harish', 'Yamuna',
    'Sathish', 'Aishwarya', 'Mukesh', 'Vidya', 'Rajesh', 'Gayathri', 'Prasanna', 'Malathi',
    'Senthil', 'Uma', 'Ganesh', 'Roja', 'Vikram', 'Janani', 'Sundar', 'Pavithra',
    'Arjun', 'Sneha', 'Elango', 'Rekha', 'Mohan',
]
LAST_NAMES = [
    'Kumar', 'Raj', 'Prakash', 'Murugan', 'S', 'R', 'Krishnan', 'Selvam', 'Iyer',
    'Pillai', 'Nair', 'Subramaniam', 'Venkatesh', 'Natarajan', 'Rajendran', 'Balan',
    'Chandran', 'Devan', 'Ganesan', 'Mani',
]
COMPANIES = [
    'Zoho', 'Infosys', 'TCS', 'Wipro', 'Cognizant', 'Accenture', 'HCL Technologies',
    'Freshworks', 'Amazon', 'Verteil Technologies', 'Sutherland', 'IBM India',
    'Capgemini', 'Tech Mahindra', 'Virtusa', 'Byjus', 'Swiggy',
]
JOB_ROLES = [
    'Software Engineer', 'Full Stack Developer', 'QA Automation Engineer',
    'Data Analyst', 'DevOps Engineer', 'Backend Developer', 'Frontend Developer',
    'Systems Engineer', 'Cloud Engineer', 'ML Engineer',
]
SKILL_BANK = [
    ('Python', 'Programming'), ('Java', 'Programming'), ('C++', 'Programming'),
    ('JavaScript', 'Web'), ('React', 'Web'), ('Node.js', 'Web'), ('Django', 'Web'),
    ('SQL', 'Database'), ('MongoDB', 'Database'), ('PostgreSQL', 'Database'),
    ('AWS', 'Cloud'), ('Docker', 'Cloud'), ('Kubernetes', 'Cloud'),
    ('Selenium', 'Testing'), ('Machine Learning', 'AI'), ('Data Analysis', 'AI'),
    ('Git', 'Tools'), ('Linux', 'Tools'), ('REST API', 'Web'), ('Spring Boot', 'Programming'),
]
CITIES = ['Chennai', 'Bangalore', 'Coimbatore', 'Hyderabad', 'Pune', 'Kochi', 'Madurai', 'Erode']

STAFF_DESIGNATIONS = ['Assistant Professor', 'Associate Professor', 'Professor', 'Lab Instructor']
STAFF_SUBJECTS = ['DBMS', 'Operating Systems', 'Software Engineering', 'Computer Networks', 'Java Programming', 'Data Structures']
STAFF_RESEARCH = ['Data Mining', 'Cloud Computing', 'Machine Learning', 'Web Technologies', 'Cyber Security']

FORUM_CATEGORIES = ['placement', 'subject', 'project', 'internship', 'coding', 'higher_studies', 'general']
FORUM_QUESTIONS = [
    'How to prepare for the full stack task round?',
    'Best resources for DBMS interview questions?',
    'Which cloud certification is worth it for freshers?',
    'How to structure a final year project report?',
    'Tips for cracking the aptitude round?',
    'Django vs Node.js for a placement project?',
    'How many LeetCode problems before placements?',
    'What to say in HR round for career gap questions?',
    'Good open source projects for beginners?',
    'How to prepare a one-page resume?',
    'Best way to learn SQL for interviews?',
    'Group discussion tips for campus placement?',
]

EVENT_TYPES = ['webinar', 'workshop', 'alumni_meet', 'hackathon', 'guest_lecture', 'training']
EVENT_TITLES_UPCOMING = [
    ('Alumni Career Guidance Webinar 2026', 'webinar',
     'Join our alumni panel for a live Q&A on career planning, interview preparation, and the placement landscape in 2026. Open to all final-year students.'),
    ('Resume Building Workshop', 'workshop',
     'A hands-on workshop to craft a winning resume. Alumni experts will review your resume live and provide actionable feedback.'),
    ('Aptitude Training Camp', 'training',
     'Intensive two-day camp covering quantitative aptitude, logical reasoning, and verbal ability. Essential preparation for campus placement drives.'),
    ('Industry Connect Meetup', 'alumni_meet',
     'Network directly with alumni working in top MNCs. Build connections, explore referral opportunities, and get insider tips on placement.'),
    ('Hackathon Preparation Session', 'workshop',
     'Learn how to approach hackathon problems, form strong teams, and present solutions effectively. Led by previous hackathon winners from our department.'),
    ('Career Guidance Webinar — Higher Studies Abroad', 'webinar',
     'Guidance on MS/MBA applications, GRE/GMAT preparation, SOP writing, and funding opportunities. Experts from the US and UK will answer your questions.'),
]
EVENT_TITLES_PAST = [
    ('Alumni Meet 2025', 'alumni_meet',
     'Annual alumni gathering bringing together graduates from all batches. A celebration of achievements and reconnecting with the department.'),
    ('Mock GD & PI Session', 'training',
     'Practice group discussions and panel interviews under simulated campus placement conditions. Alumni volunteers acted as interviewers.'),
    ('DevOps Tools Workshop', 'workshop',
     'Deep dive into Docker, Kubernetes, and CI/CD pipelines. Participants built and deployed containerized applications during the session.'),
    ('AI/ML Career Paths Webinar', 'webinar',
     'A comprehensive guide to building a career in artificial intelligence and machine learning, covering skills, certifications, and job market trends.'),
    ('Departmental Hackathon 2025', 'hackathon',
     'A 24-hour coding challenge where teams competed to solve real-world problems. Over 50 students participated, with prizes for the top three teams.'),
    ('Guest Lecture: Cloud Computing & the Future', 'guest_lecture',
     'Dr. R. Krishnan, a cloud architect at Amazon, spoke about the evolution of cloud infrastructure and how students can build cloud skills for the job market.'),
    ('Higher Studies Guidance Session', 'guest_lecture',
     'Our alumni currently studying at international universities shared their application experiences and tips for securing admission to top programs.'),
    ('Placement Bootcamp', 'training',
     'A three-day intensive placement bootcamp covering aptitude, DSA, system design basics, and HR interview prep. Conducted by our placement coordination team.'),
    ('Coding Challenge — ACM Chapter', 'hackathon',
     'The departmental ACM student chapter organized a competitive coding contest with problems ranging from beginner to advanced difficulty levels.'),
]



def make_dummy_photo(name):
    return SimpleUploadedFile(name, b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDAT\x08\xd7c\xf8\xcf\xc0\x00\x00\x03\x01\x01\x00\x18\xdd\x8d\xb0\x00\x00\x00\x00IEND\xaeB`\x82', content_type='image/png')

def make_dummy_resume(name):
    return SimpleUploadedFile(name, b'Dummy Resume Content PDF format mock', content_type='application/pdf')

def business_day_offset(days_back):
    """A datetime `days_back` days before now, at a plausible working hour,
    so seeded history doesn't all cluster at midnight or at the exact
    moment the command ran."""
    days_back = max(int(days_back), 0)
    dt = timezone.now() - timedelta(days=days_back, hours=random.randint(0, 10), minutes=random.randint(0, 59))
    return dt


def backdate(model, pk, days_back):
    """auto_now_add fields can't be set on create(); update() after the
    fact bypasses that so history looks spread across ~90 days instead
    of all landing at "now"."""
    model.objects.filter(pk=pk).update(created_at=business_day_offset(days_back))


class Command(BaseCommand):
    help = 'Create/refresh the full AlumniBridge demo dataset (2 admins, 25 staff, 25 alumni, 25 students + ~90 days history).'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset-history', action='store_true',
            help='Wipe and regenerate the ~90 days of activity history for the seeded members (accounts are kept).',
        )

    def handle(self, *args, **options):
        random.seed(RNG_SEED)
        with transaction.atomic():
            members = self._seed_members()
            history_done = SiteSetting.objects.filter(key=HISTORY_FLAG_KEY, value='1').exists()
            if options['reset_history'] and history_done:
                self._wipe_history(members)
                history_done = False
            if not history_done:
                self._seed_history(members)
                SiteSetting.objects.update_or_create(key=HISTORY_FLAG_KEY, defaults={'value': '1'})
                self.stdout.write(self.style.SUCCESS('Demo history generated (~90 days, spread across every module).'))
            else:
                self.stdout.write('Demo history already present -- skipped (use --reset-history to regenerate).')

        self._print_login_info(members)

    # ------------------------------------------------------------------ #
    # Members
    # ------------------------------------------------------------------ #
    def _seed_members(self):
        dept, _ = Department.objects.get_or_create(
            code='MCA', defaults={'name': 'Department of Computer Applications', 'description': 'Premium MCA department network.'}
        )
        batches = []
        for name, start, end in [('2021-2023', 2021, 2023), ('2022-2024', 2022, 2024), ('2023-2025', 2023, 2025), ('2024-2026', 2024, 2026), ('2025-2027', 2025, 2027)]:
            b, _ = Batch.objects.get_or_create(name=name, defaults={'start_year': start, 'end_year': end})
            batches.append(b)

        skills = {}
        for name, cat in SKILL_BANK:
            skills[name], _ = Skill.objects.get_or_create(name=name, defaults={'category': cat})
        skill_pool = list(skills.values())

        for company in COMPANIES:
            CompanyNetwork.objects.get_or_create(company_name=company, defaults={'alumni_count': random.randint(3, 40), 'industry': 'IT Services', 'location': random.choice(CITIES)})

        name_cycle = [(f, l) for f in FIRST_NAMES for l in LAST_NAMES]
        random.shuffle(name_cycle)
        name_iter = iter(name_cycle)

        def next_name():
            return next(name_iter)

        def make_user(first, last, role, index, status='verified'):
            email = f'{first.lower()}.{last.lower()}.{role}{index}@alumnibridge.local'
            username = email
            password = f'{role}@12345'
            user, created = User.objects.get_or_create(
                username=username, defaults={'email': email, 'first_name': first, 'last_name': last}
            )
            if role == 'admin':
                user.is_staff = True
                user.is_superuser = True
            if created:
                user.set_password(password)  # hashed via PASSWORD_HASHERS -- never stored raw
            user.save()
            profile, _ = UserProfile.objects.get_or_create(
                user=user, defaults={'role': role, 'approval_status': status, 'department': dept, 'email_verified': True}
            )
            profile.role = role
            profile.approval_status = status
            profile.department = dept
            profile.email_verified = True
            profile.phone = f'9{random.randint(100000000, 999999999)}'
            profile.location = random.choice(CITIES)
            profile.linkedin = f'https://www.linkedin.com/in/{first.lower()}-{last.lower()}{index}'
            profile.github = f'https://github.com/{first.lower()}{last.lower()}{index}'
            profile.portfolio = f'https://{first.lower()}{last.lower()}{index}.github.io'
            profile.languages = random.choice(['English, Tamil', 'English, Hindi, Tamil', 'English, Malayalam', 'English', 'Tamil, English'])
            profile.bio = f'{first} {last} -- {role} at AlumniBridge MCA department.'
            profile.photo = make_dummy_photo(f'{username}_photo.png')
            if role == 'student':
                profile.resume = make_dummy_resume(f'{username}_resume.pdf')
            profile.save()
            profile.skills.set(random.sample(skill_pool, k=random.randint(2, 6)))
            return user, profile

        admins = [self._ensure_demo_admin(dept)]
        for i in range(1):
            first, last = next_name()
            u, p = make_user(first, last, 'admin', i + 1)
            admins.append(u)

        staff_users = []
        for i in range(25):
            first, last = next_name()
            u, p = make_user(first, last, 'staff', i + 1)
            p.designation = random.choice(STAFF_DESIGNATIONS)
            p.qualification = random.choice(['M.E., Ph.D.', 'M.Tech., Ph.D.', 'M.C.A., M.Phil.', 'M.Sc., Ph.D.'])
            p.subject_handled = ', '.join(random.sample(STAFF_SUBJECTS, k=2))
            p.office_hours = f'Mon-Fri {random.choice(["2:00 PM - 3:00 PM", "3:00 PM - 4:00 PM", "10:00 AM - 11:00 AM"])}'
            p.research_area = random.choice(STAFF_RESEARCH)
            p.current_work_status = 'working'
            p.save()
            staff_users.append(u)

        alumni_users = []
        for i in range(25):
            first, last = next_name()
            u, p = make_user(first, last, 'alumni', i + 1)
            p.batch = random.choice(batches[:3])  # graduated batches only
            p.company = random.choice(COMPANIES)
            p.job_role = random.choice(JOB_ROLES)
            p.current_work_status = 'working'
            p.passed_out_year = random.choice([2021, 2022, 2023, 2024])
            p.experience_years = round(random.uniform(0.5, 6.0), 1)
            p.available_for_mentorship = random.random() < 0.7
            p.referral_available = random.random() < 0.5
            p.mentor_rating = round(random.uniform(3.5, 5.0), 2) if p.available_for_mentorship else 0
            p.contribution_score = random.randint(10, 100)
            p.save()
            alumni_users.append(u)

        student_users = []
        for i in range(25):
            first, last = next_name()
            u, p = make_user(first, last, 'student', i + 1)
            p.batch = random.choice(batches[3:])  # current batches
            p.register_number = f'25MCR{100 + i}'
            p.current_work_status = 'looking'
            p.save()
            student_users.append(u)
            PlacementProgress.objects.get_or_create(student=u, defaults={
                'aptitude': random.randint(30, 95), 'dsa': random.randint(20, 90), 'dbms': random.randint(30, 95),
                'os': random.randint(30, 90), 'cn': random.randint(30, 90), 'oop': random.randint(30, 95),
                'sql': random.randint(30, 95), 'resume': random.randint(20, 90), 'mock_interview': random.randint(0, 85),
            })

        return {'dept': dept, 'batches': batches, 'skills': skill_pool,
                'admins': admins, 'staff': staff_users, 'alumni': alumni_users, 'students': student_users}

    def _ensure_demo_admin(self, dept):
        email = 'admin@alumnibridge.local'
        user = User.objects.filter(email__iexact=email).first() or User.objects.filter(username__iexact=email).first()
        created = user is None
        if created:
            user = User.objects.create(username=email, email=email, first_name='Demo', last_name='Admin', is_staff=True, is_superuser=True)
        elif user.username != email and not User.objects.filter(username=email).exclude(pk=user.pk).exists():
            user.username = email
        user.email = email
        user.set_password('admin123')
        user.is_staff = True
        user.is_superuser = True
        user.save(update_fields=['username', 'email', 'password', 'is_staff', 'is_superuser'])
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.role = 'admin'
        profile.approval_status = 'verified'
        profile.email_verified = True
        profile.department = dept
        profile.save()
        return user

    # ------------------------------------------------------------------ #
    # History
    # ------------------------------------------------------------------ #
    def _wipe_history(self, m):
        all_users = m['admins'] + m['staff'] + m['alumni'] + m['students']
        LoginLog.objects.filter(user__in=all_users).delete()
        ActivityLog.objects.filter(user__in=all_users).delete()
        Job.objects.filter(posted_by__in=all_users).delete()
        Event.objects.filter(created_by__in=all_users).delete()
        Announcement.objects.filter(posted_by__in=all_users).delete()
        Resource.objects.filter(uploaded_by__in=all_users).delete()
        ForumPost.objects.filter(author__in=all_users).delete()
        ChatRoom.objects.filter(participants__in=all_users).distinct().delete()
        MentorshipRequest.objects.filter(student__in=all_users).delete()
        ResumeUpload.objects.filter(student__in=all_users).delete()
        MockInterview.objects.filter(student__in=all_users).delete()
        Achievement.objects.filter(owner__in=all_users).delete()
        ComplaintReport.objects.filter(reporter__in=all_users).delete()
        Notification.objects.filter(target__in=all_users).delete()
        ConnectionRequest.objects.filter(sender__in=all_users).delete()

    def _seed_history(self, m):
        staff, alumni, students = m['staff'], m['alumni'], m['students']
        all_active = staff + alumni + students

        # --- Login logs: mostly success, a few failed attempts, spread over 90 days
        for u in all_active:
            for _ in range(random.randint(2, 6)):
                days_back = random.randint(0, HISTORY_DAYS)
                success = random.random() > 0.08
                log = LoginLog.objects.create(user=u if success else None, email=u.email, ip_address=f'10.0.{random.randint(0,255)}.{random.randint(1,254)}', user_agent='Mozilla/5.0 (Demo Seed)', success=success)
                backdate(LoginLog, log.pk, days_back)
                if success:
                    act = ActivityLog.objects.create(user=u, action='Logged in', module='Auth', ip_address=log.ip_address)
                    backdate(ActivityLog, act.pk, days_back)

        # --- Jobs (posted by alumni/staff), applications, referral requests
        jobs = []
        for _ in range(18):
            poster = random.choice(alumni + staff)
            days_back = random.randint(5, HISTORY_DAYS)
            job = Job.objects.create(
                title=random.choice(JOB_ROLES),
                company=random.choice(COMPANIES), job_type=random.choice(['internship', 'fulltime', 'parttime']),
                location=random.choice(CITIES), ctc=random.choice(['20000/month', '3.5 LPA', '4.2 LPA', '25000/month', '6 LPA']),
                skills_required=', '.join(random.sample([s.name for s in m['skills']], k=3)),
                eligibility='No standing arrears', description='Demo-seeded opening for placement practice and portal testing.',
                posted_by=poster, is_verified=True, status=random.choice(['open', 'open', 'open', 'closed']),
                last_date=date.today() + timedelta(days=random.randint(5, 40)),
            )
            backdate(Job, job.pk, days_back)
            jobs.append(job)

        for job in jobs:
            applicants = random.sample(students, k=random.randint(0, 8))
            for stu in applicants:
                try:
                    app = JobApplication.objects.create(job=job, student=stu, status=random.choice(['applied', 'shortlisted', 'rejected', 'selected']))
                    backdate(JobApplication, app.pk, random.randint(0, HISTORY_DAYS))
                except Exception:
                    pass
            if random.random() < 0.4:
                ref_alumni = random.choice(alumni)
                stu = random.choice(students)
                ref = ReferralRequest.objects.create(job=job, student=stu, alumni=ref_alumni, message='Could you refer me for this role?', status=random.choice(['pending', 'accepted', 'referred', 'rejected']))
                backdate(ReferralRequest, ref.pk, random.randint(0, HISTORY_DAYS))

        # --- Events: mostly past (with attendance + certificates), a few upcoming
        upcoming_events = EVENT_TITLES_UPCOMING
        past_events = EVENT_TITLES_PAST
        today = timezone.now().date()
        for i, (title, etype, description) in enumerate(past_events):
            ev_date = today - timedelta(days=random.randint(7, HISTORY_DAYS))
            event = Event.objects.create(
                title=title, event_type=etype,
                description=description,
                speaker_name=f'{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}' if random.random() < 0.7 else '',
                date=ev_date, start_time=time(random.choice([9, 10, 14, 15]), 0),
                end_time=time(random.choice([11, 12, 16, 17]), 0),
                venue=random.choice(['Seminar Hall A', 'Main Auditorium', 'Lab 3 (CSE Block)', 'Room 204']),
                online_link='https://meet.google.com/demo-past-event' if random.random() < 0.3 else '',
                created_by=random.choice(staff), is_published=True,
            )
            days_back = (today - ev_date).days
            backdate(Event, event.pk, days_back)
            attendees = random.sample(students + alumni, k=random.randint(3, 15))
            for att in attendees:
                status = 'present' if random.random() < 0.8 else 'absent'
                try:
                    reg = EventRegistration.objects.create(event=event, user=att, attendance_status=status)
                except Exception:
                    continue
                backdate(EventRegistration, reg.pk, days_back)
                if status == 'present':
                    cert_id = f'ABC-{event.pk:04d}-{att.pk:04d}'
                    if not EventCertificate.objects.filter(certificate_id=cert_id).exists():
                        cert = EventCertificate.objects.create(
                            event_registration=reg,
                            certificate_id=cert_id,
                        )
                        EventCertificate.objects.filter(pk=cert.pk).update(issued_at=business_day_offset(max(days_back - 1, 0)))

        for i, (title, etype, description) in enumerate(upcoming_events):
            ev_date = today + timedelta(days=random.randint(7, 45))
            Event.objects.create(
                title=title, event_type=etype,
                description=description,
                speaker_name=f'{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}' if random.random() < 0.7 else '',
                date=ev_date, start_time=time(random.choice([9, 10, 14, 15]), 0),
                end_time=time(random.choice([11, 12, 16, 17]), 0),
                venue=random.choice(['Seminar Hall A', 'Main Auditorium', '']),
                online_link='https://meet.google.com/demo-upcoming' if random.random() < 0.5 else '',
                created_by=random.choice(staff), is_published=True,
            )

        # --- Announcements
        ann_data = [
            ('Complete Your Profile Before the Placement Drive',
             'All students are requested to complete their profiles, upload a recent photo, and list at least 5 skills. Profiles are used for mentor matching during the upcoming placement season.',
             'urgent'),
            ('Mock Interview Slots Now Open',
             'Book your mock interview slots with experienced alumni interviewers. Slots fill up fast — visit the Mock Interview section to schedule your session.',
             'important'),
            ('Resume Review Service Available This Week',
             'Alumni volunteers are available to review your resume and provide detailed feedback. Upload your resume in the Resume Review section to get started.',
             'important'),
            ('New Job Openings — Software & Data Engineering Roles',
             'Several alumni have posted new full-time and internship openings at Zoho, Infosys, and Freshworks. Check the Jobs section for eligibility details and application links.',
             'normal'),
            ('Departmental Hackathon — Registrations Open',
             'The annual departmental hackathon is now open for registration. Teams of 2–4 students can register through the Events section. Theme: Smart Campus Solutions.',
             'important'),
            ('Alumni Meet 2026 — Save the Date',
             'Our annual alumni gathering is scheduled. All alumni are invited to register and reconnect with the department. Details will be shared in the Events section.',
             'normal'),
            ('Placement Training Sessions Begin Next Week',
             'Placement preparation sessions covering DSA, aptitude, and mock interviews begin next week. Attendance is mandatory for all eligible final-year students.',
             'urgent'),
            ('Update Your Placement Readiness Score',
             'Please log in and update your placement readiness scores across all topics before the end of the month. This helps the placement team identify students who need additional support.',
             'normal'),
            ('Share Your Interview Experiences on the Forum',
             'If you have recently attended a campus placement interview, please share your experience on the Forum. Your insights will help juniors prepare effectively.',
             'normal'),
            ('Digital ID Cards Now Available',
             'Your AlumniBridge Digital ID card is now available for download. Visit the Digital ID section from your dashboard to generate and download your ID.',
             'normal'),
        ]
        for title, body, priority in ann_data:
            ann = Announcement.objects.create(title=title, body=body, priority=priority, posted_by=random.choice(staff))
            backdate(Announcement, ann.pk, random.randint(0, HISTORY_DAYS))

        # --- Resources
        for i in range(12):
            res = Resource.objects.create(
                title=f'{random.choice(STAFF_SUBJECTS)} {random.choice(["Notes", "Question Bank", "Roadmap", "Lab Manual"])}',
                resource_type=random.choice(['notes', 'question', 'lab', 'placement', 'roadmap']),
                subject=random.choice(STAFF_SUBJECTS), semester=str(random.randint(1, 4)),
                description='Demo-seeded resource for portal testing.', uploaded_by=random.choice(staff),
                download_count=random.randint(0, 120),
            )
            backdate(Resource, res.pk, random.randint(0, HISTORY_DAYS))

        # --- Forum threads + answers, one best-answer per resolved thread
        for question in FORUM_QUESTIONS:
            author = random.choice(students)
            days_back = random.randint(0, HISTORY_DAYS)
            post = ForumPost.objects.create(title=question, body=f'{question} Looking for practical guidance from seniors/alumni.', category=random.choice(FORUM_CATEGORIES), author=author, upvotes=random.randint(0, 20))
            backdate(ForumPost, post.pk, days_back)
            answerers = random.sample(alumni + staff, k=random.randint(0, 3))
            best_set = False
            for ans_author in answerers:
                ans = ForumAnswer.objects.create(post=post, author=ans_author, body='Practical, demo-seeded answer covering the key points to focus on.', upvotes=random.randint(0, 15))
                backdate(ForumAnswer, ans.pk, max(days_back - random.randint(0, 5), 0))
                if not best_set and random.random() < 0.5:
                    ans.is_best_answer = True
                    ans.save(update_fields=['is_best_answer'])
                    post.is_resolved = True
                    post.save(update_fields=['is_resolved'])
                    best_set = True

        # --- Connections + chat (group room + 1:1 rooms from accepted connections)
        group_room, _ = ChatRoom.objects.get_or_create(name='Placement Mentorship Group', defaults={'is_group': True})
        group_room.participants.set(staff[:5] + alumni[:8] + students)
        for sender, text in [(random.choice(staff), 'Welcome to the placement mentorship group.'),
                              (random.choice(alumni), 'Share your resume and target role, we will guide you.'),
                              (random.choice(students), 'Thank you, this is really helpful!')]:
            msg = Message.objects.create(room=group_room, sender=sender, body=text)
            backdate(Message, msg.pk, random.randint(0, HISTORY_DAYS))

        for _ in range(60):
            student = random.choice(students)
            mentor = random.choice(alumni + staff + students)
            if student == mentor: continue
            status = random.choice(['pending', 'accepted', 'accepted', 'accepted', 'rejected'])
            conn = ConnectionRequest.objects.create(sender=student, receiver=mentor, message='Would love to connect and discuss career goals.', status=status)
            backdate(ConnectionRequest, conn.pk, random.randint(30, HISTORY_DAYS))
            if status == 'accepted':
                room, created = ChatRoom.objects.get_or_create(is_group=False, name=f'{student.username}-{mentor.username}')
                if created:
                    room.participants.set([student, mentor])
                    base_days = random.randint(20, HISTORY_DAYS - 10)
                    msgs = [
                        (student, 'Hi! Thanks for accepting my connection request.'),
                        (mentor, 'Happy to connect! How can I help you?'),
                        (student, 'I had a few questions about placements and projects. Can you take a look at my UI mockup?'),
                        (mentor, 'Sure, send it over.'),
                        (student, 'Here it is.', True),
                        (mentor, 'Looks great! Maybe adjust the alignment a bit.'),
                        (student, 'Thanks, will do!'),
                        (mentor, 'Let me know if you need any more help.'),
                    ]
                    for i, m_data in enumerate(msgs):
                        sndr = m_data[0]
                        txt = m_data[1]
                        has_file = len(m_data) > 2
                        m_ = Message.objects.create(room=room, sender=sndr, body=txt)
                        if has_file:
                            m_.file = make_dummy_photo(f'chat_{m_.pk}.png')
                            m_.save()
                        backdate(Message, m_.pk, max(0, base_days - (i * random.randint(1, 5))))

        # --- Mentorship requests (mixed statuses, ratings/feedback on completed)
        topics = ['placement', 'resume', 'project', 'mock', 'career', 'company']
        for _ in range(22):
            student = random.choice(students)
            mentor = random.choice(alumni)
            status = random.choice(['pending', 'accepted', 'completed', 'completed', 'rejected'])
            mr = MentorshipRequest.objects.create(
                student=student, mentor=mentor, topic=random.choice(topics),
                preferred_date=date.today() + timedelta(days=random.randint(-30, 15)),
                preferred_time=time(random.choice([16, 17, 18, 19]), 0),
                status=status, notes='Requesting guidance ahead of the placement drive.',
            )
            if status == 'completed':
                mr.rating = random.randint(3, 5)
                mr.student_feedback = 'Very helpful session, cleared my doubts.'
                mr.mentor_feedback = 'Good progress, keep practicing DSA.'
                mr.save(update_fields=['rating', 'student_feedback', 'mentor_feedback'])
            backdate(MentorshipRequest, mr.pk, random.randint(0, HISTORY_DAYS))

        # --- Resume uploads + reviews
        for stu in random.sample(students, k=18):
            up = ResumeUpload.objects.create(student=stu, title='My Resume', file='', resume_text='Python Django React SQL project internship certification', score=random.randint(40, 95), status=random.choice(['Needs Review', 'Good', 'Placement Ready']))
            backdate(ResumeUpload, up.pk, random.randint(0, HISTORY_DAYS))
            if random.random() < 0.7:
                rev = ResumeReview.objects.create(resume=up, reviewer=random.choice(staff + alumni), comments='Add measurable impact to your project descriptions and keep it one page.', score=up.score, status=random.choice(['needs_improvement', 'good', 'placement_ready']))
                backdate(ResumeReview, rev.pk, random.randint(0, HISTORY_DAYS))

        # --- Mock interviews (mixed statuses with scores/feedback)
        for _ in range(16):
            stu = random.choice(students)
            interviewer = random.choice(alumni + staff)
            status = random.choice(['pending', 'scheduled', 'completed', 'completed', 'cancelled'])
            mi = MockInterview.objects.create(
                student=stu, interviewer=interviewer, interview_type=random.choice(['hr', 'technical', 'coding', 'fullstack']),
                scheduled_date=date.today() + timedelta(days=random.randint(-HISTORY_DAYS, 10)),
                scheduled_time=time(random.choice([15, 16, 17, 18]), 0), status=status,
            )
            if status == 'completed':
                mi.score = random.randint(50, 95)
                mi.feedback = 'Solid fundamentals; work on structuring answers more concisely.'
                mi.improvement_points = 'Practice explaining projects in under 2 minutes.'
                mi.save(update_fields=['score', 'feedback', 'improvement_points'])
            backdate(MockInterview, mi.pk, random.randint(0, HISTORY_DAYS))

        # --- Achievements
        for i in range(14):
            owner = random.choice(alumni + students)
            ach = Achievement.objects.create(
                title=(f'{owner.get_full_name()} -- {random.choice(["placed at", "recognized for", "won"])} '
                       f'{random.choice(COMPANIES + ["a coding hackathon", "a paper publication"])}'),
                achievement_type=random.choice(['placement', 'hackathon', 'award', 'publication']),
                description='Demo-seeded achievement for portal testing.', owner=owner,
                company=random.choice(COMPANIES) if random.random() < 0.5 else '',
                achievement_date=date.today() - timedelta(days=random.randint(0, HISTORY_DAYS)),
            )
            backdate(Achievement, ach.pk, random.randint(0, HISTORY_DAYS))

        # --- Complaint reports
        complaint_subjects = ['Inappropriate forum comment', 'Spam job posting', 'Fake profile details', 'Harassment in chat', 'Duplicate account', 'Incorrect placement data']
        for subject in random.sample(complaint_subjects, k=6):
            comp = ComplaintReport.objects.create(reporter=random.choice(all_active), reported_user=random.choice(all_active), subject=subject, description='Demo-seeded report for admin workflow testing.', status=random.choice(['open', 'reviewing', 'resolved', 'rejected']))
            backdate(ComplaintReport, comp.pk, random.randint(0, HISTORY_DAYS))

        # --- Notifications (roughly half read / half unread)
        notif_templates = [
            'A new job matching your skills was posted.', 'Your mentorship request was updated.',
            'A new event has been announced.', 'Your resume was reviewed.',
            'Your account status was updated.', 'A new department announcement was posted.',
        ]
        for u in random.sample(all_active, k=min(50, len(all_active))):
            for _ in range(random.randint(1, 4)):
                notif = Notification.objects.create(target=u, title='AlumniBridge Update', message=random.choice(notif_templates), is_read=random.random() < 0.5)
                backdate(Notification, notif.pk, random.randint(0, HISTORY_DAYS))

    # ------------------------------------------------------------------ #
    def _print_login_info(self, m):
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('AlumniBridge demo data ready (2 admins, 25 staff, 25 alumni, 25 students).'))
        self.stdout.write('Login pattern for every seeded account:')
        self.stdout.write('  firstname.lastname.role<N>@alumnibridge.local   /   role@12345')
        self.stdout.write('  e.g. an alumni account -> some.name.alumni7@alumnibridge.local / alumni@12345')
        self.stdout.write('Sample usernames from this run:')
        for label, users in [('admin', m['admins'][:1]), ('staff', m['staff'][:1]), ('alumni', m['alumni'][:1]), ('student', m['students'][:1])]:
            if users:
                self.stdout.write(f'  {label}: {users[0].username}')
