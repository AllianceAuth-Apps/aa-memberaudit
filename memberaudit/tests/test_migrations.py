from importlib import import_module

from django.apps import apps
from esi.models import Scope, Token

from app_utils.testing import NoSocketsTestCase

from memberaudit.models import Character, CharacterUpdateStatus
from memberaudit.tests.testdata.factories_2 import (
    CharacterFactory,
    CharacterUpdateStatusFactory,
)

migration_0022 = import_module("memberaudit.migrations.0022_reset_false_token_errors")


def _create_status_with_token_error(
    character: Character, section=Character.UpdateSection.SHIP
) -> CharacterUpdateStatus:
    return CharacterUpdateStatusFactory(
        character=character,
        section=section,
        is_success=False,
        has_token_error=True,
    )


class TestMigration0022ResetTokenErrors(NoSocketsTestCase):
    def test_should_reset_token_errors_only_for_characters_with_all_scopes(self):
        # given
        character_1 = CharacterFactory()  # has token with more than required scopes
        status_1 = _create_status_with_token_error(character_1)
        status_1b = _create_status_with_token_error(
            character_1, section=Character.UpdateSection.WALLET_BALLANCE
        )

        character_2 = CharacterFactory()
        Token.objects.filter(character_id=character_2.character_id).delete()
        status_2 = _create_status_with_token_error(character_2)

        character_3 = CharacterFactory()
        token = Token.objects.get(character_id=character_3.character_id)
        token.scopes.remove(Scope.objects.get(name="esi-location.read_ship_type.v1"))
        status_3 = _create_status_with_token_error(character_3)

        # when
        migration_0022.reset_token_errors(apps, None)

        # then
        status_1.refresh_from_db()
        self.assertFalse(status_1.has_token_error)
        self.assertFalse(status_1.is_success)
        status_1b.refresh_from_db()
        self.assertFalse(status_1b.has_token_error)
        status_2.refresh_from_db()
        self.assertTrue(status_2.has_token_error)
        status_3.refresh_from_db()
        self.assertTrue(status_3.has_token_error)
