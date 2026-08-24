from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import Event, Game, Player, Team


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


@admin.register(Event)
class EventAdmin(ModelAdmin):
    list_display = ["game", "player", "event_type", "created_at"]
    list_filter = ["event_type", "game"]
    search_fields = ["player__name", "game__opponent"]
    autocomplete_fields = ["game", "player"]
