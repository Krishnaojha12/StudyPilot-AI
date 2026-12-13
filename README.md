# StudyPilot AI 📚

> An AI-powered adaptive study planner that helps students stay on track by reorganizing their study schedules when they fall behind.

**Hackathon:** Rack It Up 2026  
**Theme:** Student Life & Learning  
**Core Innovation:** Adaptive Study Recovery Engine

---

## 🚀 Overview

StudyPilot AI is an intelligent study-planning application designed to help students manage subjects, study plans, tasks, and academic deadlines.

Unlike traditional planners that only remind students about pending work, StudyPilot AI helps students recover from missed study sessions by generating an updated schedule based on their remaining tasks and available study time.

It also includes an AI Study Mentor that helps students understand concepts and get study-related guidance.

## ✨ Key Features

### 1. Student Authentication
- Student registration and login.
- Secure authentication using Supabase.
- Individual student profiles.
- User-specific data access.

### 2. Personalized Dashboard
- Overview of subjects and study plans.
- Task progress tracking.
- Upcoming tasks and deadlines.
- Personalized study workspace.

### 3. Subject Management
- Add and manage multiple subjects.
- Set examination dates.
- Edit and organize subject information.
- Archive or delete subjects.

### 4. Study Plan Management
- Create study plans.
- Organize study activities.
- Track plan progress.
- Activate, edit, archive, or delete plans.

### 5. Task Management
- Create tasks with deadlines.
- Track pending and completed tasks.
- Update or delete tasks.
- Monitor study progress.

### 6. Adaptive Study Recovery Engine ⭐

The core innovation of StudyPilot AI.

When students miss planned study activities, the recovery engine helps them reorganize their pending work.

**Workflow:**

1. Identify pending and missed tasks.
2. Review the selected study plan.
3. Consider available study time.
4. Generate a recovery preview.
5. Allow the student to review the proposed changes.
6. Apply the updated schedule after confirmation.

The recovery process uses deterministic Python logic rather than depending on an AI-generated scheduling decision.

### 7. AI Study Mentor
- AI-powered study assistance.
- Study-related explanations and guidance.
- Context-aware responses using student information.
- Conversation history.
- Persistent chat messages.
- Adaption API integration.

### 8. Secure Database
- Supabase PostgreSQL database.
- Row Level Security (RLS).
- Student-specific data isolation.
- Secure database access through Supabase authentication.

---

## 🛠️ Technology Stack

| Category | Technology |
|---|---|
| Frontend / UI | Streamlit |
| Programming Language | Python |
| Database | Supabase PostgreSQL |
| Authentication | Supabase Auth |
| AI Integration | Adaption API |
| Scheduling Engine | Pure-Python deterministic planner (`src/planner/recovery.py`) |
| Visualization | Streamlit metrics, progress bars and custom CSS theme |
| Configuration | python-dotenv |
| Version Control | Git and GitHub |

---

## 🏗️ Project Architecture

```text
StudyPilot-AI/
│
├── app.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
│
├── .streamlit/
│   └── config.toml
│
├── db/
│   ├── schema.sql
│   ├── policies.sql
│   ├── recovery_rpc.sql
│   └── seed.sql
│
└── src/
    ├── core/
    │   ├── auth_service.py
    │   ├── config.py
    │   └── supabase_client.py
    │
    ├── planner/
    │   └── recovery.py
    │
    ├── services/
    │   ├── analytics_service.py
    │   ├── mentor_service.py
    │   ├── plan_service.py
    │   ├── profile_service.py
    │   ├── recovery_service.py
    │   ├── study_session_service.py
    │   ├── subject_service.py
    │   └── task_service.py
    │
    └── mentor_ui.py
```

### Architecture Highlights

- **Core:** Authentication, configuration, and Supabase client management.
- **Services:** Business logic for profiles, subjects, plans, tasks, recovery, analytics, and AI mentoring.
- **Planner:** Scheduling and recovery logic.
- **Database:** SQL schema, security policies, recovery RPC, and optional demo data.
- **UI:** Streamlit application and AI Mentor interface.

---

## ⚙️ Installation and Setup

### Prerequisites

- Python 3.14.5 (development environment used for verification).
- Git.
- A Supabase project.
- Adaption API credentials for AI Mentor functionality.

### Step 1: Clone the repository

```bash
git clone https://github.com/Krishnaojha12/StudyPilot-AI.git
cd StudyPilot-AI
```

### Step 2: Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 4: Configure environment variables

Create your local `.env` file:

```powershell
Copy-Item .env.example .env
```

Open `.env` and configure the required credentials.

### Step 5: Configure Supabase

Run the SQL files in your Supabase SQL Editor in this order:

1. `db/schema.sql`
2. `db/policies.sql`
3. `db/recovery_rpc.sql`

`db/seed.sql` is optional and can be used for demo data.

Ensure Row Level Security is enabled and the required policies are configured.

### Step 6: Configure AI Mentor

Set the Adaption API configuration in your environment:

- `ADAPTION_ENABLED`
- `ADAPTION_BASE_URL`
- `ADAPTION_MODEL`
- `ADAPTION_API_KEY`

Keep API credentials private.

### Step 7: Run the application

```bash
streamlit run app.py
```

The application will open in your browser.

---

## 🔐 Environment Configuration

The application uses environment variables and Streamlit secrets for configuration.

| Variable | Purpose |
|---|---|
| `APP_ENV` | Application environment |
| `LOG_LEVEL` | Logging level |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_ANON_KEY` | Supabase anon / publishable key |
| `ADAPTION_ENABLED` | Enables or disables AI Mentor |
| `ADAPTION_BASE_URL` | Adaption API endpoint |
| `ADAPTION_MODEL` | AI model identifier |
| `ADAPTION_API_KEY` | Adaption API credential |

Never commit `.env` or real API credentials to GitHub.

---

## 🛡️ Security

StudyPilot AI uses multiple security measures:

- Supabase authentication for student accounts.
- Row Level Security policies for user-specific database access.
- Student-specific Supabase sessions.
- Environment-based secret management.
- Protection against exposing privileged service-role credentials.
- AI integration separated from the deterministic study recovery logic.

---

## 💡 What Makes StudyPilot AI Different?

Traditional study planners generally focus on creating schedules and reminding students about their pending work.

StudyPilot AI focuses on helping students recover when their original study schedule becomes difficult to follow.

Its Adaptive Study Recovery Engine provides a way to reorganize pending work instead of simply displaying missed deadlines.

The AI Study Mentor adds another layer of support by helping students with study-related questions.

---

## 🔮 Future Enhancements

Potential improvements include:

- Voice-based interaction.
- More advanced personalized study recommendations.
- Enhanced learning analytics.
- Additional progress visualizations.
- Improved mobile experience.
- More intelligent study-time recommendations.

---

## 🏁 Hackathon Project

**StudyPilot AI — Rack It Up 2026**

Built under the **Student Life & Learning** theme.

The goal is to make study planning more adaptive, practical, and student-focused.

---

## 👨‍💻 Getting Started

Clone the repository, configure your Supabase credentials, install the dependencies, and launch the Streamlit application.

**StudyPilot AI — Don't just plan your studies. Recover, adapt, and keep learning.**
