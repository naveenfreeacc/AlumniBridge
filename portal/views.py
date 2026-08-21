from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.http import HttpResponse, JsonResponse
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from .forms import (
    AnnouncementForm, CareerRoadmapForm, ComplaintReportForm, EventForm, ForumAnswerForm,
    ForumPostForm, JobApplyForm, JobForm, MentorshipRequestForm, MockInterviewForm,
    ProfileForm, ReferralRequestForm, RegisterForm, ResourceForm, ResumeReviewForm,
    ResumeUploadForm
)
from .models import (
    ActivityLog, Announcement, Batch, ChatRoom, CompanyNetwork, ComplaintReport, Department,
    Event, EventCertificate, EventRegistration, ForumAnswer, ForumPost, Job, JobApplication,
    LoginLog, MentorshipRequest, Message, MockInterview, Notification, PlacementProgress,
    ReferralRequest, Resource, ResumeReview, ResumeUpload, Skill, UserProfile, Achievement
)
from .utils import career_roadmap, company_counts, recommend_alumni, score_resume_text


def paginate_queryset(request, queryset, per_page=20):
    page_obj = Paginator(queryset, per_page).get_page(request.GET.get('page'))
    query = request.GET.copy()
    query.pop('page', None)
    return page_obj, query.urlencode()


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0]
    return request.META.get('REMOTE_ADDR')


def log_activity(request, action, module='', details=''):
    if request.user.is_authenticated:
        ActivityLog.objects.create(user=request.user, action=action, module=module, ip_address=get_client_ip(request), details=details)


def home(request):
    stats = {
        'students': UserProfile.objects.filter(role='student').count(),
        'alumni': UserProfile.objects.filter(role='alumni').count(),
        'staff': UserProfile.objects.filter(role='staff').count(),
        'jobs': Job.objects.filter(status='open').count(),
    }
    achievements = Achievement.objects.order_by('-created_at')[:4]
    companies = CompanyNetwork.objects.order_by('-alumni_count')[:8]
    return render(request, 'portal/home.html', {'stats': stats, 'achievements': achievements, 'companies': companies})


def about(request):
    return render(request, 'portal/about.html')


def _find_login_user(identifier):
    identifier = (identifier or '').strip()
    if not identifier:
        return None
    user = User.objects.filter(email__iexact=identifier).first()
    if user:
        return user
    profile = UserProfile.objects.filter(register_number__iexact=identifier).select_related('user').first()
    if profile:
        return profile.user
    user = User.objects.filter(username__iexact=identifier).first()
    if user:
        return user
    matches = [u for u in User.objects.all() if (u.get_full_name() or '').strip().lower() == identifier.lower()]
    if len(matches) == 1:
        return matches[0]
    return None


def login_view(request):
    if request.method == 'POST':
        identifier = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        login_user = _find_login_user(identifier)
        auth_username = login_user.username if login_user else identifier
        user = authenticate(request, username=auth_username, password=password)
        LoginLog.objects.create(email=identifier or '', user=user if user else None, ip_address=get_client_ip(request), user_agent=request.META.get('HTTP_USER_AGENT',''), success=bool(user))
        if user:
            login(request, user)
            log_activity(request, 'Logged in', 'Auth')
            return redirect('dashboard')
        messages.error(request, 'Invalid login ID/email/roll number or password.')
    return render(request, 'portal/auth/login.html')

@login_required
@require_POST
def logout_view(request):
    log_activity(request, 'Logged out', 'Auth')
    logout(request)
    return redirect('home')


@login_required
def dashboard(request):
    profile = getattr(request.user, 'profile', None)
    if profile is None:
        messages.error(request, 'Your profile is not available. Contact an administrator.')
        return redirect('home')
    if profile.approval_status == 'blocked':
        return render(request, 'portal/auth/pending.html', {'status': 'Blocked', 'message': 'Your account is blocked. Contact department admin.'})
    if profile.approval_status == 'rejected':
        return render(request, 'portal/auth/pending.html', {'status': 'Rejected', 'message': 'Your account was rejected. Contact staff for correction.'})
    if profile.approval_status == 'pending' and profile.role != 'admin':
        return render(request, 'portal/auth/pending.html', {'status': 'Pending Approval', 'message': 'Your account is waiting for staff/admin approval.'})
    if profile.role == 'admin':
        return redirect('admin_dashboard')
    if profile.role == 'staff':
        return redirect('staff_dashboard')
    if profile.role == 'alumni':
        return redirect('alumni_dashboard')
    return redirect('student_dashboard')


@login_required
def profile_view(request, username=None):
    user = get_object_or_404(User, username=username) if username else request.user
    profile = get_object_or_404(UserProfile, user=user)
    connection_status = None
    has_connection = False
    if request.user != user:
        conn = ConnectionRequest.objects.filter(Q(sender=request.user, receiver=user) | Q(sender=user, receiver=request.user)).order_by('-created_at').first()
        if conn:
            connection_status = conn.status
            has_connection = conn.status == 'accepted'
    return render(request, 'portal/modules/profile.html', {'profile_user': user, 'profile': profile, 'connection_status': connection_status, 'has_connection': has_connection})


@login_required
def profile_edit(request):
    profile = getattr(request.user, 'profile', None) or UserProfile(user=request.user)
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        clear_photo_requested = any(key.endswith('-clear') and ('photo' in key.lower() or 'image' in key.lower()) for key in request.POST.keys())
        if form.is_valid():
            request.user.first_name = form.cleaned_data['first_name']
            request.user.last_name = form.cleaned_data['last_name']
            request.user.email = form.cleaned_data['email']
            request.user.save()
            obj = form.save(commit=False)
            if clear_photo_requested and obj.photo:
                try:
                    obj.photo.delete(save=False)
                except Exception:
                    pass
                obj.photo = ''
            obj.save()
            if hasattr(form, 'save_m2m'):
                form.save_m2m()
            messages.success(request, 'Profile updated successfully.')
            return redirect('profile')
    else:
        form = ProfileForm(instance=profile, initial={'first_name': request.user.first_name, 'last_name': request.user.last_name, 'email': request.user.email})
    return render(request, 'portal/modules/form.html', {'form': form, 'title': 'Edit Profile', 'button': 'Save Profile'})


@login_required
def staff_directory(request):
    profiles = UserProfile.objects.filter(role='staff', approval_status__in=['approved','verified']).select_related('user','department')
    profiles, page_query = paginate_queryset(request, profiles)
    return render(request, 'portal/modules/staff_directory.html', {'profiles': profiles, 'page_query': page_query})


@login_required
def student_directory(request):
    profiles = UserProfile.objects.filter(role='student', approval_status__in=['approved','verified']).select_related('user','department','batch').prefetch_related('skills')
    profiles, page_query = paginate_queryset(request, profiles)
    return render(request, 'portal/modules/student_directory.html', {'profiles': profiles, 'page_query': page_query})


@login_required
def mentorship(request):
    if request.method == 'POST':
        form = MentorshipRequestForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.student = request.user
            obj.save()
            Notification.objects.create(target=obj.mentor, title='New Mentorship Request', message=f'{request.user.get_full_name()} requested mentorship.')
            messages.success(request, 'Mentorship request sent.')
            return redirect('mentorship')
    else:
        form = MentorshipRequestForm()
        form.fields['mentor'].queryset = User.objects.filter(profile__role='alumni', profile__available_for_mentorship=True, profile__approval_status__in=['approved','verified'])
    my_requests = MentorshipRequest.objects.filter(Q(student=request.user) | Q(mentor=request.user)).order_by('-created_at')
    return render(request, 'portal/modules/mentorship.html', {'form': form, 'requests': my_requests})


