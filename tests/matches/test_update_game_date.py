import datetime

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from matches.models import Game, Opponent, Season, Team, UserPreferences

User = get_user_model()


class UpdateGameDateSeasonTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="tester", password="pass1234")
        self.team = Team.objects.create(name="TestTeam")
        UserPreferences.objects.create(user=self.user, edit_team=self.team)
        self.client.login(username="tester", password="pass1234")
        self.game = Game.objects.create(
            opponent=Opponent.objects.get_or_create(name="Ajax")[0], date=datetime.date(2026, 8, 1), team=self.team
        )

    def test_season_updates_when_date_changes_to_different_season(self):
        self.assertEqual(self.game.season, Season.objects.get(start_year=2026))

        response = self.client.post(
            reverse("matches:update_game_date", kwargs={"pk": self.game.pk}),
            {"date": "2027-03-15"},
        )

        self.assertEqual(response.status_code, 200)
        self.game.refresh_from_db()
        self.assertEqual(self.game.date.isoformat(), "2027-03-15")
        # March falls before July, so it belongs to the season that started
        # the previous year (2026-2027), same as the original date.
        self.assertEqual(self.game.season, Season.objects.get(start_year=2026))

    def test_season_updates_when_date_moves_to_a_later_season(self):
        response = self.client.post(
            reverse("matches:update_game_date", kwargs={"pk": self.game.pk}),
            {"date": "2027-08-01"},
        )

        self.assertEqual(response.status_code, 200)
        self.game.refresh_from_db()
        self.assertEqual(self.game.season, Season.objects.get(start_year=2027))

    def test_invalid_date_does_not_change_season(self):
        original_season = self.game.season

        response = self.client.post(
            reverse("matches:update_game_date", kwargs={"pk": self.game.pk}),
            {"date": "not-a-date"},
        )

        self.assertEqual(response.status_code, 400)
        self.game.refresh_from_db()
        self.assertEqual(self.game.season, original_season)

    def test_date_with_no_existing_season_creates_one_on_the_fly(self):
        self.assertFalse(Season.objects.filter(start_year=2099).exists())

        response = self.client.post(
            reverse("matches:update_game_date", kwargs={"pk": self.game.pk}),
            {"date": "2099-08-01"},
        )

        self.assertEqual(response.status_code, 200)
        self.game.refresh_from_db()
        new_season = Season.objects.get(start_year=2099)
        self.assertEqual(new_season.end_year, 2100)
        self.assertEqual(self.game.season, new_season)
