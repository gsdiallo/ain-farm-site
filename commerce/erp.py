"""Interconnexion avec le module de commercialisation de l'ERP.

- Sortie : transmission des demandes qualifiées sous forme de prospects/devis,
  signée HMAC-SHA256, avec journal de statut et commande de reprise.
- Entrée : lecture des disponibilités par l'ERP, via un jeton Bearer.
"""
import hashlib
import hmac
import json
import logging
import urllib.error
import urllib.request

from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


def is_configured():
    return bool(settings.ERP_BASE_URL and settings.ERP_WEBHOOK_SECRET)


def build_lead_payload(quote):
    return {
        "event": "lead.created",
        "external_reference": quote.ref,
        "source": "site_web",
        "request_type": quote.request_type,
        "buyer_type": quote.buyer_type,
        "name": quote.name,
        "email": quote.email,
        "phone": quote.phone,
        "organization": quote.organization,
        "delivery_location": quote.delivery_location,
        "desired_date": quote.desired_date.isoformat() if quote.desired_date else None,
        "message": quote.message,
        "acquisition": {
            "source": quote.source, "medium": quote.medium, "campaign": quote.campaign, "referrer": quote.referrer,
        },
        "items": [
            {
                "sku": item.product.slug if item.product else "",
                "product_name": item.product_name,
                "quantity": str(item.quantity),
                "unit": item.unit,
                "note": item.note,
            }
            for item in quote.items.select_related("product")
        ],
        "created_at": quote.created_at.isoformat(),
    }


def _post_json(url, payload, headers):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(request, timeout=8) as response:  # noqa: S310 (URL configurée par l'exploitant)
        raw = response.read(200_000)
        return response.status, json.loads(raw.decode("utf-8") or "{}")


def transmit_quote(quote):
    if not is_configured():
        quote.erp_status = quote.ErpStatus.NOT_CONFIGURED
        quote.save(update_fields=["erp_status"])
        return False
    payload = build_lead_payload(quote)
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    signature = hmac.new(settings.ERP_WEBHOOK_SECRET.encode("utf-8"), body, hashlib.sha256).hexdigest()
    url = f"{settings.ERP_BASE_URL}/api/v1/leads"

    class _Request(urllib.request.Request):
        def __init__(self):
            super().__init__(
                url, data=body, method="POST",
                headers={
                    "Content-Type": "application/json",
                    "X-AIN-Signature": f"sha256={signature}",
                    "X-AIN-Event": "lead.created",
                    "User-Agent": "AINFarm-Site/1.0",
                },
            )

    try:
        with urllib.request.urlopen(_Request(), timeout=8) as response:  # noqa: S310
            data = json.loads((response.read(100_000) or b"{}").decode("utf-8"))
            if 200 <= response.status < 300:
                quote.erp_status = quote.ErpStatus.SYNCED
                quote.erp_reference = str(data.get("reference", data.get("id", "")))[:80]
                quote.erp_error = ""
                quote.erp_synced_at = timezone.now()
                quote.save(update_fields=["erp_status", "erp_reference", "erp_error", "erp_synced_at"])
                return True
            raise urllib.error.HTTPError(url, response.status, "Statut inattendu", response.headers, None)
    except Exception as exc:
        logger.warning("Transmission ERP impossible pour %s : %s", quote.ref, exc)
        quote.erp_status = quote.ErpStatus.FAILED
        quote.erp_error = str(exc)[:900]
        quote.save(update_fields=["erp_status", "erp_error"])
        return False
