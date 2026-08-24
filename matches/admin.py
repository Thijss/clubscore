from django.contrib import admin

from .models import Event, Game, Player

admin.site.register(Player)
admin.site.register(Game)
admin.site.register(Event)
