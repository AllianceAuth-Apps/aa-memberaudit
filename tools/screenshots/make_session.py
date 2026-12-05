"""Create or delete a login session for taking screenshots.

Run inside the Django shell of the dev site, e.g.:

    CHARACTER_ID=95391458 python manage.py shell < make_session.py
    DELETE_SESSION=1 python manage.py shell < make_session.py

The session belongs to the owner of the character, so no EVE SSO login is needed.
The session key is stored in the repo's .temp/screenshots/session.json,
which is gitignored and must never be committed.
"""

import json
import os
from importlib import import_module
from pathlib import Path

from django.conf import settings

import memberaudit
from memberaudit.models import Character

DARK_THEME = "allianceauth.theme.darkly.auth_hooks.DarklyThemeHook"

out_dir = Path(memberaudit.__file__).resolve().parents[1] / ".temp" / "screenshots"
session_file = out_dir / "session.json"
engine = import_module(settings.SESSION_ENGINE)

if os.environ.get("DELETE_SESSION"):
    data = json.loads(session_file.read_text())
    engine.SessionStore(session_key=data["session_key"]).delete()
    session_file.unlink()
    print("Session deleted")
else:
    character_id = int(os.environ["CHARACTER_ID"])
    character = Character.objects.get(eve_character__character_id=character_id)
    user = character.eve_character.character_ownership.user

    session = engine.SessionStore()
    session["_auth_user_id"] = str(user.pk)
    session["_auth_user_backend"] = settings.AUTHENTICATION_BACKENDS[0]
    session["_auth_user_hash"] = user.get_session_auth_hash()
    session["THEME"] = DARK_THEME  # AA only applies the user's theme on SSO login
    session.create()

    out_dir.mkdir(parents=True, exist_ok=True)
    session_file.write_text(
        json.dumps(
            {
                "cookie_name": settings.SESSION_COOKIE_NAME,
                "session_key": session.session_key,
                "character_pk": character.pk,
            }
        )
    )
    print(f"Session created for user {user.username}, stored in {session_file}")
