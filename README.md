# CCCUP XL — External Registration System (Archive)

## Overview
CCCUP XL is a web-based registration platform developed for CC CUP, a prestigious large-scale student competition hosted by SMA Kolese Kanisius Jakarta.

The system was designed to handle complex registration workflows for over 20 different competitions, ranging from sports (Mini Soccer, Basketball, Volleyball) to arts (Modern Dance, Band, Digital Painting) and academic/hobbyists (English Debate, Cubing, Chess). It provides a centralized hub for external schools and participants to manage their team data, upload required documents, and track their registration status in real-time.

---

## ⚠️ Repository Status
This repository serves as an **archival version** of the project.

The original development repository (including full commit history) is no longer available.  
This repo was recreated to document the system architecture, implementation, and key learnings from the registration service deployment.

---

## Project Scale
- 🎭 **20+ Competition Categories** (Sports, Arts, Academics)
- 🏫 **Hundreds of Participating Schools**
- ☁️ **Cloud-Native Document Storage** (Cloudinary integration)
- 📊 **Dynamic Requirements** (Intake forms tailored to each sport's rules)
- 📅 **Live Deployment** (Heroku-based production environment)

---

## Features
- **Dynamic Registration Dashboard**: A personalized hub for participants to manage multiple competition entries.
- **Intelligent Intake Forms**: Automatically adapts fields (weight/height for martial arts, roles for short movies, instrument list for bands) based on competition metadata.
- **Document Management System**: Secure PDF and image uploads for student IDs, birth certificates, and parent consent forms.
- **Real-time Status Tracking**: Users can monitor their progress through multiple stages: `PENDING` → `SUBMITTED` → `REVIEWED` → `ACCEPTED` / `OUT OF QUOTA`.
- **Admin Management Panel**: Centralized control for the committee to review submissions, manage quotas, and verify payments.
- **Quota Management**: Handles complex selective quotas and first-come-first-served logic.

---

## Tech Stack
**Backend**
- Python / Flask (Main Application)
- SQLAlchemy (ORM)
- Flask-Migrate (Database migrations)

**Frontend**
- HTML5 (Semantic Structure)
- Jinja2 (Templating engine)
- Vanilla CSS / Javascript
- Cloudinary Upload Widget (Client-side integration)

**Database**
- PostgreSQL (Heroku Postgres)

**Infrastructure**
- Heroku (Hosting & Dynos)
- Cloudinary (Media & Document Storage)

---

## System Design (Core Flow)
Participant → Flask App → PostgreSQL (Metadata & Status) → Cloudinary (Documents)

- **Authentication**: Custom session-based authentication with role separation (User, Admin, Superadmin).
- **Metadata-Driven**: Competition rules, quotas, and required fields are defined in a centralized configuration, allowing for rapid adjustments without code changes.

---

## Security & Reliability Notes

### Document Handling & Reliability
During live deployment, the system faced challenges with high-resolution image uploads and potential timeouts.

**Implementation Fixes:**
- **Cloudinary Integration**: Moved file handling to Cloudinary to offload processing from the main server.
- **Request Optimization**: Implemented specific error handling for `RequestEntityTooLarge` (limit 10MB) and optimized server timeouts during concurrent uploads.

---

### Quota Integrity
In high-demand categories (e.g., Mini Soccer SMA), race conditions for the last available slots were a priority.

**Implementation:**
- Implemented logic to handle "Out of Quota" states gracefully.
- Dynamic status mapping to keep users informed if they were on a waiting list or if the competition was full.

---

### Session Control
- JWT-like session handling to maintain user state.
- Strict route protection via custom decorators (`admin_required_view`, `regis_login_required`).

---

## Lessons Learned
- **Metadata Flexibility**: Using a metadata-driven approach for competition rules saved significant development time when rules changed mid-process.
- **Cloud Loading**: Offloading file storage to Cloudinary was essential for maintaining performance on Heroku's ephemeral filesystem.
- **Status Communication**: Clear, granular status updates (e.g., "Waiting for Payment" vs "Reviewed") significantly reduced user support inquiries.
- **Frontend Validation**: Robust client-side validation paired with strict backend checks is critical for complex multi-member forms.


## Credits
Developed by the Digital Infrastructure Team — CC CUP

Special mention:
- Aric Hartono (Quality Assurance & Bug Testing)
