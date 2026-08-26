from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

import datetime
import functools

from .models import Event, Game, Player, Season, Team, UserPreferences


def can_record_matches(user):
    return (
        user.is_superuser
        or user.is_staff
        or user.groups.filter(name="editors").exists()
    )


def editor_required(view_func):
    @functools.wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not can_record_matches(request.user):
            return HttpResponseForbidden(
                "You do not have permission to record matches."
            )
        return view_func(request, *args, **kwargs)

    return wrapper


@login_required
def home(request):
    preferences = UserPreferences.for_user(request.user)
    season = preferences.view_season or Season.for_date(timezone.now().date())
    games = season.games.select_related("team").order_by("-date")
    if preferences.view_team_id:
        games = games.filter(team=preferences.view_team)
    return render(request, "matches/home.html", {
        "season": season,
        "team": preferences.view_team,
        "games": games,
        "can_record_matches": can_record_matches(request.user),
    })


@login_required
@editor_required
def new_match(request):
    preferences = UserPreferences.for_user(request.user)
    if not preferences.edit_team_id:
        messages.warning(request, "Select a team preference before starting a match.")
        return redirect("matches:preferences")
    return render(request, "matches/new_match.html")


@login_required
def preferences_view(request):
    preferences = UserPreferences.for_user(request.user)
    if request.method == "POST":
        view_team_id = request.POST.get("team")
        season_id = request.POST.get("season")
        preferences.view_team = (
            get_object_or_404(Team, pk=view_team_id) if view_team_id else None
        )
        preferences.view_season = (
            get_object_or_404(Season, pk=season_id) if season_id else None
        )
        preferences.save()
        messages.success(request, "Preferences saved.")
        return redirect("matches:home")
    return render(request, "matches/preferences.html", {
        "preferences": preferences,
        "teams": Team.objects.all(),
        "seasons": Season.objects.all(),
    })


@login_required
@editor_required
def start_match(request):
    if request.method == "POST":
        opponent = request.POST.get("opponent", "").strip()
        if opponent:
            preferences = UserPreferences.for_user(request.user)
            if not preferences.edit_team_id:
                messages.warning(
                    request, "Select a team preference before starting a match."
                )
                return redirect("matches:preferences")
            today = timezone.now().date()
            game = Game.objects.create(
                opponent=opponent, date=today, team=preferences.edit_team
            )
            return redirect("matches:match_detail", pk=game.pk)
    return redirect("matches:new_match")


def _build_events(game):
    combined = list(
        game.events.filter(
            event_type__in=[
                Event.EventType.GOAL,
                Event.EventType.OPPONENT_GOAL,
                Event.EventType.HALF_TIME,
            ]
        )
        .select_related("player", "assist__player")
        .order_by("created_at")
    )

    events = []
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
        events.append({
            "side": side,
            "player": obj.player.name if side == "us" else None,
            "assist": assist.player.name if assist else None,
            "score_us": score_us,
            "score_opponent": score_opponent,
        })
    return events


def _locked_response():
    return JsonResponse(
        {"ok": False, "errors": {"__all__": ["This match is locked for editing."]}},
        status=403,
    )


@login_required
def match_detail(request, pk):
    game = get_object_or_404(Game, pk=pk)
    team = game.team
    players = list(Player.objects.filter(team=team).values("id", "name"))
    half_time_added = game.events.filter(
        event_type=Event.EventType.HALF_TIME
    ).exists()
    return render(request, "matches/match_detail.html", {
        "game": game,
        "players": players,
        "team_name": team.name if team else "Us",
        "goals_count": game.goals_count,
        "opponent_goals_count": game.opponent_goals_count,
        "half_time_added": half_time_added,
        "events": _build_events(game),
    })


@login_required
@require_POST
def record_goal(request, pk, player_id):
    game = get_object_or_404(Game, pk=pk)
    if not game.editable:
        return _locked_response()
    player = get_object_or_404(Player, pk=player_id)
    goal = Event.objects.create(
        game=game, event_type=Event.EventType.GOAL, player=player
    )
    return JsonResponse({
        "ok": True,
        "goal_id": goal.id,
        "player": player.name,
        "goals_count": game.goals_count,
        "opponent_goals_count": game.opponent_goals_count,
    })


@login_required
@require_POST
def record_opponent_goal(request, pk):
    game = get_object_or_404(Game, pk=pk)
    if not game.editable:
        return _locked_response()
    Event.objects.create(game=game, event_type=Event.EventType.OPPONENT_GOAL)
    return JsonResponse({
        "ok": True,
        "goals_count": game.goals_count,
        "opponent_goals_count": game.opponent_goals_count,
    })


@login_required
@require_POST
def record_assist(request, pk, goal_id, player_id):
    game = get_object_or_404(Game, pk=pk)
    if not game.editable:
        return _locked_response()
    goal = get_object_or_404(
        Event, pk=goal_id, game=game, event_type=Event.EventType.GOAL
    )
    player = get_object_or_404(Player, pk=player_id)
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
def record_half_time(request, pk):
    game = get_object_or_404(Game, pk=pk)
    if not game.editable:
        return _locked_response()
    if game.events.filter(event_type=Event.EventType.HALF_TIME).exists():
        return JsonResponse(
            {"ok": False, "errors": {"__all__": ["Half time has already been added."]}},
            status=400,
        )
    Event.objects.create(game=game, event_type=Event.EventType.HALF_TIME)
    return JsonResponse({"ok": True})


@login_required
@require_POST
def undo_last_event(request, pk):
    game = get_object_or_404(Game, pk=pk)
    if not game.editable:
        return _locked_response()
    last_event = game.events.order_by("-created_at").first()
    if last_event:
        if last_event.event_type == Event.EventType.ASSIST and last_event.goal_id:
            last_event.goal.delete()
        else:
            last_event.delete()

    return JsonResponse({
        "ok": True,
        "goals_count": game.goals_count,
        "opponent_goals_count": game.opponent_goals_count,
    })


@login_required
@require_POST
def update_game_date(request, pk):
    game = get_object_or_404(Game, pk=pk)
    if not game.editable:
        return _locked_response()
    new_date = request.POST.get("date", "").strip()
    try:
        parsed_date = datetime.date.fromisoformat(new_date)
    except ValueError:
        return JsonResponse(
            {"ok": False, "errors": {"date": ["Enter a valid date."]}}, status=400
        )
    game.date = parsed_date
    game.season = Season.for_date(parsed_date)
    game.save()
    return JsonResponse({"ok": True, "date": game.date.isoformat()})


@login_required
@require_POST
def toggle_editable(request, pk):
    game = get_object_or_404(Game, pk=pk)
    game.editable = not game.editable
    game.save(update_fields=["editable"])
    return JsonResponse({"ok": True, "editable": game.editable})


@login_required
@require_POST
def delete_match(request, pk):
    game = get_object_or_404(Game, pk=pk)
    if not game.editable:
        return _locked_response()
    game.delete()
    return JsonResponse({"ok": True})
