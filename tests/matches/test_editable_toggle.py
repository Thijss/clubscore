import datetime

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from matches.models import Game, Opponent, Player, Team, UserPreferences

User = get_user_model()


class EditableToggleTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="tester", password="pass1234")
        self.team = Team.objects.create(name="TestTeam")
        self.player = Player.objects.create(name="Ole", team=self.team)
        UserPreferences.objects.create(user=self.user, edit_team=self.team)
        self.client.login(username="tester", password="pass1234")
        self.game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Ajax")[0], date=datetime.date(2026, 8, 1), team=self.team
        )

    def test_game_is_editable_by_default(self):
        self.assertTrue(self.game.editable)

    def test_toggle_editable_flips_state(self):
        response = self.client.post(
            reverse("matches:toggle_editable", kwargs={"pk": self.game.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"ok": True, "editable": False})
        self.game.refresh_from_db()
        self.assertFalse(self.game.editable)

        response = self.client.post(
            reverse("matches:toggle_editable", kwargs={"pk": self.game.pk})
        )

        self.assertEqual(response.json(), {"ok": True, "editable": True})
        self.game.refresh_from_db()
        self.assertTrue(self.game.editable)

    def test_toggle_editable_rejected_for_user_without_edit_permission(self):
        other_team = Team.objects.create(name="OtherTeam")
        other_game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="PSV")[0], date=datetime.date(2026, 8, 1), team=other_team
        )

        response = self.client.post(
            reverse("matches:toggle_editable", kwargs={"pk": other_game.pk})
        )

        self.assertEqual(response.status_code, 403)
        other_game.refresh_from_db()
        self.assertTrue(other_game.editable)

    def test_toggle_editable_button_hidden_without_edit_permission(self):
        other_team = Team.objects.create(name="OtherTeam")
        other_game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="PSV")[0], date=datetime.date(2026, 8, 1), team=other_team
        )

        response = self.client.get(
            reverse("matches:match_detail", kwargs={"pk": other_game.pk})
        )

        self.assertNotContains(response, 'id="lock-match-btn"')
        self.assertNotContains(response, 'id="unlock-match-btn"')

    def test_toggle_editable_button_shown_with_edit_permission(self):
        response = self.client.get(
            reverse("matches:match_detail", kwargs={"pk": self.game.pk}),
            follow=True,
        )

        self.assertRedirects(
            response, reverse("matches:match_edit", kwargs={"pk": self.game.pk})
        )
        self.assertContains(response, 'id="lock-match-btn"')

    def test_locked_match_hides_edit_controls(self):
        self.game.editable = False
        self.game.save(update_fields=["editable"])

        response = self.client.get(
            reverse("matches:match_detail", kwargs={"pk": self.game.pk})
        )

        self.assertNotContains(response, 'id="goal-btn"')
        self.assertNotContains(response, 'id="opponent-goal-btn"')
        self.assertNotContains(response, 'id="half-time-btn"')

    def test_editable_match_shows_edit_controls(self):
        response = self.client.get(
            reverse("matches:match_detail", kwargs={"pk": self.game.pk}),
            follow=True,
        )

        self.assertContains(response, 'id="goal-btn"')
        self.assertContains(response, 'id="opponent-goal-btn"')
        self.assertContains(response, 'id="half-time-btn"')

    def test_record_goal_rejected_when_locked(self):
        self.game.editable = False
        self.game.save(update_fields=["editable"])

        response = self.client.post(
            reverse(
                "matches:record_goal",
                kwargs={"pk": self.game.pk, "player_id": self.player.pk},
            )
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.game.goals_count, 0)

    def test_record_opponent_goal_rejected_when_locked(self):
        self.game.editable = False
        self.game.save(update_fields=["editable"])

        response = self.client.post(
            reverse("matches:record_opponent_goal", kwargs={"pk": self.game.pk})
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.game.opponent_goals_count, 0)

    def test_record_half_time_rejected_when_locked(self):
        self.game.editable = False
        self.game.save(update_fields=["editable"])

        response = self.client.post(
            reverse("matches:record_half_time", kwargs={"pk": self.game.pk})
        )

        self.assertEqual(response.status_code, 403)

    def test_undo_last_event_rejected_when_locked(self):
        self.client.post(
            reverse(
                "matches:record_goal",
                kwargs={"pk": self.game.pk, "player_id": self.player.pk},
            )
        )
        self.game.editable = False
        self.game.save(update_fields=["editable"])

        response = self.client.post(
            reverse("matches:undo_last_event", kwargs={"pk": self.game.pk})
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.game.goals_count, 1)

    def test_update_game_date_rejected_when_locked(self):
        self.game.editable = False
        self.game.save(update_fields=["editable"])

        response = self.client.post(
            reverse("matches:update_game_date", kwargs={"pk": self.game.pk}),
            {"date": "2027-01-01"},
        )

        self.assertEqual(response.status_code, 403)
        self.game.refresh_from_db()
        self.assertEqual(self.game.date, datetime.date(2026, 8, 1))

    def test_record_goal_succeeds_when_editable(self):
        response = self.client.post(
            reverse(
                "matches:record_goal",
                kwargs={"pk": self.game.pk, "player_id": self.player.pk},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.game.goals_count, 1)

    def test_delete_match_removes_game_when_editable(self):
        response = self.client.post(
            reverse("matches:delete_match", kwargs={"pk": self.game.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"ok": True})
        self.assertFalse(Game.objects.filter(pk=self.game.pk).exists())

    def test_delete_match_rejected_when_locked(self):
        self.game.editable = False
        self.game.save(update_fields=["editable"])

        response = self.client.post(
            reverse("matches:delete_match", kwargs={"pk": self.game.pk})
        )

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Game.objects.filter(pk=self.game.pk).exists())

    def test_delete_match_button_hidden_when_locked(self):
        self.game.editable = False
        self.game.save(update_fields=["editable"])

        response = self.client.get(
            reverse("matches:match_detail", kwargs={"pk": self.game.pk})
        )

        self.assertNotContains(response, 'id="delete-match-btn"')

    def test_delete_match_button_shown_when_editable(self):
        response = self.client.get(
            reverse("matches:match_detail", kwargs={"pk": self.game.pk}),
            follow=True,
        )

        self.assertContains(response, 'id="delete-match-btn"')


class RegularUserInProgressMatchTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="viewer", password="pass1234")
        self.client.login(username="viewer", password="pass1234")
        self.team = Team.objects.create(name="TestTeam")
        self.game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Ajax")[0], date=datetime.date(2026, 8, 1), team=self.team
        )

    def test_regular_user_redirected_from_in_progress_match(self):
        response = self.client.get(
            reverse("matches:match_detail", kwargs={"pk": self.game.pk}),
            follow=True,
        )

        self.assertRedirects(response, reverse("matches:home"))
        messages = list(response.context["messages"])
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].tags, "warning")
        self.assertIn("still being edited", str(messages[0]))

    def test_regular_user_can_view_locked_match(self):
        self.game.editable = False
        self.game.save(update_fields=["editable"])

        response = self.client.get(
            reverse("matches:match_detail", kwargs={"pk": self.game.pk})
        )

        self.assertEqual(response.status_code, 200)

    def test_home_highlights_editable_matches(self):
        response = self.client.get(reverse("matches:home"))

        self.assertContains(response, "bg-amber-100")


class MatchEditAccessTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="tester", password="pass1234")
        self.team = Team.objects.create(name="TestTeam")
        UserPreferences.objects.create(user=self.user, edit_team=self.team)
        self.client.login(username="tester", password="pass1234")
        self.game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Ajax")[0], date=datetime.date(2026, 8, 1), team=self.team
        )

    def test_match_edit_redirects_to_detail_without_permission(self):
        other_team = Team.objects.create(name="OtherTeam")
        other_game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="PSV")[0], date=datetime.date(2026, 8, 1), team=other_team
        )

        response = self.client.get(
            reverse("matches:match_edit", kwargs={"pk": other_game.pk})
        )

        self.assertRedirects(
            response, reverse("matches:match_detail", kwargs={"pk": other_game.pk})
        )

    def test_match_edit_redirects_to_detail_when_locked(self):
        self.game.editable = False
        self.game.save(update_fields=["editable"])

        response = self.client.get(
            reverse("matches:match_edit", kwargs={"pk": self.game.pk})
        )

        self.assertRedirects(
            response, reverse("matches:match_detail", kwargs={"pk": self.game.pk})
        )

    def test_match_edit_renders_for_permitted_editable_match(self):
        response = self.client.get(
            reverse("matches:match_edit", kwargs={"pk": self.game.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="lock-match-btn"')
        self.assertContains(response, 'id="goal-btn"')

    def test_match_detail_shows_reopen_button_when_locked_and_permitted(self):
        self.game.editable = False
        self.game.save(update_fields=["editable"])

        response = self.client.get(
            reverse("matches:match_detail", kwargs={"pk": self.game.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="unlock-match-btn"')


class HomeAwayToggleTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="tester", password="pass1234")

        self.team = Team.objects.create(name="TestTeam")
        UserPreferences.objects.create(user=self.user, edit_team=self.team)
        self.client.login(username="tester", password="pass1234")

        self.game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Ajax")[0], date=datetime.date(2026, 8, 1), team=self.team
        )

    def test_game_is_home_by_default(self):
        self.assertTrue(self.game.home)

    def test_toggle_home_away_flips_state(self):
        response = self.client.post(
            reverse("matches:toggle_home_away", kwargs={"pk": self.game.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"ok": True, "home": False})
        self.game.refresh_from_db()
        self.assertFalse(self.game.home)

        response = self.client.post(
            reverse("matches:toggle_home_away", kwargs={"pk": self.game.pk})
        )

        self.assertEqual(response.json(), {"ok": True, "home": True})
        self.game.refresh_from_db()
        self.assertTrue(self.game.home)

    def test_toggle_home_away_rejected_for_user_without_edit_permission(self):
        other_team = Team.objects.create(name="OtherTeam")
        other_game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="PSV")[0], date=datetime.date(2026, 8, 1), team=other_team
        )

        response = self.client.post(
            reverse("matches:toggle_home_away", kwargs={"pk": other_game.pk})
        )

        self.assertEqual(response.status_code, 403)
        other_game.refresh_from_db()
        self.assertTrue(other_game.home)

    def test_toggle_home_away_rejected_when_locked(self):
        self.game.editable = False
        self.game.save(update_fields=["editable"])

        response = self.client.post(
            reverse("matches:toggle_home_away", kwargs={"pk": self.game.pk})
        )

        self.assertEqual(response.status_code, 403)
        self.game.refresh_from_db()
        self.assertTrue(self.game.home)

    def test_toggle_home_btn_shown_on_edit_page(self):
        response = self.client.get(
            reverse("matches:match_edit", kwargs={"pk": self.game.pk})
        )

        self.assertContains(response, 'id="toggle-home-btn"')

    def test_toggle_home_btn_not_shown_on_detail_page(self):
        self.game.editable = False
        self.game.save(update_fields=["editable"])

        response = self.client.get(
            reverse("matches:match_detail", kwargs={"pk": self.game.pk})
        )

        self.assertNotContains(response, 'id="toggle-home-btn"')

    @staticmethod
    def _scoreboard_html(response):
        content = response.content.decode()
        start = content.index('id="scoreboard"')
        end = content.index("</div>", start)
        return content[start:end]

    def test_scoreboard_shows_team_left_when_home(self):
        response = self.client.get(
            reverse("matches:match_edit", kwargs={"pk": self.game.pk})
        )

        scoreboard = self._scoreboard_html(response)
        self.assertLess(scoreboard.index("TestTeam"), scoreboard.index("Ajax"))

    def test_scoreboard_shows_team_right_when_away(self):
        self.game.home = False
        self.game.save(update_fields=["home"])

        response = self.client.get(
            reverse("matches:match_edit", kwargs={"pk": self.game.pk})
        )

        scoreboard = self._scoreboard_html(response)
        self.assertLess(scoreboard.index("Ajax"), scoreboard.index("TestTeam"))

    def test_homepage_shows_team_left_when_home(self):
        self.game.editable = False
        self.game.save(update_fields=["editable"])

        response = self.client.get(reverse("matches:home"))

        content = response.content.decode()
        self.assertLess(content.index("TestTeam"), content.index("Ajax"))

    def test_homepage_shows_team_right_when_away(self):
        self.game.home = False
        self.game.editable = False
        self.game.save(update_fields=["home", "editable"])

        response = self.client.get(reverse("matches:home"))

        content = response.content.decode()
        self.assertLess(content.index("Ajax"), content.index("TestTeam"))
