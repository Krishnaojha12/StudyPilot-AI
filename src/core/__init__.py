"""Core building blocks shared by every layer of StudyPilot AI.

``config`` is the single entry point for configuration and the only module
that reads credentials. Later phases add ``models`` (plain dataclasses for
Task, Plan and RecoveryAction) here as well.
"""
