"""Django app definition."""

from typing_extensions import override

from django.apps import AppConfig


class MemberAuditConfig(AppConfig):
    """App config for Member Audit."""

    name = "memberaudit"
    label = "memberaudit"
    verbose_name = "Member Audit"

    @override
    def ready(self) -> None:
        from memberaudit import (
            checks,  # noqa: F401
            signals,  # noqa: F401
        )