@login_required
@require_POST
def update_mentorship_status(request, pk, status):
    item = get_object_or_404(MentorshipRequest, pk=pk)
    if status in dict(MentorshipRequest.STATUS_CHOICES) and (request.user == item.mentor or request.user.profile.role in ['staff','admin']):
        item.status = status
        item.save(update_fields=['status'])
        Notification.objects.create(target=item.student, title='Mentorship Updated', message=f'Your mentorship status is {status}.')
        messages.success(request, 'Mentorship status updated.')
    return redirect('mentorship')


@login_required
def referrals(request):
    if request.method == 'POST':
        form = ReferralRequestForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.student = request.user
            obj.save()
            Notification.objects.create(target=obj.alumni, title='Referral Request', message=f'{request.user.get_full_name()} requested referral.')
            messages.success(request, 'Referral request sent.')
            return redirect('referrals')
    else:
        form = ReferralRequestForm()
        form.fields['alumni'].queryset = User.objects.filter(profile__role='alumni', profile__referral_available=True)
    items = ReferralRequest.objects.filter(Q(student=request.user) | Q(alumni=request.user)).order_by('-created_at')
    return render(request, 'portal/modules/referrals.html', {'form': form, 'referrals': items})


@login_required
def events(request):
    today = timezone.now().date()
    upcoming = Event.objects.filter(is_published=True, date__gte=today).order_by('date', 'start_time')
    past = Event.objects.filter(is_published=True, date__lt=today).order_by('-date', '-start_time')
    return render(request, 'portal/modules/events.html', {
        'upcoming_events': upcoming,
        'past_events': past,
    })


@login_required
@require_POST
def event_register(request, pk):
    event = get_object_or_404(Event, pk=pk)
    EventRegistration.objects.get_or_create(event=event, user=request.user)
    messages.success(request, 'Event registration completed.')
    return redirect('events')


@login_required
def announcements(request):
    role = request.user.profile.role
    items = Announcement.objects.filter(Q(target_role='') | Q(target_role=role)).order_by('-created_at')
    items, page_query = paginate_queryset(request, items)
    return render(request, 'portal/modules/announcements.html', {'announcements': items, 'page_query': page_query})


@login_required
def resources(request):
    items = Resource.objects.filter(is_approved=True).order_by('-created_at')
    items, page_query = paginate_queryset(request, items)
    return render(request, 'portal/modules/resources.html', {'resources': items, 'page_query': page_query})


@login_required
def forum(request):
    if request.method == 'POST':
        form = ForumPostForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.author = request.user
            obj.save()
            messages.success(request, 'Question posted.')
            return redirect('forum')
    else:
        form = ForumPostForm()
    posts = ForumPost.objects.annotate(answer_count=Count('answers')).order_by('-created_at')
    posts, page_query = paginate_queryset(request, posts)
    return render(request, 'portal/modules/forum.html', {'posts': posts, 'form': form, 'page_query': page_query})


@login_required
def forum_detail(request, pk):
    post = get_object_or_404(ForumPost, pk=pk)
    if request.method == 'POST':
        form = ForumAnswerForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.post = post
            obj.author = request.user
            obj.save()
            messages.success(request, 'Answer added.')
            return redirect('forum_detail', pk=post.pk)
    else:
        form = ForumAnswerForm()
    return render(request, 'portal/modules/forum_detail.html', {'post': post, 'form': form})


@login_required
def mock_interview(request):
    if request.method == 'POST':
        form = MockInterviewForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.student = request.user
            obj.save()
            Notification.objects.create(target=obj.interviewer, title='Mock Interview Booking', message=f'{request.user.get_full_name()} booked mock interview.')
            messages.success(request, 'Mock interview booking submitted.')
            return redirect('mock_interview')
    else:
        form = MockInterviewForm()
        form.fields['interviewer'].queryset = User.objects.filter(Q(profile__role='alumni') | Q(profile__role='staff'), profile__approval_status__in=['approved','verified'])
    items = MockInterview.objects.filter(Q(student=request.user) | Q(interviewer=request.user)).order_by('-created_at')
    return render(request, 'portal/modules/mock_interview.html', {'form': form, 'interviews': items})


@login_required
def achievements(request):
    items = Achievement.objects.order_by('-achievement_date','-created_at')
    return render(request, 'portal/modules/achievements.html', {'achievements': items})


@login_required
def company_network(request):
    alumni = UserProfile.objects.filter(role='alumni').exclude(company='')
    counts = company_counts(alumni)
    companies = CompanyNetwork.objects.order_by('-alumni_count')

    enriched_companies = []
    for c in companies:
        avatars = UserProfile.objects.filter(role='alumni', company__iexact=c.company_name).exclude(photo='')[:3]
        enriched_companies.append({
            'company_name': c.company_name,
            'alumni_count': c.alumni_count,
            'location': c.location,
            'industry': c.industry,
            'avatars': avatars
        })
        
    enriched_counts = []
    for comp, count in counts:
        avatars = UserProfile.objects.filter(role='alumni', company__iexact=comp).exclude(photo='')[:3]
        enriched_counts.append({
            'company_name': comp,
            'alumni_count': count,
            'avatars': avatars
        })

    return render(request, 'portal/modules/company_network.html', {'counts': enriched_counts, 'companies': enriched_companies})


@login_required
def notifications(request):
    items = Notification.objects.filter(target=request.user).order_by('-created_at')
    is_ajax = request.GET.get('ajax') or request.POST.get('ajax')
    if request.method == 'POST' and request.POST.get('mark_read'):
        items.update(is_read=True)
        if is_ajax:
            return JsonResponse({'ok': True, 'unread': 0})
        return redirect('notifications')
    if is_ajax:
        data = [{
            'id': n.id, 'title': n.title, 'message': n.message,
            'link': n.link, 'is_read': n.is_read,
            'created': n.created_at.strftime('%b %d, %I:%M %p'),
        } for n in items[:8]]
        return JsonResponse({'items': data, 'unread': items.filter(is_read=False).count()})
    items, page_query = paginate_queryset(request, items)
    return render(request, 'portal/modules/notifications.html', {'notifications': items, 'page_query': page_query})


@login_required
@require_POST
def mark_notification_read(request, pk):
    notif = get_object_or_404(Notification, pk=pk, target=request.user)
    notif.is_read = True
    notif.save(update_fields=['is_read'])
    if request.GET.get('ajax') or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        unread = Notification.objects.filter(target=request.user, is_read=False).count()
        return JsonResponse({'ok': True, 'unread': unread})
    return redirect(notif.link or 'notifications')


@login_required
def career_ai(request):
    plan = None
    if request.method == 'POST':
        form = CareerRoadmapForm(request.POST)
        if form.is_valid():
            plan = career_roadmap(form.cleaned_data['role'], form.cleaned_data['current_level'], form.cleaned_data['target_days'])
    else:
        form = CareerRoadmapForm()
    return render(request, 'portal/modules/career_ai.html', {'form': form, 'plan': plan})


