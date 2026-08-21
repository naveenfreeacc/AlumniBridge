from django.conf import settings
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone

from .utils import (
    validate_chat_attachment, validate_document_upload, validate_image_upload, validate_resource_upload,
)


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Department(TimeStampedModel):
    name = models.CharField(max_length=120, unique=True)
    code = models.CharField(max_length=20, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name


class Batch(TimeStampedModel):
    name = models.CharField(max_length=30, unique=True)
    start_year = models.PositiveIntegerField()
    end_year = models.PositiveIntegerField()

    def __str__(self):
        return self.name


class Skill(TimeStampedModel):
    name = models.CharField(max_length=80, unique=True)
    category = models.CharField(max_length=80, blank=True)

    def __str__(self):
        return self.name


class UserProfile(TimeStampedModel):
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('alumni', 'Alumni'),
        ('staff', 'Staff'),
        ('admin', 'Admin / HOD'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('blocked', 'Blocked'),
        ('verified', 'Verified'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    approval_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    email_verified = models.BooleanField(default=False)
    department = models.ForeignKey(Department, null=True, blank=True, on_delete=models.SET_NULL)
    batch = models.ForeignKey(Batch, null=True, blank=True, on_delete=models.SET_NULL)
    register_number = models.CharField(max_length=50, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    location = models.CharField(max_length=120, blank=True)
    languages = models.CharField(max_length=120, blank=True)
    bio = models.TextField(blank=True)
    photo = models.FileField(upload_to='profile_photos/', blank=True, null=True, validators=[validate_image_upload])
    cover_image = models.FileField(upload_to='cover_images/', blank=True, null=True, validators=[validate_image_upload])
    resume = models.FileField(upload_to='resumes/', blank=True, null=True, validators=[validate_document_upload])
    linkedin = models.URLField(blank=True)
    github = models.URLField(blank=True)
    portfolio = models.URLField(blank=True)
    skills = models.ManyToManyField(Skill, blank=True)

    # Alumni/current career fields
    WORK_STATUS_CHOICES = [
        ('working', 'Currently Working'),
        ('looking', 'Looking for Opportunity'),
        ('higher_studies', 'Higher Studies'),
        ('freelancing', 'Freelancing'),
        ('entrepreneur', 'Entrepreneur'),
        ('not_updated', 'Not Updated'),
    ]
    current_work_status = models.CharField(max_length=30, choices=WORK_STATUS_CHOICES, default='not_updated')
    company = models.CharField(max_length=120, blank=True)
    job_role = models.CharField(max_length=120, blank=True)
    experience_years = models.DecimalField(max_digits=4, decimal_places=1, default=0)
    passed_out_year = models.PositiveIntegerField(null=True, blank=True)
    available_for_mentorship = models.BooleanField(default=False)
    referral_available = models.BooleanField(default=False)
    contribution_score = models.PositiveIntegerField(default=0)
    mentor_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    profile_views = models.PositiveIntegerField(default=0)

    # Staff fields
    designation = models.CharField(max_length=120, blank=True)
    qualification = models.CharField(max_length=150, blank=True)
    subject_handled = models.CharField(max_length=150, blank=True)
    office_hours = models.CharField(max_length=120, blank=True)
    research_area = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f'{self.user.get_full_name() or self.user.username} - {self.get_role_display()}'

    @property
    def full_name(self):
        return self.user.get_full_name() or self.user.username

    @property
    def is_approved(self):
        return self.approval_status in ['approved', 'verified']


class ConnectionRequest(TimeStampedModel):
    STATUS_CHOICES = [('pending','Pending'),('accepted','Accepted'),('rejected','Rejected')]
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_connections')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_connections')
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    def __str__(self):
        return f'{self.sender} -> {self.receiver} ({self.status})'


class MentorSlot(TimeStampedModel):
    mentor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mentor_slots')
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_booked = models.BooleanField(default=False)

    def __str__(self):
        return f'{self.mentor} {self.date} {self.start_time}'


class MentorshipRequest(TimeStampedModel):
    STATUS_CHOICES = [('pending','Pending'),('accepted','Accepted'),('rejected','Rejected'),('completed','Completed')]
    TOPIC_CHOICES = [
        ('placement','Placement Guidance'),
        ('resume','Resume Review'),
        ('project','Project Guidance'),
        ('mock','Mock Interview'),
        ('career','Career Roadmap'),
        ('company','Company Specific Guidance'),
    ]
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mentorship_requests')
    mentor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mentor_requests')
    topic = models.CharField(max_length=40, choices=TOPIC_CHOICES)
    preferred_date = models.DateField(null=True, blank=True)
    preferred_time = models.TimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    meeting_link = models.URLField(blank=True)
    notes = models.TextField(blank=True)
    student_feedback = models.TextField(blank=True)
    mentor_feedback = models.TextField(blank=True)
    rating = models.PositiveSmallIntegerField(default=0)

    def __str__(self):
        return f'{self.student} -> {self.mentor} ({self.topic})'


class Job(TimeStampedModel):
    TYPE_CHOICES = [('internship','Internship'),('fulltime','Full Time'),('parttime','Part Time'),('contract','Contract')]
    STATUS_CHOICES = [('open','Open'),('closed','Closed'),('draft','Draft')]
    title = models.CharField(max_length=160)
    company = models.CharField(max_length=120)
    job_type = models.CharField(max_length=30, choices=TYPE_CHOICES, default='fulltime')
    location = models.CharField(max_length=120)
    ctc = models.CharField(max_length=80, blank=True)
    skills_required = models.CharField(max_length=250)
    eligibility = models.TextField(blank=True)
    description = models.TextField()
    apply_link = models.URLField(blank=True)
    last_date = models.DateField(null=True, blank=True)
    posted_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name='posted_jobs')
    is_verified = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')

    def __str__(self):
        return f'{self.title} - {self.company}'


class JobApplication(TimeStampedModel):
    STATUS_CHOICES = [('applied','Applied'),('shortlisted','Shortlisted'),('rejected','Rejected'),('selected','Selected')]
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='job_applications')
    resume = models.FileField(upload_to='resumes/applications/', blank=True, null=True, validators=[validate_document_upload])
    cover_note = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='applied')

    class Meta:
        unique_together = ('job', 'student')

    def __str__(self):
        return f'{self.student} -> {self.job}'


