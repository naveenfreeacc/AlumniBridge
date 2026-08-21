from collections import Counter


RESUME_KEYWORDS = {
    'Programming': ['python', 'java', 'javascript', 'c', 'sql'],
    'Web': ['html', 'css', 'react', 'node', 'django', 'api'],
    'Database': ['mysql', 'mongodb', 'postgresql', 'sqlite'],
    'Tools': ['git', 'github', 'postman', 'docker', 'linux'],
    'Projects': ['project', 'deployed', 'dashboard', 'authentication', 'crud'],
    'Placement': ['internship', 'certification', 'achievement', 'problem solving', 'leetcode'],
}


def score_resume_text(text):
    text = (text or '').lower()
    matched = []
    total_keywords = sum(len(v) for v in RESUME_KEYWORDS.values())
    hit_count = 0
    for category, words in RESUME_KEYWORDS.items():
        for word in words:
            if word in text:
                hit_count += 1
                matched.append(word)
    score = min(100, 25 + int((hit_count / max(total_keywords, 1)) * 75))
    missing = []
    for category, words in RESUME_KEYWORDS.items():
        if not any(word in text for word in words):
            missing.append(category)
    status = 'Placement Ready' if score >= 80 else 'Good' if score >= 60 else 'Needs Improvement'
    suggestions = [
        'Add measurable project impact and GitHub links.',
        'Mention technology stack clearly in every project.',
        'Add internship, certifications, and problem-solving profiles.',
        'Keep the resume one page and ATS friendly.',
    ]
    if missing:
        suggestions.insert(0, 'Improve these sections: ' + ', '.join(missing))
    return {'score': score, 'matched': matched, 'missing': missing, 'status': status, 'suggestions': suggestions}


def career_roadmap(role, current_level='beginner', target_days='90'):
    role_map = {
        'fullstack': ['HTML/CSS/JS', 'React', 'Node or Django', 'Database', 'REST API', 'Authentication', 'Deployment'],
        'data_analyst': ['Excel', 'SQL', 'Python', 'Pandas', 'Power BI', 'Statistics', 'Dashboard Project'],
        'qa': ['Manual Testing', 'Test Cases', 'Selenium', 'API Testing', 'SQL', 'Git', 'Automation Framework'],
        'cloud': ['Linux', 'Networking', 'AWS Basics', 'EC2/S3/IAM', 'Docker', 'CI/CD', 'Cloud Project'],
        'aiml': ['Python', 'Numpy/Pandas', 'ML Algorithms', 'Model Evaluation', 'Flask/Django API', 'Deployment'],
        'java_backend': ['Core Java', 'OOP', 'JDBC', 'Spring Boot', 'SQL', 'REST API', 'Microservice Basics'],
    }
    topics = role_map.get(role, role_map['fullstack'])
    days = int(target_days)
    chunk = max(days // max(len(topics), 1), 1)
    plan = []
    start = 1
    for topic in topics:
        end = min(start + chunk - 1, days)
        plan.append({'range': f'Day {start}-{end}', 'topic': topic, 'task': f'Learn {topic}, practice basics, and add one mini output to GitHub.'})
        start = end + 1
        if start > days:
            break
    plan.append({'range': f'Final {min(7, days)} days', 'topic': 'Interview + Project Polish', 'task': 'Revise fundamentals, prepare self-intro, update resume, and do mock interviews.'})
    return plan


def recommend_alumni(student_profile, alumni_profiles, limit=6):
    student_skills = set(s.name.lower() for s in student_profile.skills.all()) if student_profile else set()
    scored = []
    for alumni in alumni_profiles:
        score = 0
        reasons = []
        alumni_skills = set(s.name.lower() for s in alumni.skills.all())
        common = student_skills & alumni_skills
        if common:
            score += len(common) * 20
            reasons.append('skill match: ' + ', '.join(sorted(common)))
        if alumni.available_for_mentorship:
            score += 25
            reasons.append('available for mentorship')
        if alumni.referral_available:
            score += 15
            reasons.append('referral available')
        if student_profile and alumni.department_id == student_profile.department_id:
            score += 10
            reasons.append('same department')
        score += int(alumni.mentor_rating * 5)
        scored.append((score, alumni, reasons or ['active alumni profile']))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [{'score': s, 'profile': p, 'reasons': r} for s, p, r in scored[:limit]]


def company_counts(alumni_profiles):
    companies = [p.company for p in alumni_profiles if p.company]
    return Counter(companies).most_common()


# --- Shared file-upload validation ---------------------------------------
# Every FileField in models.py that accepts user uploads (photos, resumes,
# posters, certificates, resources, chat attachments, achievement images)
# previously had no type or size check at all -- anything of any size
# could be uploaded. These validators are attached directly on the model
# fields (see models.py) so the check runs on every save path (admin,
# forms, or code), not just wherever a ModelForm happens to be used.
import os
from django.core.exceptions import ValidationError

IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
DOCUMENT_EXTENSIONS = {'.pdf', '.doc', '.docx'}
RESOURCE_EXTENSIONS = DOCUMENT_EXTENSIONS | {'.ppt', '.pptx', '.zip', '.txt'}
CHAT_ATTACHMENT_EXTENSIONS = IMAGE_EXTENSIONS | DOCUMENT_EXTENSIONS


def _validate_upload(value, allowed_extensions, label, max_mb):
    ext = os.path.splitext(getattr(value, 'name', '') or '')[1].lower()
    if ext not in allowed_extensions:
        raise ValidationError(
            f'Unsupported {label} file type "{ext or "unknown"}". Allowed: {", ".join(sorted(allowed_extensions))}.'
        )
    size = getattr(value, 'size', None)
    max_bytes = max_mb * 1024 * 1024
    if size and size > max_bytes:
        raise ValidationError(f'{label.capitalize()} file is too large ({size // 1024} KB). Maximum allowed is {max_mb} MB.')


def validate_image_upload(value):
    _validate_upload(value, IMAGE_EXTENSIONS, 'image', max_mb=5)
    try:
        from PIL import Image
        image = Image.open(value)
        image.verify()
        value.seek(0)
    except Exception as exc:
        raise ValidationError('The uploaded image is invalid or unreadable.') from exc


def validate_document_upload(value):
    _validate_upload(value, DOCUMENT_EXTENSIONS, 'document', max_mb=10)


def validate_resource_upload(value):
    _validate_upload(value, RESOURCE_EXTENSIONS, 'resource', max_mb=15)


def validate_chat_attachment(value):
    _validate_upload(value, CHAT_ATTACHMENT_EXTENSIONS, 'attachment', max_mb=10)
