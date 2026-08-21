# AlumniBridge Backend API Design

## Authentication
- POST /api/auth/register
- POST /api/auth/login
- POST /api/auth/forgot-password
- POST /api/auth/verify-email

## Users
- GET /api/users/me
- PUT /api/users/me
- GET /api/admin/users
- PUT /api/admin/users/:id/status

## Alumni
- GET /api/alumni?skill=&company=&batch=&location=
- GET /api/alumni/:id
- POST /api/alumni/:id/connect
- POST /api/alumni/:id/mentorship-request

## Mentorship
- GET /api/mentorship/my-requests
- POST /api/mentorship
- PUT /api/mentorship/:id/status
- POST /api/mentorship/:id/feedback

## Jobs and Referrals
- GET /api/jobs
- POST /api/jobs
- POST /api/jobs/:id/apply
- POST /api/jobs/:id/referral-request
- PUT /api/jobs/:id/status

## Events
- GET /api/events
- POST /api/events
- POST /api/events/:id/register
- POST /api/events/:id/attendance
- GET /api/events/:id/certificate

## Resources
- GET /api/resources
- POST /api/resources/upload
- DELETE /api/resources/:id

## Forum
- GET /api/forum/posts
- POST /api/forum/posts
- POST /api/forum/posts/:id/answers
- PUT /api/forum/answers/:id/best

## Reports
- GET /api/admin/reports/users.xlsx
- GET /api/admin/reports/mentorship.pdf
- GET /api/admin/reports/placement.pdf
