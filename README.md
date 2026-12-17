# AIN Farm — site vitrine et boutique de saison

![Aperçu de l’accueil AIN Farm](docs/apercus/accueil-desktop.png)

Site web **francophone, responsive et accessible** pour AIN Farm (Atlas Ibrahimia Noria), ferme familiale dans la zone des Niayes au Sénégal. Le prototype réunit une vitrine de marque, une boutique avec réservation de stock, un espace client, un espace de gestion, des passeports de récolte QR et un flux de stocks pour l’ERP.

> **État : prototype de démonstration prêt à être testé.** Les prix, stocks, lots, actualités, zones et coordonnées sont fictifs ou à confirmer. Les paiements sont simulés. Les mentions légales et les crédits photo sont à compléter avant toute mise en ligne commerciale.

![Planche de synthèse](docs/apercus/planche-site.jpg)

## 1. L’expérience conçue

- **Positionnement** : « Cultivé dans les Niayes, élevé et préparé pour vous. » Une identité éditoriale chaleureuse et sobre, inspirée du logo existant : ivoire, vert profond, terre cuite et ocre, typographies Fraunces et Manrope auto-hébergées.
- **Maraîchage et basse-cour** : légumes, fruits et racines de saison côtoient les œufs fermiers, le poulet fermier entier et la pintade fermière. La page d’accueil raconte les deux univers, et le catalogue, le calendrier, les passeports de lot et les actualités reflètent cette double activité.
- **Signature digitale** : le **passeport de récolte** donne à chaque lot une fiche lisible et un QR code imprimable ; la page d’accueil montre un exemple réel du parcours.
- **Parcours d’achat** : catalogue filtrable, panier persistant, livraison par zone ou retrait, quantités par pas, précommandes avec acompte, paiement de démonstration, confirmation, facture PDF.
- **Professionnels** : page dédiée, tarifs pro, demande de devis multi-produits, espace professionnel et compte validé.
- **Engagement** : la ferme, la qualité, le calendrier des récoltes avec alertes e-mail, le journal, le contact et des pages légales.
- **Back-office** : tableau de bord synthétique, suivi des commandes, demandes de devis, alertes, messages de contact et accès à l’administration Django.
- **Industrialisation** : API de disponibilités pour l’ERP, sitemap XML, robots.txt, endpoint de santé, en-têtes de sécurité, limitation de tentatives, 2FA pour l’administration.

## 2. Démarrage local

Prérequis : Python 3.12+ et, pour le contrôle visuel, Google Chrome.

```powershell
# Depuis la racine du projet
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Facultatif : moteur de test navigateur
.\.venv\Scripts\python.exe -m playwright install chromium

# Configuration locale minimale dans .env
# DJANGO_DEBUG=True
# DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost,testserver
# SITE_URL=http://127.0.0.1:8000
# DEMO_MODE=True
# ENABLE_ERP=False

.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py setup_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Ouvrir <http://127.0.0.1:8000/>. Le projet peut aussi tourner sans le module ERP : il suffit de laisser `ENABLE_ERP=False` dans `.env`.

### Comptes de démonstration

La commande `setup_demo` crée ou réinitialise les comptes ci-dessous et affiche le mot de passe ainsi que le secret TOTP de l’administrateur. Le mot de passe par défaut est `AinFarm!2026` ; il peut être changé avec `--password`.

| Rôle | Identifiant | Accès |
|---|---|---|
| Cliente | `awa.client@ainfarm.demo` | `/compte/` |
| Professionnel validé | `teranga.pro@ainfarm.demo` | `/compte/` et `/compte/pro/` |
| Administrateur (2FA) | `admin@ainfarm.demo` | `/gestion/` et `/admin/` |

Pour la 2FA, ajouter le secret affiché par `setup_demo` dans une application TOTP (Google Authenticator, Aegis, 1Password, etc.), puis saisir le code à la première visite de `/gestion/`. Ces identifiants sont strictement locaux et de démonstration.

### Réinitialiser la démonstration

```powershell
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py setup_demo
```

`seed_demo` est idempotent : 5 catégories, 12 produits, 8 lots, 3 zones, 6 pages éditoriales dont les pages légales, 4 actualités. Les stocks, prix, dates de récolte et informations de basse-cour sont des données de démonstration à valider par la ferme.

## 3. Vérification et qualité

```powershell
$env:PYTHONIOENCODING='utf-8'

