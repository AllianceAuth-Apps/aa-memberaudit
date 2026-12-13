# ruff: noqa: E402
"""
This is a standalone scripts that creates invalid structure ids
in order to test the ESI error rate limit handling for structures
"""

from app_utils.scripts import start_django

start_django()

import random

from memberaudit.models import Character, Location

print("Trying to resolve multiple random structure IDs...")
character = Character.objects.first()
token = character.fetch_token()
base_structure_id = 1000000000000

for _ in range(120):
    random_structure_id = random.randint(1000000000000, 1100000000000)
    Location.objects.update_or_create_esi_async(id=random_structure_id, token=token)

print("Completed.")