class ReferralRequest(TimeStampedModel):
    STATUS_CHOICES = [('pending','Pending'),('accepted','Accepted'),('rejected','Rejected'),('referred','Referred')]
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='referral_requests')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='referral_requests')
    alumni = models.ForeignKey(User, on_delete=models.CASCADE, related_name='referrals_to_handle')
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    def __str__(self):
        return f'{self.student} referral from {self.alumni}'


class Event(TimeStampedModel):
    TYPE_CHOICES = [('webinar','Webinar'),('workshop','Workshop'),('alumni_meet','Alumni Meet'),('hackathon','Hackathon'),('guest_lecture','Guest Lecture'),('training','Placement Training')]
    title = models.CharField(max_length=180)
    event_type = models.CharField(max_length=40, choices=TYPE_CHOICES, default='webinar')
    description = models.TextField()
    speaker_name = models.CharField(max_length=120, blank=True)
    speaker_profile = models.TextField(blank=True)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField(null=True, blank=True)
    venue = models.CharField(max_length=150, blank=True)
    online_link = models.URLField(blank=True)
    poster = models.FileField(upload_to='event_posters/', blank=True, null=True, validators=[validate_image_upload])
    created_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name='created_events')
    is_published = models.BooleanField(default=True)

    def __str__(self):
        return self.title


class EventRegistration(TimeStampedModel):
    ATTENDANCE_CHOICES = [('registered','Registered'),('present','Present'),('absent','Absent')]
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='registrations')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='event_registrations')
    attendance_status = models.CharField(max_length=20, choices=ATTENDANCE_CHOICES, default='registered')

    class Meta:
        unique_together = ('event', 'user')

    def __str__(self):
        return f'{self.user} - {self.event}'


class EventCertificate(TimeStampedModel):
    event_registration = models.OneToOneField(EventRegistration, on_delete=models.CASCADE, related_name='certificate')
    certificate_id = models.CharField(max_length=80, unique=True)
    certificate_file = models.FileField(upload_to='certificates/', blank=True, null=True, validators=[validate_document_upload])
    issued_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.certificate_id


class Announcement(TimeStampedModel):
    PRIORITY_CHOICES = [('normal','Normal'),('important','Important'),('urgent','Urgent')]
    title = models.CharField(max_length=180)
    body = models.TextField()
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='normal')
    posted_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name='announcements')
    target_role = models.CharField(max_length=20, blank=True, help_text='student/alumni/staff/admin or blank for all')

    def __str__(self):
        return self.title


