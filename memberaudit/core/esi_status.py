"""Determine which character sections are currently reported as unavailable by ESI."""

import dataclasses
import posixpath
import random
from http import HTTPStatus
from time import sleep
from typing import Any

import requests
from redis.exceptions import LockError, LockNotOwnedError
from requests.exceptions import RequestException

from django.conf import settings
from django.core.cache import cache

from allianceauth.services.hooks import get_extension_logger

from memberaudit import __version__
from memberaudit.models import Character

logger = get_extension_logger(__name__)

_CACHE_KEY = "memberaudit-esi-status"
_CACHE_TIMEOUT = 120
_CACHE_TIMEOUT_FAILURE = 15
_CACHED_FAILURE = "failed"  # sentinel
_ESI_STATUS_JSON_URL = "https://esi.evetech.net/meta/status"
_COMPATIBILITY_DATE = "2025-12-16"
_MAX_RETRIES = 3
_REQUEST_TIMEOUT = (5, 30)
_LOCK_TIMEOUT = 150  # auto-expiry, so a dead holder can't block forever
_LOCK_BLOCKING_TIMEOUT = 100  # < _LOCK_TIMEOUT, so waiters give up first


@dataclasses.dataclass(frozen=True)
class _Endpoint:
    """A ESI endpoint."""

    method: str
    path: str

    def __post_init__(self):
        if (
            not self.method
            or not self.path
            or not isinstance(self.method, str)
            or not isinstance(self.path, str)
        ):
            raise ValueError(f"invalid: {self}")
        object.__setattr__(self, "method", self.method.upper())
        object.__setattr__(self, "path", _normalize_path(self.path))


def _normalize_path(path: str) -> str:
    """Return a normalized ESI path, e.g. '/Characters//{id}/assets/' -> '/characters/{id}/assets'."""
    path = posixpath.normpath(path.strip())
    return path.lower()


_REQUIRED_ENDPOINTS_FOR_SECTIONS = {
    Character.UpdateSection.ASSETS: [
        _Endpoint("GET", "/characters/{character_id}/assets"),
        _Endpoint("POST", "/characters/{character_id}/assets/names"),
    ],
    Character.UpdateSection.ATTRIBUTES: [
        _Endpoint("GET", "/characters/{character_id}/attributes"),
    ],
    Character.UpdateSection.CHARACTER_DETAILS: [
        _Endpoint("GET", "/characters/{character_id}"),
    ],
    Character.UpdateSection.CONTACTS: [
        _Endpoint("GET", "/characters/{character_id}/contacts"),
        _Endpoint("GET", "/characters/{character_id}/contacts/labels"),
    ],
    Character.UpdateSection.CONTRACTS: [
        _Endpoint("GET", "/characters/{character_id}/contracts"),
        _Endpoint("GET", "/characters/{character_id}/contracts/{contract_id}/bids"),
        _Endpoint("GET", "/characters/{character_id}/contracts/{contract_id}/items"),
    ],
    Character.UpdateSection.CORPORATION_HISTORY: [
        _Endpoint("GET", "/characters/{character_id}/corporationhistory"),
    ],
    Character.UpdateSection.FW_STATS: [
        _Endpoint("GET", "/characters/{character_id}/fw/stats"),
    ],
    Character.UpdateSection.IMPLANTS: [
        _Endpoint("GET", "/characters/{character_id}/implants"),
    ],
    Character.UpdateSection.JUMP_CLONES: [
        _Endpoint("GET", "/characters/{character_id}/clones"),
    ],
    Character.UpdateSection.LOCATION: [
        _Endpoint("GET", "/characters/{character_id}/location"),
    ],
    Character.UpdateSection.LOYALTY: [
        _Endpoint("GET", "/characters/{character_id}/loyalty/points"),
    ],
    Character.UpdateSection.MAILS: [
        _Endpoint("GET", "/characters/{character_id}/mail"),
        _Endpoint("GET", "/characters/{character_id}/mail/labels"),
        _Endpoint("GET", "/characters/{character_id}/mail/lists"),
        _Endpoint("GET", "/characters/{character_id}/mail/{mail_id}"),
    ],
    Character.UpdateSection.MINING_LEDGER: [
        _Endpoint("GET", "/characters/{character_id}/mining"),
    ],
    Character.UpdateSection.ONLINE_STATUS: [
        _Endpoint("GET", "/characters/{character_id}/online"),
    ],
    Character.UpdateSection.PLANETS: [
        _Endpoint("GET", "/characters/{character_id}/planets"),
    ],
    Character.UpdateSection.ROLES: [
        _Endpoint("GET", "/characters/{character_id}/roles"),
    ],
    Character.UpdateSection.SHIP: [
        _Endpoint("GET", "/characters/{character_id}/ship"),
    ],
    Character.UpdateSection.SKILLS: [
        _Endpoint("GET", "/characters/{character_id}/skills"),
    ],
    Character.UpdateSection.SKILL_QUEUE: [
        _Endpoint("GET", "/characters/{character_id}/skillqueue"),
    ],
    Character.UpdateSection.STANDINGS: [
        _Endpoint("GET", "/characters/{character_id}/standings"),
    ],
    Character.UpdateSection.TITLES: [
        _Endpoint("GET", "/characters/{character_id}/titles"),
    ],
    Character.UpdateSection.WALLET_BALLANCE: [
        _Endpoint("GET", "/characters/{character_id}/wallet"),
    ],
    Character.UpdateSection.WALLET_JOURNAL: [
        _Endpoint("GET", "/characters/{character_id}/wallet/journal"),
    ],
    Character.UpdateSection.WALLET_TRANSACTIONS: [
        _Endpoint("GET", "/characters/{character_id}/wallet/transactions"),
    ],
}
"""Endpoints which must be available for an endpoint to function."""


