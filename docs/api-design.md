# API Design Draft

This project currently uses Django server-rendered pages. If converted to REST API, endpoints can be:

```text
POST /api/auth/register/
POST /api/auth/login/
GET  /api/profile/me/
PUT  /api/profile/me/
GET  /api/alumni/?skill=&company=&q=
POST /api/mentorship/
PATCH /api/mentorship/{id}/status/
GET  /api/jobs/
POST /api/jobs/
POST /api/jobs/{id}/apply/
POST /api/referrals/
GET  /api/events/
POST /api/events/{id}/register/
GET  /api/resources/
POST /api/forum/
POST /api/forum/{id}/answers/
GET  /api/notifications/
POST /api/resume-score/
POST /api/career-roadmap/
GET  /api/reports/summary/
```
