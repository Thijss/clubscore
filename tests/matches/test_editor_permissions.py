from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from matches.models import Team

User = get_user_model()


class EditorPermissionTests(TestCase):
    def setUp(self):
        self.team = Team.objects.create(name="TestTeam")

    def test_editors_group_exists(self):
        self.assertTrue(Group.objects.filter(name="editors").exists())

    def test_plain_user_cannot_access_new_match(self):
        User.objects.create_user(username="plain", password="pass1234")
        self.client.login(username="plain", password="pass1234")

        response = self.client.get(reverse("matches:new_match"))

        self.assertEqual(response.status_code, 403)

    def test_plain_user_cannot_start_match(self):
        User.objects.create_user(username="plain", password="pass1234")
        self.client.login(username="plain", password="pass1234")

        response = self.client.post(
            reverse("matches:start_match"), {"opponent": "Ajax"}
        )

        self.assertEqual(response.status_code, 403)

    def test_editor_user_can_access_new_match(self):
        user = User.objects.create_user(username="editor", password="pass1234")
        user.groups.add(Group.objects.get(name="editors"))
        self.client.login(username="editor", password="pass1234")

        response = self.client.get(reverse("matches:new_match"), follow=True)

        self.assertRedirects(response, reverse("matches:preferences"))

    def test_staff_user_can_access_new_match(self):
        user = User.objects.create_user(
            username="staffer", password="pass1234", is_staff=True
        )
        self.client.login(username="staffer", password="pass1234")

        response = self.client.get(reverse("matches:new_match"), follow=True)

        self.assertRedirects(response, reverse("matches:preferences"))

    def test_superuser_can_access_new_match(self):
        user = User.objects.create_superuser(
            username="boss", password="pass1234", email="boss@example.com"
        )
        self.client.login(username="boss", password="pass1234")

        response = self.client.get(reverse("matches:new_match"), follow=True)

        self.assertRedirects(response, reverse("matches:preferences"))

    def test_home_hides_new_match_button_for_plain_user(self):
        User.objects.create_user(username="plain", password="pass1234")
        self.client.login(username="plain", password="pass1234")

        response = self.client.get(reverse("matches:home"))

        self.assertNotContains(response, "New match")

    def test_home_shows_new_match_button_for_editor(self):
        user = User.objects.create_user(username="editor", password="pass1234")
        user.groups.add(Group.objects.get(name="editors"))
        self.client.login(username="editor", password="pass1234")

        response = self.client.get(reverse("matches:home"))

        self.assertContains(response, "New match")