@login_required
def approvals(request):
    if request.user.profile.role not in ['staff', 'admin']:
        messages.error(request, 'Only staff/admin can manage approvals.')
        return redirect('dashboard')
    profiles = UserProfile.objects.filter(approval_status='pending').order_by('-created_at')
    profiles, page_query = paginate_queryset(request, profiles)
    return render(request, 'portal/modules/approvals.html', {'profiles': profiles, 'page_query': page_query})


@login_required
def complaint_report(request):
    if request.method == 'POST':
        form = ComplaintReportForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.reporter = request.user
            obj.save()
            messages.success(request, 'Report submitted to admin.')
            return redirect('dashboard')
    else:
        form = ComplaintReportForm()
    return render(request, 'portal/modules/form.html', {'form': form, 'title': 'Report / Complaint', 'button': 'Submit Report'})


@login_required
def settings_page(request):
    from django.contrib.auth.forms import PasswordChangeForm
    from django.contrib.auth import update_session_auth_hash
    pwd_form = PasswordChangeForm(user=request.user)
    if request.method == 'POST' and 'change_password' in request.POST:
        pwd_form = PasswordChangeForm(data=request.POST, user=request.user)
        if pwd_form.is_valid():
            pwd_form.save()
            update_session_auth_hash(request, pwd_form.user)
            messages.success(request, 'Password changed successfully.')
            return redirect('settings')
        else:
            messages.error(request, 'Please correct the errors below.')
    return render(request, 'portal/modules/settings.html', {'pwd_form': pwd_form})


# === FINAL REQUIRED PREMIUM ADDONS ===
# These definitions intentionally override selected earlier simple views and add production-style pages.
import csv
import io
import json
import secrets
from datetime import timedelta
from django.conf import settings
from django.contrib.auth.views import PasswordResetView, PasswordResetDoneView, PasswordResetConfirmView, PasswordResetCompleteView
from django.core.mail import send_mail
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.urls import reverse
from django.views.decorators.http import require_POST
from .forms import PlacementProgressForm, ChatMessageForm, CSVImportForm
from .models import ConnectionRequest, EmailVerificationToken
from .security import approved_required, role_required, can_edit_owned, current_role


