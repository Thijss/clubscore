"""Match detail and edit page views."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from ..models import Event, Game, Player
from .common import can_edit_game, get_preferences


def _build_events(game: Game) -> list[dict[str, str | int | bool | None]]:
    combined = list(
        game.events.filter(  # ty: ignore[missing-attribute]
            event_type__in=[
                Event.EventType.GOAL,
                Event.EventType.OPPONENT_GOAL,
                Event.EventType.HALF_TIME,
            ]
        )
        .select_related("player", "assist__player")
        .order_by("created_at")
    )

    events: list[dict[str, str | int | None]] = []
    score_us = 0
    score_opponent = 0
    for obj in combined:
        if obj.event_type == Event.EventType.HALF_TIME:
            events.append({"side": "half_time"})
            continue

        side = "us" if obj.event_type == Event.EventType.GOAL else "opponent"
        if side == "us":
            score_us += 1
        else:
            score_opponent += 1
        assist = getattr(obj, "assist", None)
        events.append(
            {
                "side": side,
                "player": obj.player.name if side == "us" and obj.player else None,
                "own_goal": obj.own_goal,
                "assist": assist.player.name if assist else None,
                "score_us": score_us,
                "score_opponent": score_opponent,
            }
        )
    return events


def match_detail(request: HttpRequest, pk: int) -> HttpResponse:
    game = get_object_or_404(Game, pk=pk)
    preferences = get_preferences(request)
    if game.editable and not preferences.edit_team_id:
        messages.warning(request, "That match is still being edited. Check again later.")
        return redirect("matches:home")
    is_editable_by_user = can_edit_game(request, game)
    if is_editable_by_user and game.editable:
        return redirect("matches:match_edit", pk=game.pk)
    team = game.team
    return render(
        request,
        "matches/match_detail.html",
        {
            "game": game,
            "team_name": team.name if team else "Us",
            "goals_count": game.goals_count,
            "opponent_goals_count": game.opponent_goals_count,
            "events": _build_events(game),
            "can_edit_game": is_editable_by_user,
        },
    )


@login_required
def match_edit(request: HttpRequest, pk: int) -> HttpResponse:
    game = get_object_or_404(Game, pk=pk)
    if not can_edit_game(request, game):
        return redirect("matches:match_detail", pk=game.pk)
    if not game.editable:
        return redirect("matches:match_detail", pk=game.pk)
    team = game.team
    players = list(game.players.values("id", "name"))
    team_players = list(Player.objects.filter(team=team).values("id", "name"))
    half_time_added = game.events.filter(  # ty: ignore[missing-attribute]
        event_type=Event.EventType.HALF_TIME
    ).exists()
    return render(
        request,
        "matches/match_edit.html",
        {
            "game": game,
            "players": players,
            "team_players": team_players,
            "team_name": team.name if team else "Us",
            "goals_count": game.goals_count,
            "opponent_goals_count": game.opponent_goals_count,
            "half_time_added": half_time_added,
            "events": _build_events(game),
        },
    )
