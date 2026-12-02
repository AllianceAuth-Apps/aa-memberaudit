import json
from contextlib import contextmanager
from http import HTTPStatus
from pathlib import Path
from unittest.mock import patch

import pook
from redis.exceptions import LockError, LockNotOwnedError

from app_utils.testing import CacheFake, NoSocketsTestCase

from memberaudit.core import esi_status
from memberaudit.models import Character
from memberaudit.tests.utils import TestCaseWithClearCache

MODULE_PATH = "memberaudit.core.esi_status"


class TestEndpoint(NoSocketsTestCase):
    def test_can_create_valid_endpoint(self):
        # when
        ep = esi_status._Endpoint("GET", "/characters/{character_id}/assets")
        # then
        self.assertEqual(ep.method, "GET")
        self.assertEqual(ep.path, "/characters/{character_id}/assets")

    def test_should_normalize_path(self):
        cases = [
            ("/characters/{character_id}/assets", "/characters/{character_id}/assets"),
            ("/characters/{character_id}/assets/", "/characters/{character_id}/assets"),
            ("/Characters/{character_id}/Assets", "/characters/{character_id}/assets"),
            ("/characters//{character_id}/assets", "/characters/{character_id}/assets"),
            (
                " /characters/{character_id}/assets ",
                "/characters/{character_id}/assets",
            ),
        ]
        for path, want in cases:
            with self.subTest(path=path):
                # when
                ep = esi_status._Endpoint("GET", path)
                # then
                self.assertEqual(ep.path, want)

    def test_should_uppercase_method(self):
        # when
        ep = esi_status._Endpoint("get", "/characters/{character_id}/assets")
        # then
        self.assertEqual(ep.method, "GET")

    def test_should_not_allow_invalid_creation(self):
        cases = [
            ("", ""),
            ("", "/characters/{character_id}"),
            ("GET", ""),
            (1, "/characters/{character_id}"),
            ("GET", ["/characters/{character_id}"]),
        ]
        for method, path in cases:
            with self.subTest(method=method, path=path):
                with self.assertRaises(ValueError):
                    esi_status._Endpoint(method, path)


class CacheFake2(CacheFake):
    def __init__(self):
        super().__init__()
        self.lock_count = 0
        self.on_lock = None  # called when trying to acquire the lock
        self.acquire_error = None  # raised instead of acquiring the lock
        self.release_error = None  # raised when the lock is released

    @contextmanager
    def lock(self, key, timeout=None, blocking_timeout=None):
        self.lock_count += 1
        if self.on_lock:
            self.on_lock()
        if self.acquire_error:
            raise self.acquire_error
        yield None
        if self.release_error:
            raise self.release_error


