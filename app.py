
from __future__ import annotations

from datetime import date, datetime

import streamlit as st

from src.core.auth_service import (
    AuthenticationError,
    get_current_user,
    sign_in,
    sign_out,
    sign_up,
)

from src.services.profile_service import (
    ProfileServiceError,
    get_student_profile,
    update_student_profile,
)

from src.services.subject_service import (
    SubjectServiceError,
    create_subject,
    get_subjects,
    update_subject,
    archive_subject,
    delete_subject,
)

from src.services.plan_service import (
    PlanServiceError,
    create_plan,
    get_plans,
    update_plan,
    activate_plan,
    archive_plan,
    delete_plan,
)

from src.services.task_service import (
    TaskServiceError,
    create_task,
    get_tasks,
    update_task,
    complete_task,
    delete_task,
)

from src.services.recovery_service import (
    RecoveryServiceError,
    generate_recovery_plan,
    apply_recovery_plan,
)

from src.mentor_ui import render_mentor_page


# ---------------------------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------------------------

st.set_page_config(
    page_title="StudyPilot AI",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------
# PREMIUM LIGHT LAVENDER THEME
# ---------------------------------------------------------

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    :root {
        --sp-ink: #202044;
        --sp-muted: #696985;
        --sp-purple: #7657d5;
        --sp-purple-dark: #6042bf;
        --sp-border: #e8e4f5;
        --sp-surface: #ffffff;
    }

    .stApp {
        background:
            radial-gradient(circle at 8% 0%, rgba(180, 164, 255, .22), transparent 27%),
            radial-gradient(circle at 95% 8%, rgba(166, 196, 255, .20), transparent 25%),
            #f7f7fc;
        color: var(--sp-ink);
        font-family: 'Inter', sans-serif;
    }

    [data-testid="stHeader"] {
        background: transparent !important;
        box-shadow: none !important;
        border-bottom: 0 !important;
    }

    [data-testid="stAppViewContainer"] > .main {
        border-top: 0 !important;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #f0edff 0%, #f5f4ff 55%, #edf2ff 100%);
        border-right: 1px solid #e4def7;
    }

    [data-testid="stSidebar"] > div:first-child {
        padding-top: 1.15rem;
    }

    .sidebar-brand {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 16px 14px;
        margin: 3px 0 18px 0;
        border-radius: 18px;
        background: linear-gradient(125deg, #e3dcff 0%, #e8edff 100%);
        border: 1px solid #d9d1f5;
        box-shadow: 0 7px 18px rgba(83, 66, 145, .09);
    }

    .sidebar-brand-icon {
        display: grid;
        place-items: center;
        width: 43px;
        height: 43px;
        flex: 0 0 43px;
        border-radius: 13px;
        background: #ffffff;
        font-size: 23px;
        box-shadow: 0 3px 9px rgba(74, 57, 132, .10);
    }

    .sidebar-brand-title {
        color: #30265f;
        font-size: 1.08rem;
        font-weight: 800;
        letter-spacing: -.35px;
        line-height: 1.25;
    }

    .sidebar-brand-subtitle {
        color: #77709b;
        font-size: .62rem;
        font-weight: 750;
        letter-spacing: 1.15px;
        margin-top: 4px;
    }

    .sidebar-nav-label {
        color: #8279a5;
        font-size: .67rem;
        font-weight: 800;
        letter-spacing: 1.5px;
        padding: 0 5px 8px 5px;
    }

    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] span {
        color: #39345d;
    }

    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: #30265f !important;
        letter-spacing: -.4px;
    }

    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2 {
        background: linear-gradient(120deg, #e4dcff, #e5edff);
        border: 1px solid #ded5fb;
        border-radius: 16px;
        padding: 15px 13px;
        margin: 4px 0 8px 0;
        box-shadow: 0 5px 16px rgba(91, 69, 165, .08);
    }

    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        padding: 0 5px 8px 5px;
    }

    [data-testid="stSidebar"] [role="radiogroup"] {
        gap: 8px;
    }

    [data-testid="stSidebar"] [role="radio"] {
        background: rgba(255,255,255,.82);
        border: 1px solid rgba(130,108,202,.17);
        border-radius: 13px;
        padding: 10px 12px;
        margin: 3px 0;
        min-height: 42px;
        transition: background .18s ease, border-color .18s ease, box-shadow .18s ease, transform .18s ease;
    }

    [data-testid="stSidebar"] [role="radio"]:hover {
        background: #ffffff;
        border-color: #bbaaf0;
        box-shadow: 0 4px 12px rgba(91,69,165,.10);
        transform: translateX(2px);
    }

    [data-testid="stSidebar"] [role="radio"][aria-checked="true"] {
        background: linear-gradient(105deg, #6f55c9, #8875df);
        border-color: #6f55c9;
        box-shadow: 0 6px 15px rgba(112,84,207,.20);
    }

    [data-testid="stSidebar"] [role="radio"][aria-checked="true"] * {
        color: #ffffff !important;
    }

    [data-testid="stSidebar"] [role="radio"][aria-checked="true"] svg {
        fill: #ffffff;
    }

    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
        color: #70698d !important;
        font-size: .82rem;
    }

    h1, h2, h3, h4 {
        color: #252344 !important;
        font-weight: 750 !important;
        letter-spacing: -.45px;
    }

    p, label, [data-testid="stMarkdownContainer"] {
        color: #555572;
    }

    [data-testid="stCaptionContainer"] p,
    .muted {
        color: var(--sp-muted) !important;
    }

    [data-testid="stMetric"] {
        background: linear-gradient(145deg, #ffffff 0%, #f4f1ff 100%);
        border: 1px solid #e7e1f7;
        border-radius: 18px;
        padding: 17px 19px;
        box-shadow: 0 5px 18px rgba(75, 57, 132, .055);
    }

    [data-testid="stMetricLabel"] {
        color: #77718f !important;
        font-weight: 600;
    }

    [data-testid="stMetricValue"] {
        color: #30265f !important;
        font-weight: 750;
    }

    [data-testid="stMetricDelta"] {
        color: #5e9b7a !important;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1500px;
    }

    .hero {
        padding: 30px 32px;
        border-radius: 24px;
        background: linear-gradient(115deg, #6550c7 0%, #8067dc 52%, #7298e8 100%);
        margin-bottom: 24px;
        box-shadow: 0 14px 34px rgba(100, 78, 190, .18);
        border: 1px solid rgba(255,255,255,.35);
    }

    .hero h1 {
        color: #ffffff !important;
        margin: 0 0 8px 0;
        font-size: clamp(1.8rem, 3vw, 2.45rem);
        letter-spacing: -.8px;
    }

    .hero p {
        color: #f0edff !important;
        margin: 0;
        font-size: 1rem;
    }

    .section-card {
        background: linear-gradient(135deg, #ffffff 0%, #f7f5ff 100%);
        border: 1px solid var(--sp-border);
        padding: 19px 21px;
        border-radius: 17px;
        margin-bottom: 13px;
        box-shadow: 0 5px 18px rgba(65, 51, 120, .045);
    }

    .section-card h3 {
        color: #493b87 !important;
        margin-top: 0;
    }

    .status-pill {
        display: inline-block;
        padding: 5px 11px;
        border-radius: 20px;
        background: #eee9ff;
        color: #6048b5;
        font-size: 12px;
        font-weight: 700;
    }

    /* Default buttons stay light and readable; only primary actions are purple. */
    .stButton > button,
    [data-testid="stFormSubmitButton"] > button {
        border-radius: 11px;
        border: 1px solid #d9d2ed;
        background: #ffffff !important;
        color: #55458f !important;
        font-weight: 650;
        min-height: 2.55rem;
        transition: background .18s ease, border-color .18s ease, box-shadow .18s ease, transform .18s ease;
        box-shadow: 0 2px 7px rgba(72, 58, 125, .06);
    }

    .stButton > button:hover,
    [data-testid="stFormSubmitButton"] > button:hover {
        border-color: #a998df;
        background: #f2efff !important;
        color: #493783 !important;
        transform: translateY(-1px);
        box-shadow: 0 5px 13px rgba(92, 73, 153, .10);
    }

    .stButton > button:focus,
    [data-testid="stFormSubmitButton"] > button:focus {
        outline: none;
        box-shadow: 0 0 0 3px rgba(118, 87, 213, .14);
    }

    /* Primary actions remain purple, not every ordinary button. */
    .stButton > button[kind="primary"],
    [data-testid="stFormSubmitButton"] > button[kind="primary"] {
        background: linear-gradient(105deg, #7054cf, #8870df) !important;
        border-color: #765bd0;
        color: #ffffff !important;
    }

    /* Logout turns white while pressed, then returns to its normal light style. */
    [data-testid="stSidebar"] .stButton > button {
        background: #ffffff !important;
        color: #55458f !important;
        border: 1px solid #d9d2ed;
    }

    [data-testid="stSidebar"] .stButton > button:active {
        background: #ffffff !important;
        color: #654bc2 !important;
        border-color: #7657d5 !important;
    }

    .stTextInput input,
    .stTextArea textarea,
    .stNumberInput input,
    .stDateInput input,
    .stTimeInput input {
        background: #ffffff !important;
        color: #292744 !important;
        border: 1px solid #ddd7ef !important;
        border-radius: 10px !important;
    }

    .stTextInput input:focus,
    .stTextArea textarea:focus,
    .stNumberInput input:focus,
    .stDateInput input:focus {
        border-color: #927be0 !important;
        box-shadow: 0 0 0 2px rgba(146,123,224,.13) !important;
    }

    div[data-baseweb="select"] > div {
        background: #ffffff;
        border: 1px solid #ddd7ef;
        border-radius: 10px;
        color: #292744;
    }

    [data-testid="stExpander"] {
        border: 1px solid #e6e1f2;
        border-radius: 14px;
        background: rgba(255,255,255,.88);
        box-shadow: 0 3px 12px rgba(65, 51, 120, .035);
        overflow: hidden;
    }

    [data-testid="stExpander"] summary p {
        color: #373257 !important;
        font-weight: 650;
    }

    [data-testid="stTabs"] button[role="tab"] {
        color: #655d82;
        font-weight: 650;
    }

    [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
        color: #654bc2;
    }

    [data-testid="stProgressBar"] > div > div {
        background: linear-gradient(90deg, #7657d5, #8c78e6);
        border-radius: 20px;
    }

    hr {
        border-color: #e8e3f2;
    }

    .mentor-header {
        padding: 23px 25px;
        border-radius: 20px;
        background: linear-gradient(112deg, #eeeaff 0%, #e9efff 100%);
        border: 1px solid #e0daf7;
        margin-bottom: 19px;
        box-shadow: 0 6px 20px rgba(75, 57, 132, .055);
    }

    .mentor-header h1 {
        color: #34286e !important;
        margin-bottom: 7px;
    }

    .mentor-header p {
        color: #625b83 !important;
    }

    [data-testid="stAlert"] {
        border-radius: 12px;
    }

    @media (max-width: 768px) {
        .block-container { padding-left: 1rem; padding-right: 1rem; }
        .hero { padding: 23px 20px; border-radius: 19px; }
    }

    /* Refined sidebar: richer lavender surface, clear navigation hierarchy. */
    [data-testid="stSidebar"] {
        background:
            radial-gradient(circle at 0% 0%, rgba(185, 169, 255, .34), transparent 34%),
            linear-gradient(180deg, #eeeaff 0%, #f7f5ff 48%, #eef2ff 100%) !important;
        border-right: 1px solid #e1dcf2;
    }

    .sidebar-brand {
        position: relative;
        overflow: hidden;
        padding: 18px 15px;
        margin: 4px 0 22px 0;
        border-radius: 20px;
        background: linear-gradient(125deg, #ded5ff 0%, #e8eaff 58%, #e4f0ff 100%);
        border: 1px solid #d5cdf2;
        box-shadow: 0 10px 24px rgba(75, 58, 139, .12);
    }

    .sidebar-brand::after {
        content: "";
        position: absolute;
        width: 100px;
        height: 100px;
        right: -35px;
        top: -42px;
        border-radius: 50%;
        background: rgba(255,255,255,.38);
        pointer-events: none;
    }

    .sidebar-brand-icon {
        width: 48px;
        height: 48px;
        flex-basis: 48px;
        border-radius: 15px;
        background: linear-gradient(145deg, #ffffff, #f4f0ff);
        border: 1px solid rgba(255,255,255,.9);
        box-shadow: 0 5px 13px rgba(79, 61, 142, .12);
    }

    .sidebar-brand-title {
        color: #30245f !important;
        font-size: 1.12rem;
        letter-spacing: -.45px;
    }

    .sidebar-brand-subtitle {
        color: #706694 !important;
        font-size: .60rem;
        letter-spacing: 1.25px;
    }

    .sidebar-nav-label {
        display: flex;
        align-items: center;
        gap: 8px;
        color: #81769f !important;
        font-size: .66rem;
        letter-spacing: 1.7px;
        padding: 0 5px 9px;
    }

    .sidebar-nav-label::after {
        content: "";
        height: 1px;
        flex: 1;
        background: #ded8ef;
    }

    [data-testid="stSidebar"] [role="radiogroup"] {
        gap: 7px !important;
    }

    [data-testid="stSidebar"] [role="radio"] {
        min-height: 45px;
        padding: 10px 13px !important;
        border-radius: 13px !important;
        background: rgba(255,255,255,.72) !important;
        border: 1px solid #e6e0f3 !important;
        box-shadow: 0 2px 7px rgba(65, 49, 118, .035);
        transition: all .18s ease;
    }

    [data-testid="stSidebar"] [role="radio"]:hover {
        background: #ffffff !important;
        border-color: #c9bdf0 !important;
        box-shadow: 0 5px 13px rgba(75, 58, 139, .09);
        transform: translateX(3px);
    }

    [data-testid="stSidebar"] [role="radio"][aria-checked="true"] {
        background: linear-gradient(105deg, #e3dcff 0%, #e8edff 100%) !important;
        border: 1px solid #c9bdf0 !important;
        box-shadow: inset 3px 0 0 #8066d7, 0 4px 11px rgba(75, 58, 139, .08);
        transform: none;
    }

    [data-testid="stSidebar"] [role="radio"][aria-checked="true"] * {
        color: #49377f !important;
        font-weight: 750 !important;
    }

    [data-testid="stSidebar"] [role="radio"] > div:first-child {
        border-color: #b8acd9 !important;
    }

    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        padding-left: 5px;
        padding-right: 5px;
    }

    /* All ordinary buttons stay white; no blanket purple button fill. */
    .stButton > button,
    [data-testid="stFormSubmitButton"] > button,
    [data-testid="stBaseButton-secondary"],
    [data-testid="stBaseButton-primary"] {
        background: #ffffff !important;
        color: #514477 !important;
        border: 1px solid #dcd5ed !important;
        border-radius: 11px !important;
        font-weight: 650 !important;
        box-shadow: 0 2px 7px rgba(72, 58, 125, .055) !important;
        transition: background .16s ease, border-color .16s ease, box-shadow .16s ease !important;
    }

    .stButton > button:hover,
    [data-testid="stFormSubmitButton"] > button:hover,
    [data-testid="stBaseButton-secondary"]:hover,
    [data-testid="stBaseButton-primary"]:hover {
        background: #f4f1ff !important;
        color: #493783 !important;
        border-color: #c8bce9 !important;
        box-shadow: 0 4px 11px rgba(72, 58, 125, .09) !important;
    }

    .stButton > button:active,
    [data-testid="stFormSubmitButton"] > button:active,
    [data-testid="stBaseButton-secondary"]:active,
    [data-testid="stBaseButton-primary"]:active,
    [data-testid="stSidebar"] .stButton > button:active {
        background: #ffffff !important;
        color: #493783 !important;
        border-color: #b9a9e7 !important;
        transform: translateY(0);
    }

    [data-testid="stSidebar"] .stButton > button {
        width: 100%;
        min-height: 43px;
        background: #ffffff !important;
        color: #514477 !important;
        border: 1px solid #d9d1eb !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
    }

    [data-testid="stSidebar"] .stButton > button:hover {
        background: #f5f2ff !important;
        border-color: #c6b9e9 !important;
    }

    [data-testid="stSidebar"] .stButton > button:active {
        background: #ffffff !important;
        color: #514477 !important;
    }

    /* Keep labels and navigation readable against the light sidebar. */
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] span {
        color: #40385f;
    }



    /* ==========================================
        STUDYPILOT AI — PREMIUM SIDEBAR NAVIGATION
    ========================================== */

    [data-testid="stSidebar"] [role="radiogroup"] {
        display: flex !important;
        flex-direction: column !important;
        gap: 10px !important;
        padding: 3px 2px !important;
    }

    [data-testid="stSidebar"] [role="radio"] {
        position: relative !important;
        min-height: 49px !important;
        padding: 12px 15px !important;
        margin: 0 !important;
        background: rgba(255, 255, 255, .88) !important;
        border: 1px solid #e5def5 !important;
        border-radius: 14px !important;
        box-shadow: 0 3px 9px rgba(67, 51, 120, .045) !important;
        transition: background .2s ease, border-color .2s ease,
                    box-shadow .2s ease, transform .2s ease !important;
    }

    [data-testid="stSidebar"] [role="radio"]:hover {
        background: #f5f1ff !important;
        border-color: #c8b9ee !important;
        transform: translateX(3px) !important;
        box-shadow: 0 6px 14px rgba(90, 68, 155, .09) !important;
    }

    [data-testid="stSidebar"] [role="radio"][aria-checked="true"] {
        background: linear-gradient(
            110deg,
            #e9e2ff 0%,
            #edf0ff 100%
        ) !important;
        border: 1px solid #c9b9f0 !important;
        box-shadow:
            inset 4px 0 0 #8066d7,
            0 5px 13px rgba(90, 68, 155, .09) !important;
        transform: none !important;
    }

    [data-testid="stSidebar"] [role="radio"][aria-checked="true"] * {
        color: #49377f !important;
        font-weight: 750 !important;
    }

    [data-testid="stSidebar"] [role="radio"] > div:first-child {
        border-color: #b9a9df !important;
    }

    [data-testid="stSidebar"] [role="radio"]:focus-visible {
        outline: 2px solid #8066d7 !important;
        outline-offset: 3px !important;
    }



    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------
# STATE
# ---------------------------------------------------------

def initialize_state() -> None:
    if "auth_user" not in st.session_state:
        st.session_state.auth_user = None

    if "recovery_preview" not in st.session_state:
        st.session_state.recovery_preview = None

    if "recovery_preview_key" not in st.session_state:
        st.session_state.recovery_preview_key = None


# ---------------------------------------------------------
# AUTHENTICATION
# ---------------------------------------------------------

def show_auth_page() -> None:
    st.markdown(
        """
        <div class="hero">
            <h1>📚 StudyPilot AI</h1>
            <p>Your Intelligent Study & Recovery Companion</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    signup_tab, login_tab = st.tabs(
        ["Create Account", "Login"]
    )

    with signup_tab:
        st.subheader("Create your student account")

        with st.form("signup_form"):
            full_name = st.text_input("Full name")
            email = st.text_input("Email address")

            password = st.text_input(
                "Password",
                type="password",
                help="Use at least 8 characters.",
            )

            confirm_password = st.text_input(
                "Confirm password",
                type="password",
            )

            submitted = st.form_submit_button(
                "Create Account",
                use_container_width=True,
            )

        if submitted:
            if password != confirm_password:
                st.error("Passwords do not match.")
            else:
                try:
                    result = sign_up(
                        full_name=full_name,
                        email=email,
                        password=password,
                    )

                    if result["confirmation_required"]:
                        st.success(result["message"])

                    elif result["success"]:
                        st.success(result["message"])
                        st.rerun()

                    else:
                        st.error("Account creation was unsuccessful.")

                except AuthenticationError as exc:
                    st.error(str(exc))

    with login_tab:
        st.subheader("Welcome back")

        with st.form("login_form"):
            login_email = st.text_input(
                "Email address",
                key="login_email",
            )

            login_password = st.text_input(
                "Password",
                type="password",
                key="login_password",
            )

            login_submitted = st.form_submit_button(
                "Login",
                use_container_width=True,
            )

        if login_submitted:
            try:
                result = sign_in(
                    email=login_email,
                    password=login_password,
                )

                st.session_state.auth_user = result["user"]
                st.rerun()

            except AuthenticationError as exc:
                st.error(str(exc))


# ---------------------------------------------------------
# PROFILE
# ---------------------------------------------------------

def show_profile_section(user, profile: dict) -> None:
    st.subheader("👤 Student Profile")

    with st.form("profile_update_form"):
        display_name = st.text_input(
            "Full name",
            value=profile.get("display_name") or "",
            max_chars=80,
        )

        timezone_value = st.text_input(
            "Timezone",
            value=profile.get("timezone") or "UTC",
            max_chars=64,
        )

        daily_capacity = st.number_input(
            "Daily study capacity (minutes)",
            min_value=15,
            max_value=960,
            value=int(profile.get("daily_capacity_minutes") or 120),
            step=15,
        )

        submitted = st.form_submit_button(
            "Save Profile",
            use_container_width=True,
        )

    if submitted:
        try:
            update_student_profile(
                user_id=user.id,
                display_name=display_name,
                timezone=timezone_value,
                daily_capacity_minutes=int(daily_capacity),
            )

            st.success("Profile updated successfully!")
            st.rerun()

        except ProfileServiceError as exc:
            st.error(str(exc))


# ---------------------------------------------------------
# SUBJECTS
# ---------------------------------------------------------

def parse_exam_date(value) -> date | None:
    if not value:
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def show_create_subject_form(user) -> None:
    with st.expander("➕ Add New Subject", expanded=False):
        with st.form("create_subject_form"):
            name = st.text_input(
                "Subject name",
                max_chars=80,
                placeholder="Example: Data Analytics",
            )

            difficulty = st.select_slider(
                "Difficulty level",
                options=[1, 2, 3, 4, 5],
                value=3,
            )

            has_exam = st.checkbox("Add exam date")
            exam_date = (
                st.date_input("Exam date", value=date.today())
                if has_exam
                else None
            )

            color = st.color_picker(
                "Subject colour",
                value="#6366f1",
            )

            submitted = st.form_submit_button(
                "Add Subject",
                use_container_width=True,
            )

        if submitted:
            try:
                create_subject(
                    user_id=user.id,
                    name=name,
                    difficulty=int(difficulty),
                    exam_date=(
                        exam_date.isoformat()
                        if exam_date
                        else None
                    ),
                    color=color,
                )

                st.success("Subject added successfully!")
                st.rerun()

            except SubjectServiceError as exc:
                st.error(str(exc))


def show_subject_card(user, subject: dict) -> None:
    subject_id = subject["id"]
    name = subject.get("name", "Unnamed Subject")
    difficulty = int(subject.get("difficulty", 3))
    exam_date = parse_exam_date(subject.get("exam_date"))
    color = subject.get("color", "#6366f1")

    with st.expander(f"📘 {name}"):
        st.markdown(
            f"<span style='display:inline-block;width:12px;"
            f"height:12px;border-radius:50%;background:{color};'>"
            f"</span> **Subject colour**",
            unsafe_allow_html=True,
        )

        st.write(f"Difficulty: {difficulty}/5")
        st.write(
            f"Exam date: {exam_date.isoformat() if exam_date else 'Not set'}"
        )

        with st.form(f"edit_subject_{subject_id}"):
            new_name = st.text_input(
                "Subject name",
                value=name,
                max_chars=80,
                key=f"name_{subject_id}",
            )

            new_difficulty = st.select_slider(
                "Difficulty",
                options=[1, 2, 3, 4, 5],
                value=difficulty,
                key=f"difficulty_{subject_id}",
            )

            has_exam = st.checkbox(
                "Add exam date",
                value=exam_date is not None,
                key=f"has_exam_{subject_id}",
            )

            new_exam_date = (
                st.date_input(
                    "Exam date",
                    value=exam_date or date.today(),
                    key=f"exam_{subject_id}",
                )
                if has_exam
                else None
            )

            new_color = st.color_picker(
                "Subject colour",
                value=color,
                key=f"color_{subject_id}",
            )

            update_clicked = st.form_submit_button(
                "Save Changes",
                use_container_width=True,
            )

        if update_clicked:
            try:
                update_subject(
                    user_id=user.id,
                    subject_id=subject_id,
                    updates={
                        "name": new_name,
                        "difficulty": int(new_difficulty),
                        "exam_date": (
                            new_exam_date.isoformat()
                            if new_exam_date
                            else None
                        ),
                        "color": new_color,
                    },
                )

                st.success("Subject updated.")
                st.rerun()

            except SubjectServiceError as exc:
                st.error(str(exc))

        col1, col2 = st.columns(2)

        with col1:
            if st.button(
                "Archive",
                key=f"archive_{subject_id}",
                use_container_width=True,
            ):
                try:
                    archive_subject(user.id, subject_id)
                    st.success("Subject archived.")
                    st.rerun()
                except SubjectServiceError as exc:
                    st.error(str(exc))

        with col2:
            confirm = st.checkbox(
                "Confirm deletion",
                key=f"confirm_subject_{subject_id}",
            )

            if st.button(
                "Delete",
                key=f"delete_subject_{subject_id}",
                disabled=not confirm,
                use_container_width=True,
            ):
                try:
                    delete_subject(user.id, subject_id)
                    st.success("Subject deleted.")
                    st.rerun()
                except SubjectServiceError as exc:
                    st.error(str(exc))


def show_subjects_section(user) -> None:
    st.title("📚 My Subjects")
    st.caption("Organize your learning subjects and exam dates.")

    show_create_subject_form(user)

    show_archived = st.checkbox("Show archived subjects")

    try:
        subjects = get_subjects(
            user_id=user.id,
            include_archived=show_archived,
        )

        if not subjects:
            st.info("No subjects found. Add your first subject.")
            return

        st.write(f"**Your Subjects · {len(subjects)}**")

        for subject in subjects:
            show_subject_card(user, subject)

    except SubjectServiceError as exc:
        st.error(str(exc))


# ---------------------------------------------------------
# STUDY PLANS
# ---------------------------------------------------------

def show_create_plan_form(user) -> None:
    with st.expander("＋ Create a Study Plan", expanded=True):
        with st.form("create_plan_form"):
            name = st.text_input(
                "Plan name",
                placeholder="Example: Semester 5 Preparation",
                max_chars=120,
            )

            col1, col2 = st.columns(2)

            with col1:
                start_date = st.date_input(
                    "Start date",
                    value=date.today(),
                )

            with col2:
                end_date = st.date_input(
                    "End date",
                    value=date.today(),
                )

            status = st.selectbox(
                "Initial status",
                ["draft", "active"],
                help="Only one active plan is allowed per student.",
            )

            submitted = st.form_submit_button(
                "Create Study Plan",
                use_container_width=True,
            )

        if submitted:
            try:
                create_plan(
                    user_id=user.id,
                    name=name,
                    start_date=start_date.isoformat(),
                    end_date=end_date.isoformat(),
                    status=status,
                )

                st.success("Study plan created!")
                st.rerun()

            except PlanServiceError as exc:
                st.error(str(exc))


def show_plan_card(user, plan: dict) -> None:
    plan_id = plan["id"]
    name = plan.get("name", "Untitled plan")
    status = plan.get("status", "draft")

    with st.expander(
        f"📅 {name}  ·  {status.upper()}",
        expanded=status == "active",
    ):
        st.write(f"Start: {plan.get('start_date')}")
        st.write(f"End: {plan.get('end_date')}")

        try:
            tasks = get_tasks(
                user_id=user.id,
                plan_id=plan_id,
            )
            completed = sum(
                1 for task in tasks
                if task.get("status") == "completed"
            )
            progress = completed / len(tasks) if tasks else 0

            st.progress(
                progress,
                text=f"{completed}/{len(tasks)} tasks completed",
            )

        except TaskServiceError as exc:
            st.error(str(exc))

        with st.form(f"edit_plan_{plan_id}"):
            new_name = st.text_input(
                "Plan name",
                value=name,
                max_chars=120,
                key=f"plan_name_{plan_id}",
            )

            try:
                start_value = date.fromisoformat(
                    str(plan["start_date"])[:10]
                )
                end_value = date.fromisoformat(
                    str(plan["end_date"])[:10]
                )
            except (ValueError, KeyError):
                start_value = date.today()
                end_value = date.today()

            new_start = st.date_input(
                "Start date",
                value=start_value,
                key=f"plan_start_{plan_id}",
            )

            new_end = st.date_input(
                "End date",
                value=end_value,
                key=f"plan_end_{plan_id}",
            )

            save_plan = st.form_submit_button(
                "Save Plan Changes",
                use_container_width=True,
            )

        if save_plan:
            try:
                update_plan(
                    user_id=user.id,
                    plan_id=plan_id,
                    updates={
                        "name": new_name,
                        "start_date": new_start.isoformat(),
                        "end_date": new_end.isoformat(),
                    },
                )

                st.success("Plan updated.")
                st.rerun()

            except PlanServiceError as exc:
                st.error(str(exc))

        col1, col2 = st.columns(2)

        with col1:
            if status != "active":
                if st.button(
                    "Activate Plan",
                    key=f"activate_plan_{plan_id}",
                    use_container_width=True,
                ):
                    try:
                        activate_plan(user.id, plan_id)
                        st.success("Plan activated.")
                        st.rerun()
                    except PlanServiceError as exc:
                        st.error(
                            "Could not activate plan. "
                            "Check whether another plan is active. "
                            + str(exc)
                        )

            else:
                if st.button(
                    "Archive Plan",
                    key=f"archive_plan_{plan_id}",
                    use_container_width=True,
                ):
                    try:
                        archive_plan(user.id, plan_id)
                        st.success("Plan archived.")
                        st.rerun()
                    except PlanServiceError as exc:
                        st.error(str(exc))

        with col2:
            confirm = st.checkbox(
                "Confirm plan deletion",
                key=f"confirm_plan_{plan_id}",
                help="Deleting a plan also deletes its associated tasks.",
            )

            if st.button(
                "Delete Plan",
                key=f"delete_plan_{plan_id}",
                disabled=not confirm,
                use_container_width=True,
            ):
                try:
                    delete_plan(user.id, plan_id)
                    st.success("Plan deleted.")
                    st.rerun()
                except PlanServiceError as exc:
                    st.error(str(exc))


def show_plans_section(user) -> None:
    st.title("🗓️ Study Plans")
    st.caption(
        "Create and manage your personal study preparation plans."
    )

    show_create_plan_form(user)

    st.divider()

    try:
        plans = get_plans(user.id)

        if not plans:
            st.info("Create your first study plan to get started.")
            return

        active_count = sum(
            1 for plan in plans
            if plan.get("status") == "active"
        )

        col1, col2 = st.columns(2)

        with col1:
            st.metric("Total Plans", len(plans))

        with col2:
            st.metric("Active Plans", active_count)

        for plan in plans:
            show_plan_card(user, plan)

    except PlanServiceError as exc:
        st.error(str(exc))


# ---------------------------------------------------------
# TASKS
# ---------------------------------------------------------

def show_create_task_form(user, plans, subjects) -> None:
    if not plans:
        st.info("Create a study plan before adding tasks.")
        return

    usable_plans = [
        plan for plan in plans
        if plan.get("status") != "archived"
    ]

    if not usable_plans:
        st.warning("You need a non-archived study plan.")
        return

    plan_options = {
        plan["name"]: plan["id"]
        for plan in usable_plans
    }

    subject_options = {
        subject["name"]: subject["id"]
        for subject in subjects
    }

    with st.expander("＋ Add a Study Task", expanded=True):
        with st.form("create_task_form"):
            title = st.text_input(
                "Task title",
                placeholder="Example: Revise Regression Analysis",
                max_chars=160,
            )

            plan_name = st.selectbox(
                "Study plan",
                list(plan_options.keys()),
            )

            subject_name = st.selectbox(
                "Subject (optional)",
                ["No subject"] + list(subject_options.keys()),
            )

            notes = st.text_area(
                "Notes",
                max_chars=2000,
            )

            col1, col2 = st.columns(2)

            with col1:
                due_date = st.date_input(
                    "Due date",
                    value=date.today(),
                )

                priority = st.select_slider(
                    "Priority",
                    options=[1, 2, 3, 4, 5],
                    value=3,
                    help="1 = Low, 5 = Highest",
                )

            with col2:
                estimated_minutes = st.number_input(
                    "Estimated study time (minutes)",
                    min_value=5,
                    max_value=600,
                    value=45,
                    step=5,
                )

            submitted = st.form_submit_button(
                "Create Task",
                use_container_width=True,
            )

        if submitted:
            try:
                create_task(
                    user_id=user.id,
                    plan_id=plan_options[plan_name],
                    title=title,
                    due_date=due_date.isoformat(),
                    subject_id=(
                        subject_options.get(subject_name)
                        if subject_name != "No subject"
                        else None
                    ),
                    notes=notes,
                    priority=int(priority),
                    estimated_minutes=int(estimated_minutes),
                )

                st.success("Study task created!")
                st.rerun()

            except TaskServiceError as exc:
                st.error(str(exc))


def show_task_card(user, task: dict, subjects_by_id: dict) -> None:
    task_id = task["id"]
    title = task.get("title", "Untitled task")
    status = task.get("status", "pending")
    priority = task.get("priority", 3)

    subject_id = task.get("subject_id")
    subject_name = subjects_by_id.get(subject_id, "No subject")

    status_icons = {
        "pending": "⏳",
        "in_progress": "🔵",
        "completed": "✅",
        "missed": "⚠️",
        "skipped": "⏭️",
    }

    with st.expander(
        f"{status_icons.get(status, '📌')} {title} · {status.upper()}"
    ):
        col1, col2, col3 = st.columns(3)

        with col1:
            st.caption("SUBJECT")
            st.write(subject_name)

        with col2:
            st.caption("PRIORITY")
            st.write(f"{priority}/5")

        with col3:
            st.caption("DUE DATE")
            st.write(task.get("due_date", "Not set"))

        st.write(
            f"Estimated time: {task.get('estimated_minutes', 45)} minutes"
        )

        if task.get("notes"):
            st.caption(task["notes"])

        with st.form(f"edit_task_{task_id}"):
            new_title = st.text_input(
                "Task title",
                value=title,
                max_chars=160,
                key=f"task_title_{task_id}",
            )

            try:
                current_due = date.fromisoformat(
                    str(task["due_date"])[:10]
                )
            except (ValueError, KeyError):
                current_due = date.today()

            new_due = st.date_input(
                "Due date",
                value=current_due,
                key=f"task_due_{task_id}",
            )

            new_priority = st.select_slider(
                "Priority",
                options=[1, 2, 3, 4, 5],
                value=int(priority),
                key=f"task_priority_{task_id}",
            )

            new_minutes = st.number_input(
                "Estimated minutes",
                min_value=5,
                max_value=600,
                value=int(task.get("estimated_minutes", 45)),
                step=5,
                key=f"task_minutes_{task_id}",
            )

            new_notes = st.text_area(
                "Notes",
                value=task.get("notes") or "",
                max_chars=2000,
                key=f"task_notes_{task_id}",
            )

            subject_names = ["No subject"] + list(subjects_by_id.values())

            current_subject_name = subject_name
            if current_subject_name not in subject_names:
                current_subject_name = "No subject"

            new_subject_name = st.selectbox(
                "Subject",
                subject_names,
                index=subject_names.index(current_subject_name),
                key=f"task_subject_{task_id}",
            )

            save_task = st.form_submit_button(
                "Save Task Changes",
                use_container_width=True,
            )

        if save_task:
            reverse_subjects = {
                name: subject_id
                for subject_id, name in subjects_by_id.items()
            }

            try:
                update_task(
                    user_id=user.id,
                    task_id=task_id,
                    updates={
                        "title": new_title,
                        "due_date": new_due.isoformat(),
                        "priority": int(new_priority),
                        "estimated_minutes": int(new_minutes),
                        "notes": new_notes,
                        "subject_id": (
                            reverse_subjects.get(new_subject_name)
                            if new_subject_name != "No subject"
                            else None
                        ),
                    },
                )

                st.success("Task updated.")
                st.rerun()

            except TaskServiceError as exc:
                st.error(str(exc))

        col1, col2 = st.columns(2)

        with col1:
            if status != "completed":
                if st.button(
                    "Mark Completed",
                    key=f"complete_{task_id}",
                    use_container_width=True,
                ):
                    try:
                        complete_task(user.id, task_id)
                        st.success("Task completed!")
                        st.rerun()
                    except TaskServiceError as exc:
                        st.error(str(exc))

        with col2:
            confirm = st.checkbox(
                "Confirm deletion",
                key=f"confirm_task_{task_id}",
            )

            if st.button(
                "Delete Task",
                key=f"delete_task_{task_id}",
                disabled=not confirm,
                use_container_width=True,
            ):
                try:
                    delete_task(user.id, task_id)
                    st.success("Task deleted.")
                    st.rerun()
                except TaskServiceError as exc:
                    st.error(str(exc))


def show_tasks_section(user) -> None:
    st.title("📝 My Tasks")
    st.caption("Track your study tasks and daily progress.")

    try:
        plans = get_plans(user.id)
        subjects = get_subjects(user.id)

        show_create_task_form(user, plans, subjects)

        selected_plan = st.selectbox(
            "Filter by study plan",
            ["All Plans"] + [
                plan["name"] for plan in plans
            ],
        )

        plan_lookup = {
            plan["name"]: plan["id"]
            for plan in plans
        }

        selected_plan_id = (
            plan_lookup.get(selected_plan)
            if selected_plan != "All Plans"
            else None
        )

        status_filter = st.selectbox(
            "Filter by status",
            [
                "All",
                "pending",
                "in_progress",
                "completed",
                "missed",
                "skipped",
            ],
        )

        tasks = get_tasks(
            user_id=user.id,
            plan_id=selected_plan_id,
            status=(
                None if status_filter == "All"
                else status_filter
            ),
        )

        subjects_by_id = {
            subject["id"]: subject["name"]
            for subject in subjects
        }

        if not tasks:
            st.info("No tasks found for this filter.")
            return

        completed = sum(
            1 for task in tasks
            if task.get("status") == "completed"
        )

        progress = completed / len(tasks)

        st.progress(
            progress,
            text=f"{completed} of {len(tasks)} tasks completed",
        )

        for task in tasks:
            show_task_card(user, task, subjects_by_id)

    except (PlanServiceError, SubjectServiceError, TaskServiceError) as exc:
        st.error(str(exc))


# ---------------------------------------------------------
# ADAPTIVE RECOVERY
# ---------------------------------------------------------

def show_recovery_section(user) -> None:
    st.title("🔄 Adaptive Study Recovery")

    st.caption(
        "Recover missed study tasks with a realistic, multi-day plan."
    )

    st.markdown(
        """
        <div class="section-card">
            <h3>⚡ Recovery Engine</h3>
            <p>
                StudyPilot AI reviews your pending tasks, available time
                and study plan capacity to prepare a recovery schedule.
                You stay in control: nothing changes until you confirm.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        active_plans = get_plans(
            user.id,
            status="active",
        )
        subjects = get_subjects(user.id)

        if not active_plans:
            st.warning(
                "You need an active study plan before using Adaptive Recovery."
            )
            st.info("Open Study Plans and activate a plan first.")
            return

        plan_lookup = {
            str(plan["id"]): plan
            for plan in active_plans
        }

        subject_lookup = {
            str(subject["id"]): subject
            for subject in subjects
        }

        st.subheader("Recovery Settings")

        selected_plan_id = st.selectbox(
            "Choose active study plan",
            options=list(plan_lookup.keys()),
            format_func=lambda plan_id: plan_lookup[plan_id].get(
                "name",
                "Untitled plan",
            ),
            key="recovery_plan_selector",
        )

        subject_options = [None] + list(subject_lookup.keys())

        selected_subject_id = st.selectbox(
            "Subject filter",
            options=subject_options,
            format_func=lambda subject_id: (
                "All subjects"
                if subject_id is None
                else subject_lookup[subject_id].get("name", "Subject")
            ),
            key="recovery_subject_selector",
        )

        selected_minutes = st.number_input(
            "Available study time for today (minutes)",
            min_value=1,
            max_value=960,
            value=120,
            step=15,
            help=(
                "This is today's available time. Following days use "
                "your daily capacity from Student Profile."
            ),
            key="recovery_available_minutes",
        )

        preview_key = (
            selected_plan_id,
            selected_subject_id,
            int(selected_minutes),
        )

        if (
            st.session_state.recovery_preview_key is not None
            and st.session_state.recovery_preview_key != preview_key
        ):
            st.session_state.recovery_preview = None
            st.session_state.recovery_preview_key = None

        st.caption(
            "Your future daily capacity is taken from your Student Profile."
        )

        if st.button(
            "✨ Generate Recovery Preview",
            use_container_width=True,
            type="primary",
        ):
            try:
                with st.spinner("Analyzing your study tasks..."):
                    preview = generate_recovery_plan(
                        user_id=user.id,
                        available_minutes=int(selected_minutes),
                        plan_id=selected_plan_id,
                        subject_id=selected_subject_id,
                    )

                st.session_state.recovery_preview = preview
                st.session_state.recovery_preview_key = preview_key
                st.session_state.pop("confirm_recovery_application", None)
                st.success("Recovery preview generated!")

            except RecoveryServiceError as exc:
                st.session_state.recovery_preview = None
                st.session_state.recovery_preview_key = None
                st.error(str(exc))

        preview = st.session_state.recovery_preview

        if not preview or st.session_state.recovery_preview_key != preview_key:
            st.info(
                "Choose your settings and generate a preview to see your recovery schedule."
            )
            return

        scheduled_tasks = preview.get("scheduled_tasks", [])
        unscheduled_tasks = preview.get("unscheduled_tasks", [])
        daily_schedule = preview.get("daily_schedule", [])

        st.divider()
        st.subheader("📊 Recovery Overview")

        total_tasks = len(scheduled_tasks) + len(unscheduled_tasks)
        total_used = sum(
            int(day.get("used_minutes", 0))
            for day in daily_schedule
        )

        metric1, metric2, metric3, metric4 = st.columns(4)

        with metric1:
            st.metric("Tasks to Recover", total_tasks)

        with metric2:
            st.metric("Scheduled", len(scheduled_tasks))

        with metric3:
            st.metric("Unscheduled", len(unscheduled_tasks))

        with metric4:
            st.metric("Study Minutes", total_used)

        st.caption(
            "Unscheduled tasks are not deleted or modified. "
            "They remain available for your next recovery attempt."
        )

        st.divider()
        st.subheader("📅 Multi-Day Recovery Schedule")

        if not daily_schedule:
            st.info("No daily schedule was generated.")
        else:
            for index, day in enumerate(daily_schedule):
                day_date = day.get("date", "Date unavailable")
                day_tasks = day.get("tasks", [])
                used_minutes = int(day.get("used_minutes", 0))

                capacity = (
                    int(preview.get("available_minutes", 120))
                    if index == 0
                    else int(
                        preview.get("daily_capacity_minutes", 120)
                    )
                )

                with st.expander(
                    f"Day {index + 1} · {day_date} · "
                    f"{used_minutes}/{capacity} minutes",
                    expanded=index == 0,
                ):
                    st.progress(
                        min(used_minutes / capacity, 1.0)
                        if capacity > 0
                        else 0,
                        text=f"{used_minutes} of {capacity} minutes planned",
                    )

                    if not day_tasks:
                        st.caption("No tasks scheduled for this day.")
                    else:
                        for task in day_tasks:
                            task_id = str(task.get("id", ""))
                            current_task = next(
                                (
                                    item for item in scheduled_tasks
                                    if str(item.get("id")) == task_id
                                ),
                                task,
                            )

                            st.markdown(
                                f"**📝 {current_task.get('title', 'Study task')}**"
                            )

                            task_col1, task_col2, task_col3 = st.columns(3)

                            with task_col1:
                                st.caption(
                                    f"Duration: "
                                    f"{task.get('estimated_minutes', 0)} min"
                                )

                            with task_col2:
                                st.caption(
                                    f"Priority: "
                                    f"{task.get('priority', 'N/A')}/5"
                                )

                            with task_col3:
                                st.caption(
                                    f"Suggested date: {day_date}"
                                )

        if unscheduled_tasks:
            st.divider()
            st.subheader("⚠️ Tasks Not Scheduled")

            for task in unscheduled_tasks:
                st.markdown(
                    f"- **{task.get('title', 'Study task')}** "
                    f"· {task.get('estimated_minutes', 0)} minutes "
                    f"· Priority {task.get('priority', 'N/A')}/5"
                )

            st.warning(
                "These tasks could not fit within the available plan dates "
                "and capacity. They will remain unchanged."
            )

        if not scheduled_tasks:
            st.warning(
                "There are no tasks ready to apply in this recovery preview."
            )
            return

        st.divider()
        st.subheader("✅ Confirm Recovery")

        st.write(
            f"StudyPilot AI is ready to reschedule "
            f"{len(scheduled_tasks)} task(s)."
        )

        confirmed = st.checkbox(
            "I have reviewed this schedule and want to apply these changes.",
            key="confirm_recovery_application",
        )

        if st.button(
            "Apply Recovery Schedule",
            use_container_width=True,
            type="primary",
            disabled=not confirmed,
        ):
            try:
                with st.spinner("Applying your recovery schedule..."):
                    result = apply_recovery_plan(
                        user_id=user.id,
                        recovery_plan=preview,
                    )

                st.session_state.recovery_preview = None
                st.session_state.recovery_preview_key = None
                st.session_state.pop("confirm_recovery_application", None)

                st.success(
                    f"Recovery applied! "
                    f"{result['scheduled_count']} task(s) scheduled. "
                    f"{result['updated_count']} due date(s) updated."
                )

                st.rerun()

            except RecoveryServiceError as exc:
                st.error(str(exc))

    except (
        RecoveryServiceError,
        PlanServiceError,
        SubjectServiceError,
        TaskServiceError,
    ) as exc:
        st.error(str(exc))


# ---------------------------------------------------------
# AI STUDY MENTOR
# ---------------------------------------------------------

def show_ai_mentor_section(user) -> None:
    try:
        profile = get_student_profile(user.id)
        subjects = get_subjects(user.id)
        plans = get_plans(user.id)
        tasks = get_tasks(user.id)

        student_context = {
            "subjects": [
                subject.get("name")
                for subject in subjects
                if subject.get("name")
            ],
            "pending_topics": [
                task.get("title")
                for task in tasks
                if task.get("status") in {
                    "pending",
                    "missed",
                    "in_progress",
                }
                and task.get("title")
            ],
            "completed_topics": [
                task.get("title")
                for task in tasks
                if task.get("status") == "completed"
                and task.get("title")
            ],
            "study_goal": (
                plans[0].get("name", "")
                if plans else ""
            ),
            "available_minutes": (
                profile.get("daily_capacity_minutes", 120)
                if profile else 120
            ),
        }

        render_mentor_page(
            user_id=user.id,
            student_context=student_context,
        )

    except (
        ProfileServiceError,
        SubjectServiceError,
        PlanServiceError,
        TaskServiceError,
    ) as exc:
        st.error(str(exc))


# ---------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------

def show_dashboard(user) -> None:
    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand">
                <div class="sidebar-brand-icon">📚</div>
                <div>
                    <div class="sidebar-brand-title">StudyPilot AI</div>
                    <div class="sidebar-brand-subtitle">YOUR LEARNING SPACE</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown('<div class="sidebar-nav-label">WORKSPACE</div>', unsafe_allow_html=True)

        page = st.radio(
            "Navigation",
            [
                "Dashboard",
                "My Profile",
                "My Subjects",
                "Study Plans",
                "My Tasks",
                "Adaptive Recovery",
                "AI Study Mentor",
            ],
            label_visibility="collapsed",
        )

        st.divider()

        st.caption(
            f"Signed in as {getattr(user, 'email', 'Student')}"
        )

        if st.button("Logout", use_container_width=True):
            try:
                sign_out()
                st.session_state.auth_user = None
                st.session_state.recovery_preview = None
                st.session_state.recovery_preview_key = None
                st.session_state.pop("confirm_recovery_application", None)
                st.rerun()
            except AuthenticationError as exc:
                st.error(str(exc))

    if page == "Dashboard":
        show_home_dashboard(user)

    elif page == "My Profile":
        st.title("👤 My Profile")

        try:
            profile = get_student_profile(user.id)

            if profile:
                show_profile_section(user, profile)
            else:
                st.warning("No profile found.")

        except ProfileServiceError as exc:
            st.error(str(exc))

    elif page == "My Subjects":
        show_subjects_section(user)

    elif page == "Study Plans":
        show_plans_section(user)

    elif page == "My Tasks":
        show_tasks_section(user)

    elif page == "Adaptive Recovery":
        show_recovery_section(user)

    elif page == "AI Study Mentor":
        show_ai_mentor_section(user)


def show_home_dashboard(user) -> None:
    st.markdown(
        """
        <div class="hero">
            <h1>Welcome to StudyPilot AI 🚀</h1>
            <p>
                Plan smarter. Learn consistently.
                Recover confidently.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        profile = get_student_profile(user.id)
        subjects = get_subjects(user.id)
        plans = get_plans(user.id)
        tasks = get_tasks(user.id)

        completed = sum(
            1 for task in tasks
            if task.get("status") == "completed"
        )

        pending = sum(
            1 for task in tasks
            if task.get("status") in {"pending", "in_progress"}
        )

        active_plans = sum(
            1 for plan in plans
            if plan.get("status") == "active"
        )

        st.subheader("Your Learning Overview")

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            st.metric("Subjects", len(subjects))

        with c2:
            st.metric("Study Plans", len(plans))

        with c3:
            st.metric("Pending Tasks", pending)

        with c4:
            st.metric("Completed Tasks", completed)

        st.divider()

        left, right = st.columns(2)

        with left:
            st.subheader("📈 Study Progress")

            progress = completed / len(tasks) if tasks else 0

            st.progress(
                progress,
                text=(
                    f"{completed}/{len(tasks)} tasks completed"
                    if tasks
                    else "Create tasks to start tracking progress"
                ),
            )

            st.caption(
                f"Daily capacity: "
                f"{profile.get('daily_capacity_minutes', 120) if profile else 120} minutes"
            )

        with right:
            st.subheader("🎯 Active Study Plans")
            st.metric("Currently Active", active_plans)

            if not plans:
                st.info("Create your first study plan.")
            else:
                for plan in plans:
                    if plan.get("status") == "active":
                        st.markdown(
                            f"""
                            <div class="section-card">
                                <strong>📅 {plan['name']}</strong>
                                <div class="muted">
                                    Ends on {plan['end_date']}
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

        st.divider()
        st.subheader("⚡ Upcoming Tasks")

        upcoming = sorted(
            [
                task for task in tasks
                if task.get("status") in {"pending", "in_progress"}
            ],
            key=lambda task: task.get("due_date", ""),
        )[:5]

        if not upcoming:
            st.info("No pending tasks. Add a task to get started.")
        else:
            for task in upcoming:
                st.markdown(
                    f"""
                    <div class="section-card">
                        <strong>📝 {task['title']}</strong>
                        <div class="muted">
                            Due: {task['due_date']}
                            · Priority: {task['priority']}/5
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    except (
        ProfileServiceError,
        SubjectServiceError,
        PlanServiceError,
        TaskServiceError,
    ) as exc:
        st.error(str(exc))


# ---------------------------------------------------------
# MAIN
# ---------------------------------------------------------

def main() -> None:
    initialize_state()

    if st.session_state.auth_user is None:
        try:
            user = get_current_user()
            st.session_state.auth_user = user

        except AuthenticationError:
            st.session_state.auth_user = None

    if st.session_state.auth_user is None:
        show_auth_page()
    else:
        show_dashboard(st.session_state.auth_user)


if __name__ == "__main__":
    main()