def portal_send_mail(subject, message, recipients):
    recipients = [r for r in recipients if r]
    if not recipients:
        return 0
    try:
        return send_mail(subject, message, getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@alumnibridge.local'), recipients, fail_silently=True)
    except Exception:
        return 0


def create_email_token(user, request=None):
    token = secrets.token_urlsafe(40)
    obj = EmailVerificationToken.objects.create(user=user, token=token, expires_at=timezone.now()+timedelta(days=2))
    if request:
        link = request.build_absolute_uri(reverse('verify_email', args=[token]))
        portal_send_mail(
            'Verify your AlumniBridge account',
            f'Hello {user.get_full_name() or user.username},\n\nVerify your email using this link:\n{link}\n\nThis link expires in 48 hours.',
            [user.email]
        )
    return obj


def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.email = form.cleaned_data['email']
            user.first_name = form.cleaned_data['first_name']
            user.last_name = form.cleaned_data['last_name']
            user.save()
            UserProfile.objects.create(
                user=user,
                role=form.cleaned_data['role'],
                register_number=form.cleaned_data.get('register_number',''),
                phone=form.cleaned_data.get('phone',''),
                approval_status='pending',
                email_verified=False,
            )
            create_email_token(user, request)
            for admin_user in User.objects.filter(profile__role__in=['staff','admin']):
                Notification.objects.create(target=admin_user, title='New Account Approval', message=f'{user.get_full_name() or user.username} registered as {form.cleaned_data["role"]}.')
            messages.success(request, 'Registration submitted. Check email verification link, then wait for staff/admin approval.')
            return redirect('login')
    else:
        form = RegisterForm()
    return render(request, 'portal/auth/register.html', {'form': form})


def verify_email(request, token):
    item = get_object_or_404(EmailVerificationToken, token=token, is_used=False)
    if item.is_expired:
        messages.error(request, 'Verification link expired. Login and request a new link.')
        return redirect('login')
    profile, _ = UserProfile.objects.get_or_create(user=item.user)
    profile.email_verified = True
    profile.save(update_fields=['email_verified'])
    item.is_used = True
    item.save(update_fields=['is_used'])
    messages.success(request, 'Email verified successfully. Your account still needs staff/admin approval.')
    return redirect('login')


@login_required
def resend_verification(request):
    profile = request.user.profile
    if profile.email_verified:
        messages.info(request, 'Your email is already verified.')
    else:
        create_email_token(request.user, request)
        messages.success(request, 'Verification email sent again.')
    return redirect('dashboard')


@role_required('student')
def student_dashboard(request):
    progress = PlacementProgress.objects.filter(student=request.user).first() or PlacementProgress(student=request.user)
    profile = request.user.profile
    alumni_profiles = UserProfile.objects.filter(role='alumni', approval_status__in=['approved','verified']).prefetch_related('skills')
    recommendations = recommend_alumni(profile, alumni_profiles)
    weak = sorted([
        ('Aptitude', progress.aptitude), ('DSA', progress.dsa), ('DBMS', progress.dbms), ('OS', progress.os),
        ('CN', progress.cn), ('OOP', progress.oop), ('SQL', progress.sql), ('Resume', progress.resume), ('Mock Interview', progress.mock_interview)
    ], key=lambda x: x[1])[:3]
    context = {
        'progress': progress,
        'weak_areas': weak,
        'mentorships': MentorshipRequest.objects.filter(student=request.user).order_by('-created_at')[:5],
        'jobs': Job.objects.filter(status='open').order_by('-created_at')[:5],
        'events': Event.objects.filter(is_published=True, date__gte=timezone.now().date()).order_by('date')[:5],
        'announcements': Announcement.objects.filter(Q(target_role='') | Q(target_role='student')).order_by('-created_at')[:5],
        'recommendations': recommendations,
    }
    return render(request, 'portal/dashboards/student.html', context)


@role_required('alumni')
def alumni_dashboard(request):
    context = {
        'mentor_requests': MentorshipRequest.objects.filter(mentor=request.user).order_by('-created_at')[:8],
        'jobs_posted': Job.objects.filter(posted_by=request.user).order_by('-created_at')[:5],
        'referrals': ReferralRequest.objects.filter(alumni=request.user).order_by('-created_at')[:5],
        'reviews': ResumeReview.objects.filter(reviewer=request.user).count(),
        'connections': ConnectionRequest.objects.filter(receiver=request.user, status='pending').count(),
        'mock_interviews': MockInterview.objects.filter(interviewer=request.user).order_by('-created_at')[:5],
    }
    return render(request, 'portal/dashboards/alumni.html', context)


@role_required('staff','admin')
def staff_dashboard(request):
    context = {
        'pending_users': UserProfile.objects.filter(approval_status='pending').order_by('-created_at')[:10],
        'students_count': UserProfile.objects.filter(role='student').count(),
        'alumni_count': UserProfile.objects.filter(role='alumni').count(),
        'events': Event.objects.order_by('-created_at')[:5],
        'resources': Resource.objects.order_by('-created_at')[:5],
        'open_complaints': ComplaintReport.objects.filter(status='open').count(),
    }
    return render(request, 'portal/dashboards/staff.html', context)


@role_required('admin')
def admin_dashboard(request):
    role_counts = UserProfile.objects.values('role').annotate(total=Count('id')).order_by('role')
    chart_data = {
        'roles': list(role_counts),
        'companies': list(UserProfile.objects.filter(role='alumni').exclude(company='').values('company').annotate(total=Count('id')).order_by('-total')[:8]),
        'mentorships': list(MentorshipRequest.objects.values('status').annotate(total=Count('id'))),
    }
    context = {
        'role_counts': role_counts,
        'pending_count': UserProfile.objects.filter(approval_status='pending').count(),
        'jobs_count': Job.objects.count(),
        'events_count': Event.objects.count(),
        'mentorship_count': MentorshipRequest.objects.count(),
        'reports_count': ComplaintReport.objects.filter(status='open').count(),
        'logs': ActivityLog.objects.order_by('-created_at')[:10],
        'chart_data_json': json.dumps(chart_data, default=str),
    }
    return render(request, 'portal/dashboards/admin.html', context)


def public_profile_view(request, username):
    user_obj = get_object_or_404(User, username=username)
    profile = get_object_or_404(UserProfile, user=user_obj, approval_status__in=['approved','verified'])
    return render(request, 'portal/modules/profile.html', {'profile_user': user_obj, 'profile': profile, 'public_view': True})


@login_required
def digital_id(request, username=None):
    user_obj = get_object_or_404(User, username=username) if username else request.user
    if user_obj != request.user and current_role(request.user) not in ['staff','admin']:
        messages.error(request, 'Only staff/admin can view another user digital ID.')
        return redirect('profile')
    return render(request, 'portal/modules/digital_id.html', {'profile_user': user_obj, 'profile': user_obj.profile})


def qr_code_view(request, username):
    user_obj = get_object_or_404(User, username=username)
    url = request.build_absolute_uri(reverse('public_profile_clean', args=[username]))
    try:
        import qrcode
        img = qrcode.make(url)
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        buf.seek(0)
        return HttpResponse(buf.getvalue(), content_type='image/png')
    except Exception:
        # SVG fallback pattern; qrcode package makes it fully scannable after pip install.
        safe = url.replace('&', '&amp;').replace('<', '&lt;')
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240"><rect width="100%" height="100%" fill="white"/><rect x="18" y="18" width="204" height="204" fill="none" stroke="black" stroke-width="6"/><text x="120" y="112" text-anchor="middle" font-size="18" font-family="Arial">AlumniBridge</text><text x="120" y="140" text-anchor="middle" font-size="12" font-family="Arial">{user_obj.username}</text><title>{safe}</title></svg>'
        return HttpResponse(svg, content_type='image/svg+xml')


@approved_required
def alumni_directory(request):
    q = request.GET.get('q','')
    company = request.GET.get('company','')
    skill = request.GET.get('skill','')
    batch = request.GET.get('batch','')
    location = request.GET.get('location','')
    role = request.GET.get('role','')
    mentor = request.GET.get('mentor','')
    referral = request.GET.get('referral','')
    sort = request.GET.get('sort','rating')
    profiles = UserProfile.objects.filter(role='alumni', approval_status__in=['approved','verified']).select_related('user','department','batch').prefetch_related('skills')
    if q:
        profiles = profiles.filter(Q(user__first_name__icontains=q) | Q(user__last_name__icontains=q) | Q(company__icontains=q) | Q(job_role__icontains=q) | Q(location__icontains=q))
    if company:
        profiles = profiles.filter(company__icontains=company)
    if skill:
        profiles = profiles.filter(skills__name__icontains=skill)
    if batch:
        profiles = profiles.filter(batch__name__icontains=batch)
    if location:
        profiles = profiles.filter(location__icontains=location)
    if role:
        profiles = profiles.filter(job_role__icontains=role)
    if mentor == 'yes':
        profiles = profiles.filter(available_for_mentorship=True)
    if referral == 'yes':
        profiles = profiles.filter(referral_available=True)
    order_map = {'rating': '-mentor_rating', 'experience': '-experience_years', 'views': '-profile_views', 'name': 'user__first_name'}
    profiles = profiles.order_by(order_map.get(sort, '-mentor_rating'))
    profiles, page_query = paginate_queryset(request, profiles.distinct())
    context = {'profiles': profiles, 'page_query': page_query, 'q': q, 'company': company, 'skill': skill, 'batch': batch, 'location': location, 'role': role, 'mentor': mentor, 'referral': referral, 'sort': sort}
    return render(request, 'portal/modules/alumni_directory.html', context)


@approved_required
def jobs(request):
    q = request.GET.get('q','')
    location = request.GET.get('location','')
    job_type = request.GET.get('job_type','')
    verified = request.GET.get('verified','')
    sort = request.GET.get('sort','latest')
    items = Job.objects.filter(status='open')
    if q:
        items = items.filter(Q(title__icontains=q) | Q(company__icontains=q) | Q(skills_required__icontains=q) | Q(location__icontains=q))
    if location:
        items = items.filter(location__icontains=location)
    if job_type:
        items = items.filter(job_type=job_type)
    if verified == 'yes':
        items = items.filter(is_verified=True)
    if sort == 'last_date':
        items = items.order_by('last_date')
    else:
        items = items.order_by('-created_at')
    items, page_query = paginate_queryset(request, items)
    return render(request, 'portal/modules/jobs.html', {'jobs': items, 'page_query': page_query, 'q': q, 'location': location, 'job_type': job_type, 'verified': verified, 'sort': sort})


@role_required('alumni','staff','admin')
def job_create(request):
    if request.method == 'POST':
        form = JobForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.posted_by = request.user
            obj.is_verified = current_role(request.user) in ['staff','admin']
            obj.save()
            for student in User.objects.filter(profile__role='student', profile__approval_status__in=['approved','verified'])[:100]:
                Notification.objects.create(target=student, title='New Job Posted', message=f'{obj.title} at {obj.company}', link=reverse('jobs'))
            portal_send_mail('New job posted on AlumniBridge', f'{obj.title} at {obj.company}\nSkills: {obj.skills_required}', list(User.objects.filter(profile__role='student').exclude(email='').values_list('email', flat=True)[:50]))
            messages.success(request, 'Job posted successfully.')
            return redirect('jobs')
    else:
        form = JobForm()
    return render(request, 'portal/modules/form.html', {'form': form, 'title': 'Post Job / Internship', 'button': 'Save Job'})


@approved_required
def job_apply(request, pk):
    if current_role(request.user) != 'student':
        messages.error(request, 'Only students can apply for jobs.')
        return redirect('jobs')
    job = get_object_or_404(Job, pk=pk, status='open')
    if request.method == 'POST':
        form = JobApplyForm(request.POST, request.FILES)
        if form.is_valid():
            obj, created = JobApplication.objects.get_or_create(job=job, student=request.user, defaults={'cover_note': form.cleaned_data.get('cover_note',''), 'resume': form.cleaned_data.get('resume')})
            if not created:
                messages.info(request, 'You already applied for this job.')
            else:
                Notification.objects.create(target=job.posted_by, title='New Job Application', message=f'{request.user.get_full_name()} applied for {job.title}')
                messages.success(request, 'Job application submitted.')
            return redirect('jobs')
    else:
        form = JobApplyForm()
    return render(request, 'portal/modules/form.html', {'form': form, 'title': f'Apply for {job.title}', 'button': 'Submit Application'})


@approved_required
def job_edit(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if not can_edit_owned(request.user, job):
        messages.error(request, 'You cannot edit this job.')
        return redirect('jobs')
    if request.method == 'POST':
        form = JobForm(request.POST, instance=job)
        if form.is_valid():
            form.save(); messages.success(request, 'Job updated.'); return redirect('jobs')
    else:
        form = JobForm(instance=job)
    return render(request, 'portal/modules/form.html', {'form': form, 'title': 'Edit Job', 'button': 'Update Job'})


@approved_required
def job_delete(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if not can_edit_owned(request.user, job):
        messages.error(request, 'You cannot delete this job.')
    elif request.method == 'POST':
        job.delete(); messages.success(request, 'Job deleted.')
    return redirect('jobs')


@approved_required
@require_POST
def update_application_status(request, pk, status):
    app = get_object_or_404(JobApplication, pk=pk)
    if current_role(request.user) not in ['staff','admin'] and app.job.posted_by != request.user:
        messages.error(request, 'You cannot update this application.')
        return redirect('jobs')
    if status in dict(JobApplication.STATUS_CHOICES):
        app.status = status; app.save(update_fields=['status'])
        Notification.objects.create(target=app.student, title='Application Status Updated', message=f'{app.job.title}: {status}')
        messages.success(request, 'Application status updated.')
    return redirect('reports')


@role_required('staff','admin')
def event_create(request):
    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES)
        if form.is_valid():
            obj = form.save(commit=False); obj.created_by = request.user; obj.save()
            for user in User.objects.filter(profile__approval_status__in=['approved','verified'])[:150]:
                Notification.objects.create(target=user, title='New Department Event', message=f'{obj.title} on {obj.date}', link=reverse('events'))
            messages.success(request, 'Event created.')
            return redirect('events')
    else:
        form = EventForm()
    return render(request, 'portal/modules/form.html', {'form': form, 'title': 'Create Event', 'button': 'Save Event'})


@approved_required
def event_edit(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if not can_edit_owned(request.user, event):
        messages.error(request, 'You cannot edit this event.'); return redirect('events')
    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES, instance=event)
        if form.is_valid(): form.save(); messages.success(request, 'Event updated.'); return redirect('events')
    else:
        form = EventForm(instance=event)
    return render(request, 'portal/modules/form.html', {'form': form, 'title': 'Edit Event', 'button': 'Update Event'})


@approved_required
def event_delete(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if can_edit_owned(request.user, event) and request.method == 'POST':
        event.delete(); messages.success(request, 'Event deleted.')
    return redirect('events')


@approved_required
def event_calendar(request):
    today = timezone.now().date()
    events_qs = Event.objects.filter(is_published=True, date__gte=today).order_by('date','start_time')
    return render(request, 'portal/modules/event_calendar.html', {'events': events_qs})


@role_required('staff','admin')
def event_attendance(request, pk):
    event = get_object_or_404(Event, pk=pk)
    regs = event.registrations.select_related('user','user__profile').order_by('user__first_name')
    if request.method == 'POST':
        present_ids = set(request.POST.getlist('present'))
        for reg in regs:
            reg.attendance_status = 'present' if str(reg.id) in present_ids else 'absent'
            reg.save(update_fields=['attendance_status'])
            if reg.attendance_status == 'present':
                EventCertificate.objects.get_or_create(event_registration=reg, defaults={'certificate_id': f'AB-{event.id}-{reg.user.id}-{timezone.now().strftime("%Y%m%d%H%M")}'})
        messages.success(request, 'Attendance updated and certificates issued for present students.')
        return redirect('event_attendance', pk=event.pk)
    return render(request, 'portal/modules/event_attendance.html', {'event': event, 'registrations': regs})


@login_required
def certificate_view(request, pk):
    reg = get_object_or_404(EventRegistration, pk=pk)
    if reg.user != request.user and current_role(request.user) not in ['staff','admin']:
        messages.error(request, 'You cannot access this certificate.')
        return redirect('events')
    if reg.attendance_status != 'present' and current_role(request.user) == 'student':
        messages.error(request, 'Certificate is available only after staff marks your attendance as present.')
        return redirect('events')
    cert = getattr(reg, 'certificate', None)
    if cert is None:
        messages.info(request, 'The certificate has not been issued yet.')
        return redirect('events')
    verify_url = request.build_absolute_uri(reverse('certificate_verify', args=[cert.certificate_id]))
    return render(request, 'portal/modules/certificate.html', {'cert': cert, 'reg': reg, 'verify_url': verify_url})


def certificate_verify(request, certificate_id):
    cert = get_object_or_404(EventCertificate, certificate_id=certificate_id)
    return render(request, 'portal/modules/certificate_verify.html', {'cert': cert, 'reg': cert.event_registration})


@login_required
def certificate_download(request, pk):
    cert = get_object_or_404(EventCertificate, pk=pk)
    reg = cert.event_registration
    if reg.user != request.user and current_role(request.user) not in ['staff','admin']:
        messages.error(request, 'You cannot download this certificate.')
        return redirect('events')
    try:
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.pdfgen import canvas
        from reportlab.lib.units import inch
        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=landscape(A4))
        w, h = landscape(A4)
        c.setLineWidth(6); c.rect(36, 36, w-72, h-72)
        c.setFont('Helvetica-Bold', 34); c.drawCentredString(w/2, h-105, 'Certificate of Participation')
        c.setFont('Helvetica', 15); c.drawCentredString(w/2, h-150, 'This is proudly presented to')
        c.setFont('Helvetica-Bold', 28); c.drawCentredString(w/2, h-195, reg.user.get_full_name() or reg.user.username)
        c.setFont('Helvetica', 15); c.drawCentredString(w/2, h-235, f'for attending {reg.event.title}')
        c.drawCentredString(w/2, h-262, f'on {reg.event.date} at AlumniBridge Department Network')
        c.setFont('Helvetica-Bold', 12); c.drawString(70, 70, f'Certificate ID: {cert.certificate_id}')
        c.drawRightString(w-70, 70, 'Verified by AlumniBridge')
        c.save(); buffer.seek(0)
        return FileResponse(buffer, as_attachment=True, filename=f'{cert.certificate_id}.pdf')
    except Exception:
        messages.error(request, 'PDF engine is not installed. Run: pip install reportlab')
        return redirect('certificate_view', pk=reg.pk)


@role_required('staff','admin')
def announcement_create(request):
    if request.method == 'POST':
        form = AnnouncementForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False); obj.posted_by = request.user; obj.save()
            targets = User.objects.filter(profile__approval_status__in=['approved','verified'])
            if obj.target_role:
                targets = targets.filter(profile__role=obj.target_role)
            for u in targets[:150]:
                Notification.objects.create(target=u, title='Department Announcement', message=obj.title, link=reverse('announcements'))
            messages.success(request, 'Announcement posted.')
            return redirect('announcements')
    else:
        form = AnnouncementForm()
    return render(request, 'portal/modules/form.html', {'form': form, 'title': 'Post Announcement', 'button': 'Publish'})


@approved_required
def announcement_edit(request, pk):
    item = get_object_or_404(Announcement, pk=pk)
    if not can_edit_owned(request.user, item): return redirect('announcements')
    if request.method == 'POST':
        form = AnnouncementForm(request.POST, instance=item)
        if form.is_valid(): form.save(); messages.success(request, 'Announcement updated.'); return redirect('announcements')
    else: form = AnnouncementForm(instance=item)
    return render(request, 'portal/modules/form.html', {'form': form, 'title': 'Edit Announcement', 'button': 'Update'})


@approved_required
def announcement_delete(request, pk):
    item = get_object_or_404(Announcement, pk=pk)
    if can_edit_owned(request.user, item) and request.method == 'POST': item.delete(); messages.success(request, 'Announcement deleted.')
    return redirect('announcements')


@role_required('staff','admin','alumni')
def resource_create(request):
    if request.method == 'POST':
        form = ResourceForm(request.POST, request.FILES)
        if form.is_valid():
            obj = form.save(commit=False); obj.uploaded_by = request.user; obj.is_approved = current_role(request.user) in ['staff','admin']; obj.save()
            messages.success(request, 'Resource uploaded.' + ('' if obj.is_approved else ' Waiting for staff/admin approval.'))
            return redirect('resources')
    else:
        form = ResourceForm()
    return render(request, 'portal/modules/form.html', {'form': form, 'title': 'Upload Study Resource', 'button': 'Upload'})


@approved_required
def resource_edit(request, pk):
    item = get_object_or_404(Resource, pk=pk)
    if not can_edit_owned(request.user, item): return redirect('resources')
    if request.method == 'POST':
        form = ResourceForm(request.POST, request.FILES, instance=item)
        if form.is_valid(): form.save(); messages.success(request, 'Resource updated.'); return redirect('resources')
    else: form = ResourceForm(instance=item)
    return render(request, 'portal/modules/form.html', {'form': form, 'title': 'Edit Resource', 'button': 'Update'})


@approved_required
def resource_delete(request, pk):
    item = get_object_or_404(Resource, pk=pk)
    if can_edit_owned(request.user, item) and request.method == 'POST': item.delete(); messages.success(request, 'Resource deleted.')
    return redirect('resources')


@approved_required
def resource_download(request, pk):
    item = get_object_or_404(Resource, pk=pk, is_approved=True)
    if item.file:
        return FileResponse(item.file.open('rb'), as_attachment=True, filename=item.file.name.split('/')[-1])
    messages.info(request, 'No downloadable file attached to this resource.')
    return redirect('resources')


@approved_required
def forum_edit(request, pk):
    post = get_object_or_404(ForumPost, pk=pk)
    if not can_edit_owned(request.user, post): return redirect('forum')
    if request.method == 'POST':
        form = ForumPostForm(request.POST, instance=post)
        if form.is_valid(): form.save(); messages.success(request, 'Forum post updated.'); return redirect('forum_detail', pk=post.pk)
    else: form = ForumPostForm(instance=post)
    return render(request, 'portal/modules/form.html', {'form': form, 'title': 'Edit Forum Question', 'button': 'Update'})


@approved_required
def forum_delete(request, pk):
    post = get_object_or_404(ForumPost, pk=pk)
    if can_edit_owned(request.user, post) and request.method == 'POST': post.delete(); messages.success(request, 'Forum post deleted.')
    return redirect('forum')


@approved_required
@require_POST
def mark_best_answer(request, pk):
    answer = get_object_or_404(ForumAnswer, pk=pk)
    if answer.post.author == request.user or current_role(request.user) in ['staff','admin']:
        answer.post.answers.update(is_best_answer=False)
        answer.is_best_answer = True; answer.save(update_fields=['is_best_answer'])
        answer.post.is_resolved = True; answer.post.save(update_fields=['is_resolved'])
        messages.success(request, 'Best answer marked.')
    return redirect('forum_detail', pk=answer.post.pk)


def accepted_connection_exists(user1, user2):
    return ConnectionRequest.objects.filter(Q(sender=user1, receiver=user2, status='accepted') | Q(sender=user2, receiver=user1, status='accepted')).exists()


def get_or_create_private_room(user1, user2):
    room = ChatRoom.objects.filter(is_group=False, participants=user1).filter(participants=user2).annotate(member_count=Count('participants')).filter(member_count=2).first()
    if room:
        return room
    name1 = user1.get_full_name() or user1.username
    name2 = user2.get_full_name() or user2.username
    room = ChatRoom.objects.create(name=f'{name1} ↔ {name2}', is_group=False)
    room.participants.add(user1, user2)
    return room
@approved_required
@require_POST
def send_connection(request, username):
    receiver = get_object_or_404(User, username=username)
    if receiver == request.user:
        messages.info(request, 'You cannot connect with yourself.')
        return redirect('public_profile', username=username)
    existing = ConnectionRequest.objects.filter(Q(sender=request.user, receiver=receiver) | Q(sender=receiver, receiver=request.user)).order_by('-created_at').first()
    if existing and existing.status == 'accepted':
        room = get_or_create_private_room(request.user, receiver)
        return redirect(f'{reverse("chat")}?room={room.pk}')
    if existing and existing.status == 'pending':
        messages.info(request, 'Connection request is already pending. Chat opens after acceptance.')
        return redirect('public_profile', username=username)
    if existing and existing.status == 'rejected':
        existing.sender = request.user; existing.receiver = receiver; existing.status = 'pending'; existing.message = request.POST.get('message',''); existing.save()
    else:
        ConnectionRequest.objects.create(sender=request.user, receiver=receiver, message=request.POST.get('message',''))
    Notification.objects.create(target=receiver, title='New Connection Request', message=f'{request.user.get_full_name() or request.user.username} wants to connect. Accept it to start one-to-one chat.', link=reverse('connection_requests'))
    messages.success(request, 'Connection request sent. Chat will be enabled after alumni accepts it.')
    return redirect('public_profile', username=username)


@approved_required
def connection_requests(request):
    received = ConnectionRequest.objects.filter(receiver=request.user).order_by('-created_at')
    sent = ConnectionRequest.objects.filter(sender=request.user).order_by('-created_at')
    return render(request, 'portal/modules/connections.html', {'received': received, 'sent': sent})


@approved_required
@require_POST
def update_connection(request, pk, status):
    item = get_object_or_404(ConnectionRequest, pk=pk, receiver=request.user)
    if status in ['accepted','rejected']:
        item.status = status
        item.save(update_fields=['status'])
        if status == 'accepted':
            room = get_or_create_private_room(item.sender, item.receiver)
            chat_link = reverse('chat') + f'?room={room.pk}'
            Notification.objects.create(target=item.sender, title='Connection Accepted', message=f'{request.user.get_full_name() or request.user.username} accepted your request. You can chat now.', link=chat_link)
            messages.success(request, 'Connection accepted. One-to-one chat room created.')
        else:
            Notification.objects.create(target=item.sender, title='Connection Rejected', message=f'{request.user.get_full_name() or request.user.username} rejected your request.')
            messages.success(request, 'Connection request rejected.')
    return redirect('connection_requests')


@approved_required
def start_private_chat(request, username):
    other = get_object_or_404(User, username=username)
    if other == request.user:
        messages.info(request, 'You cannot chat with yourself.')
        return redirect('chat')
    if not accepted_connection_exists(request.user, other):
        messages.error(request, 'First send a connection request. Chat opens only after the other user accepts it.')
        return redirect('public_profile', username=username)
    room = get_or_create_private_room(request.user, other)
    return redirect(f'{reverse("chat")}?room={room.pk}')


@approved_required
def placement_progress_update(request):
    progress = PlacementProgress.objects.filter(student=request.user).first() or PlacementProgress(student=request.user)
    if request.method == 'POST':
        form = PlacementProgressForm(request.POST, instance=progress)
        if form.is_valid(): form.save(); messages.success(request, 'Placement progress updated.'); return redirect('student_dashboard')
    else: form = PlacementProgressForm(instance=progress)
    return render(request, 'portal/modules/form.html', {'form': form, 'title': 'Update Placement Readiness', 'button': 'Save Progress'})


@role_required('alumni','staff','admin')
def resume_review_add(request, pk):
    resume = get_object_or_404(ResumeUpload, pk=pk)
    if request.method == 'POST':
        form = ResumeReviewForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False); obj.resume = resume; obj.reviewer = request.user; obj.save()
            resume.score = max(resume.score, obj.score); resume.status = obj.get_status_display(); resume.save(update_fields=['score','status'])
            Notification.objects.create(target=resume.student, title='Resume Reviewed', message=f'Your resume got {obj.score}/100 from {request.user.get_full_name()}.', link=reverse('resume_review'))
            messages.success(request, 'Resume review submitted.')
            return redirect('resume_review')
    else:
        form = ResumeReviewForm()
    return render(request, 'portal/modules/form.html', {'form': form, 'title': 'Add Resume Review', 'button': 'Submit Review'})


