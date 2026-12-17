from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("la-ferme/", views.la_ferme, name="la_ferme"),
    path("qualite-traceabilite/", views.qualite, name="qualite"),
    path("pages/<slug:slug>/", views.editorial_page, name="editorial_page"),
    path("actualites/", views.news_list, name="news_list"),
    path("actualites/<slug:slug>/", views.news_detail, name="news_detail"),
    path("tracabilite/", views.traceability_home, name="traceability_home"),
    path("tracabilite/<str:code>/", views.traceability_lot, name="traceability_lot"),
    path("tracabilite/<str:code>/qr.png", views.traceability_qr, name="traceability_qr"),
    path("calendrier-des-recoltes/", views.calendar, name="calendar"),
    path("alertes-recoltes/inscription/", views.harvest_alert_subscribe, name="harvest_alert_subscribe"),
    path("contact/", views.contact, name="contact"),
    path("mentions-legales/", views.legal_page, {"kind": "mentions-legales"}, name="legal_notice"),
    path("conditions-generales-de-vente/", views.legal_page, {"kind": "cgv"}, name="terms"),
    path("politique-de-confidentialite/", views.legal_page, {"kind": "confidentialite"}, name="privacy"),
    path("plan-du-site/", views.sitemap_page, name="sitemap_page"),
    path("robots.txt", views.robots_txt, name="robots_txt"),
    path("gestion/", views.dashboard, name="dashboard"),
    path("verification-admin/", views.admin_otp, name="admin_otp"),
    path("sante/", views.health, name="health"),
]
