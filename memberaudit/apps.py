"""Django app definition."""

from typing_extensions import override

from django.apps import AppConfig

from memberaudit import __version__


class MemberAuditConfig(AppConfig):
    """App config for Member Audit."""

    name = "memberaudit"
    label = "memberaudit"
    verbose_name = f"Member Audit v{__version__}"

    @override
    def ready(self) -> None:
        from memberaudit import (
            checks,  # noqa: F401
            signals,  # noqa: F401
        )
