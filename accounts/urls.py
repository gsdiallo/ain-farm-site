from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("inscription/", views.signup, name="signup"),
    path("connexion/", views.login_view, name="login"),
    path("deconnexion/", views.logout_view, name="logout"),
    path("", views.dashboard, name="dashboard"),
    path("profil/", views.profile, name="profile"),
    path("pro/", views.pro_account, name="pro_account"),
    path("commandes/<str:ref>/", views.order_detail, name="order_detail"),
    path("commandes/<str:ref>/annuler/", views.order_cancel, name="order_cancel"),
    path("commandes/<str:ref>/renouveler/", views.reorder, name="reorder"),
]
