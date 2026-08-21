-- AlumniBridge Database Schema Draft

CREATE TABLE users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(160) UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,
  role VARCHAR(20) CHECK(role IN ('student','alumni','staff','admin')) NOT NULL,
  status VARCHAR(20) DEFAULT 'pending',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE student_profiles (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  register_number VARCHAR(40),
  department VARCHAR(80),
  batch VARCHAR(20),
  semester VARCHAR(20),
  skills TEXT,
  resume_url TEXT,
  placement_readiness INTEGER DEFAULT 0,
  FOREIGN KEY(user_id) REFERENCES users(id)
);

CREATE TABLE alumni_profiles (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  passed_out_year VARCHAR(10),
  company VARCHAR(120),
  job_role VARCHAR(120),
  experience VARCHAR(40),
  location VARCHAR(100),
  skills TEXT,
  available_for_mentorship BOOLEAN DEFAULT 1,
  referral_available BOOLEAN DEFAULT 0,
  verified BOOLEAN DEFAULT 0,
  FOREIGN KEY(user_id) REFERENCES users(id)
);

CREATE TABLE staff_profiles (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  designation VARCHAR(120),
  qualification VARCHAR(120),
  subject_handled TEXT,
  office_hours VARCHAR(100),
  research_area TEXT,
  FOREIGN KEY(user_id) REFERENCES users(id)
);

CREATE TABLE mentorship_requests (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  student_id INTEGER NOT NULL,
  mentor_id INTEGER NOT NULL,
  topic VARCHAR(120),
  requested_time DATETIME,
  meeting_link TEXT,
  status VARCHAR(20) DEFAULT 'pending',
  feedback TEXT,
  rating INTEGER,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE jobs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  posted_by INTEGER NOT NULL,
  title VARCHAR(160),
  company VARCHAR(120),
  job_type VARCHAR(50),
  location VARCHAR(100),
  ctc VARCHAR(60),
  skills_required TEXT,
  eligibility TEXT,
  apply_link TEXT,
  status VARCHAR(20) DEFAULT 'open',
  verified BOOLEAN DEFAULT 0,
  last_date DATE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE job_applications (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  job_id INTEGER NOT NULL,
  student_id INTEGER NOT NULL,
  resume_url TEXT,
  status VARCHAR(30) DEFAULT 'applied',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE referrals (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  job_id INTEGER NOT NULL,
  student_id INTEGER NOT NULL,
  alumni_id INTEGER NOT NULL,
  message TEXT,
  status VARCHAR(20) DEFAULT 'pending'
);

CREATE TABLE events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title VARCHAR(160),
  description TEXT,
  event_date DATETIME,
  venue VARCHAR(160),
  online_link TEXT,
  speaker_name VARCHAR(120),
  poster_url TEXT,
  created_by INTEGER,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE event_registrations (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  event_id INTEGER NOT NULL,
  user_id INTEGER NOT NULL,
  attendance_status VARCHAR(20) DEFAULT 'registered',
  certificate_url TEXT
);

CREATE TABLE announcements (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title VARCHAR(160),
  message TEXT,
  priority VARCHAR(20) DEFAULT 'normal',
  created_by INTEGER,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE resources (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title VARCHAR(160),
  subject VARCHAR(100),
  semester VARCHAR(40),
  file_type VARCHAR(30),
  file_url TEXT,
  uploaded_by INTEGER,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE forum_posts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER,
  category VARCHAR(80),
  title VARCHAR(180),
  body TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE forum_answers (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  post_id INTEGER,
  user_id INTEGER,
  answer TEXT,
  is_best_answer BOOLEAN DEFAULT 0,
  upvotes INTEGER DEFAULT 0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE notifications (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER,
  title VARCHAR(160),
  message TEXT,
  is_read BOOLEAN DEFAULT 0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE mock_interviews (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  student_id INTEGER,
  interviewer_id INTEGER,
  interview_type VARCHAR(80),
  scheduled_time DATETIME,
  score INTEGER,
  feedback TEXT,
  status VARCHAR(20) DEFAULT 'booked'
);

CREATE TABLE resume_reviews (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  student_id INTEGER,
  reviewer_id INTEGER,
  resume_url TEXT,
  score INTEGER,
  comments TEXT,
  status VARCHAR(30) DEFAULT 'needs_improvement'
);
