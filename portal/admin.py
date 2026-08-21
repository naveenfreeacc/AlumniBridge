from django.contrib import admin
from .models import *


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'role', 'approval_status', 'department', 'batch', 'current_work_status', 'company', 'job_role', 'available_for_mentorship')
    list_filter = ('role', 'approval_status', 'department', 'current_work_status', 'available_for_mentorship', 'referral_available')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'user__email', 'company', 'job_role', 'register_number')


for model in [
    Department, Batch, Skill, ConnectionRequest, MentorSlot, MentorshipRequest, Job, JobApplication,
    ReferralRequest, Event, EventRegistration, EventCertificate, Announcement, Resource, ForumPost,
    ForumAnswer, ChatRoom, Message, Notification, ResumeUpload, ResumeReview, MockInterview,
    Achievement, CompanyNetwork, PlacementProgress, ComplaintReport, ActivityLog, LoginLog, SiteSetting, EmailVerificationToken
]:
    try:
        admin.site.register(model)
    except admin.sites.AlreadyRegistered:
        pass
