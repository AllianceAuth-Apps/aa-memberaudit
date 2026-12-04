"""Launcher views."""

import datetime as dt
import hashlib

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.models import Permission
from django.core.cache import cache
from django.db import transaction
from django.db.models import Sum
from django.http import HttpRequest, HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.html import format_html
from django.utils.timezone import now
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_http_methods
from esi.decorators import token_required

from allianceauth.eveonline.models import EveCharacter
from allianceauth.notifications import notify
from allianceauth.services.hooks import get_extension_logger
from app_utils.django import users_with_permission

from memberaudit import __title__, tasks
from memberaudit.app_settings import MEMBERAUDIT_TASKS_NORMAL_PRIORITY
from memberaudit.core import player_count
from memberaudit.models import (
    Character,
    CharacterAsset,
    CharacterMiningLedgerEntry,
    CharacterSkillpoints,
    CharacterWalletBalance,
    CharacterWalletJournalEntry,
    ComplianceGroupDesignation,
)
from memberaudit.views._common import add_common_context

logger = get_extension_logger(__name__)

DASHBOARD_ASSET_VALUE_CACHE_TIMEOUT = 5 * 60


@login_required
@permission_required("memberaudit.basic_access")
def index(request):
    """Render index view."""
    return redirect("memberaudit:launcher")


@login_required
@permission_required("memberaudit.basic_access")
def launcher(request) -> HttpResponse:
    """Render launcher view."""
    context_1 = _dashboard_panel(request)
    context_2 = _characters_panel(request)
    context = add_common_context(request, {**context_1, **context_2})
    return render(request, "memberaudit/launcher.html", context)


def _dashboard_panel(request: HttpRequest) -> dict:
    """Render context for dashboard panel."""
    characters = list(Character.objects.owned_by_user(request.user))
    total_wallet_isk = CharacterWalletBalance.objects.filter(
        character__in=characters
    ).aggregate(Sum("total"))["total__sum"]

    # current month is determined in EVE time (UTC)
    today = now().date()
    first_of_month = dt.datetime(today.year, today.month, 1, tzinfo=dt.timezone.utc)
    mining_entries = CharacterMiningLedgerEntry.objects.filter(character__in=characters)
    total_mined_isk = (
        mining_entries.filter(date__year=today.year, date__month=today.month)
        .annotate_pricing()
        .aggregate(Sum("total"))["total__sum"]
        or 0
    )

    wallet_entries = CharacterWalletJournalEntry.objects.filter(
        character__in=characters
    )
    total_ratted_isk = (
        wallet_entries.filter(
            ref_type="bounty_prizes",
            date__gte=first_of_month,
        ).aggregate(Sum("amount"))["amount__sum"]
        or 0
    )

    total_character_skillpoints = CharacterSkillpoints.objects.filter(
        character__in=characters
    ).aggregate(Sum("total"))["total__sum"]

    known_characters_count = EveCharacter.objects.filter(
        character_ownership__user=request.user
    ).count()
    registered_count = len(characters)
    try:
        registered_percent = round(registered_count / known_characters_count * 100)
    except ZeroDivisionError:
        registered_percent = None

    context = {
        "registered_count": registered_count,
        "known_characters_count": known_characters_count,
        "registered_percent": registered_percent,
        "total_wallet_isk": total_wallet_isk,
        "total_mined_isk": total_mined_isk,
        "total_ratted_isk": total_ratted_isk,
        "total_character_skillpoints": total_character_skillpoints,
    }
    return context


def _characters_panel(request: HttpRequest) -> dict:
    """Render context for character panel."""
    owned_chars_query = (
        EveCharacter.objects.filter(character_ownership__user=request.user)
        .select_related(
            "memberaudit_character",
            "memberaudit_character__location",
            "memberaudit_character__location__eve_solar_system",
            "memberaudit_character__location__location__eve_solar_system",
            "memberaudit_character__location__location__eve_solar_system__eve_constellation__eve_region",
            "memberaudit_character__skillpoints",
            "memberaudit_character__unread_mail_count",
            "memberaudit_character__wallet_balance",
        )
        .order_by("character_name")
    )
    has_auth_characters = owned_chars_query.exists()
    auth_characters = []
    unregistered_chars = []
    for eve_character in owned_chars_query:
        try:
            character: Character = eve_character.memberaudit_character
        except AttributeError:
            unregistered_chars.append(eve_character.character_name)
        else:
            needs_refresh = character.is_disabled or character.has_token_issue()
            auth_characters.append(
                {
                    "character_id": eve_character.character_id,
                    "character_name": eve_character.character_name,
                    "character": character,
                    "total_update_status": character.calc_total_update_status(),
                    "needs_refresh": needs_refresh,
                    "alliance_id": eve_character.alliance_id,
                    "alliance_name": eve_character.alliance_name,
                    "corporation_id": eve_character.corporation_id,
                    "corporation_name": eve_character.corporation_name,
                }
            )

    unregistered_chars = sorted(unregistered_chars)
    characters_need_token_refresh = sorted(
        obj["character_name"] for obj in auth_characters if obj["needs_refresh"]
    )

    try:
        main_character_id = request.user.profile.main_character.character_id
    except AttributeError:
        main_character_id = None

    context = {
        "page_title": _("My Characters"),
        "auth_characters": auth_characters,
        "has_auth_characters": has_auth_characters,
        "unregistered_chars": unregistered_chars,
        "has_registered_characters": len(auth_characters) > 0,
        "main_character_id": main_character_id,
        "characters_need_token_refresh": characters_need_token_refresh,
    }

    return context


