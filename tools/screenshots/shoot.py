"""Take the screenshots for the documentation from a running dev site.

Usage:
    python shoot.py              # all screenshots
    python shoot.py launcher viewer_bio
    python shoot.py --list

Needs a session from make_session.py. See README.md for the full procedure.
"""

import argparse
import json
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

OUT_DIR = Path(__file__).resolve().parents[2] / ".temp" / "screenshots"
VIEWER = "/member-audit/character_viewer/{character_pk}/"
REPORTS = "/member-audit/reports"
TALL = 2400  # window height for content longer than a screen

FITTING = """[Tristan, Tristan - Standard Kite]

Nanofiber Internal Structure II
Drone Damage Amplifier II
Drone Damage Amplifier II

5MN Cold-Gas Enduring Microwarpdrive
Medium Azeotropic Restrained Shield Extender
Warp Disruptor II

125mm Gatling AutoCannon II, EMP S
125mm Gatling AutoCannon II, EMP S
[Empty High slot]

Small Capacitor Control Circuit I
Small Polycarbon Engine Housing I
Small EM Shield Reinforcer I
"""

# Viewer tabs: screenshot name -> tab id in tabs_navigation.html.
# Only the tab content is shown, as it starts with its own heading.
VIEWER_TABS = {
    "viewer_assets": "assets",
    "viewer_attributes": "attributes",
    "viewer_bio": "bio",
    "viewer_contacts": "contacts",
    "viewer_contracts": "contracts",
    "viewer_corporations": "history",
    "viewer_fw_stats": "fw_stats",
    "viewer_implants": "implants",
    "viewer_jump_clones": "clones",
    "viewer_loyalty": "loyalty",
    "viewer_mails": "mail",
    "viewer_market_transactions": "wallet_transactions",
    "viewer_mining": "mining_ledger",
    "viewer_npc_standings": "standings",
    "viewer_planets": "planets",
    "viewer_roles": "roles",
    "viewer_skill_queue": "skillqueue",
    "viewer_skill_sets": "skill_sets",
    "viewer_skills": "skills",
    "viewer_titles": "titles",
    "viewer_wallet_transactions": "wallet_journal",
}

# Whole pages: screenshot name -> (path, tab id or None).
# Shown with the AA menu bar, cut off below the page content.
PAGES = {
    "launcher": ("/member-audit/launcher", None),
    "finder": ("/member-audit/character_finder", None),
    "user_compliance_report": (REPORTS, "user_compliance"),
    "corporation_compliance_report": (REPORTS, "corporation_compliance"),
    "skill_set_report": (REPORTS, "skill_sets"),
    "data_export": ("/member-audit/data-export/", None),
}

# Detail modals in the viewer: screenshot name -> (tab id, modal id, row text).
# Opened with the button in the table row containing the text. Only the modal is shown.
VIEWER_MODALS = {
    "viewer_assets_container": (
        "assets",
        "modalCharacterAssetContainer",
        "Station Container",
    ),
    "viewer_mails_mail": ("mail", "modalCharacterMail", "The Metamorphosis"),
    "viewer_contracts_details": (
        "contracts",
        "modalCharacterContract",
        "Item Exchange",
    ),
    "viewer_skill_sets_details": (
        "skill_sets",
        "modalCharacterSkillSetDetails",
        "Tristan - Standard Kite",
    ),
}


class Shooter:
    """Takes screenshots of a logged-in dev site."""

    def __init__(self, page: Page | None, base_url: str, width: int, character_pk: int):
        """Page can be None when only listing the screenshots."""
        self.page = page
        self.base_url = base_url
        self.width = width
        self.character_pk = character_pk

    def open(self, path: str):
        """Open a page with the AA sidebar collapsed, like in the existing shots."""
        self.page.goto(f"{self.base_url}{path}", wait_until="networkidle")
        toggle = self.page.locator("a.navbar-brand[data-bs-target='#sidebar']")
        if toggle.count():  # collapse the AA sidebar
            toggle.click()
            self.page.wait_for_timeout(600)

    def show_tab(self, tab: str):
        """Activate a tab, opening its dropdown menu first if needed."""
        button = self.page.locator(f"[data-bs-target='#{tab}']")
        if "dropdown-item" in (button.get_attribute("class") or ""):
            button.locator(
                "xpath=ancestor::li[contains(@class,'dropdown')][1]/a"
            ).click()
        button.click()
        self.page.wait_for_load_state("networkidle")
        self.page.wait_for_timeout(800)

    def settle(self):
        """Move the mouse away and let animations finish."""
        self.page.mouse.move(0, 0)  # no hover effects
        self.page.wait_for_timeout(300)

    def clip_to(self, path: Path, bottom: float, margin: int):
        """Save the full window width down to the given bottom."""
        self.page.screenshot(
            path=path,
            full_page=True,
            clip={"x": 0, "y": 0, "width": self.width, "height": bottom + margin},
        )

    def viewer_tab(self, path: Path, tab: str):
        """Only the tab content, as it starts with its own heading."""
        self.open(VIEWER.format(character_pk=self.character_pk))
        self.show_tab(tab)
        self.settle()
        self.page.locator("div.card.card-tabs").screenshot(path=path)

    def viewer_modal(self, path: Path, tab: str, modal: str, row_text: str):
        """Only the modal, without the page behind it."""
        self.open(VIEWER.format(character_pk=self.character_pk))
        self.show_tab(tab)
        row = self.page.locator(f"#{tab} tr", has_text=row_text).first
        row.locator(f"[data-bs-target='#{modal}']").click()
        self.page.locator(f"#{modal}.show").wait_for()
        self.page.wait_for_load_state("networkidle")
        self.page.wait_for_timeout(800)
        self.settle()
        self.page.locator(f"#{modal} .modal-content").screenshot(path=path)

    def whole_page(self, path: Path, url: str, tab: str | None):
        """With the AA menu bar, cut off below the page content."""
        self.open(url)
        if tab:
            self.show_tab(tab)
        self.settle()
        bottom = self.page.evaluate(
            "() => document.querySelector('.nav-padding > .my-3')"
            ".getBoundingClientRect().bottom"
        )
        self.clip_to(path, bottom, 16)

    def viewer(self, path: Path):
        """Exactly one screen, as the README image."""
        self.page.set_viewport_size({"width": self.width, "height": 864})
        self.open(VIEWER.format(character_pk=self.character_pk))
        self.show_tab("assets")
        self.page.evaluate(
            "() => document.querySelector('.nav-padding').scrollTo(0, 0)"
        )
        self.settle()
        self.page.screenshot(path=path)
        self.page.set_viewport_size({"width": self.width, "height": TALL})

    def admin(self, path: Path, url: str, fitting: bool = False):
        """Admin site page, cut off below its content."""
        self.page.set_viewport_size({"width": self.width, "height": 700})
        self.page.goto(f"{self.base_url}{url}", wait_until="networkidle")
        if fitting:
            self.page.locator("textarea").first.fill(FITTING)
            self.page.locator("textarea").first.blur()
        self.settle()
        bottom = self.page.evaluate(
            """() => Math.max(...[...document.querySelectorAll('#content *')]
                .filter(e => e.offsetParent !== null)
                .map(e => e.getBoundingClientRect().bottom))"""
        )
        self.clip_to(path, bottom, 24)
        self.page.set_viewport_size({"width": self.width, "height": TALL})