@approved_required
def resume_review(request):
    analysis = None
    if request.method == 'POST':
        form = ResumeUploadForm(request.POST, request.FILES)
        if form.is_valid():
            obj = form.save(commit=False); obj.student = request.user
            analysis = score_resume_text(obj.resume_text)
            obj.score = analysis['score']; obj.status = analysis['status']; obj.save()
            messages.success(request, 'Resume uploaded and scored.')
            return redirect('resume_review')
    else:
        form = ResumeUploadForm()
    if current_role(request.user) in ['alumni','staff','admin']:
        resumes = ResumeUpload.objects.select_related('student','student__profile').order_by('-created_at')
    else:
        resumes = ResumeUpload.objects.filter(student=request.user).order_by('-created_at')
    return render(request, 'portal/modules/resume_review.html', {'form': form, 'resumes': resumes, 'analysis': analysis})


@approved_required
def chat(request):
    rooms = ChatRoom.objects.filter(participants=request.user).prefetch_related('participants')
    selected_id = request.GET.get('room')
    selected = rooms.filter(pk=selected_id).first() if selected_id else rooms.first()
    if request.method == 'POST' and selected:
        form = ChatMessageForm(request.POST, request.FILES)
        if form.is_valid() and (form.cleaned_data.get('body') or form.cleaned_data.get('file')):
            msg = Message.objects.create(room=selected, sender=request.user, body=form.cleaned_data.get('body',''), file=form.cleaned_data.get('file'))
            for p in selected.participants.exclude(id=request.user.id):
                Notification.objects.create(target=p, title=f"New message from {request.user.first_name or request.user.username}", message=msg.body[:50] if msg.body else 'Shared a file', link=f"{reverse('chat')}?room={selected.pk}")
            return redirect(f'{reverse("chat")}?room={selected.pk}')
    else:
        form = ChatMessageForm()
    return render(request, 'portal/modules/chat.html', {'rooms': rooms, 'selected': selected, 'form': form})