class Resource(TimeStampedModel):
    TYPE_CHOICES = [('notes','Notes'),('ppt','PPT'),('question','Previous Question'),('lab','Lab Program'),('placement','Placement Material'),('paper','Research Paper'),('roadmap','Roadmap')]
    title = models.CharField(max_length=180)
    resource_type = models.CharField(max_length=30, choices=TYPE_CHOICES, default='notes')
    subject = models.CharField(max_length=120, blank=True)
    semester = models.CharField(max_length=40, blank=True)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to='resources/', blank=True, null=True, validators=[validate_resource_upload])
    uploaded_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name='resources')
    download_count = models.PositiveIntegerField(default=0)
    is_approved = models.BooleanField(default=True)

    def __str__(self):
        return self.title


class ForumPost(TimeStampedModel):
    CATEGORY_CHOICES = [('placement','Placement'),('subject','Subject'),('project','Project'),('internship','Internship'),('coding','Coding'),('higher_studies','Higher Studies'),('general','General')]
    title = models.CharField(max_length=200)
    body = models.TextField()
    category = models.CharField(max_length=40, choices=CATEGORY_CHOICES, default='general')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='forum_posts')
    is_resolved = models.BooleanField(default=False)
    upvotes = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.title


class ForumAnswer(TimeStampedModel):
    post = models.ForeignKey(ForumPost, on_delete=models.CASCADE, related_name='answers')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='forum_answers')
    body = models.TextField()
    is_best_answer = models.BooleanField(default=False)
    upvotes = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f'Answer by {self.author}'


class ChatRoom(TimeStampedModel):
    name = models.CharField(max_length=160, blank=True)
    participants = models.ManyToManyField(User, related_name='chat_rooms')
    is_group = models.BooleanField(default=False)

    def __str__(self):
        return self.name or f'Room {self.pk}'


class Message(TimeStampedModel):
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    body = models.TextField()
    file = models.FileField(upload_to='chat_files/', blank=True, null=True, validators=[validate_chat_attachment])
    is_seen = models.BooleanField(default=False)

    def __str__(self):
        return f'{self.sender}: {self.body[:30]}'


class Notification(TimeStampedModel):
    target = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=160)
    message = models.TextField()
    link = models.CharField(max_length=200, blank=True)
    is_read = models.BooleanField(default=False)

    def __str__(self):
        return self.title


class ResumeUpload(TimeStampedModel):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='resumes')
    title = models.CharField(max_length=160, default='My Resume')
    file = models.FileField(upload_to='resumes/', validators=[validate_document_upload])
    resume_text = models.TextField(blank=True)
    score = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(max_length=40, default='Needs Review')

    def __str__(self):
        return f'{self.student} - {self.title}'


class ResumeReview(TimeStampedModel):
    STATUS_CHOICES = [('needs_improvement','Needs Improvement'),('good','Good'),('placement_ready','Placement Ready')]
    resume = models.ForeignKey(ResumeUpload, on_delete=models.CASCADE, related_name='reviews')
    reviewer = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name='resume_reviews_given')
    comments = models.TextField()
    score = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(max_length=40, choices=STATUS_CHOICES, default='needs_improvement')

    def __str__(self):
        return f'Review {self.score}/100'


class MockInterview(TimeStampedModel):
    TYPE_CHOICES = [('hr','HR'),('technical','Technical'),('coding','Coding'),('fullstack','Full Stack'),('company','Company Specific')]
    STATUS_CHOICES = [('pending','Pending'),('scheduled','Scheduled'),('completed','Completed'),('cancelled','Cancelled')]
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mock_interviews')
    interviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mock_interviews_as_interviewer')
    interview_type = models.CharField(max_length=40, choices=TYPE_CHOICES, default='technical')
    scheduled_date = models.DateField()
    scheduled_time = models.TimeField()
    meeting_link = models.URLField(blank=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='pending')
    score = models.PositiveSmallIntegerField(default=0)
    feedback = models.TextField(blank=True)
    improvement_points = models.TextField(blank=True)

    def __str__(self):
        return f'{self.student} - {self.interview_type}'


