from django.urls import path

from . import views

app_name = "matches"

urlpatterns = [
    path("", views.home, name="home"),
    path("leaderboards/goals/", views.leaderboard_goals, name="leaderboard_goals"),
    path("leaderboards/assists/", views.leaderboard_assists, name="leaderboard_assists"),
    path(
        "leaderboards/appearances/",
        views.leaderboard_appearances,
        name="leaderboard_appearances",
    ),
    path("new/", views.new_match, name="new_match"),
    path("preferences/", views.preferences_view, name="preferences"),
    path("start/", views.start_match, name="start_match"),
    path("<int:pk>/", views.match_detail, name="match_detail"),
    path("<int:pk>/edit/", views.match_edit, name="match_edit"),
    path("<int:pk>/goal/<int:player_id>/", views.record_goal, name="record_goal"),
    path("<int:pk>/own-goal/", views.record_own_goal, name="record_own_goal"),
    path(
        "<int:pk>/opponent-goal/",
        views.record_opponent_goal,
        name="record_opponent_goal",
    ),
    path(
        "<int:pk>/goal/<int:goal_id>/assist/<int:player_id>/",
        views.record_assist,
        name="record_assist",
    ),
    path("<int:pk>/half-time/", views.record_half_time, name="record_half_time"),
    path("<int:pk>/undo/", views.undo_last_event, name="undo_last_event"),
    path("<int:pk>/date/", views.update_game_date, name="update_game_date"),
    path("<int:pk>/players/", views.update_match_players, name="update_match_players"),
    path(
        "<int:pk>/toggle-editable/", views.toggle_editable, name="toggle_editable"
    ),
    path(
        "<int:pk>/toggle-home/", views.toggle_home_away, name="toggle_home_away"
    ),
    path("<int:pk>/delete/", views.delete_match, name="delete_match"),
]
