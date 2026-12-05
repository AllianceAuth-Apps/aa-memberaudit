# Feature Overview

This page shows all features of Member Audit. Click on a screenshot to see it in full size.

## Character launcher

The main page for users. Here they register their characters and see key information for each character, like affiliations, location and wallet balance.

```{image} /_static/img/launcher.png
:alt: launcher
:target: _static/img/launcher.png
```

## Dashboard

Shows totals across all characters of a user, like wallet ISK, asset value and skillpoints.

## Character viewer

Shows all details about a character. The panel at the top summarizes the character: affiliations, main character, age, skillpoints, current training, asset value, wallet balance, location, ship, security status, home station and last login. Below it, the character's data is organized in tabs. Each tab shows when its data was last updated from the EVE server.

```{image} /_static/img/viewer.png
:alt: viewer
:target: _static/img/viewer.png
```

### Assets

All assets of the character with their location, quantity, group, volume and estimated value, plus the grand total. Values are based on average market prices.

```{image} /_static/img/viewer_assets.png
:alt: viewer assets
:target: _static/img/viewer_assets.png
```

Click on the magnifier of a container or ship to see its contents:

```{image} /_static/img/viewer_assets_container.png
:alt: viewer asset container
:target: _static/img/viewer_assets_container.png
```

### Attributes

The character's attributes (perception, memory, willpower, intelligence and charisma), the date of the next neural remap and the number of available bonus remaps.

```{image} /_static/img/viewer_attributes.png
:alt: viewer attributes
:target: _static/img/viewer_attributes.png
```

### Bio

The character's bio, with the same formatting as in game.

```{image} /_static/img/viewer_bio.png
:alt: viewer bio
:target: _static/img/viewer_bio.png
```

### Contacts

The character's contacts with their standing, type and whether they are watched or blocked.

```{image} /_static/img/viewer_contacts.png
:alt: viewer contacts
:target: _static/img/viewer_contacts.png
```

### Contracts

All contracts of the character, like item exchanges, auctions and courier contracts, with their status and parties.

```{image} /_static/img/viewer_contracts.png
:alt: viewer contracts
:target: _static/img/viewer_contracts.png
```

Click on the magnifier of a contract to see all its details, including the items being exchanged or the bids of an auction:

```{image} /_static/img/viewer_contracts_details.png
:alt: viewer contract details
:target: _static/img/viewer_contracts_details.png
```

### Corporations

The character's corporation history: each corporation the character was a member of, with dates and duration. Closed corporations are marked.

```{image} /_static/img/viewer_corporations.png
:alt: viewer corporations
:target: _static/img/viewer_corporations.png
```

### Faction Warfare

The character's Faction Warfare statistics: enlisted faction, current and highest rank, plus kills and victory points for yesterday, last week and in total.

```{image} /_static/img/viewer_fw_stats.png
:alt: viewer fw stats
:target: _static/img/viewer_fw_stats.png
```

### Implants

The implants of the character's active clone.

```{image} /_static/img/viewer_implants.png
:alt: viewer implants
:target: _static/img/viewer_implants.png
```

### Jump Clones

The character's jump clones with their location and implants.

```{image} /_static/img/viewer_jump_clones.png
:alt: viewer jump clones
:target: _static/img/viewer_jump_clones.png
```

### Loyalty

The character's loyalty points for each corporation.

```{image} /_static/img/viewer_loyalty.png
:alt: viewer loyalty
:target: _static/img/viewer_loyalty.png
```

### Mails

The character's mails, organized by mail labels and mailing lists. Unread mails are shown in bold.

```{image} /_static/img/viewer_mails.png
:alt: viewer mails
:target: _static/img/viewer_mails.png
```

Click on the magnifier of a mail to read it:

```{image} /_static/img/viewer_mails_mail.png
:alt: viewer mail
:target: _static/img/viewer_mails_mail.png
```

### Market transactions

The character's buy and sell transactions on the market, with item type, quantity, unit price, client and location.

```{image} /_static/img/viewer_market_transactions.png
:alt: viewer market transactions
:target: _static/img/viewer_market_transactions.png
```

### Mining

The character's mining ledger: which ore was mined, where and when, with quantity and estimated value.

```{image} /_static/img/viewer_mining.png
:alt: viewer mining
:target: _static/img/viewer_mining.png
```

### NPC Standings

The character's standings with NPC agents, corporations and factions, both effective and unmodified by skills.

```{image} /_static/img/viewer_npc_standings.png
:alt: viewer npc standings
:target: _static/img/viewer_npc_standings.png
```

### Planets

The character's planetary colonies with their location, planet type, number of installations and upgrade level.

```{image} /_static/img/viewer_planets.png
:alt: viewer planets
:target: _static/img/viewer_planets.png
```

### Roles