@patch(MODULE_PATH + "._fetch_unavailable_sections", spec=True)
@patch(MODULE_PATH + ".cache", new_callable=CacheFake2)
class TestUnavailableSections(NoSocketsTestCase):
    def test_should_fetch_from_api_and_update_cache_when_cache_empty(
        self, _, mock_fetch_unavailable_sections
    ):
        v1 = {Character.UpdateSection.ASSETS}
        mock_fetch_unavailable_sections.return_value = v1
        x = esi_status.unavailable_sections()
        self.assertSetEqual(x, v1)

    def test_should_return_from_cache_when_cache_has_value(
        self, mock_cache: CacheFake2, _
    ):
        mock_cache.set(esi_status._CACHE_KEY, {Character.UpdateSection.ASSETS})
        x = esi_status.unavailable_sections()
        self.assertSetEqual(x, {Character.UpdateSection.ASSETS})

    def test_should_return_none_on_failure(self, _, mock_fetch_unavailable_sections):
        mock_fetch_unavailable_sections.return_value = None
        x = esi_status.unavailable_sections()
        self.assertIsNone(x)

    def test_should_return_cached_failure_without_refetching(
        self, _, mock_fetch_unavailable_sections
    ):
        # given
        mock_fetch_unavailable_sections.side_effect = [
            None,
            {Character.UpdateSection.ASSETS},
        ]
        esi_status.unavailable_sections()
        # when
        got = esi_status.unavailable_sections()
        # then
        self.assertIsNone(got)
        self.assertEqual(mock_fetch_unavailable_sections.call_count, 1)

    def test_should_cache_failure_with_short_timeout(
        self, mock_cache: CacheFake2, mock_fetch_unavailable_sections
    ):
        # given
        mock_fetch_unavailable_sections.return_value = None
        # when
        with patch.object(mock_cache, "set", wraps=mock_cache.set) as spy:
            esi_status.unavailable_sections()
        # then
        spy.assert_called_once_with(
            esi_status._CACHE_KEY,
            esi_status._CACHED_FAILURE,
            timeout=esi_status._CACHE_TIMEOUT_FAILURE,
        )

    def test_should_cache_result(self, _, mock_fetch_unavailable_sections):
        # given
        mock_fetch_unavailable_sections.return_value = {Character.UpdateSection.ASSETS}
        esi_status.unavailable_sections()
        # when
        got = esi_status.unavailable_sections()
        # then
        self.assertSetEqual(got, {Character.UpdateSection.ASSETS})
        self.assertEqual(mock_fetch_unavailable_sections.call_count, 1)

    def test_should_return_fetched_result_when_lock_expired_before_release(
        self, mock_cache: CacheFake2, mock_fetch_unavailable_sections
    ):
        # given
        mock_fetch_unavailable_sections.return_value = {Character.UpdateSection.ASSETS}
        mock_cache.release_error = LockNotOwnedError("lock expired")
        # when
        got = esi_status.unavailable_sections()
        # then
        self.assertSetEqual(got, {Character.UpdateSection.ASSETS})
        self.assertSetEqual(
            mock_cache.get(esi_status._CACHE_KEY), {Character.UpdateSection.ASSETS}
        )

    def test_should_return_cached_value_when_lock_wait_timed_out(
        self, mock_cache: CacheFake2, mock_fetch_unavailable_sections
    ):
        # given
        mock_cache.on_lock = lambda: mock_cache.set(
            esi_status._CACHE_KEY, {Character.UpdateSection.ASSETS}
        )
        mock_cache.acquire_error = LockError("timeout")
        # when
        got = esi_status.unavailable_sections()
        # then
        self.assertSetEqual(got, {Character.UpdateSection.ASSETS})
        mock_fetch_unavailable_sections.assert_not_called()

    def test_should_return_none_when_lock_wait_timed_out_and_cache_empty(
        self, mock_cache: CacheFake2, mock_fetch_unavailable_sections
    ):
        # given
        mock_cache.acquire_error = LockError("timeout")
        # when
        got = esi_status.unavailable_sections()
        # then
        self.assertIsNone(got)
        mock_fetch_unavailable_sections.assert_not_called()

    def test_should_not_lock_when_cache_has_value(
        self, mock_cache: CacheFake2, mock_fetch_unavailable_sections
    ):
        # given
        mock_cache.set(esi_status._CACHE_KEY, {Character.UpdateSection.ASSETS})
        # when
        got = esi_status.unavailable_sections()
        # then
        self.assertSetEqual(got, {Character.UpdateSection.ASSETS})
        self.assertEqual(mock_cache.lock_count, 0)
        mock_fetch_unavailable_sections.assert_not_called()

    def test_should_not_fetch_when_cache_filled_while_waiting_for_lock(
        self, mock_cache: CacheFake2, mock_fetch_unavailable_sections
    ):
        # given
        mock_cache.on_lock = lambda: mock_cache.set(
            esi_status._CACHE_KEY, {Character.UpdateSection.ASSETS}
        )
        # when
        got = esi_status.unavailable_sections()
        # then
        self.assertSetEqual(got, {Character.UpdateSection.ASSETS})
        self.assertEqual(mock_cache.lock_count, 1)
        mock_fetch_unavailable_sections.assert_not_called()


