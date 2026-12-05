"""Fill tabs that ESI left empty with fake data, so their screenshots are not blank.

Run inside the Django shell of the dev site, e.g.:

    CHARACTER_ID=95391458 python manage.py shell < test_data.py

Adds a bio and a corporation title. The next update of these sections from ESI
replaces them with the real data again.
"""

import os

from memberaudit.models import Character, CharacterDetails

STANZAS = [
    [
        "Some warp to Jita, haul and trade,",
        "some hold a gate till hulls are frayed,",
        "some run the numbers, scan the stars,",
        "some lose a Titan, wear the scars.",
    ],
    [
        "And some of us, through downtime's wait,",
        "write tools instead of holding gate:",
        "a killboard parsed, a fit made plain,",
        "a map that shows the wormhole chain.",
    ],
    [
        "We never undock, but still we play:",
        "we x up for the CTA,",
        "then push the build that pings the fleet",
        "and makes the doctrine fits complete.",
    ],
    [
        "So count us when the war is won,",
        "the devs who shipped at half past one.",
        "New Eden's built by more than ships in flight;",
        "it's built by those who code all night.",
    ],
]
TITLE = "Night Shift Developer"

character_id = int(os.environ["CHARACTER_ID"])
character = Character.objects.get(eve_character__character_id=character_id)

# bios are stored in EVE's XML format, like they come from ESI
body = "<br><br>".join("<br>".join(stanza) for stanza in STANZAS)
details = CharacterDetails.objects.get(character=character)
details.description = (
    f'<font size="13" color="#bfffffff"><b>The Other Fleet</b><br><br>{body}</font>'
)
details.save(update_fields=["description"])

character.titles.get_or_create(title_id=1, defaults={"name": TITLE})
print(f"Added fake bio and title to {character}")
