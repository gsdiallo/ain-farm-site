from django.urls import path

from . import views

app_name = "api"

urlpatterns = [
    path("stock/", views.stock_feed, name="stock_feed"),
]