class TestUnavailableSections2(TestCaseWithClearCache):
    @pook.on
    def test_should_return_unavailable_sections_as_reported_by_ESI(self):
        # given
        pook.get(
            url="https://esi.evetech.net/meta/status",
            reply=HTTPStatus.OK,
            response_json={
                "routes": [
                    {
                        "method": "GET",
                        "path": "/characters/{character_id}/mail",
                        "status": "OK",
                    },
                    {
                        "method": "GET",
                        "path": "/characters/{character_id}/loyalty/points",
                        "status": "Down",
                    },
                    {
                        "method": "GET",
                        "path": "/characters/{character_id}/loyalty/points/xyz",
                        "status": "OK",
                    },
                ]
            },
        )

        # when
        got = esi_status._fetch_unavailable_sections()

        # then
        want = {Character.UpdateSection.LOYALTY}
        self.assertEqual(want, got)

    @pook.on
    def test_should_return_an_empty_set_when_all_sections_available(self):
        # given
        pook.get(
            url="https://esi.evetech.net/meta/status",
            reply=HTTPStatus.OK,
            response_json={
                "routes": [
                    {
                        "method": "GET",
                        "path": "/characters/{character_id}/mail",
                        "status": "OK",
                    },
                    {
                        "method": "GET",
                        "path": "/characters/{character_id}/loyalty/points",
                        "status": "OK",
                    },
                ]
            },
        )
        # when
        got = esi_status._fetch_unavailable_sections()
        # then
        want = set()
        self.assertEqual(want, got)

    @pook.on
    def test_should_not_fail_when_unused_write_endpoints_are_down(self):
        # given
        pook.get(
            url="https://esi.evetech.net/meta/status",
            reply=HTTPStatus.OK,
            response_json={
                "routes": [
                    {
                        "method": "DELETE",
                        "path": "/characters/{character_id}/fittings/{fitting_id}",
                        "status": "Down",
                    },
                    {
                        "method": "PUT",
                        "path": "/characters/{character_id}/mail/{mail_id}",
                        "status": "Down",
                    },
                    {
                        "method": "GET",
                        "path": "/characters/{character_id}/loyalty/points",
                        "status": "Down",
                    },
                ]
            },
        )
        # when
        got = esi_status._fetch_unavailable_sections()
        # then
        want = {Character.UpdateSection.LOYALTY}
        self.assertEqual(want, got)

    @pook.on
    def test_should_ignore_malformed_routes(self):
        # given
        pook.get(
            url="https://esi.evetech.net/meta/status",
            reply=HTTPStatus.OK,
            response_json={
                "routes": [
                    {"path": "/characters/{character_id}/mail", "status": "Down"},
                    {"method": "GET", "status": "Down"},
                    {"method": "GET", "path": "/characters/{character_id}/mail"},
                    {
                        "method": "",
                        "path": "/characters/{character_id}/mail",
                        "status": "Down",
                    },
                    {
                        "method": 1,
                        "path": "/characters/{character_id}/mail",
                        "status": "Down",
                    },
                    {
                        "method": "GET",
                        "path": ["/characters/{character_id}/mail"],
                        "status": "Down",
                    },
                    {
                        "method": "GET",
                        "path": "/characters/{character_id}/loyalty/points",
                        "status": "Down",
                    },
                ]
            },
        )
        # when
        got = esi_status._fetch_unavailable_sections()
        # then
        want = {Character.UpdateSection.LOYALTY}
        self.assertEqual(want, got)

    @pook.on
    def test_should_match_routes_in_non_canonical_format(self):
        # given
        pook.get(
            url="https://esi.evetech.net/meta/status",
            reply=HTTPStatus.OK,
            response_json={
                "routes": [
                    {
                        "method": "get",
                        "path": "/characters/{character_id}/loyalty/points/",
                        "status": "down",
                    },
                    {
                        "method": "GET",
                        "path": "/Characters/{character_id}/Skills",
                        "status": "DOWN",
                    },
                ]
            },
        )
        # when
        got = esi_status._fetch_unavailable_sections()
        # then
        want = {Character.UpdateSection.LOYALTY, Character.UpdateSection.SKILLS}
        self.assertEqual(want, got)

    @pook.on
    def test_should_report_contacts_unavailable_when_labels_endpoint_is_down(self):
        # given
        pook.get(
            url="https://esi.evetech.net/meta/status",
            reply=HTTPStatus.OK,
            response_json={
                "routes": [
                    {
                        "method": "GET",
                        "path": "/characters/{character_id}/contacts",
                        "status": "OK",
                    },
                    {
                        "method": "GET",
                        "path": "/characters/{character_id}/contacts/labels",
                        "status": "Down",
                    },
                ]
            },
        )
        # when
        got = esi_status._fetch_unavailable_sections()
        # then
        want = {Character.UpdateSection.CONTACTS}
        self.assertEqual(want, got)

    @pook.on
    def test_should_ignore_routes_which_are_not_objects(self):
        # given
        pook.get(
            url="https://esi.evetech.net/meta/status",
            reply=HTTPStatus.OK,
            response_json={
                "routes": [
                    "/characters/{character_id}/mail",
                    {
                        "method": "GET",
                        "path": "/characters/{character_id}/loyalty/points",
                        "status": "Down",
                    },
                ]
            },
        )
        # when
        got = esi_status._fetch_unavailable_sections()
        # then
        want = {Character.UpdateSection.LOYALTY}
        self.assertEqual(want, got)

    @pook.on
    def test_should_report_when_esi_status_could_not_be_fetched(self):
        # given
        pook.get(
            url="https://esi.evetech.net/meta/status",
            reply=HTTPStatus.INTERNAL_SERVER_ERROR,
            response_json={"error": "some error"},
        )
        # when
        got = esi_status._fetch_unavailable_sections()
        # then
        self.assertIsNone(got)

    @pook.on
    def test_should_return_as_error_when_no_endpoints_are_returned(self):
        # given
        pook.get(
            url="https://esi.evetech.net/meta/status",
            reply=HTTPStatus.OK,
            response_json={"routes": []},
        )
        # when
        got = esi_status._fetch_unavailable_sections()
        # then
        self.assertIsNone(got)


