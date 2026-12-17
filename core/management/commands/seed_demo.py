from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from catalog.models import Category, Lot, Product
from commerce.models import DeliveryZone
from core.models import EditorialPage, NewsPost, SiteConfig


CATEGORIES = [
    {
        "name": "Légumes-fruits",
        "slug": "legumes-fruits",
        "tagline": "Tomates, piments et aubergines, récoltés à pleine maturité.",
        "accent": "#B45535",
        "order": 1,
    },
    {
        "name": "Aviculture",
        "slug": "aviculture",
        "tagline": "Œufs frais, poulet fermier et pintade, de notre basse-cour à votre table.",
        "accent": "#9C6237",
        "order": 2,
    },
    {
        "name": "Bulbes & racines",
        "slug": "bulbes-racines",
        "tagline": "Le goût franc de l’oignon frais des Niayes.",
        "accent": "#C08E45",
        "order": 3,
    },
    {
        "name": "Fruits",
        "slug": "fruits",
        "tagline": "Papaye, mangue et citron vert : le soleil dans votre panier.",
        "accent": "#C7812E",
        "order": 4,
    },
    {
        "name": "Légumes du potager",
        "slug": "legumes-potager",
        "tagline": "Gombo et petits volumes, au fil des récoltes.",
        "accent": "#607445",
        "order": 5,
    },
]


