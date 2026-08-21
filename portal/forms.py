import re
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import (
    Announcement, ComplaintReport, Event, ForumAnswer, ForumPost, Job, MentorshipRequest,
    MockInterview, ReferralRequest, Resource, ResumeReview, ResumeUpload, UserProfile, PlacementProgress
)


class RegisterForm(UserCreationForm):
    ROLE_CHOICES = [('student', 'Student'), ('alumni', 'Passed-out Senior / Alumni'), ('staff', 'Staff')]
    first_name = forms.CharField(max_length=80, label='First name')
    last_name = forms.CharField(max_length=80, required=False, label='Last name')
    username = forms.CharField(max_length=150, required=False, label='Login ID / Username (optional)', help_text='Leave empty. AlumniBridge creates a unique username from roll number or email. Same names are allowed.')
    email = forms.EmailField(label='Email ID')
    role = forms.ChoiceField(choices=ROLE_CHOICES)
    register_number = forms.CharField(max_length=50, required=False, label='Register number / Roll number')
    phone = forms.CharField(max_length=20, required=False)

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'email', 'role', 'register_number', 'phone', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].help_text = 'Minimum 4 characters only.'
        self.fields['password2'].help_text = 'Enter the same password again.'
        self.fields['password1'].widget.attrs.update({'minlength': '4'})
        self.fields['password2'].widget.attrs.update({'minlength': '4'})

    def _base_username(self, value):
        value = (value or '').strip().lower()
        value = re.sub(r'[^a-z0-9_@.+-]+', '', value)
        value = value.replace('@', '_').replace('.', '_')[:120].strip('_')
        return value or 'user'

    def _unique_username(self, cleaned_data):
        base = cleaned_data.get('username') or cleaned_data.get('register_number') or (cleaned_data.get('email') or '').split('@')[0] or cleaned_data.get('first_name') or 'user'
        base = self._base_username(base)
        candidate = base
        i = 1
        while User.objects.filter(username__iexact=candidate).exists():
            i += 1
            candidate = f'{base}_{i}'[:150]
        return candidate

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('This email ID is already registered. Please login using this email ID or use another email.')
        return email

    def clean_register_number(self):
        reg = (self.cleaned_data.get('register_number') or '').strip().upper()
        if reg and UserProfile.objects.filter(register_number__iexact=reg).exists():
            raise forms.ValidationError('This register/roll number is already registered. Please login using this roll number.')
        return reg

    def clean(self):
        cleaned = super().clean()
        username = self._unique_username(cleaned)
        cleaned['username'] = username
        self.instance.username = username
        return cleaned


class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=80)
    last_name = forms.CharField(max_length=80, required=False)
    email = forms.EmailField()

    class Meta:
        model = UserProfile
        fields = [
            'department','batch','register_number','phone','location','languages','bio','photo','cover_image','resume','linkedin','github','portfolio','skills',
            'current_work_status','company','job_role','experience_years','passed_out_year','available_for_mentorship','referral_available',
            'designation','qualification','subject_handled','office_hours','research_area'
        ]
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4}),
            'skills': forms.CheckboxSelectMultiple,
        }


class MentorshipRequestForm(forms.ModelForm):
    class Meta:
        model = MentorshipRequest
        fields = ['mentor', 'topic', 'preferred_date', 'preferred_time', 'notes']
        widgets = {'preferred_date': forms.DateInput(attrs={'type': 'date'}), 'preferred_time': forms.TimeInput(attrs={'type': 'time'}), 'notes': forms.Textarea(attrs={'rows': 3})}


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = ['title','company','job_type','location','ctc','skills_required','eligibility','description','apply_link','last_date','status']
        widgets = {'last_date': forms.DateInput(attrs={'type': 'date'}), 'description': forms.Textarea(attrs={'rows': 4}), 'eligibility': forms.Textarea(attrs={'rows': 3})}


class JobApplyForm(forms.Form):
    cover_note = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), required=False)
    resume = forms.FileField(required=False)


class ReferralRequestForm(forms.ModelForm):
    class Meta:
        model = ReferralRequest
        fields = ['job', 'alumni', 'message']
        widgets = {'message': forms.Textarea(attrs={'rows': 3})}


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ['title','event_type','description','speaker_name','speaker_profile','date','start_time','end_time','venue','online_link','poster','is_published']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
            'description': forms.Textarea(attrs={'rows': 4}),
            'speaker_profile': forms.Textarea(attrs={'rows': 3}),
        }


class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ['title','body','priority','target_role']
        widgets = {'body': forms.Textarea(attrs={'rows': 4})}


class ResourceForm(forms.ModelForm):
    class Meta:
        model = Resource
        fields = ['title','resource_type','subject','semester','description','file']
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}


class ForumPostForm(forms.ModelForm):
    class Meta:
        model = ForumPost
        fields = ['title','body','category']
        widgets = {'body': forms.Textarea(attrs={'rows': 5})}


class ForumAnswerForm(forms.ModelForm):
    class Meta:
        model = ForumAnswer
        fields = ['body']
        widgets = {'body': forms.Textarea(attrs={'rows': 3})}


class ResumeUploadForm(forms.ModelForm):
    class Meta:
        model = ResumeUpload
        fields = ['title', 'file', 'resume_text']
        widgets = {'resume_text': forms.Textarea(attrs={'rows': 8, 'placeholder': 'Paste resume text here for instant score analysis'})}


class ResumeReviewForm(forms.ModelForm):
    class Meta:
        model = ResumeReview
        fields = ['comments','score','status']
        widgets = {'comments': forms.Textarea(attrs={'rows': 4})}


class MockInterviewForm(forms.ModelForm):
    class Meta:
        model = MockInterview
        fields = ['interviewer','interview_type','scheduled_date','scheduled_time','meeting_link']
        widgets = {'scheduled_date': forms.DateInput(attrs={'type': 'date'}), 'scheduled_time': forms.TimeInput(attrs={'type': 'time'})}


class ComplaintReportForm(forms.ModelForm):
    class Meta:
        model = ComplaintReport
        fields = ['reported_user','subject','description']
        widgets = {'description': forms.Textarea(attrs={'rows': 4})}


class CareerRoadmapForm(forms.Form):
    role = forms.ChoiceField(choices=[
        ('fullstack','Full Stack Developer'),
        ('data_analyst','Data Analyst'),
        ('qa','QA Automation Engineer'),
        ('cloud','Cloud Engineer'),
        ('aiml','AI / ML Engineer'),
        ('java_backend','Java Backend Developer'),
    ])
    current_level = forms.ChoiceField(choices=[('beginner','Beginner'),('intermediate','Intermediate'),('advanced','Advanced')])
    target_days = forms.ChoiceField(choices=[('30','30 Days'),('60','60 Days'),('90','90 Days')])


class PlacementProgressForm(forms.ModelForm):
    class Meta:
        model = PlacementProgress
        fields = ['aptitude','dsa','dbms','os','cn','oop','sql','resume','mock_interview']
        widgets = {field: forms.NumberInput(attrs={'min': 0, 'max': 100}) for field in fields}


class ChatMessageForm(forms.Form):
    body = forms.CharField(widget=forms.TextInput(attrs={'placeholder': 'Type a message...', 'autocomplete': 'off'}), required=False)
    file = forms.FileField(required=False)


class CSVImportForm(forms.Form):
    role = forms.ChoiceField(choices=[('student','Students'),('alumni','Alumni'),('staff','Staff')])
    csv_file = forms.FileField(help_text='CSV columns: username,email,first_name,last_name,register_number,phone,batch,company,job_role,location')