# 41 tests : panier, prix, stock, paiements simulés, devis, comptes, contenus, SEO, API
.\.venv\Scripts\python.exe manage.py test accounts catalog commerce core api --verbosity 1

# Contrôle navigateur (serveur lancé requis)
New-Item -ItemType Directory -Force -Path .tmp | Out-Null
$env:TEMP=(Resolve-Path '.tmp').Path; $env:TMP=$env:TEMP
# Renseigner le « Secret TOTP (hex) » affiché par setup_demo
$env:DEMO_TOTP_HEX='coller-le-secret-hexadecimal-ici'
.\.venv\Scripts\python.exe tools\qa_screenshots.py http://127.0.0.1:8000
```

Le script de QA (`tools/qa_screenshots.py`) vérifie les 19 pages publiques en desktop et mobile, audite les débordements horizontaux, images cassées et erreurs console/réseau, puis contrôle l’espace cliente et le tableau de bord de gestion. Les captures sont dans `media/qa/final/`. Le script attend Chrome à l’emplacement Windows par défaut ; définir `CHROME_PATH` si nécessaire. Le secret TOTP nécessaire au contrôle de gestion est fourni par `setup_demo` et transmis uniquement par la variable d’environnement `DEMO_TOTP_HEX`.

Les tests du module ERP sont volontairement exclus de la commande : l’ERP possède son propre chantier et ses propres tests. Le site fonctionne avec `ENABLE_ERP=False`.

### Ce qui a été contrôlé

- **41 tests automatisés au vert** sur `accounts`, `catalog`, `commerce`, `core` et `api`.
- **19 pages publiques** répondent en HTTP 200 en desktop et en mobile ; aucun débordement horizontal, aucune image cassée, aucune erreur console ou requête en échec pendant le parcours QA.
- **Parcours d’achat complet** testé dans Chrome : ajout panier → livraison → coordonnées → paiement simulé accepté → confirmation → facture PDF → espace client.
- **Espace de gestion** : connexion administrateur, vérification TOTP et tableau de bord.
- **Mobile** : captures détaillées de l’accueil, du catalogue, d’une fiche produit, du calendrier et du contact ; corrections des filtres, du menu, des grilles et du pied de page.

## 4. Architecture

| Dossier | Rôle |
|---|---|
| `ainfarm/` | Réglages, routage, WSGI |
| `core/` | Pages éditoriales, journal, traçabilité, calendrier, contact, alertes, administration 2FA, sitemap |
| `catalog/` | Catégories, produits, stocks, saisonnalité, illustrations |
| `accounts/` | Compte client, profil, demande d’ouverture professionnelle |
| `commerce/` | Panier, commandes, paiements de démonstration, factures PDF, devis professionnels |
| `api/` | Flux stocks en lecture seule pour l’ERP |
| `templates/` | Gabarits Django (45 fichiers) |
| `static/` | CSS, JavaScript, polices, illustrations, photos |
| `erp/` | Module ERP séparé, chargé uniquement si `ENABLE_ERP=True` |
| `tools/` | Préparation d’assets, illustrations SVG, QA navigateur |

### Modèle de données essentiel

- `Product` : prix standard et pro, unité, pas et minimum de commande, stock, précommande, mois de saisonnalité, lot, visuel.
- `DeliveryZone` : zones et frais ; `Order` / `OrderItem` : instantané des prix, mode de réception, statut, réservation.
- `PaymentTransaction` / `StockMovement` : journal des paiements de démonstration et mouvements de stock.
- `QuoteRequest` / `QuoteItem` : devis professionnel structuré.
- `Lot`, `HarvestAlert`, `ContactMessage`, `NewsPost`, `Page`, `Notification`, `SiteConfig`.

### URL utiles

| URL | Page |
|---|---|
| `/` | Accueil |
| `/produits/` | Catalogue ; `/produits/<slug>/` fiche produit |
| `/panier/` | Panier |
| `/commande/livraison/`, `/commande/coordonnees/`, `/commande/paiement/` | Tunnel de commande |
| `/professionnels/`, `/demande-de-devis/` | Offre et devis pro |
| `/tracabilite/` | Passeport de récolte ; `/tracabilite/AF-DEMO-TOM-01/` exemple |
| `/calendrier-des-recoltes/` | Calendrier et alertes |
| `/actualites/` | Journal de la ferme |
| `/contact/` | Contact |
| `/compte/connexion/` | Connexion |
| `/compte/` | Espace cliente (connexion requise) |
| `/gestion/` | Tableau de bord (équipe + 2FA) |
| `/admin/` | Administration Django |
| `/sante/` | Vérification de santé |
| `/api/stock/` | Disponibilités pour l’ERP, jeton requis |
| `/sitemap.xml`, `/robots.txt`, `/plan-du-site/` | SEO et navigation |
| `/mentions-legales/`, `/conditions-generales-de-vente/`, `/politique-de-confidentialite/` | Informations légales |

### Flux de stocks et ERP

Le site expose en lecture seule :

```http
GET /api/stock/
Authorization: Bearer <ERP_API_TOKEN>
```

La variable `ERP_API_TOKEN` doit être définie et non vide ; sinon l’endpoint répond `503`. Sans jeton valide, il répond `401`. La réponse contient l’horodatage, la devise `XOF`, les produits disponibles et leurs attributs utiles (unité, stock, précommande, saison) — aucune donnée cliente. Le secret n’est jamais exposé au navigateur.

## 5. Paiements et notifications

Le paiement est un **simulateur local explicite** : la page de passerelle porte le badge « DÉMO » et indique qu’aucun montant réel n’est débité. Les boutons permettent de tester succès, refus et annulation ; les transitions de stock et de commande sont réelles côté base de démonstration.

Avant d’encaisser de vrais paiements, il faudra :

1. choisir un prestataire agréé (Wave, Orange Money, carte via un agrégateur/CMI) ;
2. implémenter la création de session et la vérification signée des webhooks ;
3. remplacer `views.demo_gateway` par l’adaptateur du prestataire, sans jamais confirmer une commande depuis le navigateur ;
4. ajouter les tests d’idempotence, de montant, de devise et de rejeu.

Les e-mails (confirmation, alertes, contact, devis) passent par le backend Django configuré (`console` en développement, SMTP en production). WhatsApp est proposé sous forme de lien direct ; l’envoi automatique WhatsApp/SMS n’est pas activé dans ce prototype.

## 6. Passage en production — checklist

- [ ] Remplacer les **coordonnées de démonstration** : l’adresse, le téléphone `+221 77 000 00 00`, les e-mails et les horaires doivent être confirmés par AIN Farm, dans `SiteConfig` (administration ou données de seed).
- [ ] Faire valider les **prix, unités, stocks, saisons et frais de livraison** réels.
- [ ] Compléter les **mentions légales et CGV/CGU** : société, responsable de publication, RCCM, NINEA, capital, hébergeur, médiation, rétractation. Les valeurs actuelles sont des espaces à renseigner.
- [ ] Remplacer les visuels de démonstration par les **photos réelles de la ferme** et conserver les crédits Wikimedia pour les éventuels visuels maintenus (voir `/pages/credits-photos/`).
- [ ] Relire les allégations éditoriales (origine, pratiques, saisonnalité) et les faire valider par l’exploitation. Les indications de saison sont des repères, pas une garantie de récolte.
- [ ] Passer `DJANGO_DEBUG=False`, générer un **secret Django robuste**, configurer `DJANGO_ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `SITE_URL` en HTTPS et servir derrière un reverse proxy TLS.
- [ ] Utiliser **PostgreSQL** (`POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`) et sauvegarder la base ainsi que les médias.
- [ ] Configurer le **SMTP transactionnel**, tester les deliverability et la journalisation des échecs.
- [ ] Lancer `collectstatic --noinput` puis servir avec Gunicorn/Waitress + WhiteNoise (ou Nginx en amont).
- [ ] Créer les comptes réels, désactiver ou supprimer les comptes et mots de passe de démonstration, activer la 2FA de l’administration.
- [ ] Planifier `release_expired_reservations` (commande de gestion ou tâche planifiée) pour libérer les stocks des paiements abandonnés.
- [ ] Brancher un vrai prestataire de paiement et ses webhooks signés avant d’ouvrir les ventes en ligne.
- [ ] Mettre en place la supervision (endpoint `/sante/`, erreurs 5xx, sauvegardes, disponibilité) et une politique de conservation RGPD/loi sénégalaise sur les données personnelles.
- [ ] Faire un audit de sécurité et de performance avant mise en ligne (revue des dépendances, en-têtes, CSP, journaux).

