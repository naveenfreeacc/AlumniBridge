# AlumniBridge GitHub Upload Steps

## 1. Create repository
Go to GitHub → New repository → Repository name: `AlumniBridge` → Create repository.

## 2. Upload using Git commands
Open terminal inside the extracted `AlumniBridge_GitHub_READY` folder.

```bash
git init
git add .
git commit -m "Initial commit - AlumniBridge final project"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/AlumniBridge.git
git push -u origin main
```

Replace `YOUR_USERNAME` with your GitHub username.

## 3. After cloning
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

## Demo logins
Admin: admin@alumnibridge.local / admin123
Staff: staff@alumnibridge.local / staff123
Alumni: arun@alumnibridge.local / alumni123
Student: student@alumnibridge.local / student123
