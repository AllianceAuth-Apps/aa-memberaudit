"""Reset token errors which were falsely recorded during SSO outages."""

from django.db import migrations
from django.db.models import Count

# scopes required to update all sections which are always enabled,
# frozen at the time of this migration
REQUIRED_SCOPES = [
    "esi-assets.read_assets.v1",
    "esi-characters.read_contacts.v1",
    "esi-characters.read_fw_stats.v1",
    "esi-characters.read_loyalty.v1",
    "esi-characters.read_standings.v1",
    "esi-characters.read_titles.v1",
    "esi-clones.read_clones.v1",
    "esi-clones.read_implants.v1",
    "esi-contracts.read_character_contracts.v1",
    "esi-industry.read_character_mining.v1",
    "esi-location.read_location.v1",
    "esi-location.read_online.v1",
    "esi-location.read_ship_type.v1",
    "esi-mail.read_mail.v1",
    "esi-planets.manage_planets.v1",
    "esi-skills.read_skillqueue.v1",
    "esi-skills.read_skills.v1",
    "esi-universe.read_structures.v1",
    "esi-wallet.read_character_wallet.v1",
]


def reset_token_errors(apps, schema_editor):
    """Reset token errors for sections of characters which still have a token
    with all required scopes.
    """
    CharacterUpdateStatus = apps.get_model("memberaudit", "CharacterUpdateStatus")
    Token = apps.get_model("esi", "Token")

    statuses_with_token_error = CharacterUpdateStatus.objects.filter(
        has_token_error=True
    )
    flagged_character_ids = list(
        statuses_with_token_error.order_by()
        .values_list("character__eve_character__character_id", flat=True)
        .distinct()
    )
    # only required scopes are counted, so tokens may have additional scopes
    character_ids_with_token = list(
        Token.objects.filter(
            character_id__in=flagged_character_ids,
            scopes__name__in=REQUIRED_SCOPES,
        )
        .annotate(num_scopes=Count("scopes", distinct=True))
        .filter(num_scopes=len(REQUIRED_SCOPES))
        .values_list("character_id", flat=True)
    )
    statuses_with_token_error.filter(
        character__eve_character__character_id__in=character_ids_with_token
    ).update(has_token_error=False)


class Migration(migrations.Migration):
    dependencies = [
        ("memberaudit", "0021_add_sharing_timeout"),
        ("esi", "0013_squashed_0012_fix_token_type_choices"),
    ]

    operations = [
        migrations.RunPython(reset_token_errors, migrations.RunPython.noop),
    ]
