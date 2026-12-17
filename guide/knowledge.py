"""Connaissances initiales du Guide AIN Farm.

Elles sont volontairement prudentes : aucune certification, aucun mode
d’élevage précis ni aucune garantie ne sont affirmés s’ils ne figurent pas
déjà dans les contenus publiés du site.
"""

from .models import GuideEntry


Entry = GuideEntry
Pose = GuideEntry.Pose
Mode = GuideEntry.AnswerMode


DEFAULT_ENTRIES = [
    {
        "slug": "bonjour",
        "question": "Bonjour !",
        "keywords": "bonjour, salut, bonsoir, hello, coucou, salam, bien le bonjour",
        "answer": (
            "Bonjour et bienvenue chez AIN Farm ! Je suis votre guide numérique. "
            "Posez-moi vos questions sur la ferme, ses produits, leur saisonnalité, la livraison ou la traçabilité."
        ),
        "pose": Pose.WELCOME,
        "order": 90,
    },
    {
        "slug": "merci",
        "question": "Merci !",
        "keywords": "merci, merci beaucoup, parfait merci, super merci, c est gentil",
        "answer": "Avec plaisir ! Bonne découverte des produits de la ferme, et à bientôt sur AIN Farm.",
        "pose": Pose.CONFIRM,
        "order": 91,
    },
    {
        "slug": "catalogue",
        "question": "Quels produits vendez-vous ?",
        "short_label": "Produits & prix",
        "keywords": (
            "produits, vendez vous, que vendez vous, que proposez vous, catalogue, "
            "quels produits, quels sont vos produits, qu est ce que vous vendez, vos prix"
        ),
        "answer_mode": Mode.CATALOG,
        "answer": "Voici les produits actuellement proposés sur la boutique AIN Farm :",
        "pose": Pose.PRESENTING,
        "order": 10,
    },
    {
        "slug": "saison",
        "question": "Qu’est-ce qui est de saison en ce moment ?",
        "short_label": "De saison",
        "keywords": (
            "de saison, saison, en ce moment, disponible maintenant, disponibles maintenant, "
            "recolte du mois, que recoltez vous, qu est ce qui est disponible, arrivages"
        ),
        "answer_mode": Mode.SEASON,
        "pose": Pose.PRESENTING,
        "order": 20,
    },
    {
        "slug": "livraison",
        "question": "Où livrez-vous et à quel prix ?",
        "short_label": "Livraison",
        "keywords": (
            "livraison, livrez vous, livrer, zone de livraison, zones de livraison, frais de livraison, "
            "frais de port, dakar, thies, mboro, niayes, delai de livraison, combien coute la livraison"
        ),
        "answer_mode": Mode.DELIVERY,
        "pose": Pose.POINTING,
        "order": 30,
    },
    {
        "slug": "tracabilite",
        "question": "Comment fonctionne la traçabilité ?",
        "short_label": "Suivre un lot",
        "keywords": (
            "tracabilite, tracer, suivre un lot, suivre mon lot, code du lot, qr, qr code, scanner, "
            "passeport, provenance, d ou vient, d ou viennent, numero de lot"
        ),
        "answer": (
            "Chaque lot publié possède un code unique. En scannant le QR code d’une étiquette AIN Farm ou en "
            "saisissant ce code sur le site, vous ouvrez son passeport de traçabilité : produit, lieu de production, "
            "dates, interventions enregistrées, contrôles qualité et producteur référent.\n\n"
            "Les lots affichés sur cette démonstration portent la mention « démonstration » : ils servent à montrer "
            "le fonctionnement avant la mise en ligne des données réelles de la ferme."
        ),
        "cta_label": "Ouvrir un passeport",
        "cta_url": "/tracabilite/",
        "pose": Pose.POINTING,
        "order": 40,
    },
    {
        "slug": "commander",
        "question": "Comment passer commande ?",
        "short_label": "Commander",
        "keywords": (
            "comment commander, passer commande, passer une commande, acheter, achat, panier, "
            "comment payer, moyens de paiement, paiement, wave, orange money, carte bancaire, paiement a la livraison"
        ),
        "answer": (
            "Composez votre panier depuis la boutique, puis cliquez sur « Passer la commande ». En trois étapes, "
            "vous choisissez le mode de réception, vos coordonnées, puis votre moyen de paiement.\n\n"
            "Les moyens proposés sont Wave, Orange Money, la carte bancaire et le paiement à la livraison. Sur cette "
            "version de démonstration, le paiement est simulé : aucun montant n’est débité."
        ),
        "cta_label": "Composer mon panier",
        "cta_url": "/produits/",
        "pose": Pose.POINTING,
        "order": 50,
    },
    {
        "slug": "professionnels",
        "question": "Proposez-vous des tarifs pour les professionnels ?",
        "short_label": "Professionnels",
        "keywords": (
            "professionnel, professionnels, professionnelle, restaurant, restaurants, hotel, hotels, "
            "cantine, cantines, grossiste, grossistes, epicerie, epiceries, revendeur, revendeurs, devis, "
            "volume, tarif pro, prix pro, approvisionnement regulier"
        ),
        "answer": (
            "Oui. Restaurants, hôtels, cantines, épiceries et revendeurs peuvent demander une offre adaptée : "
            "volumes réguliers, calibres, conditionnements et fréquence de livraison. Certaines fiches produits "
            "affichent déjà un tarif professionnel, et un devis personnalisé permet d’aller plus loin."
        ),
        "cta_label": "Demander un devis",
        "cta_url": "/demande-de-devis/",
        "pose": Pose.PRESENTING,
        "order": 60,
    },
    {
        "slug": "bio",
        "question": "Vos produits sont-ils bio ?",
        "short_label": "Bio ?",
        "keywords": (
            "bio, biologique, biologique, agriculture biologique, certification, certifie, certifiee, label, "
            "pesticides, pesticide, engrais, intrants, traitement, traitements"
        ),
        "answer": (
            "AIN Farm ne revendique aucune certification biologique dans les informations publiées sur ce site. "
            "Le site ne détaille pas non plus les traitements ou les intrants utilisés.\n\n"
            "Pour connaître précisément les pratiques culturales et les justificatifs disponibles, le mieux est "
            "d’échanger directement avec l’équipe."
        ),
        "cta_label": "Poser la question à l’équipe",
        "cta_url": "/contact/",
        "pose": Pose.THINKING,
        "order": 70,
    },
    {
        "slug": "precommande",
        "question": "Comment fonctionne une précommande ?",
        "short_label": "Précommande",
        "keywords": (
            "precommande, precommander, reserve, reserver, acompte, depot, prochaine recolte, "
            "quand revient, recolte estimee, prochainement disponible"
        ),
        "answer": (
            "Un produit en précommande sera récolté plus tard : sa fiche indique la période estimée. Vous pouvez "
            "réserver votre part en passant commande ; un acompte peut être demandé selon le produit et le solde "
            "est réglé ensuite. La date de récolte reste une estimation, car elle dépend de la maturité et de la météo."
        ),
        "cta_label": "Voir les précommandes",
        "cta_url": "/produits/?dispo=precommande",
        "pose": Pose.POINTING,
        "order": 75,
    },
    {
        "slug": "contact",
        "question": "Comment joindre l’équipe AIN Farm ?",
        "short_label": "Nous joindre",
        "keywords": (
            "contact, contacter, joindre, telephone, numero, appeler, email, mail, ecrire, adresse, "
            "horaires, ou etes vous, ou se trouve la ferme, localisation, etes vous ouverts, whatsapp"
        ),
        "answer_mode": Mode.CONTACT,
        "pose": Pose.STANDARD,
        "order": 80,
    },
    {
        "slug": "ferme",
        "question": "Qui est AIN Farm ?",
        "keywords": (
            "ain farm, qui etes vous, qui est ain farm, histoire de la ferme, la ferme, votre ferme, "
            "ferme familiale, c est quoi ain farm, ou se trouve la ferme, votre histoire"
        ),
        "answer": (
            "AIN Farm — Atlas Ibrahima Noria — est une ferme familiale implantée dans la zone des Niayes, au Sénégal. "
            "On y cultive légumes, fruits et racines et on y élève poules, poulets et pintades.\n\n"
            "Le projet réunit une vitrine, une boutique en ligne et un suivi des lots pour rapprocher la ferme de votre table."
        ),
        "cta_label": "Découvrir la ferme",
        "cta_url": "/la-ferme/",
        "pose": Pose.PRESENTING,
        "order": 85,
    },
    {
        "slug": "elevage",
        "question": "Comment sont élevés vos poulets et vos œufs ?",
        "keywords": (
            "elevage, elevez vous, poules, poulailler, poulet fermier, oeufs fermiers, oeufs frais, "
            "plein air, volaille, volailles"
        ),
        "answer": (
            "La ferme élève poules, poulets et pintades à la ferme ; les œufs sont collectés et réunis par plateau "
            "de 30. Les volailles complètent l’offre maraîchère toute l’année, dans la limite des stocks.\n\n"
            "Les détails précis sur le mode d’élevage et les soins ne sont pas publiés sur le site : l’équipe "
            "peut vous répondre directement."
        ),
        "cta_label": "Voir la basse-cour",
        "cta_url": "/produits/?categorie=aviculture",
        "pose": Pose.POINTING,
        "order": 86,
    },
    {
        "slug": "compte",
        "question": "Faut-il créer un compte pour commander ?",
        "keywords": (
            "compte, creer un compte, inscription, s inscrire, sans compte, espace client, "
            "suivi de commande, suivre ma commande, connexion, mot de passe oublie"
        ),
        "answer": (
            "Vous pouvez commander sans créer de compte. Un compte client reste utile pour retrouver vos commandes "
            "et vos factures dans un même espace. La création se fait avec votre e-mail et un mot de passe."
        ),
        "cta_label": "Accéder à mon compte",
        "cta_url": "/compte/",
        "pose": Pose.STANDARD,
        "order": 87,
    },
    {
        "slug": "facture",
        "question": "Comment obtenir ma facture ?",
        "keywords": "facture, factures, obtenir ma facture, telecharger facture, justificatif d achat",
        "answer": (
            "Après une commande, votre facture est disponible dans votre espace client, sur la page de la commande. "
            "Vous pouvez la consulter ou la télécharger. Dans cette démonstration, les factures portent la mention "
            "« non valable fiscalement »."
        ),
        "cta_label": "Mon espace client",
        "cta_url": "/compte/",
        "pose": Pose.STANDARD,
        "order": 88,
    },
    {
        "slug": "annulation",
        "question": "Puis-je annuler ou modifier ma commande ?",
        "keywords": (
            "annuler, annulation, modifier ma commande, changer ma commande, erreur de commande, retour, "
            "remboursement, rembourse, reclamation, litige"
        ),
        "answer": (
            "Une commande non payée, en attente de règlement, peut être annulée depuis votre espace client ; le stock "
            "réservé est alors libéré. Pour une commande déjà payée, une modification ou un remboursement, contactez "
            "l’équipe AIN Farm rapidement afin d’étudier la demande."
        ),
        "cta_label": "Contacter l’équipe",
        "cta_url": "/contact/",
        "pose": Pose.THINKING,
        "order": 89,
    },
    {
        "slug": "conservation",
        "question": "Comment conserver mes produits ?",
        "keywords": "conservation, conserver, frigo, refrigerateur, combien de temps, duree de conservation, garder les legumes",
        "answer": (
            "Chaque fiche produit indique son conseil de conservation. D’une manière générale, gardez vos légumes au "
            "frais et à l’abri de l’humidité, et consommez-les dans les délais indiqués. Pour les œufs, suivez les "
            "conseils et la date indiqués sur l’emballage."
        ),
        "cta_label": "Voir nos produits",
        "cta_url": "/produits/",
        "pose": Pose.STANDARD,
        "order": 92,
    },
    {
        "slug": "retrait",
        "question": "Peut-on retirer sa commande à la ferme ?",
        "keywords": "retrait, retirer, retrait a la ferme, recuperer, venir chercher, point de retrait, click and collect",
        "answer": (
            "Oui, le retrait à la ferme est proposé et il est gratuit. Choisissez « Retrait à la ferme » lors de la "
            "première étape de la commande. Le point de retrait exact est communiqué dans la confirmation de votre "
            "commande. L’adresse exacte de la ferme reste à confirmer sur le site avant l’ouverture."
        ),
        "cta_label": "Commencer une commande",
        "cta_url": "/produits/",
        "pose": Pose.STANDARD,
        "order": 93,
    },
]


def seed_entries():
    """Crée les connaissances manquantes sans écraser celles modifiées par l’équipe."""
    created = 0
    for data in DEFAULT_ENTRIES:
        _, was_created = GuideEntry.objects.get_or_create(slug=data["slug"], defaults=data)
        created += int(was_created)
    return created
