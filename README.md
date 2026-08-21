# AlumniBridge

**AlumniBridge: A Smart Department Networking Platform for Students, Alumni and Faculty Collaboration**

This upgraded folder contains a premium static demo plus a real Django full-stack project scaffold with database models, role-based pages, dashboards, approval flow, jobs/referrals, mentorship, events, resources, forum, chat, resume review, mock interview, reports, notifications, QR/digital profile concept, and AI-like local recommendation/score utilities.

For production, set `SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS`, and `CSRF_TRUSTED_ORIGINS` in the deployment environment. The Render build runs migrations and static collection only; demo data is created manually with `python manage.py seed_demo` when needed.

## Best Run Steps

```bash
cd AlumniBridge_COMPLETE
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
# source venv/bin/activate

pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open:

```text
http://127.0.0.1:8000/
```

## Demo Logins After Seed

```text
Admin:  admin@alumnibridge.local / admin123
Staff:  staff@alumnibridge.local / staff123
Alumni: arun@alumnibridge.local / alumni123
Student: student@alumnibridge.local / student123
```

## Folder Map

```text
AlumniBridge_COMPLETE/
├── alumni_bridge_project/      # Django project settings
├── portal/                     # Main app: models, forms, views, urls, admin, seed data
├── templates/portal/           # Premium HTML templates
├── static/portal/              # CSS, JS, logo
├── media/                      # Uploaded files
├── docs/                       # Plan, schema, API, diagrams, checklist
├── static_demo_original/       # Your earlier static premium demo backup
├── manage.py
├── requirements.txt
└── README.md
```

## What Is Fully Added

- Real Django project structure
- Role based login/register redirection
- Student, Alumni, Staff, Admin dashboards
- Approval statuses: Pending / Approved / Rejected / Blocked / Verified
- User profiles with department, batch, skills, company, staff fields
- Alumni directory with smart filters
- Student/staff directories
- Mentorship request and mentor slot concepts
- Jobs, applications, referral requests
- Events, registrations, attendance, certificates concept
- Announcements and resources
- Discussion forum and answer system
- Chat room and messages model
- Resume upload/review and local resume scoring
- Mock interview booking and feedback fields
- Achievements and company network
- Notifications and reports
- Complaint/report and activity log models
- Placement readiness tracker
- Premium responsive UI
- Dark/light mode
- Sample seed data

## Notes

This is built as a college-final-year-ready base. You can present the static demo screenshots and also run the Django app for working features. For deployment, use Render, Railway, PythonAnywhere, or any VPS that supports Django.


## FINAL REQUIRED UPGRADE

The project now includes strict role security, CRUD modules, QR digital ID, certificate PDF download, email verification, forgot password templates, admin logs, complaints, CSV import/export, analytics chart data, AJAX chat, deployment files, and test cases.

### Extra setup for final features

```bash
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py seed_demo
python manage.py test
python manage.py runserver
```

### CSV import sample columns

```csv
username,email,first_name,last_name,register_number,phone,batch,company,job_role,location
```

### Production deployment

Use `.env.example`, set `DEBUG=False`, set `SECRET_KEY`, configure `ALLOWED_HOSTS`, and deploy with `Procfile` or `render.yaml`.


## GitHub Upload Steps

1. Create a new GitHub repository named `AlumniBridge`.
2. Extract this folder on your computer.
3. Open terminal inside this folder and run:

```bash
git init
git add .
git commit -m "Initial commit - AlumniBridge final project"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/AlumniBridge.git
git push -u origin main
```

4. Do not upload `.env`, `venv/`, `db.sqlite3`, `staticfiles/`, or user uploaded media files. They are already ignored in `.gitignore`.
5. Anyone cloning the project can run:

```bash
python -m venv venv
# Windows: venv\Scripts\activate
# Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```
