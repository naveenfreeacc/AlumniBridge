# Diagrams

## Use Case Diagram Mermaid

```mermaid
flowchart LR
Student --> Login
Alumni --> Login
Staff --> Login
Admin --> Login
Student --> AlumniDirectory
Student --> Mentorship
Student --> Jobs
Student --> Events
Student --> Resources
Student --> Forum
Student --> ResumeReview
Alumni --> Mentorship
Alumni --> Jobs
Alumni --> ResumeReview
Staff --> Announcements
Staff --> Events
Staff --> Resources
Staff --> Approvals
Admin --> Approvals
Admin --> Reports
Admin --> Users
```

## ER Diagram Mermaid

```mermaid
erDiagram
User ||--|| UserProfile : has
Department ||--o{ UserProfile : owns
Batch ||--o{ UserProfile : groups
User ||--o{ MentorshipRequest : student
User ||--o{ MentorshipRequest : mentor
Job ||--o{ JobApplication : receives
Job ||--o{ ReferralRequest : has
Event ||--o{ EventRegistration : has
ForumPost ||--o{ ForumAnswer : has
ChatRoom ||--o{ Message : contains
ResumeUpload ||--o{ ResumeReview : reviewed
```