class TestDetermineUnavailableSections(NoSocketsTestCase):
    def test_should_return_none_when_routes_are_invalid(self):
        cases = [
            {},
            {"routes": None},
            {"routes": []},
            {"routes": "oops"},
            {"routes": {"method": "GET"}},
        ]
        for route_status in cases:
            with self.subTest(route_status=route_status):
                # when
                got = esi_status._determine_unavailable_sections(route_status)
                # then
                self.assertIsNone(got)

    def test_should_log_warning_when_routes_are_invalid(self):
        # when
        with self.assertLogs(esi_status.logger, level="WARNING") as cm:
            esi_status._determine_unavailable_sections({"routes": []})
        # then
        self.assertEqual(len(cm.output), 1)
        self.assertIn("no valid routes", cm.output[0])

    def test_should_return_none_when_all_routes_are_malformed(self):
        cases = [
            # e.g. "status" renamed by ESI
            {
                "routes": [
                    {
                        "method": "GET",
                        "path": "/characters/{character_id}/skills",
                        "state": "Down",
                    }
                ]
            },
            {"routes": ["/characters/{character_id}/skills"]},
            {
                "routes": [
                    {
                        "method": "GET",
                        "path": "/characters/{character_id}/skills",
                        "status": 1,
                    }
                ]
            },
        ]
        for route_status in cases:
            with self.subTest(route_status=route_status):
                # when
                got = esi_status._determine_unavailable_sections(route_status)
                # then
                self.assertIsNone(got)

    def test_should_log_warning_when_some_routes_are_malformed(self):
        # given
        route_status = {
            "routes": [
                {
                    "method": "GET",
                    "path": "/characters/{character_id}/skills",
                    "status": "OK",
                },
                {"method": "GET", "path": "/characters/{character_id}/skills"},
            ]
        }
        # when
        with self.assertLogs(esi_status.logger, level="WARNING") as cm:
            got = esi_status._determine_unavailable_sections(route_status)
        # then
        self.assertSetEqual(got, set())
        self.assertEqual(len(cm.output), 1)
        self.assertIn("1 of 2", cm.output[0])

    def test_should_not_log_when_all_routes_are_valid(self):
        # given
        route_status = {
            "routes": [
                {
                    "method": "GET",
                    "path": "/characters/{character_id}/skills",
                    "status": "OK",
                },
                {
                    "method": "GET",
                    "path": "/characters/{character_id}/mail",
                    "status": "Down",
                },
            ]
        }
        # when
        with self.assertNoLogs(esi_status.logger, level="WARNING"):
            got = esi_status._determine_unavailable_sections(route_status)
        # then
        self.assertSetEqual(got, {Character.UpdateSection.MAILS})


