from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import Assist, Game, Goal, OpponentGoal, Player, Team


@admin.register(Team)
class TeamAdmin(ModelAdmin):
    list_display = ["name"]
    search_fields = ["name"]


@admin.register(Player)
class PlayerAdmin(ModelAdmin):
    list_display = ["name", "team"]
    list_filter = ["team"]
    search_fields = ["name"]


@admin.register(Game)
class GameAdmin(ModelAdmin):
    list_display = ["opponent", "date"]
    list_filter = ["date"]
    search_fields = ["opponent"]


@admin.register(Goal)
class GoalAdmin(ModelAdmin):
    list_display = ["game", "player", "assist_player", "created_at"]
    list_filter = ["game"]
    search_fields = ["player__name", "game__opponent"]
    autocomplete_fields = ["game", "player"]

    @admin.display(description="Assist")
    def assist_player(self, obj):
        assist = getattr(obj, "assist", None)
        return assist.player if assist else "-"


@admin.register(Assist)
class AssistAdmin(ModelAdmin):
    list_display = ["game", "player", "goal", "created_at"]
    list_filter = ["game"]
    search_fields = ["player__name", "game__opponent"]
    autocomplete_fields = ["game", "player", "goal"]


@admin.register(OpponentGoal)
class OpponentGoalAdmin(ModelAdmin):
    list_display = ["game", "created_at"]
    list_filter = ["game"]
    search_fields = ["game__opponent"]
    autocomplete_fields = ["game"]