@approved_required
def chat_poll(request, room_id):
    room = get_object_or_404(ChatRoom, pk=room_id, participants=request.user)
    after = request.GET.get('after')
    messages_qs = room.messages.select_related('sender').order_by('created_at')
    if after:
        messages_qs = messages_qs.filter(id__gt=after)
    data = [{'id': m.id, 'sender': m.sender.get_full_name() or m.sender.username, 'mine': m.sender == request.user, 'body': m.body, 'file': m.file.url if m.file else '', 'created': m.created_at.strftime('%H:%M')} for m in messages_qs[:50]]
    return JsonResponse({'messages': data})


@require_POST
@approved_required
def chat_send_ajax(request, room_id):
    room = get_object_or_404(ChatRoom, pk=room_id, participants=request.user)
    body = request.POST.get('body','').strip()
    f = request.FILES.get('file')
    if not body and not f:
        return JsonResponse({'ok': False, 'error': 'Empty message'}, status=400)
    msg = Message.objects.create(room=room, sender=request.user, body=body, file=f)
    for p in room.participants.exclude(id=request.user.id):
        Notification.objects.create(target=p, title=f"New message from {request.user.first_name or request.user.username}", message=msg.body[:50] if msg.body else 'Shared a file', link=f"{reverse('chat')}?room={room.id}")
    return JsonResponse({'ok': True, 'id': msg.id})


