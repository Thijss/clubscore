from datetime import date

from django.test import TestCase
from django.urls import reverse

from matches.models import Event, Game, Opponent, Player, Team, UserPreferences
from users.models import User


class MatchWorkflowTests(TestCase):
    def setUp(self) -> None:
        self.team = Team.objects.create(name="Clubscore")
        self.other_team = Team.objects.create(name="Visitors")
        self.opponent = Opponent.objects.create(name="Rivals")
        self.opponent.teams.add(self.team)
        self.scorer = Player.objects.create(name="Alex Scorer", team=self.team)
        self.assister = Player.objects.create(name="Mina Assist", team=self.team)
        self.user = User.objects.create_user(username="coach")
        UserPreferences.objects.create(user=self.user, edit_team=self.team)
        self.client.force_login(self.user)

    def test_match_lifecycle_updates_score_and_leaderboards(self) -> None:
        response = self.client.get(reverse("matches:new_match"))
        self.assertContains(response, self.opponent.name)

        response = self.client.post(reverse("matches:start_match"), {"opponent": self.opponent.pk})
        self.assertEqual(response.status_code, 302)
        game = Game.objects.get()
        self.assertEqual(
            response["Location"],
            reverse("matches:match_detail", kwargs={"pk": game.pk}),
        )
        self.assertEqual(game.team, self.team)
        self.assertEqual(game.opponent, self.opponent)

        game.players.add(self.scorer, self.assister)
        response = self.client.post(
            reverse(
                "matches:record_goal",
                kwargs={"pk": game.pk, "player_id": self.scorer.pk},
            )
        )
        self.assertEqual(response.status_code, 200)
        goal_id = response.json()["goal_id"]

        response = self.client.post(
            reverse(
                "matches:record_assist",
                kwargs={
                    "pk": game.pk,
                    "goal_id": goal_id,
                    "player_id": self.assister.pk,
                },
            )
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"ok": True, "player": self.assister.name})

        response = self.client.post(reverse("matches:record_opponent_goal", kwargs={"pk": game.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["opponent_goals_count"], 1)

        response = self.client.post(reverse("matches:record_half_time", kwargs={"pk": game.pk}))
        self.assertEqual(response.status_code, 200)
        response = self.client.post(reverse("matches:record_half_time", kwargs={"pk": game.pk}))
        self.assertEqual(response.status_code, 400)

        response = self.client.post(reverse("matches:toggle_editable", kwargs={"pk": game.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["editable"])

        response = self.client.post(
            reverse(
                "matches:record_goal",
                kwargs={"pk": game.pk, "player_id": self.scorer.pk},
            )
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Event.objects.filter(game=game).count(), 4)

        response = self.client.get(reverse("matches:match_detail", kwargs={"pk": game.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.scorer.name)
        self.assertContains(response, f"assist by {self.assister.name}")
        self.assertContains(response, "Half Time")
        self.assertEqual(response.context["goals_count"], 1)
        self.assertEqual(response.context["opponent_goals_count"], 1)

        goals_response = self.client.get(reverse("matches:leaderboard_goals"))
        self.assertContains(goals_response, self.scorer.name)
        self.assertEqual(goals_response.context["rankings"][0]["total"], 1)

        assists_response = self.client.get(reverse("matches:leaderboard_assists"))
        self.assertContains(assists_response, self.assister.name)
        self.assertEqual(assists_response.context["rankings"][0]["total"], 1)

        appearances_response = self.client.get(reverse("matches:leaderboard_appearances"))
        self.assertContains(appearances_response, self.scorer.name)
        self.assertContains(appearances_response, self.assister.name)
        self.assertEqual(len(appearances_response.context["rankings"]), 2)

    def test_match_updates_require_access_and_player_squad_membership(self) -> None:
        game = Game.objects.create(opponent=self.opponent, date=date(2026, 8, 1))
        game.players.add(self.scorer)

        response = self.client.post(
            reverse(
                "matches:record_goal",
                kwargs={"pk": game.pk, "player_id": self.assister.pk},
            )
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Event.objects.filter(game=game).count(), 0)

        other_user = User.objects.create_user(username="other-coach")
        UserPreferences.objects.create(user=other_user, edit_team=self.other_team)
        self.client.force_login(other_user)
        response = self.client.post(
            reverse(
                "matches:record_goal",
                kwargs={"pk": game.pk, "player_id": self.scorer.pk},
            )
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Event.objects.filter(game=game).count(), 0)

        self.client.logout()
        response = self.client.post(
            reverse(
                "matches:record_goal",
                kwargs={"pk": game.pk, "player_id": self.scorer.pk},
            )
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])
