from django.urls import path
from . import views



urlpatterns = [
    path("", views.home, name="home"),
    path("new/", views.new_match, name="new_match"),
    path("match/<int:match_id>/", views.match_view, name="match_view"),
    path("match/<int:match_id>/play/", views.play_turn, name="play_turn"),
    path("match/<int:match_id>/abandon/", views.abandon_match, name="abandon_match"),
]

