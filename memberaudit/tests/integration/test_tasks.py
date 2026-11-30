import datetime as dt
from http import HTTPStatus
from unittest import skipUnless
from unittest.mock import patch

import pook

from django.core.cache import cache
from django.test import override_settings
from django.utils.timezone import now
from esi import errors as esi_errors
from esi.models import Token
from eveuniverse.tests.testdata.factories_2 import ShipTypeFactory

from allianceauth.notifications.models import Notification

from memberaudit import tasks
from memberaudit.errors import TokenDoesNotExist
from memberaudit.models import Character, CharacterUpdateStatus
from memberaudit.tests.testdata.factories_2 import (
    CharacterFactory,
    CharacterUpdateStatusFactory,
    make_esi_url,
)
from memberaudit.tests.utils import IS_DJANGO_ESI_10_OR_HIGHER, TestCaseWithClearCache

TASKS_PATH = "memberaudit.tasks"


@override_settings(CELERY_ALWAYS_EAGER=True, CELERY_EAGER_PROPAGATES_EXCEPTIONS=True)
class TestTasks(TestCaseWithClearCache):
    @pook.on
    def test_can_update_character(self):
        # given
        character = CharacterFactory()
        section = Character.UpdateSection.SHIP
        pook.get(
            "https://esi.evetech.net/meta/status",
            reply=HTTPStatus.OK,
            response_headers={"X-Compatibility-Date": "2025-12-16"},
            response_json={
                "routes": [
                    {
                        "method": "GET",
                        "path": "/characters/{character_id}/ship",
                        "status": "OK",
                    }
                ]
            },
        )
        start_time = now() - dt.timedelta(hours=3)
        pook.get(
            "https://esi.evetech.net/latest/status/",
            reply=HTTPStatus.OK,
            response_headers={
                "X-Esi-Error-Limit-Remain": "40",
                "X-Esi-Error-Limit-Reset": "30",
            },
            response_json={
                "players": 12345,
                "server_version": "1132976",
                "start_time": start_time.isoformat(),
            },
        )
        ship_item_id = 1000000016991
        ship_name = "Shooter Boy"
        ship_type = ShipTypeFactory()
        pook.get(
            make_esi_url(f"characters/{character.character_id}/ship"),
            reply=HTTPStatus.OK,
            response_json={
                "ship_item_id": ship_item_id,
                "ship_name": ship_name,
                "ship_type_id": ship_type.id,
            },
        )

        # when
        with patch(TASKS_PATH + ".enabled_sections_by_stale_minutes") as m:
            m.return_value = [section]
            tasks.update_all_characters()

        # then
        status: CharacterUpdateStatus = character.update_status_set.get(section=section)
        self.assertTrue(status.is_success)


@skipUnless(IS_DJANGO_ESI_10_OR_HIGHER, "requires django-esi 10 or higher")
@override_settings(CELERY_ALWAYS_EAGER=True, CELERY_EAGER_PROPAGATES_EXCEPTIONS=True)
class TestUpdateCharacterDuringSSOOutage(TestCaseWithClearCache):
    def tearDown(self):
        # remove the SSO unavailable flag, so it does not leak into other tests
        cache.clear()

    def test_should_record_failed_section_without_token_error(self):
        # given
        character = CharacterFactory()
        Token.objects.filter(character_id=character.character_id).update(
            refresh_token="dummy-refresh-token", created=now() - dt.timedelta(hours=1)
        )

        # when
        with patch("esi.models.sso.refresh_token") as m:
            m.side_effect = esi_errors.SSOUnavailableError
            with self.assertRaises(esi_errors.SSOUnavailableError):
                tasks.update_character_ship(
                    character_pk=character.pk, force_update=False
                )

        # then
        status: CharacterUpdateStatus = character.update_status_set.get(
            section=Character.UpdateSection.SHIP
        )
        self.assertFalse(status.is_success)
        self.assertFalse(status.has_token_error)
        self.assertFalse(Notification.objects.filter(user=character.user).exists())


@skipUnless(IS_DJANGO_ESI_10_OR_HIGHER, "requires django-esi 10 or higher")
@override_settings(CELERY_ALWAYS_EAGER=True, CELERY_EAGER_PROPAGATES_EXCEPTIONS=True)
class TestUpdateCharacterWithRejectedToken(TestCaseWithClearCache):
    def test_should_record_token_error_and_delete_token_and_notify_user(self):
        # given
        character = CharacterFactory()
        user = character.user
        token_qs = Token.objects.filter(character_id=character.character_id)
        token_qs.update(
            refresh_token="dummy-refresh-token", created=now() - dt.timedelta(hours=1)
        )

        # when
        with patch("esi.models.sso.refresh_token") as m:
            m.side_effect = esi_errors.SSOOAuthError("invalid_grant")
            with self.assertRaises(TokenDoesNotExist):
                tasks.update_character_ship(
                    character_pk=character.pk, force_update=False
                )

        # then
        status: CharacterUpdateStatus = character.update_status_set.get(
            section=Character.UpdateSection.SHIP
        )
        self.assertFalse(status.is_success)
        self.assertTrue(status.has_token_error)
        self.assertFalse(token_qs.exists())
        self.assertTrue(Notification.objects.filter(user=user).exists())


@override_settings(CELERY_ALWAYS_EAGER=True, CELERY_EAGER_PROPAGATES_EXCEPTIONS=True)
@patch(TASKS_PATH + ".esi_status.unavailable_sections", lambda: set())
@patch(
    TASKS_PATH + ".enabled_sections_by_stale_minutes",
    lambda: [Character.UpdateSection.SHIP],
)
class TestUpdateAllCharactersRetriesFailedSections(TestCaseWithClearCache):
    @pook.on
    def test_should_retry_failed_section_without_token_error(self):
        # given
        character = CharacterFactory()
        status = CharacterUpdateStatusFactory(
            character=character,
            section=Character.UpdateSection.SHIP,
            is_success=False,
            has_token_error=False,
            error_message="SSOUnavailableError",
        )
        ship_type = ShipTypeFactory()
        pook.get(
            make_esi_url(f"characters/{character.character_id}/ship"),
            reply=HTTPStatus.OK,
            response_json={
                "ship_item_id": 1000000016991,
                "ship_name": "Shooter Boy",
                "ship_type_id": ship_type.id,
            },
        )

        # when
        tasks.update_all_characters()

        # then
        status.refresh_from_db()
        self.assertTrue(status.is_success)