@approved_required
def reports(request):
    company_rows = list(UserProfile.objects.filter(role='alumni').exclude(company='').values('company').annotate(total=Count('id')).order_by('-total')[:10])
    batch_rows = list(UserProfile.objects.exclude(batch__isnull=True).values('batch__name').annotate(total=Count('id')).order_by('batch__name'))
    skill_rows = list(Skill.objects.annotate(total=Count('userprofile')).order_by('-total')[:10].values('name','total'))
    mentorship_rows = list(MentorshipRequest.objects.values('status').annotate(total=Count('id')))
    data = {
        'students': UserProfile.objects.filter(role='student').count(),
        'alumni': UserProfile.objects.filter(role='alumni').count(),
        'staff': UserProfile.objects.filter(role='staff').count(),
        'jobs': Job.objects.count(),
        'applications': JobApplication.objects.count(),
        'mentorships': MentorshipRequest.objects.count(),
        'events': Event.objects.count(),
        'resources': Resource.objects.count(),
        'open_reports': ComplaintReport.objects.filter(status='open').count(),
    }
    charts = {'companies': company_rows, 'batches': batch_rows, 'skills': skill_rows, 'mentorships': mentorship_rows}
    return render(request, 'portal/modules/reports.html', {'data': data, 'charts_json': json.dumps(charts, default=str), 'charts': charts})


@role_required('staff','admin')
def export_csv(request, kind):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="alumnibridge_{kind}.csv"'
    writer = csv.writer(response)
    if kind == 'users':
        writer.writerow(['Name','Email','Role','Status','Department','Batch','Company','Role/Designation','Location'])
        for p in UserProfile.objects.select_related('user','department','batch'):
            writer.writerow([p.full_name, p.user.email, p.role, p.approval_status, p.department, p.batch, p.company, p.job_role or p.designation, p.location])
    elif kind == 'mentorships':
        writer.writerow(['Student','Mentor','Topic','Status','Date','Rating'])
        for m in MentorshipRequest.objects.select_related('student','mentor'):
            writer.writerow([m.student.get_full_name(), m.mentor.get_full_name(), m.topic, m.status, m.preferred_date, m.rating])
    elif kind == 'events':
        writer.writerow(['Event','Date','Registrations','Present'])
        for e in Event.objects.all():
            writer.writerow([e.title, e.date, e.registrations.count(), e.registrations.filter(attendance_status='present').count()])
    else:
        writer.writerow(['Unsupported export'])
    return response


@role_required('admin')
def admin_logs(request):
    logs = ActivityLog.objects.select_related('user').order_by('-created_at')
    login_logs = LoginLog.objects.select_related('user').order_by('-created_at')
    logs, logs_query = paginate_queryset(request, logs)
    login_logs, login_logs_query = paginate_queryset(request, login_logs)
    return render(request, 'portal/modules/admin_logs.html', {'logs': logs, 'login_logs': login_logs, 'page_query': logs_query, 'login_logs_query': login_logs_query})


