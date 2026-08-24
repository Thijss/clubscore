from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .models import Game


def home(request):
    return render(request, "matches/home.html")


def start_match(request):
    if request.method == "POST":
        opponent = request.POST.get("opponent", "").strip()
        if opponent:
            game = Game.objects.create(opponent=opponent, date=timezone.now().date())
            return redirect("matches:match_detail", pk=game.pk)
    return redirect("matches:home")


def match_detail(request, pk):
    game = get_object_or_404(Game, pk=pk)
    return render(request, "matches/match_detail.html", {"game": game})
