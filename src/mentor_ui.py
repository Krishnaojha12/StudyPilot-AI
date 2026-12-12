
from __future__ import annotations

from typing import Any

import streamlit as st

from src.services.mentor_service import (
    MentorServiceError,
    ask_mentor,
    clear_mentor_history,
    get_mentor_history,
    save_mentor_message,
)


def render_mentor_page(
    user_id: str,
    student_context: dict[str, Any] | None = None,
) -> None:

    # ---------------- PAGE STYLING ----------------

    st.markdown(
        """
        <style>
        [data-testid="stMain"] .block-container {
            min-width: 0 !important;
            width: 100% !important;
            max-width: 1400px !important;
        }

        /* Wider AI and user messages */
        [data-testid="stChatMessage"] {
            box-sizing: border-box !important;
            width: 100% !important;
            max-width: 1100px !important;
            min-width: 0 !important;
            margin-left: auto !important;
            margin-right: auto !important;
            margin-bottom: 14px !important;
            overflow-wrap: anywhere !important;
        }

        /* Prevent long content overflow */
        [data-testid="stChatMessage"] pre {
            max-width: 100% !important;
            white-space: pre-wrap !important;
            overflow-x: auto !important;
            overflow-wrap: anywhere !important;
        }

        [data-testid="stChatMessage"] table {
            display: block !important;
            max-width: 100% !important;
            overflow-x: auto !important;
        }

        [data-testid="stChatMessage"] img {
            max-width: 100% !important;
            height: auto !important;
        }

        /* Compact chat input */
        [data-testid="stChatInput"] {
            box-sizing: border-box !important;
            width: 100% !important;
            max-width: 650px !important;
            margin-left: auto !important;
            margin-right: auto !important;
        }

        [data-testid="stChatInput"] textarea {
            border-radius: 14px !important;
        }

        /* Mobile layout */
        @media (max-width: 768px) {
            [data-testid="stMain"] .block-container {
                padding-left: 1rem !important;
                padding-right: 1rem !important;
            }

            [data-testid="stChatMessage"],
            [data-testid="stChatInput"] {
                max-width: 100% !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # ---------------- PAGE HEADER ----------------

    st.markdown(
        """
        <div class="mentor-header">
            <div>
                <h1>AI Study Mentor</h1>
                <p>Your personal AI companion for smarter learning.</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not user_id:
        st.error("Please log in to use AI Study Mentor.")
        return

    st.caption(
        "Ask questions, understand difficult topics, "
        "and get guidance for your studies."
    )

    # ---------------- CLEAR CHAT ----------------

    control_col, _ = st.columns([1, 3])

    with control_col:
        if st.button(
            "Clear conversation",
            key="mentor_clear_history",
            use_container_width=True,
        ):
            try:
                deleted_count = clear_mentor_history(user_id)

                st.success(
                    f"Conversation cleared. "
                    f"{deleted_count} messages removed."
                )

                st.rerun()

            except MentorServiceError as exc:
                st.error(str(exc))

    # ---------------- LOAD CHAT HISTORY ----------------

    try:
        history = get_mentor_history(user_id, limit=30)

    except MentorServiceError as exc:
        st.error(str(exc))
        return

    # ---------------- DISPLAY CHAT ----------------

    if not history:
        st.info(
            "Your conversation starts here. "
            "Ask your first study question below!"
        )

    for message in history:

        role = message.get("role")
        content = message.get("content", "")

        if role not in {"user", "assistant"} or not content:
            continue

        with st.chat_message(role):
            st.markdown(content)

    # ---------------- CHAT INPUT ----------------

    question = st.chat_input(
        "Ask your study mentor anything...",
        max_chars=4000,
        key="mentor_chat_input",
    )

    if question:

        question = question.strip()

        if not question:
            st.warning("Please enter a question.")
            return

        try:
            # Save user message
            save_mentor_message(
                user_id=user_id,
                role="user",
                content=question,
            )

            with st.chat_message("user"):
                st.markdown(question)

            # Generate AI response
            with st.chat_message("assistant"):

                with st.spinner("StudyPilot AI is thinking..."):

                    result = ask_mentor(
                        question=question,
                        student_context=student_context,
                        history=history,
                    )

                answer = result["answer"]

                st.markdown(answer)

                # Save assistant response
                save_mentor_message(
                    user_id=user_id,
                    role="assistant",
                    content=answer,
                )

                st.caption(
                    f"AI provider: {result.get('source', 'unknown')} "
                    f"| Model: {result.get('model', 'unknown')}"
                )

        except MentorServiceError as exc:
            st.error(str(exc))

        except Exception:
            st.error(
                "Something went wrong while generating your response. "
                "Please try again."
            )