@role_required('staff','admin')
def complaints_admin(request):
    items = ComplaintReport.objects.select_related('reporter','reported_user').order_by('-created_at')
    items, page_query = paginate_queryset(request, items)
    return render(request, 'portal/modules/complaints_admin.html', {'reports': items, 'page_query': page_query})


@role_required('staff','admin')
@require_POST
def complaint_status(request, pk, status):
    item = get_object_or_404(ComplaintReport, pk=pk)
    if status in dict(ComplaintReport.STATUS_CHOICES):
        item.status = status; item.save(update_fields=['status'])
        Notification.objects.create(target=item.reporter, title='Complaint Updated', message=f'Your report is now {status}.')
        messages.success(request, 'Complaint status updated.')
    return redirect('complaints_admin')


@role_required('admin')
def users_admin(request):
    role = request.GET.get('role','')
    status = request.GET.get('status','')
    q = request.GET.get('q','')
    profiles = UserProfile.objects.select_related('user','department','batch').order_by('-created_at')
    if role: profiles = profiles.filter(role=role)
    if status: profiles = profiles.filter(approval_status=status)
    if q: profiles = profiles.filter(Q(user__first_name__icontains=q)|Q(user__last_name__icontains=q)|Q(user__email__icontains=q)|Q(register_number__icontains=q))
    profiles, page_query = paginate_queryset(request, profiles)
    return render(request, 'portal/modules/users_admin.html', {'profiles': profiles, 'page_query': page_query, 'role': role, 'status': status, 'q': q})


@role_required('admin')
@require_POST
def user_status(request, pk, status):
    profile = get_object_or_404(UserProfile, pk=pk)
    if status in ['approved','verified','rejected','blocked']:
        profile.approval_status = status; profile.save(update_fields=['approval_status'])
        Notification.objects.create(target=profile.user, title='Account Status Updated', message=f'Your account status is now {status}.')
        portal_send_mail('AlumniBridge account status updated', f'Your account status is now {status}.', [profile.user.email])
        messages.success(request, f'{profile.full_name} marked as {status}.')
    return redirect('users_admin')


@role_required('admin')
def user_delete(request, pk):
    profile = get_object_or_404(UserProfile, pk=pk)
    if request.method == 'POST' and profile.role != 'admin':
        profile.user.delete(); messages.success(request, 'User deleted.')
    return redirect('users_admin')


@role_required('staff','admin')
def import_users_csv(request):
    import_summary = None
    if request.method == 'POST':
        form = CSVImportForm(request.POST, request.FILES)
        if form.is_valid():
            role = form.cleaned_data['role']
            raw = form.cleaned_data['csv_file'].read().decode('utf-8-sig')
            reader = csv.DictReader(io.StringIO(raw))
            required_fields = ['username', 'email', 'first_name', 'last_name']
            created = updated = skipped = 0
            errors = []
            rows = list(reader)
            if not rows:
                messages.error(request, 'CSV file is empty.')
                return render(request, 'portal/modules/import_users.html', {'form': form})
            # Check headers
            missing_headers = [f for f in required_fields if f not in (rows[0].keys() if rows else [])]
            if missing_headers:
                messages.error(request, f'CSV is missing required columns: {", ".join(missing_headers)}')
                return render(request, 'portal/modules/import_users.html', {'form': form})
            for i, row in enumerate(rows, start=2):
                username = (row.get('username') or '').strip()
                email = (row.get('email') or '').strip()
                if not username or not email:
                    errors.append(f'Row {i}: username and email are required.')
                    skipped += 1
                    continue
                if User.objects.filter(email__iexact=email).exclude(username=username).exists():
                    errors.append(f'Row {i}: email "{email}" already belongs to a different user.')
                    skipped += 1
                    continue
                user, is_new = User.objects.get_or_create(
                    username=username,
                    defaults={'email': email, 'first_name': row.get('first_name',''), 'last_name': row.get('last_name','')}
                )
                if is_new:
                    user.set_password('AlumniBridge@123')
                    user.save()
                    created += 1
                else:
                    user.email = email
                    user.first_name = row.get('first_name', user.first_name)
                    user.last_name = row.get('last_name', user.last_name)
                    user.save()
                    updated += 1
                profile, _ = UserProfile.objects.get_or_create(user=user)
                profile.role = role
                profile.approval_status = 'approved'
                profile.register_number = row.get('register_number', '')
                profile.phone = row.get('phone', '')
                profile.company = row.get('company', '')
                profile.job_role = row.get('job_role', '')
                profile.location = row.get('location', '')
                profile.save()
            import_summary = {'created': created, 'updated': updated, 'skipped': skipped, 'errors': errors}
            if created or updated:
                messages.success(request, f'CSV import done. Created: {created}, Updated: {updated}, Skipped: {skipped}. Default password for new users: AlumniBridge@123')
            else:
                messages.warning(request, f'CSV import completed but no users were created/updated. Skipped: {skipped}.')
    else:
        form = CSVImportForm()
    return render(request, 'portal/modules/import_users.html', {'form': form, 'import_summary': import_summary})


# safer status updater override with email
@role_required('staff','admin')
@require_POST
def approve_user(request, pk, status):
    profile = get_object_or_404(UserProfile, pk=pk)
    if status in ['approved','verified','rejected','blocked']:
        profile.approval_status = status
        if status in ['approved','verified'] and not profile.email_verified:
            # Staff can still approve; dashboard reminds user to verify.
            pass
        profile.save(update_fields=['approval_status'])
        Notification.objects.create(target=profile.user, title='Account Status Updated', message=f'Your account status is now {status}.')
        portal_send_mail('AlumniBridge account status updated', f'Hello {profile.full_name}, your AlumniBridge account status is now {status}.', [profile.user.email])
        messages.success(request, f'{profile.full_name} marked as {status}.')
    return redirect('approvals')


# role-lock old important pages by overriding with wrappers if they were not overridden above
# Note: names already defined above are final definitions used by URL resolver.


@require_POST
def chatbot_ask(request):
    """JSON endpoint for the AlumniBridge Assistant widget. Works for
    logged-out visitors (registration/login help) and logged-in users
    alike -- see portal/chatbot.py for the actual intent matching."""
    from . import chatbot as chatbot_engine
    message = (request.POST.get('message', '') or '').strip()
    if not message:
        return JsonResponse({'error': 'Message is required.', 'lang': 'en'}, status=400)
    if len(message) > 2000:
        return JsonResponse({'error': 'Message must be 2000 characters or fewer.', 'lang': 'en'}, status=400)
    lang = request.POST.get('lang', 'en') or 'en'
    if lang not in ('en', 'ta', 'tn'):
        lang = 'en'
    answer = chatbot_engine.reply(message, request=request, lang=lang)
    if isinstance(answer, dict):
        if 'lang' not in answer:
            answer['lang'] = lang
        return JsonResponse(answer)
    return JsonResponse({'reply': answer, 'lang': lang})


def service_worker(request):
    js = """
self.addEventListener('install', function(event) { self.skipWaiting(); });
self.addEventListener('activate', function(event) {
  event.waitUntil(caches.keys().then(function(keys) { return Promise.all(keys.map(function(key) { return caches.delete(key); })); }).then(function() { return self.registration.unregister(); }).then(function() { return self.clients.claim(); }));
});
self.addEventListener('fetch', function(event) { event.respondWith(fetch(event.request)); });
"""
    return HttpResponse(js, content_type='application/javascript')
