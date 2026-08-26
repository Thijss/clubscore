from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

import datetime

from .models import Event, Game, Player, Season, Team, UserPreferences


VIEW_TEAM_SESSION_KEY = "view_team_id"
VIEW_SEASON_SESSION_KEY = "view_season_id"


def _get_preferences(request):
    if not request.user.is_authenticated:
        return UserPreferences(edit_team=None)
    return UserPreferences.for_user(request.user)


def _get_session_view_team(request):
    team_id = request.session.get(VIEW_TEAM_SESSION_KEY)
    return Team.objects.filter(pk=team_id).first() if team_id else None


def _get_session_view_season(request):
    season_id = request.session.get(VIEW_SEASON_SESSION_KEY)
    return Season.objects.filter(pk=season_id).first() if season_id else None


def home(request):
    preferences = _get_preferences(request)
    view_team = _get_session_view_team(request)
    season = _get_session_view_season(request) or Season.for_date(timezone.now().date())
    games = season.games.select_related("team").order_by("-date")
    if view_team:
        games = games.filter(team=view_team)
    return render(request, "matches/home.html", {
        "season": season,
        "team": view_team,
        "games": games,
        "can_record_matches": bool(preferences.edit_team_id),
    })


def _leaderboard_context(request):
    """Shared season/team scoping for leaderboard pages."""
    view_team = _get_session_view_team(request)
    all_time = request.GET.get("all_time") == "1"
    season = None if all_time else (
        _get_session_view_season(request) or Season.for_date(timezone.now().date())
    )
    return {
        "team": view_team,
        "season": season,
        "all_time": all_time,
    }


def leaderboard_goals(request):
    context = _leaderboard_context(request)
    events = Event.objects.filter(event_type=Event.EventType.GOAL)
    if context["season"]:
        events = events.filter(game__season=context["season"])
    if context["team"]:
        events = events.filter(game__team=context["team"])
    rankings = list(
        events.values("player__id", "player__name", "player__team__name")
        .annotate(total=Count("id"))
        .order_by("-total", "player__name")
    )
    max_total = rankings[0]["total"] if rankings else 0
    for i, row in enumerate(rankings, start=1):
        row["rank"] = i
        row["percent"] = int(row["total"] / max_total * 100) if max_total else 0
    context.update({
        "active_tab": "goals",
        "rankings": rankings,
        "show_team": not context["team"],
    })
    return render(request, "matches/leaderboard_goals.html", context)


@login_required
def new_match(request):
    preferences = UserPreferences.for_user(request.user)
    if not preferences.edit_team_id:
        return redirect("matches:home")
    return render(request, "matches/new_match.html")


def preferences_view(request):
    preferences = _get_preferences(request)
    if request.method == "POST":
        view_team_id = request.POST.get("team")
        season_id = request.POST.get("season")
        request.session[VIEW_TEAM_SESSION_KEY] = (
            get_object_or_404(Team, pk=view_team_id).pk if view_team_id else None
        )
        request.session[VIEW_SEASON_SESSION_KEY] = (
            get_object_or_404(Season, pk=season_id).pk if season_id else None
        )
        if request.user.is_superuser:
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
def start_match(request):
    if request.method == "POST":
        opponent = request.POST.get("opponent", "").strip()
        if opponent:
            preferences = UserPreferences.for_user(request.user)
            if not preferences.edit_team_id:
                return redirect("matches:home")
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


def _forbidden_response():
    return JsonResponse(
        {"ok": False, "errors": {"__all__": ["You cannot edit this team's matches."]}},
        status=403,
    )


def _not_in_squad_response():
    return JsonResponse(
        {"ok": False, "errors": {"__all__": ["This player is not part of the match squad."]}},
        status=400,
    )


def _can_edit_game(request, game):
    preferences = _get_preferences(request)
    return preferences.edit_team_id is not None and preferences.edit_team_id == game.team_id


