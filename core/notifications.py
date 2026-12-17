"""Journal d'envoi et notifications transactionnelles.

En mode démonstration, les e-mails partent vers la console et les messages
WhatsApp/SMS sont simulés. En production, brancher le backend e-mail SMTP et
un fournisseur WhatsApp Business / SMS agréé.
"""
import logging

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from .models import Notification

logger = logging.getLogger(__name__)


def send_notification(*, kind, channel, recipient, subject, body, reference=""):
    channel = channel or Notification.Channel.EMAIL
    record = Notification.objects.create(
        kind=kind, channel=channel, recipient=recipient, subject=subject, body=body, reference=reference
    )
    if channel == Notification.Channel.EMAIL:
        try:
            sent = send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [recipient], fail_silently=False)
            record.status = Notification.Status.SIMULATED if settings.DEMO_MODE else (
                Notification.Status.SENT if sent else Notification.Status.FAILED
            )
            if not sent:
                record.error = "Le backend e-mail n’a accepté aucun message."
        except Exception as exc:  # un incident d'envoi ne doit pas annuler la commande
            logger.exception("Échec de notification e-mail")
            record.status = Notification.Status.FAILED
            record.error = str(exc)[:900]
        record.processed_at = timezone.now()
        record.save()
        return record

    # WhatsApp / SMS : aucun fournisseur n'est branché dans le prototype.
    if settings.DEMO_MODE:
        record.status = Notification.Status.SIMULATED
        record.error = "Mode démonstration : message non expédié."
    else:
        record.status = Notification.Status.QUEUED
        record.error = "À raccorder à un fournisseur WhatsApp Business / SMS agréé."
    record.save()
    return record
