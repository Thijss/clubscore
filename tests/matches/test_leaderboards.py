import datetime

from django.test import TestCase
from django.urls import reverse

from matches.models import Event, Game, Opponent, Player, Season, Team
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
            opponent=Opponent.objects.get_or_create(name="Ajax")[0], date=datetime.date(2026, 8, 1), team=self.team_a
        )
        self.game_b = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Feyenoord")[0], date=datetime.date(2026, 8, 2), team=self.team_b
        )
        self.old_game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Oldenoord")[0], date=datetime.date(2024, 8, 1), team=self.team_a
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


class AssistsLeaderboardTests(TestCase):
    def setUp(self):
        self.team_a = Team.objects.create(name="TeamA")
        self.team_b = Team.objects.create(name="TeamB")
        self.ole = Player.objects.create(name="Ole", team=self.team_a)
        self.eva = Player.objects.create(name="Eva", team=self.team_a)
        self.zoe = Player.objects.create(name="Zoe", team=self.team_b)

        self.season_current = Season.for_date(datetime.date(2026, 8, 1))
        self.game_a = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Ajax")[0], date=datetime.date(2026, 8, 1), team=self.team_a
        )
        self.game_b = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Feyenoord")[0], date=datetime.date(2026, 8, 2), team=self.team_b
        )
        self.old_game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Oldenoord")[0], date=datetime.date(2024, 8, 1), team=self.team_a
        )

    def _goal_with_assist(self, game, scorer, assister):
        goal = Event.objects.create(
            game=game, event_type=Event.EventType.GOAL, player=scorer
        )
        Event.objects.create(
            game=game, event_type=Event.EventType.ASSIST, player=assister, goal=goal
        )

    def test_page_accessible_without_login(self):
        response = self.client.get(reverse("matches:leaderboard_assists"))
        self.assertEqual(response.status_code, 200)

    def test_ranks_players_by_assist_count_in_current_season(self):
        self._goal_with_assist(self.game_a, self.ole, self.eva)
        self._goal_with_assist(self.game_a, self.eva, self.ole)

        response = self.client.get(reverse("matches:leaderboard_assists"))
        rankings = response.context["rankings"]

        names = [r["player__name"] for r in rankings]
        self.assertIn("Ole", names)
        self.assertIn("Eva", names)

    def test_team_preference_filters_to_that_team_only(self):
        self._goal_with_assist(self.game_a, self.ole, self.eva)
        _set_session(self.client, **{VIEW_TEAM_SESSION_KEY: self.team_a.pk})

        response = self.client.get(reverse("matches:leaderboard_assists"))
        rankings = response.context["rankings"]

        self.assertEqual([r["player__name"] for r in rankings], ["Eva"])

    def test_all_time_aggregates_across_seasons(self):
        self._goal_with_assist(self.game_a, self.ole, self.eva)
        self._goal_with_assist(self.old_game, self.ole, self.eva)

        response = self.client.get(
            reverse("matches:leaderboard_assists"), {"all_time": "1"}
        )
        rankings = response.context["rankings"]

        self.assertEqual(rankings[0]["player__name"], "Eva")
        self.assertEqual(rankings[0]["total"], 2)

    def test_empty_state_when_no_assists(self):
        response = self.client.get(reverse("matches:leaderboard_assists"))
        self.assertContains(response, "No assists recorded yet")


class AppearancesLeaderboardTests(TestCase):
    def setUp(self):
        self.team_a = Team.objects.create(name="TeamA")
        self.team_b = Team.objects.create(name="TeamB")
        self.ole = Player.objects.create(name="Ole", team=self.team_a)
        self.eva = Player.objects.create(name="Eva", team=self.team_a)
        self.zoe = Player.objects.create(name="Zoe", team=self.team_b)

        self.season_current = Season.for_date(datetime.date(2026, 8, 1))
        # game_a squad defaults to [ole, eva] (full TeamA roster)
        self.game_a = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Ajax")[0], date=datetime.date(2026, 8, 1), team=self.team_a
        )
        self.game_b = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Feyenoord")[0], date=datetime.date(2026, 8, 2), team=self.team_b
        )
        self.old_game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Oldenoord")[0], date=datetime.date(2024, 8, 1), team=self.team_a
        )
        # differentiate appearance counts: drop Eva from the old game's squad
        self.old_game.players.remove(self.eva)

    def test_page_accessible_without_login(self):
        response = self.client.get(reverse("matches:leaderboard_appearances"))
        self.assertEqual(response.status_code, 200)

    def test_ranks_players_by_appearance_count_all_time(self):
        response = self.client.get(
            reverse("matches:leaderboard_appearances"), {"all_time": "1"}
        )
        rankings = response.context["rankings"]

        totals = {r["player__name"]: r["total"] for r in rankings}
        self.assertEqual(totals["Ole"], 2)
        self.assertEqual(totals["Eva"], 1)
        self.assertEqual(totals["Zoe"], 1)

    def test_season_scoped_only_counts_games_in_that_season(self):
        response = self.client.get(reverse("matches:leaderboard_appearances"))
        rankings = response.context["rankings"]

        totals = {r["player__name"]: r["total"] for r in rankings}
        self.assertEqual(totals, {"Ole": 1, "Eva": 1, "Zoe": 1})

    def test_team_preference_filters_to_that_team_only(self):
        _set_session(self.client, **{VIEW_TEAM_SESSION_KEY: self.team_b.pk})
        response = self.client.get(
            reverse("matches:leaderboard_appearances"), {"all_time": "1"}
        )
        rankings = response.context["rankings"]

        self.assertEqual([r["player__name"] for r in rankings], ["Zoe"])

    def test_empty_state_when_no_games(self):
        Game.objects.all().delete()
        response = self.client.get(reverse("matches:leaderboard_appearances"))
        self.assertContains(response, "No appearances recorded yet")


