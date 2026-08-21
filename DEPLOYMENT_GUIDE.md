# AlumniBridge Deployment Guide

This project is a Django app.

## Best free demo option: PythonAnywhere

Use PythonAnywhere if you want the easiest free college demo with SQLite and uploaded media stored in your account.

### 1. Upload ZIP
Upload `AlumniBridge_COMPLETE.zip` to your PythonAnywhere Files area, usually `/home/YOUR_USERNAME/`.

### 2. Open Bash console
Run:

```bash
cd ~
unzip AlumniBridge_COMPLETE.zip
cd AlumniBridge_COMPLETE
python3.11 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py collectstatic --noinput
python manage.py check
```

If `python3.11` is not available, use the Python version available on your PythonAnywhere account, for example `python3.10`.

### 3. Create web app
PythonAnywhere dashboard -> Web -> Add a new web app -> Manual configuration -> select Python 3.x.

Set virtualenv path:

```text
/home/YOUR_USERNAME/AlumniBridge_COMPLETE/venv
```

### 4. Edit WSGI file
Replace the default WSGI content with this. Change `YOUR_USERNAME`.

```python
import os
import sys

path = '/home/YOUR_USERNAME/AlumniBridge_COMPLETE'
if path not in sys.path:
    sys.path.insert(0, path)

os.environ['DJANGO_SETTINGS_MODULE'] = 'alumni_bridge_project.settings'
os.environ['DEBUG'] = 'False'
os.environ['SECRET_KEY'] = 'change-this-to-any-long-random-secret-key'
os.environ['ALLOWED_HOSTS'] = 'YOUR_USERNAME.pythonanywhere.com'
os.environ['CSRF_TRUSTED_ORIGINS'] = 'https://YOUR_USERNAME.pythonanywhere.com'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

### 5. Static and media mappings
In PythonAnywhere Web tab -> Static files:

```text
/static/  -> /home/YOUR_USERNAME/AlumniBridge_COMPLETE/staticfiles
/media/   -> /home/YOUR_USERNAME/AlumniBridge_COMPLETE/media
```

### 6. Reload
Click Reload on the Web tab.

Open:

```text
https://YOUR_USERNAME.pythonanywhere.com/
```

Demo logins:

```text
Admin:   admin@alumnibridge.local / admin123
Staff:   staff@alumnibridge.local / staff123
Alumni:  arun@alumnibridge.local / alumni123
Student: student@alumnibridge.local / student123
```

---

## Render option

Use Render if you want GitHub-based deployment and HTTPS URL.

### 1. Push project to GitHub
Do not upload `venv` or `__pycache__`.

### 2. Create Postgres on Render
Create a Render Postgres database and copy the Internal Database URL.

### 3. Create Web Service
Connect your GitHub repository.

Build command:

```bash
./build.sh
```

Start command:

```bash
gunicorn alumni_bridge_project.wsgi:application
```

Environment variables:

```text
DEBUG=False
SECRET_KEY=change-this-to-any-long-random-secret-key
ALLOWED_HOSTS=.onrender.com,alumnibridge.onrender.com
CSRF_TRUSTED_ORIGINS=https://alumnibridge.onrender.com
DATABASE_URL=your-render-postgres-internal-url
```

If your Render service name is different, replace `alumnibridge.onrender.com` with your exact Render URL.

### Important Render note
Render free web services use an ephemeral filesystem. Uploaded local media files and SQLite databases will not persist across restarts/redeploys. Use Render Postgres for database persistence. For permanent uploaded profile images/resumes/certificates on Render, use Cloudinary/S3 or paid persistent disk.
