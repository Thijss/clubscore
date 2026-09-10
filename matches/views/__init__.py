"""Views package for the matches app, split by concern:

- common: shared session/permission helpers and JSON error responses
- pages: home, leaderboards, new match, preferences
- match_detail: match detail/edit page views
- match_actions: POST-only JSON endpoints for recording events and mutating
  match state

Everything is re-exported here so callers can keep using `from . import
views` / `views.<name>` as if this were still a single module.
"""

from .common import (
    can_edit_game,
    get_preferences,
    get_session_view_season,
    get_session_view_team,
)
from .match_actions import (
    delete_match,
    record_assist,
    record_goal,
    record_half_time,
    record_opponent_goal,
    record_own_goal,
    toggle_editable,
    toggle_home_away,
    undo_last_event,
    update_game_date,
    update_match_players,
)
from .match_detail import match_detail, match_edit
from .pages import (
    home,
    leaderboard_appearances,
    leaderboard_assists,
    leaderboard_goals,
    new_match,
    page_not_found,
    preferences_view,
    start_match,
)

__all__ = [
    "can_edit_game",
    "get_preferences",
    "get_session_view_season",
    "get_session_view_team",
    "delete_match",
    "home",
    "leaderboard_appearances",
    "leaderboard_assists",
    "leaderboard_goals",
    "match_detail",
    "match_edit",
    "new_match",
    "page_not_found",
    "preferences_view",
    "record_assist",
    "record_goal",
    "record_half_time",
    "record_opponent_goal",
    "record_own_goal",
    "start_match",
    "toggle_editable",
    "toggle_home_away",
    "undo_last_event",
    "update_game_date",
    "update_match_players",
]