class Achievement(TimeStampedModel):
    TYPE_CHOICES = [('placement','Placement'),('promotion','Alumni Promotion'),('publication','Staff Publication'),('hackathon','Hackathon'),('award','Award'),('event','Event')]
    title = models.CharField(max_length=180)
    achievement_type = models.CharField(max_length=40, choices=TYPE_CHOICES, default='award')
    description = models.TextField()
    owner = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='achievements')
    company = models.CharField(max_length=120, blank=True)
    achievement_date = models.DateField(null=True, blank=True)
    image = models.FileField(upload_to='achievements/', blank=True, null=True, validators=[validate_image_upload])

    def __str__(self):
        return self.title


class CompanyNetwork(TimeStampedModel):
    company_name = models.CharField(max_length=120, unique=True)
    logo = models.FileField(upload_to='company_logos/', blank=True, null=True, validators=[validate_image_upload])
    industry = models.CharField(max_length=120, blank=True)
    location = models.CharField(max_length=120, blank=True)
    alumni_count = models.PositiveIntegerField(default=0)
    hiring_status = models.CharField(max_length=80, default='Active')

    def __str__(self):
        return self.company_name


class PlacementProgress(TimeStampedModel):
    student = models.OneToOneField(User, on_delete=models.CASCADE, related_name='placement_progress')
    aptitude = models.PositiveSmallIntegerField(default=0)
    dsa = models.PositiveSmallIntegerField(default=0)
    dbms = models.PositiveSmallIntegerField(default=0)
    os = models.PositiveSmallIntegerField(default=0)
    cn = models.PositiveSmallIntegerField(default=0)
    oop = models.PositiveSmallIntegerField(default=0)
    sql = models.PositiveSmallIntegerField(default=0)
    resume = models.PositiveSmallIntegerField(default=0)
    mock_interview = models.PositiveSmallIntegerField(default=0)

    @property
    def readiness_score(self):
        vals = [self.aptitude, self.dsa, self.dbms, self.os, self.cn, self.oop, self.sql, self.resume, self.mock_interview]
        return round(sum(vals) / len(vals)) if vals else 0

    def __str__(self):
        return f'{self.student} readiness {self.readiness_score}%'


class ComplaintReport(TimeStampedModel):
    STATUS_CHOICES = [('open','Open'),('reviewing','Reviewing'),('resolved','Resolved'),('rejected','Rejected')]
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports_made')
    reported_user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='reports_received')
    subject = models.CharField(max_length=180)
    description = models.TextField()
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='open')

    def __str__(self):
        return self.subject


class ActivityLog(TimeStampedModel):
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='activity_logs')
    action = models.CharField(max_length=160)
    module = models.CharField(max_length=80, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    details = models.TextField(blank=True)

    def __str__(self):
        return f'{self.module}: {self.action}'


class LoginLog(TimeStampedModel):
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='login_logs')
    email = models.EmailField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    success = models.BooleanField(default=True)

    def __str__(self):
        return f'{self.email} success={self.success}'


class SiteSetting(TimeStampedModel):
    key = models.CharField(max_length=120, unique=True)
    value = models.TextField(blank=True)

    def __str__(self):
        return self.key


class EmailVerificationToken(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='email_tokens')
    token = models.CharField(max_length=120, unique=True)
    is_used = models.BooleanField(default=False)
    expires_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'Email token for {self.user}'

    @property
    def is_expired(self):
        return bool(self.expires_at and timezone.now() > self.expires_at)


# AlumniBridge image upload optimizer for fast profile/photo loading
from django.db.models.signals import post_save
from django.dispatch import receiver
import os

@receiver(post_save, sender=UserProfile)
def alumnibridge_optimize_uploaded_images(sender, instance, **kwargs):
    try:
        for field_name in ['photo']:
            img_field = getattr(instance, field_name, None)
            if not img_field:
                continue
            path = img_field.path
            if not path or not os.path.exists(path) or os.path.getsize(path) < 160 * 1024:
                continue
            from PIL import Image, ImageOps
            img = Image.open(path)
            img = ImageOps.exif_transpose(img)
            if img.mode not in ('RGB','L'):
                img = img.convert('RGB')
            img.thumbnail((520, 520), Image.LANCZOS)
            ext = os.path.splitext(path)[1].lower()
            if ext in ['.jpg', '.jpeg']:
                img.save(path, 'JPEG', quality=70, optimize=True, progressive=True)
            elif ext == '.png':
                img.save(path, 'PNG', optimize=True)
            else:
                img.save(path, quality=70, optimize=True)
    except Exception:
        pass
