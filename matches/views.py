from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Assist, Game, Goal, OpponentGoal, Player, Team


@login_required
def home(request):
    return render(request, "matches/home.html")


@login_required
def start_match(request):
    if request.method == "POST":
        opponent = request.POST.get("opponent", "").strip()
        if opponent:
            game = Game.objects.create(opponent=opponent, date=timezone.now().date())
            return redirect("matches:match_detail", pk=game.pk)
    return redirect("matches:home")


def _build_events(game):
    goals = list(
        game.goals.select_related("player", "assist__player").order_by("created_at")
    )
    opponent_goals = list(game.opponentgoals.order_by("created_at"))

    combined = sorted(
        [("us", goal) for goal in goals] + [("opponent", obj) for obj in opponent_goals],
        key=lambda item: item[1].created_at,
    )

    events = []
    score_us = 0
    score_opponent = 0
    for side, obj in combined:
        if side == "us":
            score_us += 1
        else:
            score_opponent += 1
        assist = getattr(obj, "assist", None)
        events.append({
            "side": side,
            "player": obj.player.name if side == "us" else None,
            "assist": assist.player.name if assist else None,
            "score_us": score_us,
            "score_opponent": score_opponent,
        })
    return events


@login_required
def match_detail(request, pk):
    game = get_object_or_404(Game, pk=pk)
    players = list(Player.objects.values("id", "name"))
    team = Team.objects.first()
    return render(request, "matches/match_detail.html", {
        "game": game,
        "players": players,
        "team_name": team.name if team else "Us",
        "goals_count": game.goals.count(),
        "opponent_goals_count": game.opponentgoals.count(),
        "events": _build_events(game),
    })


@login_required
@require_POST
def record_goal(request, pk, player_id):
    game = get_object_or_404(Game, pk=pk)
    player = get_object_or_404(Player, pk=player_id)
    goal = Goal.objects.create(game=game, player=player)
    return JsonResponse({
        "ok": True,
        "goal_id": goal.id,
        "player": player.name,
        "goals_count": game.goals.count(),
        "opponent_goals_count": game.opponentgoals.count(),
    })


@login_required
@require_POST
def record_opponent_goal(request, pk):
    game = get_object_or_404(Game, pk=pk)
    OpponentGoal.objects.create(game=game)
    return JsonResponse({
        "ok": True,
        "goals_count": game.goals.count(),
        "opponent_goals_count": game.opponentgoals.count(),
    })


@login_required
@require_POST
def record_assist(request, pk, goal_id, player_id):
    game = get_object_or_404(Game, pk=pk)
    goal = get_object_or_404(Goal, pk=goal_id, game=game)
    player = get_object_or_404(Player, pk=player_id)
    try:
        Assist.objects.create(game=game, player=player, goal=goal)
    except ValidationError as exc:
        return JsonResponse({"ok": False, "errors": exc.message_dict}, status=400)
    return JsonResponse({"ok": True, "player": player.name})


@login_required
@require_POST
def undo_last_event(request, pk):
    game = get_object_or_404(Game, pk=pk)
    last_goal = game.goals.order_by("-created_at").first()
    last_opponent_goal = game.opponentgoals.order_by("-created_at").first()

    candidates = [obj for obj in (last_goal, last_opponent_goal) if obj is not None]
    if candidates:
        latest = max(candidates, key=lambda obj: obj.created_at)
        latest.delete()

    return JsonResponse({
        "ok": True,
        "goals_count": game.goals.count(),
        "opponent_goals_count": game.opponentgoals.count(),
    })