def unavailable_sections() -> set[Character.UpdateSection] | None:
    """Returns a set of all sections which endpoints are currently
    reported as "Down" by ESI. Returns None if there was a failure.

    An empty set means that all sections are available.

    Results are cached.
    """
    sections = cache.get(_CACHE_KEY)  # fast path: no lock on a cache hit
    if sections is not None:
        return _from_cache(sections)

    try:
        with cache.lock(
            "memberaudit-esi-status-lock",
            timeout=_LOCK_TIMEOUT,
            blocking_timeout=_LOCK_BLOCKING_TIMEOUT,
        ):
            # cache may have changed while waiting for lock
            sections = cache.get(_CACHE_KEY)
            if sections is not None:
                return _from_cache(sections)

            sections = _fetch_unavailable_sections()
            if sections is None:
                # remember failure briefly, so waiters don't all refetch in turn
                cache.set(_CACHE_KEY, _CACHED_FAILURE, timeout=_CACHE_TIMEOUT_FAILURE)
                return None
            cache.set(_CACHE_KEY, sections, timeout=_CACHE_TIMEOUT)
            return sections

    except LockNotOwnedError:
        logger.warning("ESI status lock expired before it was released.")
        return _from_cache(sections)

    except LockError:
        logger.warning("Failed to acquire ESI status lock in time.")
        # cache may have changed while waiting for lock
        return _from_cache(cache.get(_CACHE_KEY))


def _from_cache(value) -> set[Character.UpdateSection] | None:
    return None if value == _CACHED_FAILURE else value


def _fetch_unavailable_sections() -> set[Character.UpdateSection] | None:
    route_status = _fetch_route_status()
    if route_status is None:
        return None

    return _determine_unavailable_sections(route_status)


def _fetch_route_status() -> dict[str, Any] | None:
    try:
        r = _get_route_status()
        r.raise_for_status()
        route_status = r.json()
    except RequestException as exc:
        logger.warning("Failed to get ESI status. Error: %s", exc)
        return None

    if not isinstance(route_status, dict):
        logger.warning("Received invalid ESI status: %s", route_status)
        return None

    return route_status


def _get_route_status() -> requests.Response:
    """Fetch status for routes from ESI. Retry on common HTTP errors."""
    email = getattr(settings, "ESI_USER_CONTACT_EMAIL", "kalkoken87@gmail.com")

    retry_count = 0
    while True:
        response = requests.get(
            _ESI_STATUS_JSON_URL,
            timeout=_REQUEST_TIMEOUT,
            headers={
                "User-Agent": f"aa-memberaudit v{__version__} ({email})",
                "X-Compatibility-Date": _COMPATIBILITY_DATE,
            },
        )
        logger.debug(
            "esi status response: %s %s %s",
            response.status_code,
            response.headers,
            response.text,
        )
        if response.status_code not in {
            HTTPStatus.BAD_GATEWAY,
            HTTPStatus.SERVICE_UNAVAILABLE,
            HTTPStatus.GATEWAY_TIMEOUT,
        }:
            break

        retry_count += 1
        if retry_count == _MAX_RETRIES:
            break

        # random is used for backoff jitter only
        wait_secs = 0.1 * (random.uniform(2, 4) ** retry_count)  # noqa: S311
        logger.warning(
            "HTTP status code %s - Try %s/%s - Delay %f",
            response.status_code,
            retry_count,
            _MAX_RETRIES,
            wait_secs,
        )
        sleep(wait_secs)

    return response


def _determine_unavailable_sections(
    route_status: dict[str, list[dict[str, Any]]],
) -> set[Character.UpdateSection] | None:
    routes = route_status.get("routes")
    if not isinstance(routes, list) or not routes:
        logger.warning("ESI status contains no valid routes: %s", route_status)
        return None

    red_endpoints: set[_Endpoint] = set()
    malformed_count = 0
    for r in routes:
        if not isinstance(r, dict):
            malformed_count += 1
            continue
        method = _str_value(r, "method")
        path = _str_value(r, "path")
        status = _str_value(r, "status")
        if not method or not path or not status:
            malformed_count += 1
            continue
        if status.lower() != "down":
            continue
        try:
            red_endpoints.add(_Endpoint(method, path))
        except ValueError:
            malformed_count += 1

    if malformed_count == len(routes):
        logger.warning("ESI status contains only malformed routes.")
        return None

    if malformed_count:
        logger.warning(
            "Ignored %d of %d malformed routes in ESI status.",
            malformed_count,
            len(routes),
        )

    if not red_endpoints:
        return set()

    sections: set[Character.UpdateSection] = set()
    for section, endpoints in _REQUIRED_ENDPOINTS_FOR_SECTIONS.items():
        if any(ep in red_endpoints for ep in endpoints):
            sections.add(section)
    return sections


def _str_value(d: dict, k: str) -> str:
    """Return d[k] if it is a str, else an empty string."""
    v = d.get(k)
    return v if isinstance(v, str) else ""