class TestFetchRouteStatus(TestCaseWithClearCache):
    @pook.on
    def test_can_fetch_route_status(self):
        # given
        pook.get(
            url="https://esi.evetech.net/meta/status",
            reply=HTTPStatus.OK,
            response_json={
                "routes": [
                    {
                        "method": "GET",
                        "path": "/characters/{character_id}/mail",
                        "status": "OK",
                    },
                ]
            },
        )
        # when
        got = esi_status._fetch_route_status()
        # then
        want = {
            "routes": [
                {
                    "method": "GET",
                    "path": "/characters/{character_id}/mail",
                    "status": "OK",
                },
            ]
        }
        self.assertEqual(want, got)

    @pook.on
    def test_should_report_http_error(self):
        # given
        pook.get(
            url="https://esi.evetech.net/meta/status",
            reply=HTTPStatus.INTERNAL_SERVER_ERROR,
            response_json={"error": "some error"},
        )
        # when
        got = esi_status._fetch_route_status()
        # then
        self.assertIsNone(got)

    @pook.on
    def test_should_report_json_error(self):
        # given
        pook.get(
            url="https://esi.evetech.net/meta/status",
            reply=HTTPStatus.OK,
            response_body="this is not json",
        )
        # when
        got = esi_status._fetch_route_status()
        # then
        self.assertIsNone(got)

    @pook.on
    def test_should_report_json_which_is_not_an_object(self):
        # given
        pook.get(
            url="https://esi.evetech.net/meta/status",
            reply=HTTPStatus.OK,
            response_json=[],
        )
        # when
        got = esi_status._fetch_route_status()
        # then
        self.assertIsNone(got)


@patch(MODULE_PATH + ".sleep", lambda x: None)
class TestGetRouteStatus(TestCaseWithClearCache):
    @pook.on
    def test_should_return_response_when_ok(self):
        pook.get(
            url="https://esi.evetech.net/meta/status",
            reply=HTTPStatus.OK,
            response_body="ok",
        )
        # when
        got = esi_status._get_route_status()
        # then
        self.assertTrue(got.ok)
        self.assertEqual(got.text, "ok")
        self.assertTrue(pook.isdone())

    @pook.on
    def test_should_return_most_errors_directly(self):
        pook.get(
            url="https://esi.evetech.net/meta/status",
            reply=HTTPStatus.INTERNAL_SERVER_ERROR,
            response_json={"error": "some error"},
        )
        # when
        got = esi_status._get_route_status()
        # then
        self.assertEqual(got.status_code, 500)
        self.assertTrue(pook.isdone())

    @pook.on
    def test_should_retry_on_specific_errors(self):
        pook.get(
            url="https://esi.evetech.net/meta/status",
            reply=HTTPStatus.SERVICE_UNAVAILABLE,
            response_json={"error": "some error"},
            times=3,
        )
        # when
        got = esi_status._get_route_status()
        # then
        self.assertEqual(got.status_code, 503)
        self.assertTrue(pook.isdone())


class TestSectionEndpointsDef(NoSocketsTestCase):
    def test_all_sections_must_have_endpoints_defined(self):
        excluded = {Character.UpdateSection.SKILL_SETS}
        for s in Character.UpdateSection:
            if s in excluded:
                continue
            if s not in esi_status._REQUIRED_ENDPOINTS_FOR_SECTIONS:
                self.fail(f"does not cover section: {s}")
            if len(esi_status._REQUIRED_ENDPOINTS_FOR_SECTIONS[s]) == 0:
                self.fail(f"missing endpoints definition for section: {s}")

    def test_section_endpoints_must_be_valid(self):
        # given
        p = Path(__file__).parent / "esi_status_example.json"
        with p.open("r", encoding="utf8") as f:
            status = json.load(f)

        valid_endpoints = {(ep["method"], ep["path"]) for ep in status["routes"]}
        for s, endpoints in esi_status._REQUIRED_ENDPOINTS_FOR_SECTIONS.items():
            endpoints: list[esi_status._Endpoint]
            for ep in endpoints:
                if (ep.method, ep.path) not in valid_endpoints:
                    self.fail(f"{s}: invalid path: {ep}")
                    self.fail(f"{s}: invalid path: {ep}")
