# ClubScore

ClubScore is a Django app for tracking a futsal club's matches, player stats, and season performance. It is designed for teams that want a simple way to record match events, keep scorelines accurate, and review leaderboards without managing a full sports-operations platform.

## What this project does

The app helps you:

- manage teams, players, opponents, and seasons
- start a match and record goals, assists, opponent goals, and half-time events
- keep a match squad for each fixture
- lock or unlock matches for editing depending on the team's workflow
- review standings across goals, assists, and appearances
- browse match history and season-specific performance from a single dashboard

In practice, this is a lightweight internal scorebook for a futsal or football club, built around the needs of a team coach or club administrator.

## Main features

- Match lifecycle management for fixtures and results
- Player-based event tracking (goals, assists, appearances)
- Season-aware views and team filtering
- Leaderboards for goals, assists, and player appearances
- Simple authentication and admin access via Django
- SQLite-backed local setup, with environment-based configuration

## Tech stack

- Python 3.13+
- Django 6.1+
- SQLite database
- Unfold admin styling
- uv for dependency management

## Dependency updates

Dependabot checks Python (`uv`) and GitHub Actions dependencies daily at 05:00 Europe/Amsterdam. Its pull requests are queued for squash auto-merge by `.github/workflows/dependabot-auto-merge.yml`; GitHub merges them only when the required CI check, `checks`, passes.

Auto-merge also depends on repository settings:

- **Settings → General → Pull Requests:** enable **Allow auto-merge**.
- **Settings → Rules → Rulesets:** require the `checks` status check on the default branch.
- **Settings → Actions → Policies:** allow `pull_request_target` for `.github/workflows/dependabot-auto-merge.yml` and restrict actors to Dependabot and trusted maintainers.

`pull_request_target` runs with elevated permissions. The auto-merge workflow is limited to Dependabot-authored pull requests and must not check out or execute pull-request code.

## Project structure

- `clubscore/` - project settings and Django URL configuration
- `matches/` - the main app containing models, views, and templates for scores and fixtures
- `users/` - user-related app logic
- `templates/` - shared templates
- `static/` - frontend assets

## Local setup

1. Copy the example environment file:
   ```bash
   cp env.example .env
   ```

2. Install dependencies:
   ```bash
   uv sync
   ```

3. Apply database migrations:
   ```bash
   uv run python manage.py migrate
   ```

4. Create an admin user if needed:
   ```bash
   uv run python manage.py createsuperuser
   ```

5. Start the app:
   ```bash
   uv run python manage.py runserver
   ```

Then open http://127.0.0.1:8000 in your browser.

## Typical workflow

- define the team, players, and seasonal context
- create opponents and match records
- add match players and record in-game events as they happen
- view leaderboards to track top scorers and creators
- review historical game data to follow form and development across the season

## Notes

This project is oriented around team administration and score tracking rather than a public-facing sports website. It is a practical internal tool for managing club fixtures and stats in a straightforward Django application.
