"""Logic for standings in Eve Online."""

from django.db import models
from django.utils.translation import gettext_lazy as _


class Standing(models.IntegerChoices):
    """An Eve Online standing."""

    EXCELLENT = 10, _("excellent standing")
    GOOD = 5, _("good standing")
    NEUTRAL = 0, _("neutral standing")
    BAD = -5, _("bad standing")
    TERRIBLE = -10, _("terrible standing")

    @classmethod
    def from_value(cls, value: float) -> "Standing":
        """Create new objects from standing number."""
        if value > cls.GOOD:
            return cls.EXCELLENT

        if cls.GOOD >= value > cls.NEUTRAL:
            return cls.GOOD

        if value == cls.NEUTRAL:
            return cls.NEUTRAL

        if cls.NEUTRAL > value >= cls.BAD:
            return cls.BAD

        return cls.TERRIBLE


def calc_effective_standing(
    unadjusted_standing, skill_level, skill_modifier, max_possible_standing
):
    """Calculate effective after applying skill."""
    effective_standing = unadjusted_standing + (
        (max_possible_standing - unadjusted_standing) * skill_modifier * skill_level
    )
    return effective_standing