def product_seed(today, preorder_two_months=False):
    """Jeu de données indicatif, sans allégation de certification."""
    months = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
    next_month_index = (today.month + 1) % 12
    gombo_harvest = today + timedelta(days=45)
    mangue_harvest = today + timedelta(days=160)
    return [
        {
            "slug": "tomate-fraiche",
            "name": "Tomate fraîche",
            "category": "legumes-fruits",
            "tagline": "Charnue, juteuse, cueillie à point.",
            "description": "La tomate que l’on aime trancher sans couteau : une chair ferme, une eau généreuse et cette douceur acidulée qui réveille les salades comme les sauces. Nous la récoltons à maturité et la préparons en petits volumes pour préserver sa fraîcheur jusqu’à votre cuisine.",
            "unit": "kg",
            "price_xof": 800,
            "pro_price_xof": 650,
            "stock_quantity": Decimal("85"),
            "min_quantity": Decimal("0.5"),
            "step_quantity": Decimal("0.5"),
            "season_start": 11,
            "season_end": 5,
            "season_label": "Novembre → Mai",
            "is_preorder": False,
            "expected_harvest_date": None,
            "illustration": "tomate",
            "conservation": "Hors du réfrigérateur, dans un endroit frais et ventilé. Consommer dans les 3 à 5 jours.",
            "featured": True,
        },
        {
            "slug": "oignon-frais",
            "name": "Oignon frais",
            "category": "bulbes-racines",
            "tagline": "Le goût franc des Niayes, sans détour.",
            "description": "Un bulbe brillant, dense, avec cette pointe de douceur qui fait toute la différence dans un thiéboudiène ou une sauce yassa. Notre oignon est proposé frais, trié manuellement et prêt à rejoindre votre garde-manger.",
            "unit": "kg",
            "price_xof": 700,
            "pro_price_xof": 550,
            "stock_quantity": Decimal("120"),
            "min_quantity": Decimal("2"),
            "step_quantity": Decimal("0.5"),
            "season_start": 2,
            "season_end": 7,
            "season_label": "Février → Juillet",
            "is_preorder": False,
            "expected_harvest_date": None,
            "illustration": "oignon",
            "conservation": "À l’abri de la lumière et de l’humidité, dans un filet ou un panier aéré.",
            "featured": False,
        },
        {
            "slug": "piment-frais",
            "name": "Piment frais",
            "category": "legumes-fruits",
            "tagline": "La signature relevée de vos plats.",
            "description": "Rouge éclatant, parfumé et franchement relevé : notre piment frais ajoute du caractère à vos sauces, marinades et plats mijotés. Une juste dose suffit, sa vivacité fait le reste.",
            "unit": "kg",
            "price_xof": 1500,
            "pro_price_xof": 1200,
            "stock_quantity": Decimal("30"),
            "min_quantity": Decimal("0.25"),
            "step_quantity": Decimal("0.25"),
            "season_start": 10,
            "season_end": 6,
            "season_label": "Octobre → Juin",
            "is_preorder": False,
            "expected_harvest_date": None,
            "illustration": "piment",
            "conservation": "Au réfrigérateur, dans un sachet perforé ou un récipient fermé, jusqu’à une semaine.",
            "featured": True,
        },
        {
            "slug": "aubergine-africaine",
            "name": "Aubergine africaine",
            "category": "legumes-fruits",
            "tagline": "Fondante à la cuisson, généreuse en bouche.",
            "description": "Sa peau fine et sa chair tendre en font l’alliée des mafés, grillades et poêlées. Nous la choisissons ferme, bien brillante, jamais amère : la promesse d’un plat qui rassemble.",
            "unit": "kg",
            "price_xof": 850,
            "pro_price_xof": 700,
            "stock_quantity": Decimal("60"),
            "min_quantity": Decimal("0.5"),
            "step_quantity": Decimal("0.5"),
            "season_start": 11,
            "season_end": 6,
            "season_label": "Novembre → Juin",
            "is_preorder": False,
            "expected_harvest_date": None,
            "illustration": "aubergine",
            "conservation": "Dans le bac à légumes du réfrigérateur ; à consommer rapidement pour préserver sa texture.",
            "featured": True,
        },
        {
            "slug": "gombo-frais",
            "name": "Gombo frais",
            "category": "legumes-potager",
            "tagline": "La prochaine récolte se prépare maintenant.",
            "description": "Jeunes gousses vertes, croquantes et fondantes à la fois. Le gombo frais est proposé en précommande afin de réserver votre part de la prochaine cueillette et d’organiser la récolte au plus juste.",
            "unit": "kg",
            "price_xof": 1800,
            "pro_price_xof": 1500,
            "stock_quantity": Decimal("40"),
            "min_quantity": Decimal("0.5"),
            "step_quantity": Decimal("0.5"),
            "season_start": max(1, min(12, gombo_harvest.month)),
            "season_end": min(12, max(1, (gombo_harvest.month % 12) + 3)),
            "season_label": f"Prochaine récolte : {months[gombo_harvest.month - 1]}",
            "is_preorder": True,
            "expected_harvest_date": gombo_harvest,
            "deposit_percent": 30,
            "illustration": "gombo",
            "conservation": "Dans un linge propre et au frais ; idéalement consommé dans les 2 à 3 jours.",
            "featured": False,
        },
        {
            "slug": "papaye-mure",
            "name": "Papaye mûre",
            "category": "fruits",
            "tagline": "Douce, fondante, naturellement généreuse.",
            "description": "Une chair orangée, sucrée et parfumée, à savourer au petit-déjeuner ou en dessert. Nos papayes sont sélectionnées à pleine maturité pour vous offrir le meilleur de leur douceur.",
            "unit": "pièce",
            "price_xof": 2500,
            "pro_price_xof": 2100,
            "stock_quantity": Decimal("25"),
            "min_quantity": Decimal("1"),
            "step_quantity": Decimal("1"),
            "season_start": 1,
            "season_end": 12,
            "season_label": "Toute l’année",
            "is_preorder": False,
            "expected_harvest_date": None,
            "illustration": "papaye",
            "conservation": "À température ambiante jusqu’à maturité, puis au réfrigérateur 2 à 3 jours.",
            "featured": True,
        },
        {
            "slug": "mangue-kent",
            "name": "Mangue Kent",
            "category": "fruits",
            "tagline": "Le rendez-vous sucré de la saison.",
            "description": "Peau rouge et or, chair sans fibres, parfum envoûtant : la mangue Kent est une invitation à la patience. Sa récolte est annoncée pour la prochaine saison ; réservez-la dès maintenant en précommande.",
            "unit": "kg",
            "price_xof": 2500,
            "pro_price_xof": 2100,
            "stock_quantity": Decimal("35"),
            "min_quantity": Decimal("0.5"),
            "step_quantity": Decimal("0.5"),
            "season_start": max(1, min(12, mangue_harvest.month)),
            "season_end": min(12, max(1, (mangue_harvest.month % 12) + 4)),
            "season_label": f"Récolte estimée : {months[mangue_harvest.month - 1]}",
            "is_preorder": True,
            "expected_harvest_date": mangue_harvest,
            "deposit_percent": 30,
            "illustration": "mangue",
            "conservation": "À température ambiante pour poursuivre la maturation ; au réfrigérateur une fois mûre.",
            "featured": False,
        },
        {
            "slug": "citron-vert",
            "name": "Citron vert",
            "category": "fruits",
            "tagline": "Le coup de frais qui change tout.",
            "description": "Parfumé, juteux et vif, le citron vert des Niayes réveille marinades, poissons grillés, infusions et desserts. Un indispensable à garder sous la main.",
            "unit": "kg",
            "price_xof": 1200,
            "pro_price_xof": 950,
            "stock_quantity": Decimal("45"),
            "min_quantity": Decimal("0.5"),
            "step_quantity": Decimal("0.5"),
            "season_start": 1,
            "season_end": 12,
            "season_label": "Toute l’année",
            "is_preorder": False,
            "expected_harvest_date": None,
            "illustration": "citron",
            "conservation": "Au réfrigérateur, dans un sachet perforé, jusqu’à deux semaines.",
            "featured": False,
        },
        {
            "slug": "oeufs-fermiers",
            "name": "Œufs fermiers",
            "category": "aviculture",
            "tagline": "Le plateau de 30 œufs, collectés à la ferme.",
            "description": "Des œufs fermiers à la coquille claire, rassemblés en plateaux de 30. À savourer mollets, durs, en omelette ou dans vos pâtisseries : un indispensable du quotidien, de la basse-cour à votre cuisine.",
            "unit": "plateau de 30",
            "price_xof": 3000,
            "pro_price_xof": 2700,
            "stock_quantity": Decimal("60"),
            "min_quantity": Decimal("1"),
            "step_quantity": Decimal("1"),
            "season_start": 1,
            "season_end": 12,
            "season_label": "Toute l’année",
            "is_preorder": False,
            "expected_harvest_date": None,
            "illustration": "oeufs",
            "conservation": "Dans un endroit frais et sec ; au réfrigérateur, dans leur boîte, et à consommer dans les délais indiqués sur le plateau.",
            "featured": True,
        },
        {
            "slug": "poulet-fermier-entier",
            "name": "Poulet fermier entier",
            "category": "aviculture",
            "tagline": "Le classique du dimanche, prêt à cuisiner.",
            "description": "Un poulet fermier entier, sélectionné avec soin pour vos repas de la semaine comme pour les tablées du week-end. Rôti, mijoté ou découpé, il se prête à toutes vos recettes et rassemble naturellement autour de la table.",
            "unit": "pièce",
            "price_xof": 6500,
            "pro_price_xof": 6000,
            "stock_quantity": Decimal("12"),
            "min_quantity": Decimal("1"),
            "step_quantity": Decimal("1"),
            "season_start": 1,
            "season_end": 12,
            "season_label": "Toute l’année",
            "is_preorder": False,
            "expected_harvest_date": None,
            "illustration": "poulet",
            "conservation": "À conserver entre 0 et 4 °C et à cuisiner dans les délais indiqués sur l’emballage.",
            "featured": True,
        },
        {
            "slug": "cuisses-poulet-fermier",
            "name": "Cuisses de poulet fermier",
            "category": "aviculture",
            "tagline": "Deux cuisses charnues, prêtes pour le gril.",
            "description": "Deux cuisses de poulet fermier, tendres et généreuses, réunies dans une barquette prête à cuisiner. Au four avec des épices, à la poêle ou sur le gril : de quoi composer un repas simple et réconfortant.",
            "unit": "barquette de 2",
            "price_xof": 2500,
            "pro_price_xof": 2200,
            "stock_quantity": Decimal("20"),
            "min_quantity": Decimal("1"),
            "step_quantity": Decimal("1"),
            "season_start": 1,
            "season_end": 12,
            "season_label": "Toute l’année",
            "is_preorder": False,
            "expected_harvest_date": None,
            "illustration": "cuisses",
            "conservation": "À conserver entre 0 et 4 °C et à cuisiner dans les délais indiqués sur l’emballage.",
            "featured": False,
        },
        {
            "slug": "pintade-fermiere",
            "name": "Pintade fermière",
            "category": "aviculture",
            "tagline": "La volaille de fête, à la chair fine et parfumée.",
            "description": "Une pintade fermière entière, appréciée pour sa chair fine et son goût délicat. À rôtir ou à mijoter pour les repas de fête et les grandes tablées, elle apporte une alternative savoureuse au poulet.",
            "unit": "pièce",
            "price_xof": 8000,
            "pro_price_xof": 7200,
            "stock_quantity": Decimal("8"),
            "min_quantity": Decimal("1"),
            "step_quantity": Decimal("1"),
            "season_start": 1,
            "season_end": 12,
            "season_label": "Toute l’année",
            "is_preorder": False,
            "expected_harvest_date": None,
            "illustration": "pintade",
            "conservation": "À conserver entre 0 et 4 °C et à cuisiner dans les délais indiqués sur l’emballage.",
            "featured": False,
        },
    ]


