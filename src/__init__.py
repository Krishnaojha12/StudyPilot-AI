"""StudyPilot AI application package.

Declared explicitly (rather than relying on implicit namespace packages) so
that ``python -m src.core.config``, pytest collection, and any deployment
tool all resolve ``src`` the same way. Every subpackage here is imported as
``src.<area>.<module>``.
"""
