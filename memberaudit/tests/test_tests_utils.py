from app_utils.testing import NoSocketsTestCase

from memberaudit.tests.utils import is_django_esi_10_or_higher


class TestIsDjangoEsi10OrHigher(NoSocketsTestCase):
    def test_should_detect_version(self):
        cases = [
            ("10.2.0", True),
            ("10.0.0a1", True),
            ("11.0", True),
            ("9.10.1", False),
            ("8.4.0", False),
            ("", False),
            ("dev", False),
            ("v10.0", False),
            (None, False),
        ]
        for version, expected in cases:
            with self.subTest(version=version):
                # when
                result = is_django_esi_10_or_higher(version)
                # then
                self.assertIs(result, expected)