LA_FERME_BODY = """
<p>AIN Farm est née d’une conviction simple : le meilleur d’un terroir se transmet par ce que l’on cultive, mais aussi par la manière dont on le cultive. Au cœur de la zone des Niayes, notre ferme maraîchère et avicole travaille les légumes et les fruits au rythme des saisons, et élève volailles et poules pondeuses avec la même exigence de proximité.</p>
<h2>Des Niayes à votre table</h2>
<p>La zone des Niayes, cette frange littorale fertile qui s’étend au nord-ouest du Sénégal, bénéficie d’un climat et de sols particulièrement propices au maraîchage. C’est ce territoire que nous avons choisi pour cultiver tomates, piments, aubergines, gombos, oignons et fruits.</p>
<h2>La basse-cour, notre autre savoir-faire</h2>
<p>À côté des planches, notre basse-cour élève poulets, pintades et poules pondeuses. Elle complète naturellement l’offre de la ferme : des œufs frais au plateau et des volailles entières ou en découpe, disponibles tout au long de l’année. Une façon d’accompagner vos repas du quotidien comme vos grandes tablées, sans rien retirer au soin apporté à nos légumes.</p>
<blockquote>« Bien cultiver, c’est d’abord bien observer : la terre, la plante, la saison — et les attentes de celles et ceux qui cuisineront notre récolte. »</blockquote>
<h2>Une ferme à taille humaine, tournée vers l’avenir</h2>
<p>Nous croyons à une agriculture fière de ses terroirs, attentive à la qualité et ouverte sur son époque. Le site que vous parcourez prolonge ce projet : vous montrer ce que nous produisons, vous donner accès au suivi de nos lots et faciliter la rencontre entre votre cuisine et nos récoltes.</p>
<p>Les informations détaillées sur les pratiques culturales, les certifications éventuelles et les engagements de la ferme seront publiées ici dès validation par l’exploitation. Ce qui ne se prouve pas ne se promet pas : nous préférons la transparence aux slogans.</p>
<h2>Ce que nous défendons</h2>
<ul>
<li><strong>La fraîcheur</strong> : récolter au bon moment et acheminer au plus vite.</li>
<li><strong>La complémentarité</strong> : réunir le végétal et l’animal dans une même attention au bien-faire.</li>
<li><strong>La justesse</strong> : des informations claires sur l’origine et le suivi de chaque lot.</li>
<li><strong>La proximité</strong> : faire dialoguer producteurs, familles et professionnels des Niayes et au-delà.</li>
</ul>
"""


