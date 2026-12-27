import re
from pathlib import Path

from django.apps import apps
from django.test import SimpleTestCase

REPO_ROOT = Path(__file__).resolve().parents[2]


def _tables_in_script() -> set[str]:
    """Return the names of all tables dropped by the script."""
    script = (REPO_ROOT / "tools" / "drop_tables.sql").read_text(encoding="utf-8")
    return set(re.findall(r"^DROP TABLE IF EXISTS (\w+);", script, re.MULTILINE))


def _tables_in_database() -> set[str]:
    """Return the names of all tables created by the app, incl. many-to-many tables."""
    models = apps.get_app_config("memberaudit").get_models(include_auto_created=True)
    return {
        model._meta.db_table
        for model in models
        if model._meta.managed and not model._meta.proxy
    }


class TestDropTables(SimpleTestCase):
    def test_should_drop_all_tables(self):
        # when
        missing = _tables_in_database() - _tables_in_script()

        # then
        self.assertSetEqual(missing, set(), "Tables missing in tools/drop_tables.sql")