### Variables principales

Le fichier `.env.example` documente les variables. Les plus importantes :

| Variable | Usage |
|---|---|
| `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS` | Sécurité Django |
| `SITE_URL`, `CSRF_TRUSTED_ORIGINS` | URL publique et origines de confiance |
| `DEMO_MODE`, `DEMO_BANNER` | Bandeau et mentions de démonstration |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT` | PostgreSQL (SQLite si `POSTGRES_DB` vide) |
| `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | Messagerie |
| `WHATSAPP_NUMBER` | Numéro pour le lien de conversation ; vide = pas de bouton direct |
| `PAYMENT_PROVIDER_MODE` | `demo` uniquement dans ce prototype |
| `ORDER_RESERVATION_MINUTES` | Durée de réservation du stock (45 min par défaut) |
| `ERP_BASE_URL`, `ERP_WEBHOOK_SECRET`, `ERP_API_TOKEN` | Intégration ERP |
| `ENABLE_ERP` | Monte le module ERP sous `/erp/` s’il est opérationnel |

## 7. Sécurité et exploitation

- CSRF sur tous les formulaires POST, validation serveur des prix, recalcul des totaux, contrôle des quantités et du stock sous transaction et verrouillage.
- Honeypot et limitation de débit sur les formulaires publics (contact, alertes, devis) ; contenus saisis échappés par les gabarits.
- Mots de passe validés, messages d’erreur de connexion non énumérants, redirection de retour contrôlée.
- 2FA TOTP obligatoire pour l’accès à `/gestion/` et à l’administration via `AdminOTPRequiredMiddleware`.
- Cookies `HttpOnly`, `X-Frame-Options: DENY`, `nosniff`, politique de référent, HSTS/redirection HTTPS en mode production.
- Factures PDF marquées « DOCUMENT DE DÉMONSTRATION — NON VALABLE FISCALEMENT ».
- Aucune clé de paiement réelle n’est présente dans le dépôt.

## 8. Crédits et ressources

- **Logo** : fourni par AIN Farm ; décliné en médaillon détouré pour le site.
- **Photographies** : paysage « Pikine, Technopôle 02 » et scènes de marché issues de Wikimedia Commons, CC BY-SA 4.0 (voir la page Crédits photos du site). Elles illustrent le contexte des Niayes et ne représentent pas des parcelles d’AIN Farm.
- **Illustrations produits** : créations vectorielles originales du prototype (`static/img/produits/*.svg`).
- **Typographies** : Fraunces (Undercase Type) et Manrope (Mikhail Sharanda), SIL Open Font License 1.1, auto-hébergées.
- **Vue d’ensemble des captures** : `docs/apercus/`.

---

Prototype réalisé à partir du cahier des charges « Site web AIN FRAM » et enrichi par une recherche de positionnement sur les fermes et circuits courts ouest-africains. Le module ERP agricole décrit dans le TDR séparé suit son propre cycle de développement.
