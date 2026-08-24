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


class Event(models.Model):
    GOAL = "goal"
    ASSIST = "assist"
    EVENT_TYPES = [
        (GOAL, "Goal"),
        (ASSIST, "Assist"),
    ]

    game = models.ForeignKey(Game, related_name="events", on_delete=models.CASCADE)
    player = models.ForeignKey(Player, related_name="events", on_delete=models.CASCADE)
    event_type = models.CharField(max_length=10, choices=EVENT_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.player} - {self.get_event_type_display()} ({self.game})"