QUALITE_BODY = """
<p>La confiance ne se décrète pas. Chez AIN Farm, nous souhaitons qu’elle se lise, se vérifie et se transmette. C’est pourquoi chaque produit peut être relié à un lot, et chaque lot à son histoire : une parcelle ou un atelier d’élevage, une date de récolte ou de mise en lot, un conditionnement, des contrôles.</p>
<h2>Un passeport de traçabilité, pas un argument marketing</h2>
<p>Chaque lot publié dispose d’un code unique. En scannant le QR code d’une étiquette AIN Farm, vous accédez au passeport du lot : produit, lieu de production, dates, interventions enregistrées, contrôles qualité et producteur référent. L’objectif est de rendre lisible ce qui se passe en amont de votre assiette, qu’il s’agisse d’un légume ou d’une volaille.</p>
<h2>Une exigence de vérité</h2>
<blockquote>« Les informations publiées doivent être exactes et documentées. En cas de doute, on vérifie avant de publier ; on n’écrit jamais ce que l’on ne peut pas justifier. »</blockquote>
<p>Les fiches de lot sont renseignées par l’équipe à partir de ses enregistrements de terrain. Une mention absente ne signifie pas qu’aucune intervention n’a eu lieu : elle invite à nous demander des précisions. Nous préférons un formulaire incomplet à une affirmation inexacte.</p>
<h2>Le suivi, du lieu de production à la commande</h2>
<ul>
<li><strong>Traçabilité amont</strong> : chaque produit est associé à un lot et à une parcelle ou à un atelier d’élevage.</li>
<li><strong>Traçabilité aval</strong> : chaque commande conserve le détail des produits et de leurs prix.</li>
<li><strong>Accès simple</strong> : le passeport est consultable sur téléphone, sans application à installer.</li>
</ul>
<p>Les lots affichés sur ce site de démonstration utilisent des données d’exemple, clairement signalées. La méthode, elle, est bien réelle et conçue pour être alimentée par vos équipes.</p>
"""


CREDITS_BODY = """
<p>Le site AIN Farm utilise des ressources libres de droits, créditées ci-dessous. Les illustrations de produits sont des créations vectorielles originales réalisées pour ce prototype. Le logo est la propriété d’AIN Farm.</p>
<h2>Photographies</h2>
<ul>
<li><strong>Paysage des Niayes</strong> — « Pikine, Technopôle 02 », Wikimedia Commons, CC BY-SA 4.0. Photo recadrée et retouchée pour le site.</li>
<li><strong>Scène de récolte</strong> — photographie issue de la série « Senagri », Wikimedia Commons, CC BY-SA 4.0. Photo recadrée et retouchée pour le site.</li>
</ul>
<p>Ces photographies illustrent le contexte agricole des Niayes et du Sénégal ; elles ne représentent pas nécessairement des parcelles exploitées par AIN Farm. Elles seront remplacées par les photos réelles de l’exploitation avant la mise en ligne définitive.</p>
<h2>Typographies</h2>
<ul>
<li><strong>Fraunces</strong> — Undercase Type, SIL Open Font License 1.1.</li>
<li><strong>Manrope</strong> — Mikhail Sharanda, SIL Open Font License 1.1.</li>
</ul>
"""


