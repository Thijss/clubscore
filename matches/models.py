from django.core.exceptions import ValidationError
from django.db import models


class Team(models.Model):
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Player(models.Model):
    name = models.CharField(max_length=100)
    team = models.ForeignKey(Team, related_name="players", on_delete=models.CASCADE)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Game(models.Model):
    opponent = models.CharField(max_length=100)
    date = models.DateField()

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"vs {self.opponent} on {self.date}"


class AbstractEvent(models.Model):
    game = models.ForeignKey(
        Game, related_name="%(class)ss", on_delete=models.CASCADE
    )
    player = models.ForeignKey(
        Player, related_name="%(class)ss", on_delete=models.CASCADE
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.player} - {self._meta.verbose_name.title()} ({self.game})"


class Goal(AbstractEvent):
    pass


class OpponentGoal(models.Model):
    game = models.ForeignKey(
        Game, related_name="opponentgoals", on_delete=models.CASCADE
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Opponent Goal ({self.game})"


class Assist(AbstractEvent):
    goal = models.OneToOneField(Goal, related_name="assist", on_delete=models.CASCADE)

    def clean(self):
        super().clean()
        if self.goal_id and self.player_id == self.goal.player_id:
            raise ValidationError(
                "The assisting player cannot be the same player who scored the goal."
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
