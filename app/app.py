"""
ElectroLearn — Streamlit web app for browsing electronics courses.

Run with: streamlit run app/app.py
"""

import json
from pathlib import Path

import streamlit as st

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ElectroLearn",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Paths ──────────────────────────────────────────────────────────────────────
APP_DIR = Path(__file__).parent
PROJECT_ROOT = APP_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"
COURSES_DIR = DATA_DIR / "courses"
STYLES_DIR = APP_DIR / "styles"

# ── Load custom CSS ────────────────────────────────────────────────────────────
css_path = STYLES_DIR / "custom.css"
if css_path.exists():
    st.markdown(f"<style>{css_path.read_text()}</style>", unsafe_allow_html=True)


# ── Helper functions ───────────────────────────────────────────────────────────
def load_json_file(path: Path) -> dict | list | None:
    """Load a JSON file, return None if not found."""
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def load_markdown_file(path: Path) -> str | None:
    """Load a Markdown file, return None if not found."""
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return None


def get_available_subjects() -> dict[str, dict]:
    """Scan the courses directory for available subjects with outlines."""
    subjects = {}
    if not COURSES_DIR.exists():
        return subjects
    for subject_dir in sorted(COURSES_DIR.iterdir()):
        if subject_dir.is_dir():
            outline_path = subject_dir / "outline.json"
            if outline_path.exists():
                outline = load_json_file(outline_path)
                if outline:
                    subjects[subject_dir.name] = outline
    return subjects


def get_progress_key(subject_key: str) -> str:
    """Get the session state key for tracking progress."""
    return f"progress_{subject_key}"


def get_completed_lessons(subject_key: str) -> set:
    """Get the set of completed lesson IDs for a subject."""
    key = get_progress_key(subject_key)
    if key not in st.session_state:
        st.session_state[key] = set()
    return st.session_state[key]


def mark_lesson_complete(subject_key: str, lesson_id: str) -> None:
    """Mark a lesson as completed."""
    key = get_progress_key(subject_key)
    if key not in st.session_state:
        st.session_state[key] = set()
    st.session_state[key].add(lesson_id)


def mark_lesson_incomplete(subject_key: str, lesson_id: str) -> None:
    """Mark a lesson as not completed."""
    key = get_progress_key(subject_key)
    if key in st.session_state:
        st.session_state[key].discard(lesson_id)


# ── Initialize session state ──────────────────────────────────────────────────
if "current_view" not in st.session_state:
    st.session_state.current_view = "home"
if "current_subject" not in st.session_state:
    st.session_state.current_subject = None
if "current_lesson_idx" not in st.session_state:
    st.session_state.current_lesson_idx = 0


# ── Navigation helpers ─────────────────────────────────────────────────────────
def go_home():
    st.session_state.current_view = "home"
    st.session_state.current_subject = None


def go_to_course(subject_key: str):
    st.session_state.current_view = "course"
    st.session_state.current_subject = subject_key
    st.session_state.current_lesson_idx = 0


def go_to_lesson(idx: int):
    st.session_state.current_lesson_idx = idx


# ── Load data ──────────────────────────────────────────────────────────────────
available_subjects = get_available_subjects()


