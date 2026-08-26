import datetime

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from matches.models import Event, Game, Opponent, Player, Team, UserPreferences

User = get_user_model()


class GameSquadDefaultTests(TestCase):
    def test_new_game_defaults_squad_to_full_team_roster(self):
        team = Team.objects.create(name="TestTeam")
        ole = Player.objects.create(name="Ole", team=team)
        eva = Player.objects.create(name="Eva", team=team)
        other_team = Team.objects.create(name="OtherTeam")
        Player.objects.create(name="NotOnTeam", team=other_team)

        game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Ajax")[0], date=datetime.date(2026, 8, 1), team=team
        )

        self.assertEqual(
            set(game.players.values_list("id", flat=True)), {ole.pk, eva.pk}
        )

    def test_new_player_added_after_game_created_is_not_auto_added(self):
        team = Team.objects.create(name="TestTeam")
        ole = Player.objects.create(name="Ole", team=team)
        game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Ajax")[0], date=datetime.date(2026, 8, 1), team=team
        )
        eva = Player.objects.create(name="Eva", team=team)

        self.assertEqual(
            set(game.players.values_list("id", flat=True)), {ole.pk}
        )
        self.assertNotIn(eva.pk, game.players.values_list("id", flat=True))


class UpdateMatchPlayersTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="tester", password="pass1234")
        self.team = Team.objects.create(name="TestTeam")
        self.ole = Player.objects.create(name="Ole", team=self.team)
        self.eva = Player.objects.create(name="Eva", team=self.team)
        self.sam = Player.objects.create(name="Sam", team=self.team)
        UserPreferences.objects.create(user=self.user, edit_team=self.team)
        self.client.login(username="tester", password="pass1234")
        self.game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Ajax")[0], date=datetime.date(2026, 8, 1), team=self.team
        )

    def test_update_match_players_success(self):
        response = self.client.post(
            reverse("matches:update_match_players", kwargs={"pk": self.game.pk}),
            {"player_ids": [self.ole.pk, self.eva.pk]},
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["ok"])
        self.assertEqual(
            {p["id"] for p in data["players"]}, {self.ole.pk, self.eva.pk}
        )
        self.assertEqual(
            set(self.game.players.values_list("id", flat=True)),
            {self.ole.pk, self.eva.pk},
        )

    def test_update_match_players_ignores_ids_from_other_team(self):
        other_team = Team.objects.create(name="OtherTeam")
        outsider = Player.objects.create(name="Outsider", team=other_team)

        response = self.client.post(
            reverse("matches:update_match_players", kwargs={"pk": self.game.pk}),
            {"player_ids": [self.ole.pk, outsider.pk]},
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual({p["id"] for p in data["players"]}, {self.ole.pk})

    def test_update_match_players_rejected_for_user_without_edit_permission(self):
        other_team = Team.objects.create(name="OtherTeam")
        other_game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="PSV")[0], date=datetime.date(2026, 8, 1), team=other_team
        )

        response = self.client.post(
            reverse("matches:update_match_players", kwargs={"pk": other_game.pk}),
            {"player_ids": []},
        )

        self.assertEqual(response.status_code, 403)

    def test_update_match_players_rejected_when_locked(self):
        self.game.editable = False
        self.game.save(update_fields=["editable"])

        response = self.client.post(
            reverse("matches:update_match_players", kwargs={"pk": self.game.pk}),
            {"player_ids": [self.ole.pk]},
        )

        self.assertEqual(response.status_code, 403)

    def test_removing_player_with_recorded_event_is_blocked(self):
        Event.objects.create(
            game=self.game, event_type=Event.EventType.GOAL, player=self.ole
        )

        response = self.client.post(
            reverse("matches:update_match_players", kwargs={"pk": self.game.pk}),
            {"player_ids": [self.eva.pk, self.sam.pk]},
        )

        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data["ok"])
        self.assertIn("Ole", data["errors"]["__all__"][0])
        # Squad unchanged.
        self.assertEqual(
            set(self.game.players.values_list("id", flat=True)),
            {self.ole.pk, self.eva.pk, self.sam.pk},
        )

    def test_removing_player_without_events_is_allowed(self):
        response = self.client.post(
            reverse("matches:update_match_players", kwargs={"pk": self.game.pk}),
            {"player_ids": [self.eva.pk, self.sam.pk]},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            set(self.game.players.values_list("id", flat=True)),
            {self.eva.pk, self.sam.pk},
        )


class SquadGoalAssistRestrictionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="tester", password="pass1234")
        self.team = Team.objects.create(name="TestTeam")
        self.ole = Player.objects.create(name="Ole", team=self.team)
        self.eva = Player.objects.create(name="Eva", team=self.team)
        UserPreferences.objects.create(user=self.user, edit_team=self.team)
        self.client.login(username="tester", password="pass1234")
        self.game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Ajax")[0], date=datetime.date(2026, 8, 1), team=self.team
        )
        self.game.players.set([self.ole])

    def test_record_goal_rejected_for_player_outside_squad(self):
        response = self.client.post(
            reverse(
                "matches:record_goal",
                kwargs={"pk": self.game.pk, "player_id": self.eva.pk},
            )
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.game.goals_count, 0)

    def test_record_goal_allowed_for_player_in_squad(self):
        response = self.client.post(
            reverse(
                "matches:record_goal",
                kwargs={"pk": self.game.pk, "player_id": self.ole.pk},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.game.goals_count, 1)

    def test_record_assist_rejected_for_player_outside_squad(self):
        goal = Event.objects.create(
            game=self.game, event_type=Event.EventType.GOAL, player=self.ole
        )

        response = self.client.post(
            reverse(
                "matches:record_assist",
                kwargs={
                    "pk": self.game.pk,
                    "goal_id": goal.pk,
                    "player_id": self.eva.pk,
                },
            )
        )

        self.assertEqual(response.status_code, 400)


class MatchEditSquadTemplateTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="tester", password="pass1234")
        self.team = Team.objects.create(name="TestTeam")
        self.ole = Player.objects.create(name="Ole", team=self.team)
        self.eva = Player.objects.create(name="Eva", team=self.team)
        UserPreferences.objects.create(user=self.user, edit_team=self.team)
        self.client.login(username="tester", password="pass1234")
        self.game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Ajax")[0], date=datetime.date(2026, 8, 1), team=self.team
        )

    def test_manage_squad_button_and_panel_present(self):
        response = self.client.get(
            reverse("matches:match_edit", kwargs={"pk": self.game.pk})
        )

        self.assertContains(response, 'id="manage-squad-btn"')
        self.assertContains(response, 'id="squad-panel"')
        self.assertContains(response, 'id="team-players-data"')

    def test_goal_scorer_list_reflects_squad_not_full_roster(self):
        self.game.players.set([self.ole])

        response = self.client.get(
            reverse("matches:match_edit", kwargs={"pk": self.game.pk})
        )

        self.assertEqual(
            {p["id"] for p in response.context["players"]}, {self.ole.pk}
        )
        self.assertEqual(
            {p["id"] for p in response.context["team_players"]},
            {self.ole.pk, self.eva.pk},
        )
