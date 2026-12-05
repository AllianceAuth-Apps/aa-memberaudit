# Installation Guide

This page explains how to install, update and uninstall Member Audit.

## Installation

### Step  0 - Check dependencies are installed

1. Member Audit is a plugin for Alliance Auth. If you don't have Alliance Auth running already, please install it first before proceeding. (see the official [AA installation guide](https://allianceauth.readthedocs.io/en/latest/installation/auth/allianceauth/) for details)

2. Member Audit needs the app [django-eveuniverse](https://github.com/AllianceAuth-Apps/django-eveuniverse) to function. Please make sure it is installed before continuing.

### Step 1 - Install app

Make sure you are in the virtual environment (venv) of your Alliance Auth installation. Then install the newest release from PyPI:

```bash
pip install aa-memberaudit
```

### Step 2 - Configure Auth settings

Configure your Auth settings (`local.py`) as follows:

- Add `"memberaudit"` to `INSTALLED_APPS`
- Add below lines to your settings file:

```python
CELERYBEAT_SCHEDULE["memberaudit_run_regular_updates"] = {
    "task": "memberaudit.tasks.run_regular_updates",
    "schedule": 900,
}
```

- Optional: Add additional settings if you want to change any defaults. See [Settings](operations.md#settings) for the full list.

### Step 3 - Finalize App installation

Run migrations & copy static files

```bash
python manage.py migrate
python manage.py collectstatic
```

Restart your supervisor services for Auth

### Step 4 - Update EVE Online API Application

Update the Eve Online API app used for authentication in your AA installation to include the following scopes:

```text
esi-assets.read_assets.v1
esi-calendar.read_calendar_events.v1
esi-characters.read_agents_research.v1
esi-characters.read_blueprints.v1
esi-characters.read_contacts.v1
esi-characters.read_corporation_roles.v1
esi-characters.read_fatigue.v1
esi-characters.read_fw_stats.v1
esi-characters.read_loyalty.v1
esi-characters.read_medals.v1
esi-characters.read_notifications.v1
esi-characters.read_standings.v1
esi-characters.read_titles.v1
esi-clones.read_clones.v1
esi-clones.read_implants.v1
esi-contracts.read_character_contracts.v1
esi-corporations.read_corporation_membership.v1
esi-industry.read_character_jobs.v1
esi-industry.read_character_mining.v1
esi-killmails.read_killmails.v1
esi-location.read_location.v1
esi-location.read_online.v1
esi-location.read_ship_type.v1
esi-mail.organize_mail.v1
esi-mail.read_mail.v1
esi-markets.read_character_orders.v1
esi-markets.structure_markets.v1
esi-planets.manage_planets.v1
esi-planets.read_customs_offices.v1
esi-search.search_structures.v1
esi-skills.read_skillqueue.v1
esi-skills.read_skills.v1
esi-universe.read_structures.v1
esi-wallet.read_character_wallet.v1
```

### Step 5 - Verify Celery configuration

Please note that Member Audit **will not work** with the process based celery setup from the official AA installation guide!

If you have not yet switched to a thread-based celery setup, please see this step-by-step guide on how to do so: [Configuring celery workers](operations.md#configuring-celery-workers)

### Step 6 - Load Eve Universe map data

Member Audit needs EVE Online data like the map, ships, modules, skills and implants, e.g. to show locations, assets and skill sets. You need to load that data from ESI once. If you have already run those commands, you can skip this step.

Load Eve Online map:

```bash
python manage.py eveuniverse_load_data map
```

```bash
python manage.py memberaudit_load_eve
```

You may want to wait until the loading is complete before continuing.

```{hint}
These commands will spawn thousands of tasks. One easy way to monitor the progress is to watch the number of tasks shown on the Dashboard.
```

### Step 7 - Enable optional features

Some features are disabled by default. Please review and decide which features you want to enable for your installation:

- Corporation roles: Add `MEMBERAUDIT_FEATURE_ROLES_ENABLED = True` to your local settings.

### Step 8 - Setup permissions

Finally you want to setup permission to define which users / groups will have access to which parts of the app. Check out [permissions](operations.md#permissions) for details.

Congratulations you are now ready to use Member Audit!

## Updating

To update your existing installation of Member Audit first enable your virtual environment.

Then run the following commands from your AA project directory (the one that contains `manage.py`).

```bash
pip install -U aa-memberaudit
```

```bash
python manage.py migrate
```

```bash
python manage.py collectstatic
```

Finally restart your AA supervisor services.

## Uninstalling

Here is how you can uninstall Member Audit cleanly from your system.

### Step 1 - Shut down supervisors

First you should shut down all AA services.

```bash
sudo supervisorctl stop myauth:
```

### Step 2 - Remove tables from the database

Next we will remove Member Audit's table from the database.

Important: You will lose all Member Audit related data. You cannot undo this step, unless you have a backup.

First, fetch the SQL script:

```bash
wget https://raw.githubusercontent.com/AllianceAuth-Apps/aa-memberaudit/master/memberaudit/tools/drop_tables.sql
```

Next, log into mysql, switch to your database and then and run the script to drop all tables:

```bash
sudo mysql -u root
use alliance_auth;
source drop_tables.sql;
```

Check that all tables have been deleted.

```bash
show tables;
```

Then, switch back to bash and delete the sql script (it has served its purpose):

```bash
exit;
rm drop_tables.sql
```

Finally, we inform Django that the Member Audit tables have been deleted:

```bash
python manage.py migrate memberaudit zero --fake
```

### Step 3 - Remove app from Django

After the migration to zero is completed, we can now remove the Django app in your local settings.

For that remove the `"memberaudit"` in `INSTALLED_APPS` and any other setting about Member Audit, e.g. definition for tasks.

### Step 4  Uninstall Python package

Finally, we can uninstall the Python package:

```bash
pip uninstall aa-memberaudit
```

### Step 5 - Restart AA services

Member Audit is now fully uninstalled and you can restart your AA services:

```bash
sudo supervisorctl start myauth:
```