The character's corporation roles, grouped by where they apply: universal, headquarters, base and other.

This tab is only shown when the setting `MEMBERAUDIT_FEATURE_ROLES_ENABLED` is enabled.

```{image} /_static/img/viewer_roles.png
:alt: viewer roles
:target: _static/img/viewer_roles.png
```

### Skill Queue

The character's skill queue with the remaining training time for each skill, or whether training is paused.

```{image} /_static/img/viewer_skill_queue.png
:alt: viewer skill queue
:target: _static/img/viewer_skill_queue.png
```

### Skill Sets

Which skill sets the character has and which required or recommended skills are missing. See [Skill sets](#skill-sets-feature) for details.

This tab is only shown to users with the permission to view skill sets.

### Skills

All trained skills of the character with their level, grouped by skill group.

```{image} /_static/img/viewer_skills.png
:alt: viewer skills
:target: _static/img/viewer_skills.png
```

### Titles

The character's corporation titles.

```{image} /_static/img/viewer_titles.png
:alt: viewer titles
:target: _static/img/viewer_titles.png
```

### Wallet transactions

The character's wallet journal: all ISK transactions with type, parties, amount, resulting balance and description.

```{image} /_static/img/viewer_wallet_transactions.png
:alt: viewer wallet transactions
:target: _static/img/viewer_wallet_transactions.png
```

## Character sharing

Applicants can share their characters with recruiters for vetting, without giving them access to all characters. Recruiters can then view the shared characters in the character finder.

Sharing can optionally be limited in time with the setting `MEMBERAUDIT_SHARING_TIMEOUT`: once the timeout runs out a shared character is un-shared automatically.

## Character finder

Here recruiters and leadership can look for characters they have been given permission to view, e.g. to vet applicants or to audit the characters of their members.

```{image} /_static/img/finder.png
:alt: finder
:target: _static/img/finder.png
```

(skill-sets-feature)=

## Skill sets

Skill sets define the skills needed for a specific activity or ship fitting, e.g. a doctrine ship. They show at a glance which skill sets a character has and which skills are missing. Skill sets can be created manually, or from fittings and skill plans.

```{image} /_static/img/viewer_skill_sets.png
:alt: skill sets
:target: _static/img/viewer_skill_sets.png
```

Click on the magnifier of a skill set to see the required, recommended and trained level of each skill. The missing skills can be copied to the clipboard and pasted into the skill queue of the EVE client:

```{image} /_static/img/viewer_skill_sets_details.png
:alt: skill set details
:target: _static/img/viewer_skill_sets_details.png
```

See [Skill sets](user.md#skill-sets) in the user manual for details.

## Reports

Leadership can see reports about the members of their corporation or alliance:

- **User compliance**: Which users have registered all their characters
- **Corporation compliance**: Compliance rate for each corporation
- **Skill sets**: Which characters have which skill sets

```{image} /_static/img/user_compliance_report.png
:alt: user compliance report
:target: _static/img/user_compliance_report.png
```

```{image} /_static/img/corporation_compliance_report.png
:alt: corporation compliance report
:target: _static/img/corporation_compliance_report.png
```

```{image} /_static/img/skill_set_report.png
:alt: skill sets report
:target: _static/img/skill_set_report.png
```

## Compliance groups

Admins can make access to services depend on compliance, so that only users who have registered all their characters get access.

See [Compliance groups](user.md#compliance-groups) in the user manual for details.

## Notifications

- Admins can get notified when a user removes a registered character
- Users get notified when one of their characters has a token error (can be disabled with `MEMBERAUDIT_NOTIFY_TOKEN_ERRORS`)
- Users get notified when their compliance status changes (when compliance groups are enabled)

## Permissions

A flexible permission system lets admins define access levels for different roles, e.g. corporation leadership may only access reports about their own members.

See [Permissions](operations.md#permissions) in the operations manual for details.

## Data export

Contracts, contract items and the wallet journal of all characters can be exported as CSV files for processing with third party apps like Google Sheets. Exports are available on the data export page or with the management command `memberaudit_data_export`.

```{image} /_static/img/data_export.png
:alt: data export
:target: _static/img/data_export.png
```

See [Management commands](operations.md#management-commands) in the operations manual for details.

## Administration

- **Customization**: Change the app's name and many other [settings](operations.md#settings)
- **Update frequency**: Define how often each type of data is updated from the EVE server, see [Configuring update frequency](operations.md#configuring-update-frequency)
- **Scalability**: Designed to work efficiently with large numbers of characters, see [Configuring celery workers](operations.md#configuring-celery-workers)
- **Data retention**: Historical data for mails, contracts and wallets is deleted after a configurable number of days (`MEMBERAUDIT_DATA_RETENTION_LIMIT`, default: 360)

## Languages

Member Audit is available in English, German, Russian and Ukrainian.