def all_shots(shooter: Shooter) -> dict:
    """Return all screenshots as name -> function taking the output path."""
    shots = {}
    for name, tab in VIEWER_TABS.items():
        shots[name] = lambda path, tab=tab: shooter.viewer_tab(path, tab)
    for name, args in VIEWER_MODALS.items():
        shots[name] = lambda path, args=args: shooter.viewer_modal(path, *args)
    for name, (url, tab) in PAGES.items():
        shots[name] = lambda path, url=url, tab=tab: shooter.whole_page(path, url, tab)
    shots["viewer"] = shooter.viewer
    shots["skill_set_change_list"] = lambda path: shooter.admin(
        path, "/admin/memberaudit/skillset/?q=Tristan"
    )
    shots["skill_set_fitting_import"] = lambda path: shooter.admin(
        path, "/member-audit/admin/create-skillset-from-fitting", fitting=True
    )
    return dict(sorted(shots.items()))


def write_contact_sheet(page: Page, names: list[str]):
    """Write an overview of all screenshots to check them at a glance."""
    cells = "".join(
        f'<figure><figcaption>{name}</figcaption><img src="{name}.png"></figure>'
        for name in names
    )
    html_file = OUT_DIR / "_contact_sheet.html"
    html_file.write_text(
        "<html><body style='margin:0;font:14px sans-serif'>"
        "<style>figure{margin:0} img{width:100%;border:1px solid #999}</style>"
        "<div style='display:grid;grid-template-columns:repeat(4,1fr);"
        f"gap:8px;padding:8px'>{cells}</div></body></html>"
    )
    page.set_viewport_size({"width": 1800, "height": 1000})
    page.goto(html_file.as_uri())
    page.wait_for_timeout(500)
    page.screenshot(path=OUT_DIR / "_contact_sheet.png", full_page=True)


def main():
    """Take the screenshots given on the command line."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("names", nargs="*", help="screenshots to take (default: all)")
    parser.add_argument("--list", action="store_true", help="list all screenshots")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument(
        "--width", type=int, default=1536, help="window width in CSS pixels"
    )
    parser.add_argument(
        "--scale", type=float, default=1.25, help="device pixel ratio (browser zoom)"
    )
    args = parser.parse_args()

    if args.list:
        print("\n".join(all_shots(Shooter(None, args.base_url, args.width, 0))))
        return

    session = json.loads((OUT_DIR / "session.json").read_text())
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(
            viewport={"width": args.width, "height": TALL},
            device_scale_factor=args.scale,
            color_scheme="dark",  # dark Django admin
        )
        context.add_init_script(  # collapse the Django admin sidebar
            "localStorage.setItem('django.admin.navSidebarIsOpen', 'false')"
        )
        context.add_cookies(
            [
                {
                    "name": session["cookie_name"],
                    "value": session["session_key"],
                    "url": args.base_url,
                }
            ]
        )
        page = context.new_page()
        shooter = Shooter(page, args.base_url, args.width, session["character_pk"])
        shots = all_shots(shooter)

        names = args.names or list(shots)
        unknown = set(names) - set(shots)
        if unknown:
            parser.error(f"unknown screenshots: {', '.join(sorted(unknown))}")

        for name in names:
            shots[name](OUT_DIR / f"{name}.png")
            print(f"saved {name}.png")

        write_contact_sheet(page, names)
        print(f"Screenshots and contact sheet are in {OUT_DIR}")
        browser.close()


if __name__ == "__main__":
    main()