NEWS = [
    {
        "slug": "la-basse-cour-rejoint-le-marche",
        "title": "La basse-cour AIN Farm rejoint le marché",
        "category": "La ferme",
        "excerpt": "Œufs frais, poulet fermier, cuisses à griller et pintade : la basse-cour complète désormais notre offre, à côté des légumes et des fruits.",
        "cover_style": "ochre",
        "author": "L’équipe AIN Farm",
        "days_ago": 1,
        "body": """
        <p>La récolte ne fait plus seule le voyage jusqu’à votre table. Dès aujourd’hui, la basse-cour AIN Farm rejoint le marché en ligne avec quatre références : œufs fermiers, poulet fermier entier, cuisses de poulet et pintade.</p>
        <h2>Une offre qui complète le panier</h2>
        <p>Aux côtés des tomates, piments, aubergines et fruits de saison, ces produits permettent de composer un repas complet en circuit court. Tous sont disponibles toute l’année, dans la limite des quantités indiquées sur chaque fiche produit.</p>
        <blockquote>« Une seule adresse pour les légumes, les fruits et la basse-cour : voilà ce que nous voulions offrir à nos clients. »</blockquote>
        <p>Comme pour le maraîchage, chaque produit avicole dispose de sa fiche, de son prix en francs CFA et de son lot de démonstration lorsqu’il est publié. Les tarifs professionnels sont également accessibles aux restaurateurs et aux commerces après connexion à leur compte.</p>
        <h2>Découvrir la gamme</h2>
        <p>Retrouvez la nouvelle catégorie « Aviculture » dans le catalogue et sur la page d’accueil. Les visuels et les informations de cette version de démonstration restent à valider avec l’exploitation avant l’ouverture commerciale.</p>
        """,
    },
    {
        "slug": "au-rythme-des-saisons",
        "title": "Pourquoi nous respectons le rythme des saisons",
        "category": "Notre approche",
        "excerpt": "Cueillir au bon moment n’est pas un luxe : c’est la première promesse de goût. Petit tour dans notre calendrier des Niayes.",
        "cover_style": "olive",
        "author": "L’équipe AIN Farm",
        "days_ago": 3,
        "body": """
        <p>Une tomate cueillie trop tôt a la couleur de la maturité, pas sa douceur. Un gombo ramassé trop tard perd sa finesse. Cultiver au rythme des saisons, c’est accepter que chaque produit ait son moment — et que ce moment se prépare.</p>
        <h2>Le calendrier comme boussole</h2>
        <p>Aux Niayes, l’année maraîchère suit des périodes contrastées. Nous organisons les semis, les récoltes et les précommandes en tenant compte de ces cycles, plutôt que de forcer la nature à produire toute l’année les mêmes variétés.</p>
        <blockquote>« Ce qui est de saison a plus de goût, coûte moins cher à produire et se transporte mieux. »</blockquote>
        <p>Sur notre site, le tableau « Au fil de l’année » indique les périodes de récolte de chaque produit. Lorsqu’un produit approche de sa prochaine récolte, il peut être réservé en précommande avec un acompte clairement affiché.</p>
        <h2>Pourquoi proposer des précommandes ?</h2>
        <p>Réserver une récolte à venir nous permet d’ajuster les volumes et d’éviter le gaspillage. Pour vous, c’est la garantie de recevoir un produit cueilli pour votre commande, au moment annoncé. Le calendrier peut évoluer selon la météo : nous vous tenons informés.</p>
        """,
    },
    {
        "slug": "un-lot-une-histoire",
        "title": "Un lot, une histoire : ouvrez le passeport de votre récolte",
        "category": "Traçabilité",
        "excerpt": "Code unique, QR code, dates, parcelle : nous vous expliquons ce que raconte concrètement une fiche de lot.",
        "cover_style": "terracotta",
        "author": "L’équipe AIN Farm",
        "days_ago": 8,
        "body": """
        <p>Sur chaque étiquette AIN Farm, un code. Scannez-le avec l’appareil photo de votre téléphone : il ouvre le passeport de la récolte, une fiche publique et lisible qui retrace l’origine du produit.</p>
        <h2>Ce que contient le passeport</h2>
        <ul>
        <li>Le produit et le code du lot ;</li>
        <li>La parcelle et la date de récolte ;</li>
        <li>La date de conditionnement et le mode d’irrigation ;</li>
        <li>Les soins enregistrés et les contrôles qualité ;</li>
        <li>Le producteur ou responsable référent.</li>
        </ul>
        <h2>Un outil de confiance, pas une vitrine</h2>
        <p>Le passeport est alimenté à partir des enregistrements de l’équipe. Il vise à donner une information utile, compréhensible et vérifiable. Dans cette démonstration, les fiches sont des exemples signalés comme tels.</p>
        <blockquote>« Une étiquette n’a de valeur que si ce qu’elle raconte est vrai. »</blockquote>
        <p>Vous pouvez essayer le parcours dès maintenant en visitant la page Traçabilité, ou en scannant le QR code présent sur les fiches produits concernées.</p>
        """,
    },
    {
        "slug": "paniers-de-saison",
        "title": "Composer un panier de saison : nos idées pour la semaine",
        "category": "Au quotidien",
        "excerpt": "Quelques accords simples pour transformer les récoltes du moment en repas généreux et colorés.",
        "cover_style": "ochre",
        "author": "L’équipe AIN Farm",
        "days_ago": 15,
        "body": """
        <p>Un bon panier n’est pas forcément un grand panier. Quelques produits bien choisis suffisent à composer des repas variés, dès lors que l’on pense complémentarité et saison.</p>
        <h2>L’accord des textures</h2>
        <p>Associez la chair fondante de l’aubergine à la fraîcheur croquante du piment et à l’acidité vive du citron vert. Ajoutez une tomate bien mûre pour la gourmandise, et vous obtenez la base d’une poêlée ou d’une sauce pleine de caractère.</p>
        <h2>Pensez au lendemain</h2>
        <p>Un oignon frais se conserve facilement quelques jours au sec. Une papaye mûre se déguste rapidement. Les quantités indiquées sur chaque fiche produit vous aident à commander juste, sans surplus.</p>
        <ul>
        <li><strong>Pour une sauce</strong> : tomate, oignon, piment ;</li>
        <li><strong>Pour un plat mijoté</strong> : aubergine, gombo, tomate ;</li>
        <li><strong>Pour un dessert tout simple</strong> : papaye fraîche et un trait de citron vert.</li>
        </ul>
        """,
    },
]

