from django.contrib.auth.models import AbstractUser, Group


class User(AbstractUser):
    """Custom user model, defined here so it can be extended later without a
    disruptive migration to swap ``AUTH_USER_MODEL``."""



class GroupProxy(Group):
    """Proxy of django.contrib.auth's Group model, surfaced in the `users`
    app so both users and groups are managed together in the admin."""

    class Meta:
        proxy = True
        verbose_name = "Group"
        verbose_name_plural = "Groups"
