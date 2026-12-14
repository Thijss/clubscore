from typing import Any

from django.contrib import admin
from django.http import HttpRequest
from unfold.admin import ModelAdmin

from .models import (
    AssistEvent,
    Event,
    Game,
    GoalEvent,
    HalfTimeEvent,
    Opponent,
    OpponentGoalEvent,
    Player,
    Season,
    Team,
    UserPreferences,
)


@admin.register(Team)
class TeamAdmin(ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(Opponent)
class OpponentAdmin(ModelAdmin):
    list_display = ("name", "short_name", "logo")
    list_filter = ("seasons", "teams")
    search_fields = ("name",)
    filter_horizontal = ("teams", "seasons")


@admin.register(Season)
class SeasonAdmin(ModelAdmin):
    list_display = ("start_year", "end_year")
    search_fields = ("start_year", "end_year")


@admin.register(Player)
class PlayerAdmin(ModelAdmin):
    list_display = ("name", "team")
    list_filter = ("team",)
    search_fields = ("name",)


@admin.register(Game)
class GameAdmin(ModelAdmin):
    list_display = ("opponent", "date", "season", "team", "home")
    list_filter = ("date", "season", "team", "home")
    search_fields = ("opponent__name",)
    autocomplete_fields = ("season", "team", "opponent")
    filter_horizontal = ("players",)


@admin.register(UserPreferences)
class UserPreferencesAdmin(ModelAdmin):
    list_display = ("user", "edit_team")
    list_filter = ("edit_team",)
    search_fields = ("user__username",)
    autocomplete_fields = ("edit_team",)


@admin.register(GoalEvent)
class GoalEventAdmin(ModelAdmin):
    list_display = ("game", "player", "own_goal", "assist_player", "created_at")
    list_filter = ("game",)
    search_fields = ("player__name", "game__opponent")
    autocomplete_fields = ("game", "player")
    exclude = ("event_type", "goal")

    def save_model(  # ty: ignore[incompatible-method-override]
        self, request: HttpRequest, obj: Event, form: Any, change: bool
    ) -> None:
        obj.event_type = Event.EventType.GOAL
        super().save_model(request, obj, form, change)

    @admin.display(description="Assist")
    def assist_player(self, obj: Event) -> str:
        assist = getattr(obj, "assist", None)
        return assist.player if assist else "-"


@admin.register(AssistEvent)
class AssistEventAdmin(ModelAdmin):
    list_display = ("game", "player", "goal", "created_at")
    list_filter = ("game",)
    search_fields = ("player__name", "game__opponent")
    autocomplete_fields = ("game", "player")
    raw_id_fields = ("goal",)
    exclude = ("event_type",)

    def save_model(  # ty: ignore[incompatible-method-override]
        self, request: HttpRequest, obj: Event, form: Any, change: bool
    ) -> None:
        obj.event_type = Event.EventType.ASSIST
        super().save_model(request, obj, form, change)


@admin.register(OpponentGoalEvent)
class OpponentGoalEventAdmin(ModelAdmin):
    list_display = ("game", "created_at")
    list_filter = ("game",)
    search_fields = ("game__opponent",)
    autocomplete_fields = ("game",)
    exclude = ("event_type", "player", "goal")

    def save_model(  # ty: ignore[incompatible-method-override]
        self, request: HttpRequest, obj: Event, form: Any, change: bool
    ) -> None:
        obj.event_type = Event.EventType.OPPONENT_GOAL
        super().save_model(request, obj, form, change)


@admin.register(HalfTimeEvent)
class HalfTimeEventAdmin(ModelAdmin):
    list_display = ("game", "created_at")
    list_filter = ("game",)
    search_fields = ("game__opponent",)
    autocomplete_fields = ("game",)
    exclude = ("event_type", "player", "goal")

    def save_model(  # ty: ignore[incompatible-method-override]
        self, request: HttpRequest, obj: Event, form: Any, change: bool
    ) -> None:
        obj.event_type = Event.EventType.HALF_TIME
        super().save_model(request, obj, form, change)