LEGAL_PAGES = {
    "mentions-legales": """
        <p>Le présent site est édité par AIN Farm, exploitant agricole attaché au terroir des Niayes. Les informations d’identification complètes figurent dans le tableau ci-dessus et doivent être confirmées par l’entreprise avant l’ouverture publique du site.</p>
        <h2>Édition et direction</h2>
        <p>L’édition du site et la direction de la publication sont assurées par la direction d’AIN Farm. Toute demande relative au contenu éditorial peut être adressée à l’adresse de contact publiée sur le site.</p>
        <h2>Hébergement</h2>
        <p>Le nom et les coordonnées de l’hébergeur définitif seront renseignés avant la mise en ligne. Cette rubrique est volontairement signalée comme incomplète dans la version d’aperçu.</p>
        <h2>Propriété intellectuelle</h2>
        <p>Les textes, l’identité visuelle, les illustrations et la structure du site sont protégés par les règles applicables à la propriété intellectuelle. Toute reproduction ou réutilisation, totale ou partielle, sans autorisation écrite préalable est interdite. Les photographies sous licence libre conservent les mentions et licences décrites dans la page de crédits.</p>
        <h2>Informations publiées</h2>
        <p>Les disponibilités, visuels et indications de saison sont donnés à titre informatif et peuvent évoluer selon les récoltes. Les données de démonstration sont identifiées comme telles. Elles doivent être remplacées ou vérifiées avant toute utilisation commerciale.</p>
        <h2>Liens externes</h2>
        <p>Le site peut renvoyer vers des services tiers (carte, WhatsApp, réseaux sociaux, prestataire de paiement). AIN Farm n’exerce aucun contrôle sur ces services et décline toute responsabilité quant à leur disponibilité ou à leur contenu.</p>
    """,
    "confidentialite": """
        <p>AIN Farm prend au sérieux la protection des données personnelles. Cette politique explique quelles informations nous recueillons, pourquoi, combien de temps nous les conservons et comment exercer vos droits.</p>
        <h2>Responsable du traitement</h2>
        <p>Le responsable du traitement est AIN Farm. Pour toute question ou demande relative à vos données, utilisez l’adresse de contact indiquée sur le site en précisant l’objet de votre demande.</p>
        <h2>Données recueillies</h2>
        <ul><li><strong>Compte client :</strong> prénom, nom, adresse e-mail, téléphone, adresse de livraison et mot de passe chiffré.</li><li><strong>Commandes :</strong> produits choisis, montants, livraison, statut du paiement et échanges liés au service.</li><li><strong>Demandes de devis et professionnels :</strong> coordonnées professionnelles, activité, volumes et besoins exprimés.</li><li><strong>Contact et alertes récoltes :</strong> adresse e-mail, message et éventuel produit suivi.</li><li><strong>Mesure d’audience :</strong> compteurs agrégés par jour, page et origine de trafic, sans identifiant publicitaire individualisé.</li></ul>
        <h2>Finalités et bases légales</h2>
        <p>Les données servent à gérer votre compte et vos commandes (exécution du contrat), à répondre à vos demandes et vous adresser une alerte que vous avez demandée (consentement ou mesure précontractuelle), à tenir notre comptabilité et à assurer la sécurité du site (obligations légales et intérêt légitime). Nous n’utilisons pas vos données pour de la publicité ciblée et ne les vendons pas.</p>
        <h2>Durée de conservation</h2>
        <p>Les données de compte sont conservées pendant la vie du compte, puis archivées selon les durées légales applicables. Les pièces de commande et de comptabilité sont conservées le temps requis par la réglementation. Les messages de contact sont conservés le temps nécessaire au traitement de la demande. Vous pouvez vous désinscrire d’une alerte récolte à tout moment.</p>
        <h2>Destinataires et sous-traitants</h2>
        <p>Vos informations sont accessibles aux personnes habilitées d’AIN Farm et, lorsque cela est nécessaire, à nos prestataires techniques : hébergement, messagerie, transport et, à terme, prestataire de paiement. Chaque prestataire doit présenter des garanties appropriées. Tout transfert hors du Sénégal devra être encadré par les mécanismes requis par la réglementation applicable.</p>
        <h2>Cookies et mesure d’audience</h2>
        <p>Le site utilise un cookie de session strictement nécessaire au panier et à votre authentification. La fréquentation est mesurée côté serveur sous forme de compteurs agrégés, sans cookie publicitaire ni profilage individuel. Aucun traceur publicitaire n’est déposé dans cette version.</p>
        <h2>Vos droits</h2>
        <p>Selon la réglementation applicable, vous pouvez demander l’accès, la rectification, l’effacement ou la limitation de vos données, vous opposer à certains traitements ou retirer votre consentement. Vous pouvez également introduire une réclamation auprès de la Commission de protection des données personnelles (CDP) du Sénégal. Nous vous invitons à nous contacter d’abord afin de rechercher une solution amiable.</p>
        <h2>Sécurité</h2>
        <p>Nous mettons en œuvre des mesures techniques et organisationnelles raisonnables : contrôle des accès, mot de passe chiffré, protection de l’administration, dont une double authentification par application dédiée. Aucun système n’étant infaillible, signalez-nous sans délai toute anomalie suspectée.</p>
    """,
    "cgv": """
        <p>Les présentes conditions encadrent les ventes de produits agricoles proposées sur le site AIN Farm. Toute commande implique leur acceptation. Elles s’appliquent aux consommateurs et, le cas échéant, aux professionnels disposant d’une offre dédiée.</p>
        <h2>Produits et saisonnalité</h2>
        <p>Les produits sont des denrées agricoles fraîches, dont l’aspect, le calibre et la disponibilité dépendent des récoltes et des conditions climatiques. Les photographies et illustrations sont illustratives ; les caractéristiques essentielles, l’unité de vente et le prix sont indiqués sur chaque fiche. Les produits de précommande sont clairement identifiés et leur date de récolte est donnée à titre prévisionnel.</p>
        <h2>Commande et prix</h2>
        <p>Le panier récapitule les produits, quantités, sous-total, frais de livraison éventuels et total en francs CFA (XOF). Le contrat est formé après validation du paiement ou, pour le règlement à la livraison, après confirmation de la commande par nos services. Une réservation de stock peut expirer après le délai indiqué lors du paiement.</p>
        <h2>Paiement</h2>
        <p>Les moyens proposés sont affichés lors de la commande. Les paiements en ligne par Wave, Orange Money ou carte bancaire nécessitent l’intervention d’un prestataire agréé et ne seront activés qu’après raccordement effectif. Dans la version d’aperçu, le paiement en ligne est simulé et aucun montant réel n’est débité. Le paiement à la livraison reste soumis à l’acceptation de nos équipes.</p>
        <h2>Précommandes et acomptes</h2>
        <p>Lorsqu’un produit n’est pas encore récolté, un acompte peut être demandé pour réserver la récolte ; son taux est indiqué avant paiement. Le solde est réglé selon les modalités communiquées à la confirmation. En cas d’indisponibilité définitive de notre fait, les sommes versées pour le produit concerné sont restituées ou font l’objet d’un avoir avec votre accord.</p>
        <h2>Livraison et retrait</h2>
        <p>Les zones, frais et délais indicatifs sont précisés avant validation. Les délais sont exprimés en jours ouvrés et peuvent varier selon la météo, la route ou la disponibilité des récoltes. Vous devez fournir des coordonnées exactes et être joignable. Le retrait à la ferme se fait sur le créneau confirmé, à l’adresse communiquée.</p>
        <h2>Réception et réclamations</h2>
        <p>Vérifiez vos produits à la réception. En cas de produit manquant, abîmé ou non conforme, signalez-le rapidement avec la référence de commande et, si possible, des photographies. Les produits frais étant périssables, ils ne peuvent en principe pas faire l’objet d’un droit de rétractation ; les garanties légales applicables et notre politique commerciale demeurent réservées. Après analyse, nous proposons le remplacement, l’avoir ou le remboursement approprié.</p>
        <h2>Annulation</h2>
        <p>Une commande non payée en attente peut être annulée depuis l’espace client. Une commande déjà confirmée ou en préparation ne peut être annulée en ligne ; contactez-nous au plus vite, sans garantie si la préparation ou l’expédition a commencé. Les remboursements éventuels sont effectués par le moyen de paiement d’origine après validation.</p>
        <h2>Responsabilité et droit applicable</h2>
        <p>AIN Farm est responsable de l’exécution conforme de la commande selon les règles applicables. Les présentes conditions sont soumises au droit sénégalais. En cas de différend, nous privilégions une résolution amiable avant toute action devant les juridictions compétentes. Les consommateurs conservent les protections impératives de leur lieu de résidence habituelle.</p>
        <h2>Version d’aperçu</h2>
        <p>Ce texte est une base de travail rédigée pour le prototype. Il doit être relu et validé par un conseil juridique, complété avec les informations réelles de l’entreprise et adapté aux prestataires effectivement retenus avant ouverture commerciale.</p>
    """,
}