class TieHandlingTests(TestCase):
    def setUp(self):
        self.team = Team.objects.create(name="TeamA")
        self.p1 = Player.objects.create(name="Alice", team=self.team)
        self.p2 = Player.objects.create(name="Bob", team=self.team)
        self.p3 = Player.objects.create(name="Cara", team=self.team)
        self.p4 = Player.objects.create(name="Dan", team=self.team)
        self.p5 = Player.objects.create(name="Eve", team=self.team)
        self.p6 = Player.objects.create(name="Finn", team=self.team)
        self.season_current = Season.for_date(datetime.date(2026, 8, 1))
        self.game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Ajax")[0], date=datetime.date(2026, 8, 1), team=self.team
        )

    def _goals(self, player, count):
        for _ in range(count):
            Event.objects.create(
                game=self.game, event_type=Event.EventType.GOAL, player=player
            )

    def test_tie_for_first_does_not_skip_rank_two(self):
        # Alice and Bob both score 10, Cara scores 8 -> dense ranks 1, 1, 2
        self._goals(self.p1, 10)
        self._goals(self.p2, 10)
        self._goals(self.p3, 8)

        response = self.client.get(reverse("matches:leaderboard_goals"))
        rankings = {r["player__name"]: r["rank"] for r in response.context["rankings"]}

        self.assertEqual(rankings["Alice"], 1)
        self.assertEqual(rankings["Bob"], 1)
        self.assertEqual(rankings["Cara"], 2)

    def test_podium_gold_tie_fills_silver_leaves_bronze_empty(self):
        self._goals(self.p1, 10)
        self._goals(self.p2, 10)
        self._goals(self.p3, 8)

        response = self.client.get(reverse("matches:leaderboard_goals"))
        gold = response.context["podium_gold"]
        silver = response.context["podium_silver"]
        bronze = response.context["podium_bronze"]

        self.assertEqual({r["player__name"] for r in gold}, {"Alice", "Bob"})
        self.assertEqual([r["player__name"] for r in silver], ["Cara"])
        self.assertEqual(bronze, [])

    def test_tie_at_silver_stacks_both_names(self):
        self._goals(self.p1, 10)
        self._goals(self.p2, 8)
        self._goals(self.p3, 8)
        self._goals(self.p4, 5)

        response = self.client.get(reverse("matches:leaderboard_goals"))
        gold = response.context["podium_gold"]
        silver = response.context["podium_silver"]
        bronze = response.context["podium_bronze"]

        self.assertEqual([r["player__name"] for r in gold], ["Alice"])
        self.assertEqual({r["player__name"] for r in silver}, {"Bob", "Cara"})
        self.assertEqual([r["player__name"] for r in bronze], ["Dan"])

    def test_ranks_four_and_below_are_dense(self):
        # totals: 10, 9, 9, 7, 7, 5 -> dense ranks 1, 2, 2, 3, 3, 4
        self._goals(self.p1, 10)
        self._goals(self.p2, 9)
        self._goals(self.p3, 9)
        self._goals(self.p4, 7)
        self._goals(self.p5, 7)
        self._goals(self.p6, 5)

        response = self.client.get(reverse("matches:leaderboard_goals"))
        rankings = {r["player__name"]: r["rank"] for r in response.context["rankings"]}

        self.assertEqual(rankings["Alice"], 1)
        self.assertEqual(rankings["Bob"], 2)
        self.assertEqual(rankings["Cara"], 2)
        self.assertEqual(rankings["Dan"], 3)
        self.assertEqual(rankings["Eve"], 3)
        self.assertEqual(rankings["Finn"], 4)

        list_rows = {r["player__name"]: r["rank"] for r in response.context["list_rows"]}
        self.assertEqual(list_rows, {"Finn": 4})

    def test_no_tie_podium_unaffected(self):
        self._goals(self.p1, 10)
        self._goals(self.p2, 8)
        self._goals(self.p3, 5)

        response = self.client.get(reverse("matches:leaderboard_goals"))
        gold = response.context["podium_gold"]
        silver = response.context["podium_silver"]
        bronze = response.context["podium_bronze"]

        self.assertEqual([r["player__name"] for r in gold], ["Alice"])
        self.assertEqual([r["player__name"] for r in silver], ["Bob"])
        self.assertEqual([r["player__name"] for r in bronze], ["Cara"])