@login_required
@permission_required("memberaudit.basic_access")
@token_required(scopes=Character.esi_scopes())
def add_character(request, token) -> HttpResponse:
    """Render add character view."""
    eve_character = get_object_or_404(EveCharacter, character_id=token.character_id)
    with transaction.atomic():
        character = Character.objects.update_or_create(
            eve_character=eve_character, defaults={"is_disabled": False}
        )[0]
    tasks.update_character.apply_async(
        kwargs={
            "character_pk": character.pk,
            "force_update": True,
            "ignore_stale": True,
        },
        priority=MEMBERAUDIT_TASKS_NORMAL_PRIORITY,
    )
    messages.success(
        request,
        format_html(
            "<strong>{}</strong> {}",
            eve_character,
            _(
                "has been registered. "
                "Note that it can take a minute until all character data is visible."
            ),
        ),
    )
    if ComplianceGroupDesignation.objects.exists():
        tasks.update_compliance_groups_for_user.apply_async(
            args=[request.user.pk], priority=MEMBERAUDIT_TASKS_NORMAL_PRIORITY
        )
    return redirect("memberaudit:launcher")


@login_required
@permission_required("memberaudit.basic_access")
@require_http_methods(["POST"])
def remove_character(request: HttpRequest, character_pk: int) -> HttpResponse:
    """Render remove character view."""
    character = get_object_or_404(Character, pk=character_pk)
    if not character.user or character.user != request.user:
        return HttpResponseForbidden(
            f"No permission to remove character with pk {character_pk}"
        )

    character_name = character.eve_character.character_name

    # Notify that character has been dropped
    permission_to_notify = Permission.objects.select_related("content_type").get(
        content_type__app_label=Character._meta.app_label,
        codename="notified_on_character_removal",
    )
    title = _("%s: Character has been removed!") % __title__
    message = _("%(user)s has removed character %(character)s") % {
        "user": request.user,
        "character": character_name,
    }
    for to_notify in users_with_permission(permission_to_notify):
        if character.user_has_scope(to_notify):
            notify(user=to_notify, title=title, message=message, level="INFO")

    character.delete()
    messages.success(request, _("Removed character %s as requested.") % character_name)

    if ComplianceGroupDesignation.objects.exists():
        tasks.update_compliance_groups_for_user.apply_async(
            args=[request.user.pk], priority=MEMBERAUDIT_TASKS_NORMAL_PRIORITY
        )

    return redirect("memberaudit:launcher")


@login_required
@permission_required(["memberaudit.basic_access", "memberaudit.share_characters"])
@require_http_methods(["POST"])
def share_character(request: HttpRequest, character_pk: int) -> HttpResponse:
    """Render share character view."""
    character = get_object_or_404(Character, pk=character_pk)

    if not character.user or character.user != request.user:
        return HttpResponseForbidden("Forbidden to share character not owned by you.")

    character.is_shared = True
    character.shared_at = now()
    character.save()
    return redirect("memberaudit:launcher")


@login_required
@permission_required("memberaudit.basic_access")
@require_http_methods(["POST"])
def unshare_character(request: HttpRequest, character_pk: int) -> HttpResponse:
    """Render unshare character view."""
    character = get_object_or_404(Character, pk=character_pk)

    if not character.user or character.user != request.user:
        return HttpResponseForbidden("Forbidden to unshare character not owned by you.")

    character.is_shared = False
    character.shared_at = None
    character.save()
    return redirect("memberaudit:launcher")


@login_required
@permission_required("memberaudit.basic_access")
def dashboard_asset_value(request: HttpRequest) -> HttpResponse:
    """Render total asset value, loaded async and cached because the query is slow."""
    character_pks = sorted(
        Character.objects.owned_by_user(request.user).values_list("pk", flat=True)
    )
    key = _dashboard_asset_value_cache_key(request.user.pk, character_pks)
    total_asset_value = cache.get(key)
    if total_asset_value is None:
        total_asset_value = CharacterAsset.objects.filter(
            character__pk__in=character_pks
        ).total_value()
        if total_asset_value is not None:  # so newly synced assets show up right away
            cache.set(
                key, total_asset_value, timeout=DASHBOARD_ASSET_VALUE_CACHE_TIMEOUT
            )

    return render(
        request,
        "memberaudit/partials/launcher/dashboard_asset_value.html",
        {"total_asset_value": total_asset_value},
    )


def _dashboard_asset_value_cache_key(user_pk: int, character_pks: list[int]) -> str:
    # character pks in the key, so adding or removing characters shows up right away
    pks_hash = hashlib.sha256(",".join(map(str, character_pks)).encode()).hexdigest()
    return f"memberaudit-dashboard-asset-value-{user_pk}-{pks_hash}"


@login_required
@permission_required("memberaudit.basic_access")
def player_count_data(request: HttpRequest) -> JsonResponse:
    """Return current Eve player count."""
    pc = player_count.get()
    data = {"player_count": pc}
    return JsonResponse(data)
