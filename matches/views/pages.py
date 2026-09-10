"""Top-level pages: home, leaderboards, new match, preferences."""

from typing import Any

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, QuerySet
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from ..models import Event, Game, Opponent, Season, Team, UserPreferences
from .common import (
    VIEW_SEASON_SESSION_KEY,
    VIEW_TEAM_SESSION_KEY,
    get_preferences,
    get_session_view_season,
    get_session_view_team,
)


def page_not_found(request: HttpRequest, exception: Exception | None = None) -> HttpResponse:
    """Render a branded 404 page that matches the site aesthetic."""
    return render(request, "404.html", status=404)


def home(request: HttpRequest) -> HttpResponse:
    preferences = get_preferences(request)
    view_team = get_session_view_team(request)
    season = get_session_view_season(request) or Season.for_date(timezone.now().date())
    # pyrefly: ignore [missing-attribute]
    games = season.games.select_related("team").order_by("-date")
    if view_team:
        games = games.filter(team=view_team)
    return render(request, "matches/home.html", {
        "games": games,
        "can_record_matches": bool(preferences.edit_team_id),
    })


def _leaderboard_context(request: HttpRequest) -> dict[str, Any]:
    """Shared season/team scoping for leaderboard pages."""
    view_team = get_session_view_team(request)
    all_time = request.GET.get("all_time") == "1"
    season = None if all_time else (
        get_session_view_season(request) or Season.for_date(timezone.now().date())
    )
    return {
        "team": view_team,
        "season": season,
        "all_time": all_time,
    }


def _annotate_ranks(rankings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Dense ranking: ties share a rank, next distinct rank is the previous
    rank + 1 (no gaps), e.g. 1, 1, 2. Also computes each row's percent
    relative to the top total."""
    max_total = rankings[0]["total"] if rankings else 0
    prev_total = None
    prev_rank = 0
    for row in rankings:
        row["rank"] = prev_rank if row["total"] == prev_total else prev_rank + 1
        row["percent"] = int(row["total"] / max_total * 100) if max_total else 0
        prev_total = row["total"]
        prev_rank = row["rank"]
    return rankings


def _podium_groups(rankings: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Group rows into 3 fixed podium slots keyed by rank value (1/2/3).
    A slot is an empty list if no player holds that rank (only possible
    when there are fewer than 3 distinct score groups overall)."""
    return [
        [row for row in rankings if row["rank"] == rank]
        for rank in (1, 2, 3)
    ]


def _rank_events(events: QuerySet[Event]) -> list[dict[str, Any]]:
    """Rank players by event count, returning rank/percent-annotated rows."""
    rankings = list(
        events.values("player__id", "player__name", "player__team__name")
        .annotate(total=Count("id"))
        .order_by("-total", "player__name")
    )
    return _annotate_ranks(rankings)


def _add_podium_context(context: dict[str, Any], rankings: list[dict[str, Any]]) -> dict[str, Any]:
    podium_gold, podium_silver, podium_bronze = _podium_groups(rankings)
    context.update({
        "rankings": rankings,
        "podium_gold": podium_gold,
        "podium_silver": podium_silver,
        "podium_bronze": podium_bronze,
        "list_rows": [row for row in rankings if row["rank"] > 3],
    })
    return context


def leaderboard_goals(request: HttpRequest) -> HttpResponse:
    context = _leaderboard_context(request)
    events = Event.objects.filter(
        event_type=Event.EventType.GOAL,
        player__isnull=False,
    )
    if context["season"]:
        events = events.filter(game__season=context["season"])
    if context["team"]:
        events = events.filter(game__team=context["team"])
    context["active_tab"] = "goals"
    context["show_team"] = not context["team"]
    _add_podium_context(context, _rank_events(events))
    return render(request, "matches/leaderboard_goals.html", context)


def leaderboard_assists(request: HttpRequest) -> HttpResponse:
    context = _leaderboard_context(request)
    events = Event.objects.filter(event_type=Event.EventType.ASSIST)
    if context["season"]:
        events = events.filter(game__season=context["season"])
    if context["team"]:
        events = events.filter(game__team=context["team"])
    context["active_tab"] = "assists"
    context["show_team"] = not context["team"]
    _add_podium_context(context, _rank_events(events))
    return render(request, "matches/leaderboard_assists.html", context)


def leaderboard_appearances(request: HttpRequest) -> HttpResponse:
    context = _leaderboard_context(request)
    games = Game.objects.all()
    if context["season"]:
        games = games.filter(season=context["season"])
    if context["team"]:
        games = games.filter(team=context["team"])
    rankings = list(
        games.values(
            "players__id", "players__name", "players__team__name"
        )
        .filter(players__isnull=False)
        .annotate(total=Count("id", distinct=True))
        .order_by("-total", "players__name")
    )
    for row in rankings:
        row["player__id"] = row.pop("players__id")
        row["player__name"] = row.pop("players__name")
        row["player__team__name"] = row.pop("players__team__name")
    context["active_tab"] = "appearances"
    context["show_team"] = not context["team"]
    _add_podium_context(context, _annotate_ranks(rankings))
    return render(request, "matches/leaderboard_appearances.html", context)


@login_required
def new_match(request: HttpRequest) -> HttpResponse:
    preferences = UserPreferences.for_user(request.user)
    if not preferences.edit_team_id:
        return redirect("matches:home")
    opponents = Opponent.objects.filter(teams=preferences.edit_team).order_by("name")
    return render(
        request, "matches/new_match.html", {"opponents": opponents}
    )


def preferences_view(request: HttpRequest) -> HttpResponse:
    preferences = get_preferences(request)
    if request.method == "POST":
        view_team_id = request.POST.get("team")
        season_id = request.POST.get("season")
        request.session[VIEW_TEAM_SESSION_KEY] = (
            get_object_or_404(Team, pk=view_team_id).pk if view_team_id else None
        )
        request.session[VIEW_SEASON_SESSION_KEY] = (
            get_object_or_404(Season, pk=season_id).pk if season_id else None
        )
        if request.user.is_superuser:  # pyrefly: ignore [missing-attribute]
            edit_team_id = request.POST.get("edit_team")
            preferences.edit_team = (
                get_object_or_404(Team, pk=edit_team_id) if edit_team_id else None
            )
            preferences.save()
        messages.success(request, "Preferences saved.")
        return redirect("matches:home")
    return render(request, "matches/preferences.html", {
        "preferences": preferences,
        "view_team_id": request.session.get(VIEW_TEAM_SESSION_KEY),
        "view_season_id": request.session.get(VIEW_SEASON_SESSION_KEY),
        "teams": Team.objects.all(),
        "seasons": Season.objects.all(),
    })


@login_required
def start_match(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        opponent_id = request.POST.get("opponent", "").strip()
        if opponent_id:
            preferences = UserPreferences.for_user(request.user)
            if not preferences.edit_team_id:
                return redirect("matches:home")
            opponent = get_object_or_404(Opponent, pk=opponent_id)
            today = timezone.now().date()
            game = Game.objects.create(
                opponent=opponent, date=today, team=preferences.edit_team
            )
            return redirect("matches:match_detail", pk=game.pk)
    return redirect("matches:new_match")
