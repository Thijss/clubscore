from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Assist, Game, Goal, OpponentGoal, Player


def home(request):
    return render(request, "matches/home.html")


def start_match(request):
    if request.method == "POST":
        opponent = request.POST.get("opponent", "").strip()
        if opponent:
            game = Game.objects.create(opponent=opponent, date=timezone.now().date())
            return redirect("matches:match_detail", pk=game.pk)
    return redirect("matches:home")


def match_detail(request, pk):
    game = get_object_or_404(Game, pk=pk)
    players = list(Player.objects.values("id", "name"))
    return render(request, "matches/match_detail.html", {
        "game": game,
        "players": players,
    })


@require_POST
def record_goal(request, pk, player_id):
    game = get_object_or_404(Game, pk=pk)
    player = get_object_or_404(Player, pk=player_id)
    goal = Goal.objects.create(game=game, player=player)
    return JsonResponse({"ok": True, "goal_id": goal.id, "player": player.name})


@require_POST
def record_opponent_goal(request, pk):
    game = get_object_or_404(Game, pk=pk)
    OpponentGoal.objects.create(game=game)
    return JsonResponse({"ok": True})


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