class Command(BaseCommand):
    help = "Charge un jeu de données de démonstration éditoriales, catalogue, lots et zones de livraison."

    @transaction.atomic
    def handle(self, *args, **options):
        SiteConfig.get_solo()
        now = timezone.now()
        today = timezone.localdate()

        cats = {}
        for item in CATEGORIES:
            category, _ = Category.objects.update_or_create(
                slug=item["slug"],
                defaults={k: v for k, v in item.items() if k != "slug"},
            )
            cats[item["slug"]] = category

        products = {}
        for item in product_seed(today):
            data = dict(item)
            cat_slug = data.pop("category")
            data["category"] = cats[cat_slug]
            data.setdefault("is_available", True)
            data.setdefault("deposit_percent", 30)
            product, _ = Product.objects.update_or_create(slug=data.pop("slug"), defaults=data)
            products[product.slug] = product

        zones = [
            {"slug": "niayes-mboro", "name": "Niayes & Mboro", "fee_xof": 1500, "lead_time": "Sous 24 à 48 h", "description": "Livraison locale autour de la ferme.", "sort_order": 1},
            {"slug": "thies", "name": "Thiès et environs", "fee_xof": 2500, "lead_time": "48 h ouvrées", "description": "Livraison mutualisée sur Thiès.", "sort_order": 2},
            {"slug": "dakar", "name": "Dakar", "fee_xof": 3500, "lead_time": "48 à 72 h ouvrées", "description": "Livraison à Dakar sur créneau annoncé.", "sort_order": 3},
        ]
        for item in zones:
            DeliveryZone.objects.update_or_create(slug=item["slug"], defaults={**item, "is_active": True})

        lot_specs = [
            ("tomate-fraiche", "AF-DEMO-TOM-01", "Planche A1 · parcelle Nord", "Goutte-à-goutte", "Aucune intervention phytosanitaire consignée sur ce lot de démonstration. Données à remplacer par les registres réels.", "Tri manuel, fermeté et fraîcheur contrôlées avant conditionnement (démonstration).", 1),
            ("piment-frais", "AF-DEMO-PIM-01", "Planche B2 · parcelle Est", "Goutte-à-goutte", "Aucune intervention phytosanitaire consignée sur ce lot de démonstration. Données à remplacer par les registres réels.", "Sélection visuelle des fruits, contrôle de fermeté (démonstration).", 2),
            ("aubergine-africaine", "AF-DEMO-AUB-01", "Planche A3 · parcelle Nord", "Goutte-à-goutte", "Aucune intervention phytosanitaire consignée sur ce lot de démonstration. Données à remplacer par les registres réels.", "Calibre homogène, peau brillante, absence de meurtrissures visibles (démonstration).", 1),
            ("papaye-mure", "AF-DEMO-PAP-01", "Verger C · parcelle Sud", "Irrigation localisée", "Aucune intervention phytosanitaire consignée sur ce lot de démonstration. Données à remplacer par les registres réels.", "Sélection à maturité, contrôle visuel de la peau (démonstration).", 1),
            ("oeufs-fermiers", "AF-DEMO-OEU-01", "Poulailler A · lot de démonstration", "Suivi de l’atelier avicole — donnée de démonstration", "Registre d’élevage de démonstration : soins et traitements non renseignés. À compléter avec les enregistrements réels de l’exploitation.", "Contrôle visuel de la coquille, calibrage et date de collecte (démonstration).", 0),
            ("poulet-fermier-entier", "AF-DEMO-POU-01", "Poulailler A · lot de démonstration", "Suivi de l’atelier avicole — donnée de démonstration", "Registre d’élevage de démonstration : soins et traitements non renseignés. À compléter avec les enregistrements réels de l’exploitation.", "Pesée, contrôle visuel et date de mise en lot (démonstration).", 1),
            ("cuisses-poulet-fermier", "AF-DEMO-CUI-01", "Atelier de découpe · lot de démonstration", "Suivi de l’atelier avicole — donnée de démonstration", "Registre d’élevage de démonstration : soins et traitements non renseignés. À compléter avec les enregistrements réels de l’exploitation.", "Contrôle visuel et conditionnement (démonstration).", 1),
            ("pintade-fermiere", "AF-DEMO-PIN-01", "Poulailler B · lot de démonstration", "Suivi de l’atelier avicole — donnée de démonstration", "Registre d’élevage de démonstration : soins et traitements non renseignés. À compléter avec les enregistrements réels de l’exploitation.", "Pesée, contrôle visuel et date de mise en lot (démonstration).", 2),
        ]
        for slug, code, parcel, irrigation, treatments, checks, harvest_age in lot_specs:
            Lot.objects.update_or_create(
                code=code,
                defaults={
                    "product": products[slug],
                    "parcel_name": parcel,
                    "harvest_date": today - timedelta(days=harvest_age),
                    "packaging_date": today - timedelta(days=max(0, harvest_age - 1)),
                    "irrigation": irrigation,
                    "treatments": treatments,
                    "quality_checks": checks,
                    "producer": "Équipe AIN Farm — donnée de démonstration",
                    "is_published": True,
                },
            )

        pages = [
            {"slug": "la-ferme", "eyebrow": "Notre histoire", "title": "La ferme AIN, au cœur des Niayes", "intro": "Un terroir fertile, un savoir-faire exigeant et l’envie de rapprocher ceux qui cultivent de ceux qui cuisinent.", "body": LA_FERME_BODY, "seo_title": "La ferme AIN Farm, au cœur des Niayes", "seo_description": "Découvrez AIN Farm, ferme maraîchère et avicole de la zone des Niayes au Sénégal : notre approche, nos légumes, nos fruits et notre basse-cour."},
            {"slug": "qualite-traceabilite", "eyebrow": "Qualité & traçabilité", "title": "La qualité se prouve. Elle ne se promet pas.", "intro": "Derrière chaque produit, un lot. Derrière chaque lot, une histoire que nous rendons lisible.", "body": QUALITE_BODY, "seo_title": "Qualité et traçabilité | AIN Farm", "seo_description": "Découvrez notre démarche qualité et notre passeport de traçabilité : origine, dates, contrôles et suivi de lot."},
            {"slug": "credits-photos", "eyebrow": "Informations", "title": "Crédits photographiques et typographiques", "intro": "Les ressources libres utilisées sur ce site et leurs auteurs.", "body": CREDITS_BODY, "seo_title": "Crédits | AIN Farm", "seo_description": "Crédits photographiques et typographiques du site AIN Farm."},
            {"slug": "mentions-legales", "eyebrow": "Informations légales", "title": "Mentions légales", "intro": "L’identité de l’éditeur et les règles applicables aux contenus publiés sur ce site.", "body": LEGAL_PAGES["mentions-legales"], "seo_title": "Mentions légales | AIN Farm", "seo_description": "Mentions légales du site AIN Farm."},
            {"slug": "confidentialite", "eyebrow": "Informations légales", "title": "Politique de confidentialité", "intro": "Comment AIN Farm recueille, utilise et protège vos données personnelles.", "body": LEGAL_PAGES["confidentialite"], "seo_title": "Politique de confidentialité | AIN Farm", "seo_description": "Politique de confidentialité et traitement des données personnelles du site AIN Farm."},
            {"slug": "cgv", "eyebrow": "Informations légales", "title": "Conditions générales de vente", "intro": "Les règles applicables aux commandes passées sur le site AIN Farm.", "body": LEGAL_PAGES["cgv"], "seo_title": "Conditions générales de vente | AIN Farm", "seo_description": "Conditions générales de vente des produits AIN Farm."},
        ]
        for page in pages:
            EditorialPage.objects.update_or_create(slug=page["slug"], defaults={**page, "is_published": True})

        for index, item in enumerate(NEWS):
            NewsPost.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "title": item["title"],
                    "category": item["category"],
                    "excerpt": item["excerpt"],
                    "body": item["body"],
                    "cover_style": item["cover_style"],
                    "author": item["author"],
                    "published_at": now - timedelta(days=item["days_ago"]),
                    "is_published": True,
                },
            )

        from guide.knowledge import seed_entries

        guide_created = seed_entries()
        self.stdout.write(self.style.SUCCESS(
            "Démonstration prête : %s catégories, %s produits, %s lots, %s zones, %s pages, %s actualités, "
            "%s connaissance(s) de guide ajoutée(s)."
            % (len(cats), len(products), len(lot_specs), len(zones), len(pages), len(NEWS), guide_created)
        ))
