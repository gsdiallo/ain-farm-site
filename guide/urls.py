from django.urls import path

from . import views

app_name = "guide"

urlpatterns = [
    path("api/guide/ask/", views.ask, name="ask"),
    path("api/guide/vote/", views.vote, name="vote"),
]
