"""Shared session helpers, permission checks, and JSON error responses used
across the other view modules."""

from django.http import JsonResponse

from ..models import Season, Team, UserPreferences

VIEW_TEAM_SESSION_KEY = "view_team_id"
VIEW_SEASON_SESSION_KEY = "view_season_id"


def get_preferences(request):
    if not request.user.is_authenticated:
        return UserPreferences(edit_team=None)
    return UserPreferences.for_user(request.user)


def get_session_view_team(request):
    team_id = request.session.get(VIEW_TEAM_SESSION_KEY)
    return Team.objects.filter(pk=team_id).first() if team_id else None


def get_session_view_season(request):
    season_id = request.session.get(VIEW_SEASON_SESSION_KEY)
    return Season.objects.filter(pk=season_id).first() if season_id else None


def can_edit_game(request, game):
    preferences = get_preferences(request)
    return preferences.edit_team_id is not None and preferences.edit_team_id == game.team_id


def locked_response():
    return JsonResponse(
        {"ok": False, "errors": {"__all__": ["This match is locked for editing."]}},
        status=403,
    )


def forbidden_response():
    return JsonResponse(
        {"ok": False, "errors": {"__all__": ["You cannot edit this team's matches."]}},
        status=403,
    )


def not_in_squad_response():
    return JsonResponse(
        {"ok": False, "errors": {"__all__": ["This player is not part of the match squad."]}},
        status=400,
    )
