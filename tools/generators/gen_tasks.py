"""Generate code for the character section update tasks."""

from string import Template

from app_utils.scripts import start_django


def main():
    """Print a celery task for each character section."""
    start_django()

    from memberaudit.models import Character

    template = Template("""
        @shared_task(**_task_params)
        @when_esi_is_available
        def update_character_${value}(
            character_pk: int,
            force_update: bool,
            root_task_id: Optional[str] = None,
            parent_task_id: Optional[str] = None,
        ) -> None:
            \"\"\"Update ${value} for a character from ESI.\"\"\"
            _update_character_section(
                character_pk=character_pk,
                section=Character.UpdateSection.${name},
                force_update=force_update,
                root_task_id=root_task_id,
                parent_task_id=parent_task_id,
            )
    """)

    sections = set(Character.UpdateSection)
    excludes = {
        Character.UpdateSection.ASSETS,
        Character.UpdateSection.MAILS,
        Character.UpdateSection.CONTACTS,
        Character.UpdateSection.CONTRACTS,
    }
    for section in sorted(sections - excludes):
        print(template.substitute(name=section.name, value=section.value))


if __name__ == "__main__":
    main()
