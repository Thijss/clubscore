"""POST-only JSON endpoints for recording/undoing match events and mutating
match state (players, date, editable/home flags, deletion)."""

import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpRequest, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

from ..models import Event, Game, Player, Season
from .common import (
    can_edit_game,
    forbidden_response,
    locked_response,
    not_in_squad_response,
)


@login_required
@require_POST
def record_goal(request: HttpRequest, pk: int, player_id: int) -> JsonResponse:
    game = get_object_or_404(Game, pk=pk)
    if not can_edit_game(request, game):
        return forbidden_response()
    if not game.editable:
        return locked_response()
    player = get_object_or_404(Player, pk=player_id)
    if not game.players.filter(pk=player.pk).exists():
        return not_in_squad_response()
    goal = Event.objects.create(game=game, event_type=Event.EventType.GOAL, player=player)
    return JsonResponse(
        {
            "ok": True,
            "goal_id": goal.id,
            "player": player.name,
            "goals_count": game.goals_count,
            "opponent_goals_count": game.opponent_goals_count,
        }
    )


@login_required
@require_POST
def record_own_goal(request: HttpRequest, pk: int) -> JsonResponse:
    game = get_object_or_404(Game, pk=pk)
    if not can_edit_game(request, game):
        return forbidden_response()
    if not game.editable:
        return locked_response()
    goal = Event.objects.create(
        game=game,
        event_type=Event.EventType.GOAL,
        own_goal=True,
    )
    return JsonResponse(
        {
            "ok": True,
            "goal_id": goal.id,
            "goals_count": game.goals_count,
            "opponent_goals_count": game.opponent_goals_count,
        }
    )


@login_required
@require_POST
def record_opponent_goal(request: HttpRequest, pk: int) -> JsonResponse:
    game = get_object_or_404(Game, pk=pk)
    if not can_edit_game(request, game):
        return forbidden_response()
    if not game.editable:
        return locked_response()
    Event.objects.create(game=game, event_type=Event.EventType.OPPONENT_GOAL)
    return JsonResponse(
        {
            "ok": True,
            "goals_count": game.goals_count,
            "opponent_goals_count": game.opponent_goals_count,
        }
    )


@login_required
@require_POST
def record_assist(request: HttpRequest, pk: int, goal_id: int, player_id: int) -> JsonResponse:
    game = get_object_or_404(Game, pk=pk)
    if not can_edit_game(request, game):
        return forbidden_response()
    if not game.editable:
        return locked_response()
    goal = get_object_or_404(Event, pk=goal_id, game=game, event_type=Event.EventType.GOAL)
    player = get_object_or_404(Player, pk=player_id)
    if not game.players.filter(pk=player.pk).exists():
        return not_in_squad_response()
    try:
        Event.objects.create(
            game=game,
            event_type=Event.EventType.ASSIST,
            player=player,
            goal=goal,
        )
    except ValidationError as exc:
        return JsonResponse({"ok": False, "errors": exc.message_dict}, status=400)
    return JsonResponse({"ok": True, "player": player.name})


@login_required
@require_POST
def record_half_time(request: HttpRequest, pk: int) -> JsonResponse:
    game = get_object_or_404(Game, pk=pk)
    if not can_edit_game(request, game):
        return forbidden_response()
    if not game.editable:
        return locked_response()
    if game.events.filter(  # ty: ignore[missing-attribute]
        event_type=Event.EventType.HALF_TIME
    ).exists():
        return JsonResponse(
            {"ok": False, "errors": {"__all__": ["Half time has already been added."]}},
            status=400,
        )
    Event.objects.create(game=game, event_type=Event.EventType.HALF_TIME)
    return JsonResponse({"ok": True})


@login_required
@require_POST
def undo_last_event(request: HttpRequest, pk: int) -> JsonResponse:
    game = get_object_or_404(Game, pk=pk)
    if not can_edit_game(request, game):
        return forbidden_response()
    if not game.editable:
        return locked_response()
    last_event = game.events.order_by(  # ty: ignore[missing-attribute]
        "-created_at"
    ).first()
    if last_event:
        if last_event.event_type == Event.EventType.ASSIST and last_event.goal_id:
            last_event.goal.delete()
        else:
            last_event.delete()

    return JsonResponse(
        {
            "ok": True,
            "goals_count": game.goals_count,
            "opponent_goals_count": game.opponent_goals_count,
        }
    )


@login_required
@require_POST
def update_game_date(request: HttpRequest, pk: int) -> JsonResponse:
    game = get_object_or_404(Game, pk=pk)
    if not can_edit_game(request, game):
        return forbidden_response()
    if not game.editable:
        return locked_response()
    new_date = request.POST.get("date", "").strip()
    try:
        parsed_date = datetime.date.fromisoformat(new_date)
    except ValueError:
        return JsonResponse({"ok": False, "errors": {"date": ["Enter a valid date."]}}, status=400)
    game.date = parsed_date
    game.season = Season.for_date(parsed_date)
    game.save()
    return JsonResponse({"ok": True, "date": game.date.isoformat()})


@login_required
@require_POST
def update_match_players(request: HttpRequest, pk: int) -> JsonResponse:
    game = get_object_or_404(Game, pk=pk)
    if not can_edit_game(request, game):
        return forbidden_response()
    if not game.editable:
        return locked_response()

    submitted_ids = request.POST.getlist("player_ids")
    selected_players = list(Player.objects.filter(pk__in=submitted_ids, team=game.team))
    selected_ids = {player.pk for player in selected_players}

    removed_players = game.players.exclude(pk__in=selected_ids)
    blocked_names = [
        player.name for player in removed_players if Event.objects.filter(game=game, player=player).exists()
    ]
    if blocked_names:
        return JsonResponse(
            {
                "ok": False,
                "errors": {
                    "__all__": [
                        "Cannot remove {} from the squad: they already have recorded events in this match.".format(
                            ", ".join(blocked_names)
                        )
                    ]
                },
            },
            status=400,
        )

    game.players.set(selected_players)
    return JsonResponse(
        {
            "ok": True,
            "players": list(game.players.values("id", "name")),
        }
    )


@login_required
@require_POST
def toggle_editable(request: HttpRequest, pk: int) -> JsonResponse:
    game = get_object_or_404(Game, pk=pk)
    if not can_edit_game(request, game):
        return forbidden_response()
    game.editable = not game.editable
    game.save(update_fields=["editable"])
    if not game.editable:
        messages.success(request, "Match saved.")
    return JsonResponse({"ok": True, "editable": game.editable})


@login_required
@require_POST
def toggle_home_away(request: HttpRequest, pk: int) -> JsonResponse:
    game = get_object_or_404(Game, pk=pk)
    if not can_edit_game(request, game):
        return forbidden_response()
    if not game.editable:
        return locked_response()
    game.home = not game.home
    game.save(update_fields=["home"])
    return JsonResponse({"ok": True, "home": game.home})


@login_required
@require_POST
def delete_match(request: HttpRequest, pk: int) -> JsonResponse:
    game = get_object_or_404(Game, pk=pk)
    if not can_edit_game(request, game):
        return forbidden_response()
    if not game.editable:
        return locked_response()
    game.delete()
    return JsonResponse({"ok": True})
