# Database Design Summary

Main entities:

```text
Department
Batch
Skill
UserProfile
ConnectionRequest
MentorSlot
MentorshipRequest
Job
JobApplication
ReferralRequest
Event
EventRegistration
EventCertificate
Announcement
Resource
ForumPost
ForumAnswer
ChatRoom
Message
Notification
ResumeUpload
ResumeReview
MockInterview
Achievement
CompanyNetwork
PlacementProgress
ComplaintReport
ActivityLog
LoginLog
SiteSetting
```

Relationships:

- User has one UserProfile
- UserProfile belongs to Department and Batch
- UserProfile has many Skills
- Student sends MentorshipRequest to Alumni/Staff
- Alumni/Staff posts Jobs
- Student applies to Job
- Student requests Referral from Alumni
- Staff/Admin creates Events, Announcements and Resources
- Users register for Events
- ForumPost has many ForumAnswers
- ChatRoom has many Messages and participants
- ResumeUpload has many ResumeReviews
- Student has one PlacementProgress