# ══════════════════════════════════════════════════════════════════════════════
# HOME VIEW
# ══════════════════════════════════════════════════════════════════════════════
def render_home():
    # ── Hero banner with circuit art ──────────────────────────────────────
    circuit_svg = """
    <svg viewBox="0 0 400 120" xmlns="http://www.w3.org/2000/svg" style="opacity:0.6">
      <!-- Circuit traces -->
      <line x1="20" y1="60" x2="80" y2="60" stroke="#4A90D9" stroke-width="2"/>
      <line x1="80" y1="60" x2="80" y2="30" stroke="#4A90D9" stroke-width="2"/>
      <line x1="80" y1="30" x2="160" y2="30" stroke="#4A90D9" stroke-width="2"/>
      <line x1="160" y1="30" x2="160" y2="60" stroke="#4A90D9" stroke-width="2"/>
      <line x1="160" y1="60" x2="220" y2="60" stroke="#4A90D9" stroke-width="2"/>
      <line x1="80" y1="60" x2="80" y2="90" stroke="#4A90D9" stroke-width="2"/>
      <line x1="80" y1="90" x2="160" y2="90" stroke="#4A90D9" stroke-width="2"/>
      <line x1="160" y1="90" x2="160" y2="60" stroke="#4A90D9" stroke-width="2"/>

      <!-- Resistor zigzag -->
      <polyline points="95,30 100,20 110,40 120,20 130,40 140,20 145,30"
                fill="none" stroke="#53D1C5" stroke-width="2"/>

      <!-- Capacitor -->
      <line x1="110" y1="82" x2="110" y2="98" stroke="#53D1C5" stroke-width="3"/>
      <line x1="125" y1="82" x2="125" y2="98" stroke="#53D1C5" stroke-width="3"/>

      <!-- Nodes -->
      <circle cx="80" cy="60" r="4" fill="#4A90D9"/>
      <circle cx="160" cy="60" r="4" fill="#4A90D9"/>
      <circle cx="20" cy="60" r="3" fill="#53D1C5"/>
      <circle cx="220" cy="60" r="3" fill="#53D1C5"/>

      <!-- Second circuit group -->
      <line x1="240" y1="40" x2="300" y2="40" stroke="#4A90D9" stroke-width="2"/>
      <line x1="300" y1="40" x2="300" y2="80" stroke="#4A90D9" stroke-width="2"/>
      <line x1="300" y1="80" x2="240" y2="80" stroke="#4A90D9" stroke-width="2"/>
      <line x1="240" y1="80" x2="240" y2="40" stroke="#4A90D9" stroke-width="2"/>

      <!-- Inductor coil -->
      <path d="M 255,40 Q 260,25 265,40 Q 270,25 275,40 Q 280,25 285,40"
            fill="none" stroke="#53D1C5" stroke-width="2"/>

      <!-- LED triangle -->
      <polygon points="260,72 280,72 270,85" fill="none" stroke="#53D1C5" stroke-width="2"/>
      <line x1="260" y1="85" x2="280" y2="85" stroke="#53D1C5" stroke-width="2"/>

      <!-- Nodes -->
      <circle cx="240" cy="40" r="3" fill="#4A90D9"/>
      <circle cx="300" cy="40" r="3" fill="#4A90D9"/>
      <circle cx="240" cy="80" r="3" fill="#4A90D9"/>
      <circle cx="300" cy="80" r="3" fill="#4A90D9"/>

      <!-- Signal wave -->
      <path d="M 320,60 Q 330,30 340,60 Q 350,90 360,60 Q 370,30 380,60"
            fill="none" stroke="#53D1C5" stroke-width="2" stroke-dasharray="4,2"/>

      <!-- Dots decoration -->
      <circle cx="15" cy="25" r="1.5" fill="#4A90D9" opacity="0.4"/>
      <circle cx="45" cy="15" r="1" fill="#53D1C5" opacity="0.3"/>
      <circle cx="350" cy="20" r="1.5" fill="#4A90D9" opacity="0.4"/>
      <circle cx="380" cy="95" r="1" fill="#53D1C5" opacity="0.3"/>
      <circle cx="200" cy="105" r="1.5" fill="#4A90D9" opacity="0.3"/>
    </svg>
    """

    hero_html = f"""
    <div class="hero-banner">
        <div class="hero-badge">Free &amp; Open Learning Platform</div>
        <div class="hero-title">ElectroLearn</div>
        <div class="hero-subtitle">
            Master electronics fundamentals with structured courses built from
            the best free resources on the web. Designed for working professionals.
        </div>
        <div style="margin-top: 20px;">
            <div class="stats-bar">
                <div class="stat-item">
                    <div class="stat-number">6</div>
                    <div class="stat-label">Courses</div>
                </div>
                <div class="stat-item">
                    <div class="stat-number">60+</div>
                    <div class="stat-label">Lessons</div>
                </div>
                <div class="stat-item">
                    <div class="stat-number">300+</div>
                    <div class="stat-label">Quiz Questions</div>
                </div>
            </div>
        </div>
        <div class="circuit-art">{circuit_svg}</div>
    </div>
    """
    st.markdown(hero_html, unsafe_allow_html=True)

    st.markdown("")  # spacer

    if not available_subjects:
        st.warning(
            "No courses have been generated yet. Run the pipeline first:\n\n"
            "```bash\n"
            "cd ~/projects/electrolearn\n"
            "python -m pipeline.orchestrator basic_circuits\n"
            "```"
        )
        return

    # Subject config for display (including subjects not yet built)
    all_subjects = {
        "basic_circuits": {
            "icon": "⚡", "name": "Basic Circuits",
            "desc": "Voltage, current, resistance, and fundamental circuit laws",
        },
        "analog_electronics": {
            "icon": "📊", "name": "Analog Electronics",
            "desc": "Transistors, op-amps, filters, and analog design",
        },
        "digital_electronics": {
            "icon": "💻", "name": "Digital Electronics",
            "desc": "Logic gates, microcontrollers, and digital systems",
        },
        "pcb_design": {
            "icon": "🔌", "name": "PCB Design",
            "desc": "Schematic capture, layout, and manufacturing",
        },
        "rf_wireless": {
            "icon": "📡", "name": "RF & Wireless",
            "desc": "Radio frequency, antennas, and communication systems",
        },
        "power_electronics": {
            "icon": "🔋", "name": "Power Electronics",
            "desc": "DC-DC converters, inverters, and power management",
        },
    }

    # Section header
    st.markdown(
        '<div class="section-header">Available Courses</div>',
        unsafe_allow_html=True,
    )

    # Render subject cards in a grid
    cols = st.columns(3)
    for i, (key, display) in enumerate(all_subjects.items()):
        with cols[i % 3]:
            is_available = key in available_subjects
            outline = available_subjects.get(key, {})
            total_lessons = sum(
                len(m.get("lessons", []))
                for m in outline.get("modules", [])
            )
            completed = len(get_completed_lessons(key))

            with st.container(border=True):
                st.markdown(f"### {display['icon']} {display['name']}")
                st.caption(display["desc"])

                if is_available:
                    modules = len(outline.get("modules", []))
                    hours = outline.get("estimated_total_hours", "?")
                    st.markdown(
                        f"**{modules}** modules · **{total_lessons}** lessons "
                        f"· ~**{hours}** hours"
                    )
                    if total_lessons > 0:
                        progress = completed / total_lessons
                        st.progress(progress)
                        st.caption(f"{completed}/{total_lessons} completed")
                    if st.button("Start Learning", key=f"btn_{key}", type="primary"):
                        go_to_course(key)
                        st.rerun()
                else:
                    st.markdown("🔒 **Coming Soon**")
                    st.caption("Run the pipeline to generate this course")


