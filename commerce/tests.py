from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.contrib.sessions.middleware import SessionMiddleware
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import ProAccount
from catalog.models import Category, Product
from core.models import Notification

from .cart import CartError, add_to_cart, get_cart, update_cart_item
from .models import DeliveryZone, Order, PaymentTransaction, QuoteItem, QuoteRequest, StockMovement
from .services import (
    CheckoutError,
    PaymentError,
    cancel_pending_order,
    collect_cod_payment,
    create_order_from_cart,
    mark_transaction_failed,
    mark_transaction_success,
    release_expired_reservations,
    retry_payment,
)


@override_settings(DEMO_MODE=True, SITE_URL="https://ainfarm.test", ORDER_RESERVATION_MINUTES=45)
class CommerceTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name="Légumes", slug="legumes")
        cls.product = Product.objects.create(
            category=cls.category,
            name="Tomate fraîche",
            slug="tomate",
            tagline="Belle et ferme.",
            description="Tomate de saison.",
            unit="kg",
            price_xof=1000,
            pro_price_xof=800,
            stock_quantity=Decimal("10"),
            min_quantity=Decimal("1"),
            step_quantity=Decimal("1"),
            illustration="tomate",
        )
        cls.zone = DeliveryZone.objects.create(name="Dakar", slug="dakar", fee_xof=1500)
        cls.contact = {
            "first_name": "Awa", "last_name": "Ndiaye", "email": "awa@example.test",
            "phone": "+221 77 000 00 01", "company_name": "", "address": "Rue 12",
            "city": "Dakar", "instructions": "Portail bleu",
        }
        cls.tomorrow = timezone.localdate() + timedelta(days=1)

    def setUp(self):
        self.factory = RequestFactory()
        self.product.refresh_from_db()
        self.zone.refresh_from_db()

    def request(self, *, cart=None, user=None, path="/"):
        request = self.factory.post(path)
        SessionMiddleware(lambda r: None).process_request(request)
        request.user = user or AnonymousUser()
        request.session["cart"] = {str(self.product.pk): cart} if cart is not None else {}
        return request

    def create_order(self, *, cart="2", method="wave", fulfillment="delivery", user=None):
        request = self.request(cart=cart, user=user)
        return create_order_from_cart(
            request,
            fulfillment=fulfillment,
            zone=self.zone if fulfillment == "delivery" else None,
            delivery_date=self.tomorrow,
            delivery_slot="morning",
            contact=self.contact,
            payment_method=method,
        )

    def test_cart_validates_quantity_and_recomputes_totals(self):
        request = self.request(cart="2")
        self.assertEqual(get_cart(request)["subtotal"], 2000)
        self.assertEqual(request.session["cart"], {str(self.product.pk): "2"})
        with self.assertRaises(CartError):
            update_cart_item(request, self.product, Decimal("0.5"))
        with self.assertRaises(CartError):
            add_to_cart(request, self.product, Decimal("20"))
        update_cart_item(request, self.product, Decimal("3"))
        self.assertEqual(get_cart(request)["subtotal"], 3000)

    def test_online_order_reserves_stock_and_success_confirms_it_once(self):
        order, tx = self.create_order()
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, Decimal("8"))
        self.assertEqual(order.status, Order.Status.PENDING_PAYMENT)
        self.assertEqual((order.subtotal_xof, order.delivery_fee_xof, order.total_xof), (2000, 1500, 3500))
        self.assertEqual((order.amount_due_now_xof, order.amount_paid_xof), (3500, 0))
        self.assertEqual(tx.amount_xof, 3500)
        self.assertEqual(tx.status, PaymentTransaction.Status.INITIATED)

        confirmed = mark_transaction_success(order.pk, tx.pk)
        confirmed.refresh_from_db()
        tx.refresh_from_db()
        self.assertEqual(confirmed.status, Order.Status.CONFIRMED)
        self.assertEqual(confirmed.payment_status, Order.PaymentStatus.PAID)
        self.assertEqual(confirmed.amount_paid_xof, 3500)
        self.assertTrue(confirmed.invoice_number.startswith("FA-"))
        self.assertEqual(tx.status, PaymentTransaction.Status.SUCCEEDED)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, Decimal("8"))

        mark_transaction_success(order.pk, tx.pk)
        confirmed.refresh_from_db()
        self.assertEqual(confirmed.amount_paid_xof, 3500)
        self.assertEqual(confirmed.transactions.count(), 1)

    def test_tampered_payment_amount_is_rejected(self):
        order, tx = self.create_order()
        tx.amount_xof = 1
        tx.save(update_fields=["amount_xof"])
        with self.assertRaises(PaymentError):
            mark_transaction_success(order.pk, tx.pk)
        order.refresh_from_db()
        tx.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PaymentStatus.PENDING)
        self.assertEqual(tx.status, PaymentTransaction.Status.INITIATED)

    def test_failed_payment_can_be_retried_then_cancelled_without_losing_stock(self):
        order, tx = self.create_order()
        failed = mark_transaction_failed(order.pk, tx.pk)
        self.assertEqual(failed.status, Order.Status.PAYMENT_FAILED)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, Decimal("8"))

        new_tx = retry_payment(order)
        self.assertNotEqual(new_tx.pk, tx.pk)
        self.assertEqual(new_tx.status, PaymentTransaction.Status.INITIATED)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.PENDING_PAYMENT)

        cancel_pending_order(order)
        order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(order.status, Order.Status.CANCELLED)
        self.assertFalse(order.stock_reserved)
        self.assertEqual(self.product.stock_quantity, Decimal("10"))
        self.assertTrue(StockMovement.objects.filter(product=self.product, reason=StockMovement.Reason.RELEASE).exists())
        with self.assertRaises(PaymentError):
            retry_payment(order)

    def test_cash_on_delivery_skips_online_gateway_and_collects_payment(self):
        order, tx = self.create_order(method="cod", fulfillment="pickup")
        self.assertIsNone(tx)
        self.assertEqual(order.status, Order.Status.CONFIRMED)
        self.assertEqual(order.payment_status, Order.PaymentStatus.COD_DUE)
        self.assertEqual((order.amount_due_now_xof, order.delivery_fee_xof), (0, 0))
        self.assertTrue(order.invoice_number.startswith("FA-"))
        paid = collect_cod_payment(order)
        self.assertEqual(paid.payment_status, Order.PaymentStatus.PAID)
        self.assertEqual(paid.amount_paid_xof, 2000)

    def test_preorder_only_charges_the_deposit(self):
        self.product.is_preorder = True
        self.product.deposit_percent = 30
        self.product.save(update_fields=["is_preorder", "deposit_percent"])
        order, tx = self.create_order(cart="2", fulfillment="pickup")
        self.assertTrue(order.has_preorder)
        self.assertEqual((order.subtotal_xof, order.total_xof, order.amount_due_now_xof), (2000, 2000, 600))
        self.assertEqual(tx.amount_xof, 600)
        confirmed = mark_transaction_success(order.pk, tx.pk)
        confirmed.refresh_from_db()
        self.assertEqual(confirmed.payment_status, Order.PaymentStatus.DEPOSIT_PAID)
        self.assertEqual(confirmed.amount_paid_xof, 600)
        self.assertEqual(confirmed.amount_outstanding_xof, 1400)

    def test_approved_professional_gets_pro_price(self):
        user = get_user_model().objects.create_user(username="pro@example.test", email="pro@example.test", password="Test12345!")
        ProAccount.objects.create(
            user=user, company_name="Teranga Table", contact_name="Moussa", phone="+221 77 000 00 02",
            business_type=ProAccount.BusinessType.RESTAURANT, estimated_volume="80 kg / semaine",
            status=ProAccount.Status.APPROVED,
        )
        order, tx = self.create_order(user=user)
        self.assertTrue(order.is_pro)
        self.assertEqual(order.subtotal_xof, 1600)
        self.assertEqual(tx.amount_xof, 3100)

    def test_empty_cart_and_missing_delivery_details_are_rejected(self):
        request = self.request(cart=None)
        with self.assertRaises(CheckoutError):
            create_order_from_cart(
                request, fulfillment="delivery", zone=self.zone, delivery_date=self.tomorrow,
                delivery_slot="morning", contact=self.contact, payment_method="wave",
            )
        request = self.request(cart="2")
        bad_contact = {**self.contact, "address": ""}
        with self.assertRaises(CheckoutError):
            create_order_from_cart(
                request, fulfillment="delivery", zone=self.zone, delivery_date=self.tomorrow,
                delivery_slot="morning", contact=bad_contact, payment_method="wave",
            )

    def test_expired_reservations_are_released(self):
        order, _tx = self.create_order()
        Order.objects.filter(pk=order.pk).update(created_at=timezone.now() - timedelta(hours=2))
        released = release_expired_reservations()
        order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(released, [order.ref])
        self.assertEqual(order.status, Order.Status.CANCELLED)
        self.assertFalse(order.stock_reserved)
        self.assertEqual(self.product.stock_quantity, Decimal("10"))

    def test_quote_request_view_creates_lines_and_notifications(self):
        from django.core.cache import cache

        cache.clear()
        payload = {
            "name": "Awa Ndiaye", "email": "awa@example.test", "phone": "+221 77 000 00 01",
            "organization": "Teranga Table", "buyer_type": "horeca", "request_type": "quote",
            "delivery_location": "Dakar — Point E", "desired_date": "", "message": "Livraison hebdomadaire.",
            "website": "",
            "items-TOTAL_FORMS": "1", "items-INITIAL_FORMS": "0", "items-MIN_NUM_FORMS": "0",
            "items-MAX_NUM_FORMS": "15", "items-0-product": str(self.product.pk),
            "items-0-quantity": "5", "items-0-note": "Calibre moyen",
        }
        response = self.client.post(reverse("commerce:quote_request"), payload, follow=True)
        self.assertEqual(response.status_code, 200)
        quote = QuoteRequest.objects.get()
        self.assertEqual(quote.status, QuoteRequest.Status.NEW)
        self.assertEqual(quote.items.count(), 1)
        self.assertEqual(QuoteItem.objects.get().quantity, Decimal("5"))
        self.assertEqual(Notification.objects.filter(reference=quote.ref).count(), 2)
