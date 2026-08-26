from django.utils import timezone

from .models import Season


def footer_info(request):
    """Expose the viewer's selected season/team (session prefs) to every
    template, so the footer in base.html can show them site-wide."""
    from .views import _get_session_view_season, _get_session_view_team

    season = _get_session_view_season(request) or Season.for_date(timezone.now().date())
    team = _get_session_view_team(request)
    return {
        "footer_season": season,
        "footer_team": team,
    }
