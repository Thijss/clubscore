from datetime import date
from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Team(models.Model):
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Season(models.Model):
    start_year = models.IntegerField()
    end_year = models.IntegerField()

    class Meta:
        ordering = ["-start_year"]

    def __str__(self) -> str:
        return f"{self.start_year}-{self.end_year}"

    @classmethod
    def for_date(cls, date: date) -> "Season":
        """Return the season a given date falls into, assuming seasons run
        from July through June (e.g. 24 July 2026 -> the 2026-2027 season).
        Creates the season on the fly if it doesn't exist yet."""
        start_year = date.year if date.month >= 7 else date.year - 1
        season, _ = cls.objects.get_or_create(
            start_year=start_year, defaults={"end_year": start_year + 1}
        )
        return season


class Opponent(models.Model):
    name = models.CharField(max_length=100)
    short_name = models.CharField(max_length=30, blank=True)
    logo = models.CharField(
        max_length=255,
        blank=True,
        help_text="Path relative to the static root, e.g. assets/team_logos/DES.png",
    )
    teams = models.ManyToManyField(Team, related_name="opponents", blank=True)
    seasons = models.ManyToManyField(Season, related_name="opponents", blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    @property
    def display_name(self) -> str:
        return self.short_name or self.name


class Player(models.Model):
    name = models.CharField(max_length=100)
    team = models.ForeignKey(Team, related_name="players", on_delete=models.CASCADE)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class UserPreferences(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, related_name="preferences", on_delete=models.CASCADE
    )
    edit_team = models.ForeignKey(
        Team,
        related_name="+",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    def __str__(self) -> str:
        return f"Preferences for {self.user}"

    @classmethod
    def for_user(cls, user: Any) -> "UserPreferences":
        prefs, _ = cls.objects.get_or_create(user=user)
        return prefs


class Game(models.Model):
    opponent = models.ForeignKey(
        Opponent, related_name="games", on_delete=models.PROTECT
    )
    date = models.DateField()
    season = models.ForeignKey(
        Season, related_name="games", on_delete=models.PROTECT, blank=True
    )
    team = models.ForeignKey(
        Team, related_name="games", on_delete=models.CASCADE, blank=True
    )
    editable = models.BooleanField(default=True)
    home = models.BooleanField(default=True)
    players = models.ManyToManyField(Player, related_name="games", blank=True)

    class Meta:
        ordering = ["-date"]

    def __str__(self) -> str:
        return f"{self.team.name} vs {self.opponent} on {self.date}"

    @property
    def goals_count(self) -> int:
        # pyrefly: ignore [missing-attribute]
        return self.events.filter(event_type=Event.EventType.GOAL).count()

    @property
    def opponent_goals_count(self) -> int:
        # pyrefly: ignore [missing-attribute]
        return self.events.filter(event_type=Event.EventType.OPPONENT_GOAL).count()

    def save(self, *args: Any, **kwargs: Any) -> None:
        if not self.season_id:
            self.season = Season.for_date(self.date)
        if not self.team_id:
            team = Team.objects.first()
            if team is not None:
                self.team = team
        super().save(*args, **kwargs)


class Event(models.Model):
    class EventType(models.TextChoices):
        GOAL = "goal", "Goal"
        ASSIST = "assist", "Assist"
        OPPONENT_GOAL = "opponent_goal", "Opponent Goal"
        HALF_TIME = "half_time", "Half Time"

    game = models.ForeignKey(Game, related_name="events", on_delete=models.CASCADE)
    event_type = models.CharField(max_length=20, choices=EventType.choices)
    player = models.ForeignKey(
        Player,
        related_name="events",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    own_goal = models.BooleanField(default=False)
    goal = models.OneToOneField(
        "self",
        related_name="assist",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        limit_choices_to={"event_type": EventType.GOAL},
        help_text="The goal this assist belongs to (assists only).",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        player = f" - {self.player}" if self.player_id else ""
        return f"{self.get_event_type_display()}{player} ({self.game})"

    def clean(self) -> None:
        super().clean()
        if self.event_type == self.EventType.GOAL:
            self._clean_goal()
        elif self.event_type == self.EventType.ASSIST:
            self._clean_assist()
        else:
            self._clean_other_event()

        if self.event_type == self.EventType.ASSIST:
            if not self.goal_id:
                raise ValidationError("An assist must reference the goal it belongs to.")
            goal = self.goal
            if goal is None:
                raise ValidationError("An assist must reference a valid goal event.")
            if goal.event_type != self.EventType.GOAL:
                raise ValidationError("An assist can only reference a goal event.")
            if self.goal_id and self.player_id == goal.player_id:
                raise ValidationError(
                    "The assisting player cannot be the same player who scored the goal."
                )
        elif self.goal_id:
            raise ValidationError("Only assist events can reference a goal.")

        if self.event_type == self.EventType.HALF_TIME:
            # pyrefly: ignore [missing-attribute]
            existing = self.game.events.filter(event_type=self.EventType.HALF_TIME)
            if self.pk:
                existing = existing.exclude(pk=self.pk)
            if existing.exists():
                raise ValidationError(
                    "A match can only have one half-time event."
                )

    def _clean_goal(self) -> None:
        if self.own_goal == bool(self.player_id):
            raise ValidationError(
                "A goal must either be an own goal without a player or a "
                "non-own goal with a player."
            )

    def _clean_assist(self) -> None:
        if self.own_goal:
            raise ValidationError("Only goals can be marked as own goals.")
        if not self.player_id:
            raise ValidationError(
                f"A player is required for a {self.get_event_type_display()} event."
            )

    def _clean_other_event(self) -> None:
        if self.player_id or self.own_goal:
            raise ValidationError(
                f"{self.get_event_type_display()} events cannot have a player or be "
                "marked as an own goal."
            )

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.full_clean()
        super().save(*args, **kwargs)


class GoalEventManager(models.Manager["Event"]):
    def get_queryset(self) -> models.QuerySet["Event"]:
        return super().get_queryset().filter(event_type=Event.EventType.GOAL)


class AssistEventManager(models.Manager["Event"]):
    def get_queryset(self) -> models.QuerySet["Event"]:
        return super().get_queryset().filter(event_type=Event.EventType.ASSIST)


class OpponentGoalEventManager(models.Manager["Event"]):
    def get_queryset(self) -> models.QuerySet["Event"]:
        return super().get_queryset().filter(event_type=Event.EventType.OPPONENT_GOAL)


class HalfTimeEventManager(models.Manager["Event"]):
    def get_queryset(self) -> models.QuerySet["Event"]:
        return super().get_queryset().filter(event_type=Event.EventType.HALF_TIME)


class GoalEvent(Event):
    objects = GoalEventManager()  # pyrefly: ignore [bad-assignment]  # complex

    class Meta:
        proxy = True
        verbose_name = "Goal"
        verbose_name_plural = "Goals"


class AssistEvent(Event):
    objects = AssistEventManager()  # pyrefly: ignore [bad-assignment]  # complex

    class Meta:
        proxy = True
        verbose_name = "Assist"
        verbose_name_plural = "Assists"


class OpponentGoalEvent(Event):
    objects = OpponentGoalEventManager()  # pyrefly: ignore [bad-assignment]  # complex

    class Meta:
        proxy = True
        verbose_name = "Opponent Goal"
        verbose_name_plural = "Opponent Goals"


class HalfTimeEvent(Event):
    objects = HalfTimeEventManager()  # pyrefly: ignore [bad-assignment]  # complex

    class Meta:
        proxy = True
        verbose_name = "Half Time"
        verbose_name_plural = "Half Time"
