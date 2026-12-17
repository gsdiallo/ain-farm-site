from django.urls import path

from . import views

app_name = "commerce"

urlpatterns = [
    path("panier/", views.cart_detail, name="cart"),
    path("panier/ajouter/<int:product_id>/", views.cart_add, name="cart_add"),
    path("panier/mettre-a-jour/", views.cart_update, name="cart_update"),
    path("panier/retirer/<int:product_id>/", views.cart_remove, name="cart_remove"),
    path("panier/vider/", views.cart_clear, name="cart_clear"),

    path("commande/livraison/", views.checkout_delivery, name="checkout_delivery"),
    path("commande/coordonnees/", views.checkout_contact, name="checkout_contact"),
    path("commande/paiement/", views.checkout_payment, name="checkout_payment"),
    path("commande/paiement-demo/<str:ref>/", views.demo_gateway, name="demo_gateway"),
    path("commande/<str:ref>/confirmation/", views.confirmation, name="confirmation"),
    path("commande/<str:ref>/facture/", views.order_invoice, name="invoice"),
    path("commande/<str:ref>/facture/telecharger/", views.invoice_download, name="invoice_download"),
    path("commande/<str:ref>/reessayer/", views.payment_retry, name="payment_retry"),

    path("professionnels/", views.professionals, name="professionals"),
    path("demande-de-devis/", views.quote_request, name="quote_request"),
    path("demande-de-devis/recue/<str:ref>/", views.quote_success, name="quote_success"),
]
