from decimal import Decimal
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.http import HttpResponse
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from core.models import SiteConfig


BROWN = colors.HexColor("#2C1E15")
OLIVE = colors.HexColor("#66723F")
CREAM = colors.HexColor("#F7F0E4")
MUTED = colors.HexColor("#756758")
RED = colors.HexColor("#A94C35")


def fmt_xof(value):
    return f"{int(value):,}".replace(",", " ") + " FCFA"


def quantity_label(value):
    value = Decimal(value)
    return str(int(value)) if value == value.to_integral_value() else f"{value.normalize():f}".replace(".", ",")


def invoice_pdf_response(order):
    site = SiteConfig.get_solo()
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=16 * mm, leftMargin=16 * mm, topMargin=16 * mm, bottomMargin=18 * mm,
        title=f"Facture {order.invoice_number} — AIN Farm", author=site.legal_company,
    )
    styles = getSampleStyleSheet()
    brand = ParagraphStyle("Brand", parent=styles["Normal"], fontName="Times-Bold", fontSize=30, leading=31, textColor=BROWN, spaceAfter=2)
    claim = ParagraphStyle("Claim", parent=styles["Normal"], fontName="Helvetica", fontSize=8, leading=11, textColor=OLIVE, tracking=1.2)
    title = ParagraphStyle("DocTitle", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=BROWN, alignment=TA_RIGHT)
    meta = ParagraphStyle("Meta", parent=styles["Normal"], fontName="Helvetica", fontSize=8.5, leading=12, textColor=MUTED, alignment=TA_RIGHT)
    small = ParagraphStyle("Small", parent=styles["Normal"], fontName="Helvetica", fontSize=8, leading=11.5, textColor=MUTED)
    body = ParagraphStyle("Body", parent=styles["Normal"], fontName="Helvetica", fontSize=9, leading=13, textColor=BROWN)
    bold = ParagraphStyle("Bold", parent=body, fontName="Helvetica-Bold")
    right = ParagraphStyle("Right", parent=body, alignment=TA_RIGHT)
    right_bold = ParagraphStyle("RightBold", parent=right, fontName="Helvetica-Bold")
    table_head = ParagraphStyle("TableHead", parent=small, fontName="Helvetica-Bold", textColor=colors.white, fontSize=7.4, leading=9)
    table_cell = ParagraphStyle("TableCell", parent=body, fontSize=8.6, leading=11.4)
    table_small = ParagraphStyle("TableSmall", parent=small, fontSize=7.4, leading=10)
    warning = ParagraphStyle("Warning", parent=body, textColor=RED, fontName="Helvetica-Bold", alignment=TA_RIGHT, fontSize=8)
    story = []

    logo_path = Path(settings.BASE_DIR) / "static" / "img" / "logo-ainfarm.png"
    left_bits = []
    if logo_path.exists():
        left_bits.append(Image(str(logo_path), width=20 * mm, height=20 * mm * (480 / 520)))
    brand_block = [Paragraph("AIN FARM", brand), Paragraph("LE GOÛT DES NIAYES, EN CONFIANCE", claim)]
    brand_table = Table([[left_bits[0] if left_bits else "", brand_block]], colWidths=[23 * mm, 86 * mm])
    brand_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    issue_date = order.invoice_issued_at or order.created_at
    right_block = [
        Paragraph("FACTURE", title),
        Paragraph(f"N° {order.invoice_number or '—'}", meta),
        Paragraph(f"Émise le {timezone.localtime(issue_date):%d/%m/%Y}", meta),
        Paragraph(f"Commande {order.ref}", meta),
    ]
    header = Table([[brand_table, right_block]], colWidths=[112 * mm, 66 * mm])
    header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, OLIVE),
    ]))
    story += [header, Spacer(1, 8 * mm)]

    if settings.DEMO_MODE:
        story += [Paragraph("DOCUMENT DE DÉMONSTRATION — NON VALABLE FISCALEMENT", warning), Spacer(1, 3 * mm)]

    info_left = [
        Paragraph("<b>CLIENT</b>", small), Spacer(1, 2),
        Paragraph(f"{order.first_name} {order.last_name}", bold),
        Paragraph(order.company_name or "", body), Paragraph(order.email, body), Paragraph(order.phone, body),
    ]
    if order.fulfillment == order.Fulfillment.DELIVERY:
        destination = f"{order.address}<br/>{order.city}<br/>{order.zone.name if order.zone else ''}"
        fulfilment_label = f"Livraison prévue le {order.delivery_date:%d/%m/%Y} · {order.get_delivery_slot_display()}"
    else:
        destination = "Retrait à la ferme AIN Farm"
        fulfilment_label = f"Retrait prévu le {order.delivery_date:%d/%m/%Y} · {order.get_delivery_slot_display()}"
    info_right = [
        Paragraph("<b>LIVRAISON & RÈGLEMENT</b>", small), Spacer(1, 2),
        Paragraph(destination, body), Paragraph(fulfilment_label, small),
        Paragraph(f"Paiement : {order.get_payment_method_display()} — {order.get_payment_status_display()}", small),
    ]
    info = Table([[info_left, info_right]], colWidths=[84 * mm, 94 * mm])
    info.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("BACKGROUND", (0, 0), (-1, -1), CREAM),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))
    story += [info, Spacer(1, 7 * mm)]

    rows = [[
        Paragraph("DÉSIGNATION", table_head), Paragraph("QUANTITÉ", table_head),
        Paragraph("PRIX UNITAIRE", table_head), Paragraph("MONTANT", table_head),
    ]]
    for item in order.items.all():
        name = item.name
        subtitle = []
        if item.is_preorder:
            harvest = item.expected_harvest_date.strftime("%d/%m/%Y") if item.expected_harvest_date else "date à confirmer"
            subtitle.append(f"Précommande · récolte prévue le {harvest} · acompte {item.deposit_percent} %")
        designation = Paragraph(f"<b>{name}</b>" + (f"<br/><font size='7.2' color='#756758'>{' · '.join(subtitle)}</font>" if subtitle else ""), table_cell)
        rows.append([
            designation,
            Paragraph(f"{quantity_label(item.quantity)} {item.unit}", table_cell),
            Paragraph(fmt_xof(item.unit_price_xof), table_cell),
            Paragraph(fmt_xof(item.line_total_xof), table_cell),
        ])
    items_table = Table(rows, colWidths=[87 * mm, 25 * mm, 31 * mm, 35 * mm], repeatRows=1)
    items_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BROWN),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LINEBELOW", (0, 1), (-1, -1), 0.35, colors.HexColor("#DED3C3")),
        ("ALIGN", (3, 1), (3, -1), "RIGHT"),
    ]))
    story += [items_table, Spacer(1, 5 * mm)]

    totals_data = [
        ["Sous-total", fmt_xof(order.subtotal_xof)],
        ["Livraison", fmt_xof(order.delivery_fee_xof) if order.delivery_fee_xof else "Offerte (retrait)"],
        ["TOTAL", fmt_xof(order.total_xof)],
    ]
    if order.has_preorder or order.amount_outstanding_xof:
        totals_data += [
            ["Acompte / montant à la commande", fmt_xof(order.amount_due_now_xof)],
            ["Déjà réglé", fmt_xof(order.amount_paid_xof)],
            ["Reste à régler", fmt_xof(order.amount_outstanding_xof)],
        ]
    totals_rows = []
    for idx, (label, value) in enumerate(totals_data):
        is_total = label == "TOTAL"
        totals_rows.append([
            Paragraph(f"<b>{label}</b>" if is_total else label, right_bold if is_total else right),
            Paragraph(f"<b>{value}</b>" if is_total else value, right_bold if is_total else right),
        ])
    totals = Table(totals_rows, colWidths=[47 * mm, 37 * mm], hAlign="RIGHT")
    totals_style = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LINEBELOW", (0, 2), (-1, 2), 0.7, OLIVE),
    ]
    for i, row in enumerate(totals_data):
        if row[0] == "Reste à régler":
            totals_style += [("BACKGROUND", (0, i), (-1, i), CREAM)]
    totals.setStyle(TableStyle(totals_style))
    story += [totals, Spacer(1, 7 * mm)]

    note = (
        "Merci de votre confiance. Le passeport de récolte des produits concernés est accessible par le QR code "
        "figurant sur l'emballage ou depuis votre espace client. Toute question : " + site.contact_email + "."
    )
    if order.payment_method == order.PaymentMethod.COD:
        note += " Le règlement est dû à la remise de la commande."
    if order.has_preorder and order.status != order.Status.CANCELLED:
        note += " Les précommandes sont confirmées sous réserve de la récolte ; le solde est réglé à la réception."
    story += [Paragraph(note, small), Spacer(1, 3 * mm)]
    story += [Paragraph(
        f"{site.legal_company} · RCCM : {site.legal_rc} · NINEA : {site.legal_ninea} · "
        f"Siège : {site.contact_address} · {site.contact_phone} · {site.contact_email}", small
    )]

    def footer(canvas, doc_obj):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#DED3C3"))
        canvas.line(16 * mm, 12 * mm, A4[0] - 16 * mm, 12 * mm)
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(MUTED)
        canvas.drawString(16 * mm, 8 * mm, "AIN Farm — Le goût des Niayes, en confiance.")
        canvas.drawRightString(A4[0] - 16 * mm, 8 * mm, f"Facture {order.invoice_number} · page {doc_obj.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="facture-{order.invoice_number or order.ref}.pdf"'
    return response
