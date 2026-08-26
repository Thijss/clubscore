import datetime

from django.test import TestCase
from django.urls import reverse

from matches.models import Event, Game, Player, Season, Team
from matches.views import VIEW_TEAM_SESSION_KEY


def _set_session(client, **kwargs):
    session = client.session
    session.update(kwargs)
    session.save()


class GoalsLeaderboardTests(TestCase):
    def setUp(self):
        self.team_a = Team.objects.create(name="TeamA")
        self.team_b = Team.objects.create(name="TeamB")
        self.ole = Player.objects.create(name="Ole", team=self.team_a)
        self.eva = Player.objects.create(name="Eva", team=self.team_a)
        self.zoe = Player.objects.create(name="Zoe", team=self.team_b)

        self.season_current = Season.for_date(datetime.date(2026, 8, 1))
        self.season_other = Season.objects.create(start_year=2024, end_year=2025)

        self.game_a = Game.objects.create(
            opponent="Ajax", date=datetime.date(2026, 8, 1), team=self.team_a
        )
        self.game_b = Game.objects.create(
            opponent="Feyenoord", date=datetime.date(2026, 8, 2), team=self.team_b
        )
        self.old_game = Game.objects.create(
            opponent="Oldenoord", date=datetime.date(2024, 8, 1), team=self.team_a
        )

    def _goal(self, game, player):
        Event.objects.create(game=game, event_type=Event.EventType.GOAL, player=player)

    def test_page_accessible_without_login(self):
        response = self.client.get(reverse("matches:leaderboard_goals"))
        self.assertEqual(response.status_code, 200)

    def test_ranks_players_by_goal_count_in_current_season(self):
        self._goal(self.game_a, self.ole)
        self._goal(self.game_a, self.ole)
        self._goal(self.game_a, self.eva)
        self._goal(self.game_b, self.zoe)
        self._goal(self.game_b, self.zoe)
        self._goal(self.game_b, self.zoe)

        response = self.client.get(reverse("matches:leaderboard_goals"))
        rankings = response.context["rankings"]

        self.assertEqual([r["player__name"] for r in rankings], ["Zoe", "Ole", "Eva"])
        self.assertEqual([r["total"] for r in rankings], [3, 2, 1])
        self.assertEqual([r["rank"] for r in rankings], [1, 2, 3])

    def test_ties_broken_by_name(self):
        self._goal(self.game_a, self.eva)
        self._goal(self.game_a, self.ole)

        response = self.client.get(reverse("matches:leaderboard_goals"))
        rankings = response.context["rankings"]

        self.assertEqual([r["player__name"] for r in rankings], ["Eva", "Ole"])

    def test_team_preference_filters_to_that_team_only(self):
        self._goal(self.game_a, self.ole)
        self._goal(self.game_b, self.zoe)

        _set_session(self.client, **{VIEW_TEAM_SESSION_KEY: self.team_a.pk})
        response = self.client.get(reverse("matches:leaderboard_goals"))
        rankings = response.context["rankings"]

        self.assertEqual([r["player__name"] for r in rankings], ["Ole"])

    def test_no_team_preference_shows_all_teams_with_team_names(self):
        self._goal(self.game_a, self.ole)
        self._goal(self.game_b, self.zoe)

        response = self.client.get(reverse("matches:leaderboard_goals"))
        rankings = response.context["rankings"]

        team_names = {r["player__name"]: r["player__team__name"] for r in rankings}
        self.assertEqual(team_names, {"Ole": "TeamA", "Zoe": "TeamB"})
        self.assertFalse(response.context["team"])

    def test_all_time_aggregates_across_seasons(self):
        self._goal(self.game_a, self.ole)
        self._goal(self.old_game, self.ole)

        response = self.client.get(reverse("matches:leaderboard_goals"), {"all_time": "1"})
        rankings = response.context["rankings"]

        self.assertEqual(rankings[0]["player__name"], "Ole")
        self.assertEqual(rankings[0]["total"], 2)
        self.assertTrue(response.context["all_time"])

    def test_season_scoped_excludes_goals_from_other_seasons(self):
        self._goal(self.old_game, self.ole)

        response = self.client.get(reverse("matches:leaderboard_goals"))
        rankings = response.context["rankings"]

        self.assertEqual(rankings, [])

    def test_players_with_zero_goals_are_excluded(self):
        self._goal(self.game_a, self.ole)

        response = self.client.get(reverse("matches:leaderboard_goals"))
        rankings = response.context["rankings"]

        names = [r["player__name"] for r in rankings]
        self.assertNotIn("Eva", names)

    def test_empty_state_when_no_goals(self):
        response = self.client.get(reverse("matches:leaderboard_goals"))
        self.assertContains(response, "No goals scored yet")
