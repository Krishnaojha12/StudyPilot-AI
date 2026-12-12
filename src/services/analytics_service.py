from __future__ import annotations

from collections import defaultdict
from typing import Any


def calculate_completion_percentage(
    total_tasks: int,
    completed_tasks: int,
) -> float:
    """Calculate the percentage of completed tasks."""

    if total_tasks <= 0:
        return 0.0

    completed_tasks = max(
        0,
        min(completed_tasks, total_tasks),
    )

    return round(
        (completed_tasks / total_tasks) * 100,
        2,
    )


def get_task_statistics(
    tasks: list[dict[str, Any]],
) -> dict[str, Any]:
    """Calculate overall task statistics."""

    if not isinstance(tasks, list):
        raise ValueError("Tasks must be provided as a list.")

    statuses = [
        str(task.get("status", "")).lower()
        for task in tasks
    ]

    total = len(tasks)
    completed = statuses.count("completed")
    pending = statuses.count("pending")
    in_progress = statuses.count("in_progress")
    missed = statuses.count("missed")
    skipped = statuses.count("skipped")

    active_tasks = total - skipped

    return {
        "total_tasks": total,
        "active_tasks": active_tasks,
        "completed_tasks": completed,
        "pending_tasks": pending,
        "in_progress_tasks": in_progress,
        "missed_tasks": missed,
        "skipped_tasks": skipped,
        "completion_percentage": calculate_completion_percentage(
            active_tasks,
            completed,
        ),
    }


def get_study_time_statistics(
    sessions: list[dict[str, Any]],
) -> dict[str, Any]:
    """Calculate total and average study time from database sessions."""

    if not isinstance(sessions, list):
        raise ValueError("Sessions must be provided as a list.")

    durations = []

    for session in sessions:
        minutes = session.get("minutes")

        if minutes is None:
            continue

        if (
            isinstance(minutes, bool)
            or not isinstance(minutes, int)
            or not 1 <= minutes <= 720
        ):
            continue

        durations.append(minutes)

    total_minutes = sum(durations)
    total_sessions = len(sessions)
    recorded_sessions = len(durations)

    return {
        "total_sessions": total_sessions,
        "recorded_sessions": recorded_sessions,
        "total_minutes": total_minutes,
        "total_hours": round(total_minutes / 60, 2),
        "average_session_minutes": (
            round(total_minutes / recorded_sessions, 2)
            if recorded_sessions
            else 0.0
        ),
    }


def get_subject_progress(
    subjects: list[dict[str, Any]],
    tasks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Calculate task completion progress for each active subject."""

    task_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for task in tasks:
        subject_id = task.get("subject_id")

        if subject_id:
            task_groups[str(subject_id)].append(task)

    progress = []

    for subject in subjects:
        if subject.get("is_archived", False):
            continue

        subject_id = str(subject.get("id", ""))
        subject_tasks = task_groups.get(subject_id, [])

        active_tasks = [
            task
            for task in subject_tasks
            if task.get("status", "").lower() != "skipped"
        ]

        completed = sum(
            1
            for task in active_tasks
            if task.get("status", "").lower() == "completed"
        )

        total = len(active_tasks)

        progress.append({
            "subject_id": subject_id,
            "subject_name": subject.get(
                "name",
                "Unnamed Subject",
            ),
            "total_tasks": total,
            "completed_tasks": completed,
            "pending_tasks": sum(
                1
                for task in active_tasks
                if task.get("status", "").lower() == "pending"
            ),
            "missed_tasks": sum(
                1
                for task in active_tasks
                if task.get("status", "").lower() == "missed"
            ),
            "completion_percentage": calculate_completion_percentage(
                total,
                completed,
            ),
        })

    return progress


def generate_study_insights(
    task_stats: dict[str, Any],
    time_stats: dict[str, Any],
) -> list[str]:
    """Generate understandable insights from study activity."""

    insights = []

    total = task_stats.get("active_tasks", 0)
    completed = task_stats.get("completed_tasks", 0)
    pending = task_stats.get("pending_tasks", 0)
    missed = task_stats.get("missed_tasks", 0)
    skipped = task_stats.get("skipped_tasks", 0)
    completion = task_stats.get("completion_percentage", 0)

    total_minutes = time_stats.get("total_minutes", 0)

    if total == 0:
        insights.append(
            "Add your first study task to start tracking progress."
        )
    else:
        insights.append(
            f"You have completed {completed} out of {total} active study tasks."
        )

    if completion >= 80 and total > 0:
        insights.append(
            "Your task completion is strong. Keep following your plan."
        )
    elif completion >= 50:
        insights.append(
            "You are making progress. Focus on completing the remaining tasks."
        )
    elif total > 0:
        insights.append(
            "Try breaking pending topics into smaller study tasks."
        )

    if pending > 0:
        insights.append(
            f"You have {pending} pending tasks to work on."
        )

    if missed > 0:
        insights.append(
            f"You have {missed} missed tasks. Consider generating a recovery plan."
        )

    if skipped > 0:
        insights.append(
            f"You have skipped {skipped} tasks. They are excluded from active progress."
        )

    if total_minutes > 0:
        insights.append(
            f"You have recorded {round(total_minutes / 60, 2)} hours of study time."
        )
    else:
        insights.append(
            "Record a study session to track your study time."
        )

    return insights


def build_dashboard_analytics(
    subjects: list[dict[str, Any]],
    tasks: list[dict[str, Any]],
    sessions: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build a complete analytics summary for the dashboard."""

    task_stats = get_task_statistics(tasks)

    time_stats = get_study_time_statistics(sessions)

    subject_progress = get_subject_progress(
        subjects=subjects,
        tasks=tasks,
    )

    insights = generate_study_insights(
        task_stats=task_stats,
        time_stats=time_stats,
    )

    return {
        "task_statistics": task_stats,
        "study_time_statistics": time_stats,
        "subject_progress": subject_progress,
        "insights": insights,
    }