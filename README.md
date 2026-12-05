<div align="center">

<h1><img src="https://raw.githubusercontent.com/AllianceAuth-Apps/aa-memberaudit/master/docs/_static/img/icon.svg" width="42" alt="" align="absmiddle"> Member Audit</h1>

[![release](https://img.shields.io/pypi/v/aa-memberaudit?label=release)](https://pypi.org/project/aa-memberaudit/)
[![python](https://img.shields.io/pypi/pyversions/aa-memberaudit)](https://pypi.org/project/aa-memberaudit/)
[![django](https://img.shields.io/pypi/djversions/aa-memberaudit?label=django)](https://pypi.org/project/aa-memberaudit/)
[![CI/CD Pipeline](https://github.com/AllianceAuth-Apps/aa-memberaudit/actions/workflows/ci-cd.yaml/badge.svg)](https://github.com/AllianceAuth-Apps/aa-memberaudit/actions/workflows/ci-cd.yaml)
[![codecov](https://codecov.io/github/AllianceAuth-Apps/aa-memberaudit/graph/badge.svg?token=4vy5jXFKmH)](https://codecov.io/github/AllianceAuth-Apps/aa-memberaudit)
[![license](https://img.shields.io/badge/license-MIT-green)](https://github.com/AllianceAuth-Apps/aa-memberaudit#MIT-1-ov-file)
[![chat](https://img.shields.io/discord/790364535294132234)](https://discord.gg/zmh52wnfvM)

Audit, vet and monitor EVE Online characters, from skills and assets to wallets and mails.<br>Built for Alliance Auth.

**[Demo](https://auth.kalkoken.net/dashboard/)** · **[Installation](https://aa-memberaudit.readthedocs.io/en/stable/installation.html)** · **[Documentation](https://aa-memberaudit.readthedocs.io/en/stable/)** · **[Discord](https://discord.gg/zmh52wnfvM)**

<img src="https://raw.githubusercontent.com/AllianceAuth-Apps/aa-memberaudit/master/docs/_static/img/viewer.png" width="700" alt="Member Audit character viewer">
<br><br>

</div>

> [!NOTE]
> Member Audit is an app for [Alliance Auth](https://gitlab.com/allianceauth/allianceauth), the popular community platform for managing EVE Online groups. You need a running Alliance Auth installation to use it.

## Features

- **Character overview**: All your characters at a glance – affiliations, location and wallet balance per character, similar to the game launcher
- **Dashboard**: Totals across all your characters, like wallet ISK, asset value and skillpoints
- **Character viewer**: Every detail of a character without opening the EVE client – assets, skills, wallet, mails, contracts and more
- **Recruitment**: Applicants can share their characters with recruiters for vetting
- **Auditing**: Leadership can inspect the characters of their members, e.g. to find spies
- **Skill sets**: See at a glance which doctrine ships or activities a character qualifies for – create them from fittings or skill plans
- **Reports**: Compliance and skill sets across your corporation or alliance
- **Data export**: Export contracts and wallet journals as CSV for use in third party apps like Google Sheets
- **Notifications**: Users get notified about token errors and compliance changes, admins when a user removes a registered character
- **Permissions**: Fine-grained access levels, e.g. corp leadership sees only their own members
- **Compliance groups**: Optionally grant access to services only to users who have registered all their characters
- **Scalable**: Designed for large numbers of characters, with configurable update frequency and data retention
- **Multilingual**: English · Deutsch · Русский · Українська

See the [documentation](https://aa-memberaudit.readthedocs.io/en/stable/) for all features, installation and configuration.

## Extensions

Add more features to Member Audit with these community apps:

- [Dashboard](https://github.com/Geuthur/aa-memberaudit-dashboard): Show non-registered characters in the Alliance Auth dashboard
- [Doctrine Checker](https://apps.allianceauth.org/apps/detail/aa-memberaudit-dc): Check doctrine compliance
- [Discord Notify](https://github.com/AllianceAuth-Apps/aa-discordnotify): Forward notifications to users on Discord
- [Inactivity](https://github.com/AllianceAuth-Apps/aa-inactivity): Monitor the game activity of your members
- [Mail Relay](https://github.com/AllianceAuth-Apps/aa-mailrelay): Relay EVE mails to Discord channels
- [Secure Groups](https://github.com/AllianceAuth-Apps/aa-memberaudit-securegroups): Manage group membership automatically with filters based on Member Audit data, e.g. skill sets, assets or compliance

See [Alliance Auth Apps](https://apps.allianceauth.org/apps/detail/aa-memberaudit) for more.

## Support & Contribution

For bugs and feature requests, please open an [issue](https://github.com/AllianceAuth-Apps/aa-memberaudit/issues). For questions, join our [Discord](https://discord.gg/zmh52wnfvM) server.

Contributions are welcome! See [CONTRIBUTING](https://github.com/AllianceAuth-Apps/aa-memberaudit/blob/master/CONTRIBUTING.md), or discuss your idea on Discord first.

## Credits

Icon from [Font Awesome](https://fontawesome.com/) Free, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

"EVE", "EVE Online", "CCP", and all related logos and images are trademarks or registered trademarks of CCP hf.