def match_detail(request, pk):
    game = get_object_or_404(Game, pk=pk)
    preferences = _get_preferences(request)
    if game.editable and not preferences.edit_team_id:
        messages.warning(
            request, "This match is still being edited. Check again later."
        )
        return redirect("matches:home")
    can_edit_game = _can_edit_game(request, game)
    if can_edit_game and game.editable:
        return redirect("matches:match_edit", pk=game.pk)
    team = game.team
    return render(request, "matches/match_detail.html", {
        "game": game,
        "team_name": team.name if team else "Us",
        "goals_count": game.goals_count,
        "opponent_goals_count": game.opponent_goals_count,
        "events": _build_events(game),
        "can_edit_game": can_edit_game,
    })


@login_required
def match_edit(request, pk):
    game = get_object_or_404(Game, pk=pk)
    if not _can_edit_game(request, game):
        return redirect("matches:match_detail", pk=game.pk)
    if not game.editable:
        return redirect("matches:match_detail", pk=game.pk)
    team = game.team
    players = list(game.players.values("id", "name"))
    team_players = list(Player.objects.filter(team=team).values("id", "name"))
    half_time_added = game.events.filter(
        event_type=Event.EventType.HALF_TIME
    ).exists()
    return render(request, "matches/match_edit.html", {
        "game": game,
        "players": players,
        "team_players": team_players,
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
    if not _can_edit_game(request, game):
        return _forbidden_response()
    if not game.editable:
        return _locked_response()
    player = get_object_or_404(Player, pk=player_id)
    if not game.players.filter(pk=player.pk).exists():
        return _not_in_squad_response()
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
    if not _can_edit_game(request, game):
        return _forbidden_response()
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
    if not _can_edit_game(request, game):
        return _forbidden_response()
    if not game.editable:
        return _locked_response()
    goal = get_object_or_404(
        Event, pk=goal_id, game=game, event_type=Event.EventType.GOAL
    )
    player = get_object_or_404(Player, pk=player_id)
    if not game.players.filter(pk=player.pk).exists():
        return _not_in_squad_response()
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
    if not _can_edit_game(request, game):
        return _forbidden_response()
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
    if not _can_edit_game(request, game):
        return _forbidden_response()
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
    if not _can_edit_game(request, game):
        return _forbidden_response()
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
def update_match_players(request, pk):
    game = get_object_or_404(Game, pk=pk)
    if not _can_edit_game(request, game):
        return _forbidden_response()
    if not game.editable:
        return _locked_response()

    submitted_ids = request.POST.getlist("player_ids")
    selected_players = list(
        Player.objects.filter(pk__in=submitted_ids, team=game.team)
    )
    selected_ids = {player.pk for player in selected_players}

    removed_players = game.players.exclude(pk__in=selected_ids)
    blocked_names = [
        player.name
        for player in removed_players
        if Event.objects.filter(game=game, player=player).exists()
    ]
    if blocked_names:
        return JsonResponse(
            {
                "ok": False,
                "errors": {
                    "__all__": [
                        "Cannot remove {} from the squad: they already have "
                        "recorded events in this match.".format(
                            ", ".join(blocked_names)
                        )
                    ]
                },
            },
            status=400,
        )

    game.players.set(selected_players)
    return JsonResponse({
        "ok": True,
        "players": list(game.players.values("id", "name")),
    })


@login_required
@require_POST
def toggle_editable(request, pk):
    game = get_object_or_404(Game, pk=pk)
    if not _can_edit_game(request, game):
        return _forbidden_response()
    game.editable = not game.editable
    game.save(update_fields=["editable"])
    return JsonResponse({"ok": True, "editable": game.editable})


@login_required
@require_POST
def toggle_home_away(request, pk):
    game = get_object_or_404(Game, pk=pk)
    if not _can_edit_game(request, game):
        return _forbidden_response()
    if not game.editable:
        return _locked_response()
    game.home = not game.home
    game.save(update_fields=["home"])
    return JsonResponse({"ok": True, "home": game.home})


@login_required
@require_POST
def delete_match(request, pk):
    game = get_object_or_404(Game, pk=pk)
    if not _can_edit_game(request, game):
        return _forbidden_response()
    if not game.editable:
        return _locked_response()
    game.delete()
    return JsonResponse({"ok": True})