# ══════════════════════════════════════════════════════════════════════════════
# COURSE VIEW
# ══════════════════════════════════════════════════════════════════════════════
def render_course():
    subject_key = st.session_state.current_subject
    if subject_key not in available_subjects:
        st.error("Course not found.")
        if st.button("Back to Home"):
            go_home()
            st.rerun()
        return

    outline = available_subjects[subject_key]
    subject_name = outline.get("subject", subject_key.replace("_", " ").title())
    lessons_dir = COURSES_DIR / subject_key / "lessons"
    completed_lessons = get_completed_lessons(subject_key)

    # Build flat list of all lessons with their module info
    all_lessons = []
    for module in outline.get("modules", []):
        for lesson in module.get("lessons", []):
            all_lessons.append(
                {
                    "module_title": module.get("title", "Module"),
                    "module_id": module.get("id", ""),
                    **lesson,
                }
            )

    current_idx = st.session_state.current_lesson_idx
    if current_idx >= len(all_lessons):
        current_idx = 0

    # ── Sidebar ────────────────────────────────────────────────────────────
    with st.sidebar:
        if st.button("← All Courses"):
            go_home()
            st.rerun()

        st.markdown(f"## ⚡ {subject_name}")

        # Progress
        total = len(all_lessons)
        done = len(completed_lessons)
        if total > 0:
            st.progress(done / total)
            st.caption(f"Progress: {done}/{total} lessons completed")
        st.divider()

        # Module/lesson navigation
        current_module = None
        for i, lesson in enumerate(all_lessons):
            module_title = lesson["module_title"]
            if module_title != current_module:
                current_module = module_title
                st.markdown(f"**{module_title}**")

            lesson_id = lesson.get("id", f"les_{i}")
            is_done = lesson_id in completed_lessons
            is_current = i == current_idx
            icon = "✅" if is_done else ("➡️" if is_current else "○")
            label = f"{icon} {lesson['title']}"

            if st.button(
                label,
                key=f"nav_{i}",
                use_container_width=True,
                type="primary" if is_current else "secondary",
            ):
                go_to_lesson(i)
                st.rerun()

    # ── Main content ───────────────────────────────────────────────────────
    if not all_lessons:
        st.warning("No lessons found for this course.")
        return

    lesson = all_lessons[current_idx]
    lesson_id = lesson.get("id", f"les_{current_idx}")

    # Find and load the lesson Markdown file
    lesson_content = None
    if lessons_dir.exists():
        # Match by lesson index
        pattern = f"{current_idx + 1:02d}_*.md"
        md_files = list(lessons_dir.glob(pattern))
        if md_files:
            lesson_content = load_markdown_file(md_files[0])

    # Header
    st.caption(f"{lesson['module_title']}")

    if lesson_content:
        st.markdown(lesson_content, unsafe_allow_html=True)
    else:
        # Fallback: show lesson metadata
        st.markdown(f"# {lesson['title']}")
        st.markdown(lesson.get("description", ""))

        if lesson.get("learning_objectives"):
            st.markdown("## Learning Objectives")
            for obj in lesson["learning_objectives"]:
                st.markdown(f"- {obj}")

        if lesson.get("resources"):
            st.markdown("## Resources")
            for r in lesson["resources"]:
                rtype = r.get("type", "link")
                icon = {"video": "📹", "article": "📄", "tutorial": "📖"}.get(
                    rtype, "🔗"
                )
                primary = " ⭐" if r.get("is_primary") else ""
                st.markdown(
                    f"{icon} [{r.get('title', 'Resource')}]({r.get('url', '#')})"
                    f"{primary}  \n{r.get('description', '')}"
                )

    # ── Quiz section ───────────────────────────────────────────────────────
    quiz_path = None
    if lessons_dir.exists():
        quiz_pattern = f"{current_idx + 1:02d}_*_quiz.json"
        quiz_files = list(lessons_dir.glob(quiz_pattern))
        if quiz_files:
            quiz_path = quiz_files[0]

    if quiz_path:
        quiz_data = load_json_file(quiz_path)
        if quiz_data:
            st.divider()
            st.markdown("## 📝 Self-Assessment Quiz")

            for q_idx, q in enumerate(quiz_data):
                with st.container(border=True):
                    st.markdown(f"**Q{q_idx + 1}: {q['question']}**")
                    options = q.get("options", [])
                    answer_key = f"quiz_{subject_key}_{current_idx}_{q_idx}"

                    selected = st.radio(
                        "Select your answer:",
                        options,
                        key=answer_key,
                        index=None,
                        label_visibility="collapsed",
                    )

                    if selected:
                        correct = q.get("correct_answer", "")
                        # Check if selected answer starts with the correct letter
                        if selected and selected[0] == correct[0]:
                            st.success(
                                f"Correct! {q.get('explanation', '')}"
                            )
                        else:
                            st.error(
                                f"Not quite. The correct answer is "
                                f"**{correct}**. {q.get('explanation', '')}"
                            )

    # ── Bottom navigation ──────────────────────────────────────────────────
    st.divider()
    col1, col2, col3 = st.columns([1, 2, 1])

    with col1:
        if current_idx > 0:
            if st.button("← Previous Lesson"):
                go_to_lesson(current_idx - 1)
                st.rerun()

    with col2:
        is_done = lesson_id in completed_lessons
        if is_done:
            if st.button("↩️ Mark as Incomplete", use_container_width=True):
                mark_lesson_incomplete(subject_key, lesson_id)
                st.rerun()
        else:
            if st.button(
                "✅ Mark as Complete",
                type="primary",
                use_container_width=True,
            ):
                mark_lesson_complete(subject_key, lesson_id)
                st.rerun()

    with col3:
        if current_idx < len(all_lessons) - 1:
            if st.button("Next Lesson →"):
                go_to_lesson(current_idx + 1)
                st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# ROUTER
# ══════════════════════════════════════════════════════════════════════════════
if st.session_state.current_view == "course" and st.session_state.current_subject:
    render_course()
else:
    render_home()
