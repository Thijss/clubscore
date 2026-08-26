from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from matches.models import Team, UserPreferences

User = get_user_model()


class PreferencesMessageBannerTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="tester", password="pass1234")
        self.user.groups.add(Group.objects.get(name="editors"))
        self.team = Team.objects.create(name="TestTeam")
        self.client.login(username="tester", password="pass1234")

    def test_new_match_redirects_with_warning_when_team_missing(self):
        response = self.client.get(reverse("matches:new_match"), follow=True)

        self.assertRedirects(response, reverse("matches:preferences"))
        messages = list(response.context["messages"])
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].tags, "warning")
        self.assertIn("Select a team preference", str(messages[0]))
        self.assertContains(response, "Select a team preference")

    def test_start_match_redirects_with_warning_when_team_missing(self):
        response = self.client.post(
            reverse("matches:start_match"), {"opponent": "Ajax"}, follow=True
        )

        self.assertRedirects(response, reverse("matches:preferences"))
        messages = list(response.context["messages"])
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].tags, "warning")
        self.assertContains(response, "Select a team preference")

    def test_saving_preferences_shows_success_message(self):
        response = self.client.post(
            reverse("matches:preferences"),
            {"team": self.team.pk, "season": ""},
            follow=True,
        )

        self.assertRedirects(response, reverse("matches:home"))
        messages = list(response.context["messages"])
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].tags, "success")
        self.assertContains(response, "Preferences saved.")

        preferences = UserPreferences.objects.get(user=self.user)
        self.assertEqual(preferences.view_team, self.team)

    def test_new_match_succeeds_once_team_preference_set(self):
        UserPreferences.objects.create(user=self.user, edit_team=self.team)

        response = self.client.get(reverse("matches:new_match"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Select a team preference")
