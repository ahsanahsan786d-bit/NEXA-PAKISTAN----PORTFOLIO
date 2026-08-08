"""
Seed the database with an admin account and Muhammad Ahsan Tanveer's real
portfolio content, so the site isn't empty on first run.

Usage:
    cd backend
    python seed.py
Re-running is safe — it upserts the profile/admin and skips projects/
certificates/experience rows that already exist (matched by unique fields).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from app import create_app
from app.db import get_db, init_db
from app.utils.security import hash_password


def run():
    app = create_app()
    with app.app_context():
        db = get_db()

        # --- Admin user ---
        admin_email = app.config["ADMIN_EMAIL"]
        admin_password = app.config["ADMIN_PASSWORD"]
        existing_admin = db.execute("SELECT id FROM admin_users WHERE email = ?", (admin_email,)).fetchone()
        if not existing_admin:
            db.execute(
                "INSERT INTO admin_users (email, password_hash, name) VALUES (?, ?, ?)",
                (admin_email, hash_password(admin_password), "Muhammad Ahsan Tanveer"),
            )
            print(f"[seed] created admin user: {admin_email}")
        else:
            print(f"[seed] admin user already exists: {admin_email}")

        # --- Profile (singleton) ---
        db.execute(
            """
            INSERT INTO profile (id, full_name, role_title, tagline, bio, location, email,
                                  linkedin_url, github_url, avatar_url, years_experience,
                                  available_for_work, updated_at)
            VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, datetime('now'))
            ON CONFLICT(id) DO UPDATE SET
                full_name=excluded.full_name, role_title=excluded.role_title, tagline=excluded.tagline,
                bio=excluded.bio, location=excluded.location, email=excluded.email,
                linkedin_url=excluded.linkedin_url, github_url=excluded.github_url,
                avatar_url=excluded.avatar_url, years_experience=excluded.years_experience,
                updated_at=datetime('now')
            """,
            (
                "Muhammad Ahsan Tanveer",
                "Full-Stack Developer",
                "I build fast, ship clean, and treat bugs like puzzles.",
                "Full-stack web developer based in Bahawalnagar, Pakistan, currently pursuing a BS at "
                "The Islamia University of Bahawalpur. About a year into building real projects end-to-end — "
                "front end, logic, and deployment — with a habit of chasing bugs to their actual root cause "
                "instead of patching symptoms. In 2026, formalized how I use AI in that workflow through the "
                "ACT AI National Training Programme: an eight-week, nationally proctored programme under "
                "Pakistan's Prime Minister's Youth Programme, delivered with the Higher Education Commission "
                "and NAVTTC. Currently shipping SkillBridge AI and looking for the next team or problem worth "
                "getting good at.",
                "Bahawalnagar, Pakistan",
                "ahsanyoutuber015@gmail.com",
                "https://www.linkedin.com/in/ahsan-tanveer-ab4705417",
                None,
                "/assets/img/avatar.jpg",
                1,
            ),
        )
        print("[seed] profile upserted")

        # --- Skills ---
        skills = [
            ("Frontend", "HTML5 & CSS3", 90, 1),
            ("Frontend", "JavaScript", 85, 2),
            ("Frontend", "Responsive / UI Systems", 80, 3),
            ("Backend & Tools", "Server-side fundamentals", 75, 1),
            ("Backend & Tools", "Git & GitHub", 82, 2),
            ("Backend & Tools", "Debugging & QA", 88, 3),
            ("AI-Augmented Dev", "Generative AI tools", 85, 1),
            ("AI-Augmented Dev", "Agentic AI workflows", 78, 2),
            ("AI-Augmented Dev", "AI-assisted debugging", 84, 3),
        ]
        for category, name, prof, order in skills:
            exists = db.execute(
                "SELECT id FROM skills WHERE category = ? AND name = ?", (category, name)
            ).fetchone()
            if not exists:
                db.execute(
                    "INSERT INTO skills (category, name, proficiency, display_order) VALUES (?, ?, ?, ?)",
                    (category, name, prof, order),
                )
        print("[seed] skills seeded")

        # --- Projects ---
        exists = db.execute("SELECT id FROM projects WHERE slug = ?", ("skillbridge-ai",)).fetchone()
        if not exists:
            db.execute(
                """INSERT INTO projects
                   (title, slug, summary, problem, solution, features, architecture, challenges,
                    results, tech_stack, category, live_url, github_url, featured, display_order)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    "SkillBridge AI",
                    "skillbridge-ai",
                    "An AI-powered platform built off the back of the ACT AI training — helping "
                    "people bridge skill gaps with AI-assisted tools.",
                    None, None, None, None, None, None,
                    "JavaScript, AI Integration, Vercel",
                    "AI Tool",
                    "https://skillbridge-ai-by-ahsan.vercel.app/",
                    None,
                    1, 1,
                ),
            )

        exists = db.execute("SELECT id FROM projects WHERE slug = ?", ("studysync-ai",)).fetchone()
        if not exists:
            db.execute(
                """INSERT INTO projects
                   (title, slug, summary, problem, solution, features, architecture, challenges,
                    results, tech_stack, category, live_url, github_url, featured, display_order)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    "StudySync AI",
                    "studysync-ai",
                    "An AI-powered study platform that turns raw notes, lectures, and PDFs into "
                    "structured study material — flashcards, quizzes, and a revision plan — then "
                    "helps students actually stick to studying it.",
                    "Students collect study material faster than they can turn it into something "
                    "usable — raw lecture notes and PDFs pile up, but summarizing them, building "
                    "flashcards, writing practice questions, and planning revision all take time "
                    "most students don't have, especially close to exams.",
                    "Built an AI workspace where a student pastes or uploads raw notes and, through "
                    "a single server-side call to Google Gemini, gets back an executive summary, "
                    "tagged key concepts, flashcards, a multiple-choice quiz with explanations, and "
                    "a 3-day spaced-repetition revision plan. Wrapped that generation step with focus "
                    "and retention tools — a Pomodoro timer with custom ambient audio, mastery "
                    "tracking on flashcards, an exam-night cheat sheet, and light gamification — so "
                    "generating material and actually studying it live in the same place.",
                    "AI-generated notes, flashcards, quizzes, and revision plans from raw input\n"
                    "Voice doubt-solving (speech-to-text) and an audio reader (text-to-speech) for notes\n"
                    "3D-flip flashcard engine with mastery tracking and spaced repetition\n"
                    "Multiple-choice practice quizzes with instant feedback and a scored performance report\n"
                    "Pomodoro focus timer with a custom Web Audio binaural/ambient sound engine\n"
                    "One-page, print-ready exam cheat sheet generated from a student's material\n"
                    "Virtual study rooms with live chat and a group quiz \"blitz\" mode\n"
                    "Analytics dashboard: weekly focus time, subject mastery, streaks, and achievement badges",
                    "React + TypeScript + Tailwind CSS on the frontend; Express.js on a Vite-powered "
                    "backend. AI calls to Google Gemini are routed through a server-side API endpoint "
                    "rather than called from the browser, keeping the API key off the client. Audio "
                    "features (focus tones, the audio reader) run on a custom Web Audio API synthesizer "
                    "plus the browser's Speech Synthesis API — no external audio service needed. State "
                    "and progress persist client-side via local storage.",
                    "Keeping AI calls both fast and reliable enough for a live study session meant "
                    "moving them server-side and designing prompts that consistently return "
                    "structured output (summary, concepts, flashcards, quiz, plan) instead of free-form "
                    "text that would need fragile parsing. Getting the Pomodoro audio engine to "
                    "generate smooth ambient tones in real time with the Web Audio API — without an "
                    "external audio library — took more low-level tuning than expected.",
                    "A single input turns into a full study kit (summary, flashcards, quiz, revision "
                    "plan) in one step instead of several manual ones, with the focus timer, cheat "
                    "sheet, and analytics keeping the actual studying — not just the note-making — in "
                    "the same workflow.",
                    "React, TypeScript, Tailwind CSS, Express.js, Vite, Google Gemini AI, Web Audio API",
                    "AI Tool",
                    "https://studysync-ai-vert.vercel.app/",
                    None,
                    0, 2,
                ),
            )
        print("[seed] projects seeded")

        # --- Experience / journey ---
        experience = [
            (
                "ACT AI National Training Programme · Cycle 1",
                "AI Skillbridge, in partnership with HEC & NAVTTC · PM Youth Programme",
                "Jun — Jul 2026",
                "Completed an eight-week live national programme across AI Foundations, Generative AI, "
                "Agentic AI, AI Tools & Productivity, and Freelancing with AI.\n"
                "Passed the nationally proctored midterm, final assessment, and final course project.",
                0, 1,
            ),
            (
                "Full-Stack Web Development — Self-directed",
                "Independent study & project building · ~1 year",
                "Ongoing",
                "Built and debugged real projects end-to-end, from UI to logic to deployment.\n"
                "Adopted AI tools as part of the daily workflow — for research, code review, and faster debugging.",
                0, 2,
            ),
            (
                "Student, BS Programme",
                "The Islamia University of Bahawalpur, Bahawalnagar Campus",
                "Current",
                "Balancing coursework with self-taught development and AI-tooling practice.",
                0, 3,
            ),
            (
                "Add a role, internship, or freelance client",
                "—",
                "—",
                "",
                1, 4,
            ),
        ]
        for title, org, date_label, highlights, is_placeholder, order in experience:
            exists = db.execute(
                "SELECT id FROM experience WHERE title = ? AND organization = ?", (title, org)
            ).fetchone()
            if not exists:
                db.execute(
                    """INSERT INTO experience
                       (title, organization, date_label, highlights, is_placeholder, display_order)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (title, org, date_label, highlights, is_placeholder, order),
                )
        print("[seed] experience seeded")

        # --- Certificates ---
        exists = db.execute("SELECT id FROM certificates WHERE cert_number = ?", ("ACTAI-C1-2026-01072-SZEB",)).fetchone()
        if not exists:
            db.execute(
                """INSERT INTO certificates
                   (title, issuer, description, cert_number, issue_date, security_code, verify_url,
                    pillars, image_url, display_order)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    "ACT AI — Certificate of Completion",
                    "AI Skillbridge / Prime Minister's Youth Programme",
                    "A national initiative under Pakistan's Prime Minister's Youth Programme, delivered "
                    "live to HEC Smart Classrooms nationwide in partnership with the Higher Education "
                    "Commission and NAVTTC. Completed all attendance requirements, the proctored midterm, "
                    "final assessment, and final course project.",
                    "ACTAI-C1-2026-01072-SZEB",
                    "2026-07-29",
                    "8VK7F-J2KTJ",
                    "https://actai.aiskillbridge.pk/verify",
                    "AI Foundations, Generative AI, Agentic AI, AI Tools & Productivity, Freelancing with AI",
                    "/assets/img/certificate.jpg",
                    1,
                ),
            )
        print("[seed] certificates seeded")

        db.commit()
        print("[seed] done.")


if __name__ == "__main__":
    run()
