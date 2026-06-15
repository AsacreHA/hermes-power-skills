# Expéditeurs blacklistés — Boîte iCloud d'User

## 🚫 Blacklist complète (classée par catégorie)

Ces expéditeurs sont automatiquement supprimés par `scripts/cleanup-icloud.py`.

### E-commerces / marketplaces
AliExpress, Banggood, DHgate, Fnac, Footshop, Cults, Dafy Moto, Pimoroni, Microchip Technology, Motea.com, Mon-Droguiste, Tout pour Phone, Desktronic, ANYCUBIC, NACHOS, Auto5, RenderHub, LDLC, StockX, NKS center

### Agents d'achat chinois
Wegobuy, OOPBUY

### Marketing / newsletters
Lavenir.net / L'Avenir, ParuVendu.fr, RMC BFM Play, IKEA Family, BNP Paribas Fortis, PlayStation, Namecheap, 2ememain, Yoojo, Commercial Telecom, MyGLS, Mondial Relay, OneBlade, RAD, Littlstar, Basic-Fit, Vinted, YouTube, Reddit, SIXT, Mr Energie

### Marketing à sujets sensibles
Ryanair, Sony, Spotify, Can-Am Motorcycle, Ruroc, Adam & Eve, adultempire, adultdvdempire, CBD DISCOUNTER, Zamnesia, Proscenic

### Crypto / finance douteuse
Zoomex, AppMetaMaskWeb3

### Groupe Tellermedia / Eltemedia
Eltemedia, Tellermedia, Werken met Merken, Testament.be, Helan, Belgisch Advies / Belgisch Advies - Tellermedia, LRDM - Eltemedia

### Transport / colis
bpost, Colis Privé, Colis Privé, Mondial Relay, MyGLS

### Services supprimés
Revolut, IFTTT / Chelsea with IFTTT, Verisure, ATM Viaggiate, Abrège Academy, Instagram

### Réseaux sociaux / messagerie (notifs non sollicitées)
Discord, Twitch

### Marketing belge / néerlandophone
Testaankoop België, De Bonnes Affaires, Residentie West-End, Rockhal / Rockhal (Luxembourg)

### Imprimantes 3D / maker
Makeronline / MakerOnline, Protolabs, UltiMaker, Breizh Modelisme, Filigranes (librairie)

### Achats en ligne / dropshipping
SiSTRo (via Ko-fi), SleepWatch, Team B12, Farnell

### Nouveaux (batch 3)
Doccle, Crelan / Delivery Experience, Rockstar Games / Rockstar, Farmaline, GYFP, Riser, Francofolies, MuscleWiki, VSCO, QuadLock, Tufzen, Shopping Cora Messancy, Helio, CodeIPTVSmarters, Uber Schneider, Otronic, Google Cloud, Google Maps, Crowdcube, Facebook, Microsoft / comptes Microsoft, Overwolf, Prezi, Mojo, iCloud, Apple, RAD, noreplyOR, Orange Thank

## ✅ À conserver malgré la présence dans la boîte

| Expéditeur | Raison |
|---|---|
| **Orange** (factures, rappels, paiements) | Garder les mails liés à la facturation |
| **Google** (alertes sécurité, infos compte) | Garder les alertes de sécurité légitimes |
| **PayPal** (reçus de paiement, transactions) | Garder les confirmations de transactions |
| **AliExpress** (notifications commandes en cours) | Optionnel — supprimé car souvent des promos |
| **LinkedIn** (messages contacts) | Supprimé dans le nettoyage initial |

## ⚠️ Notes importantes

- **Orange :** les pubs Orange sont supprimées ; les factures, rappels et notifications de paiement sont conservées
- **Google :** seuls "Google Cloud" et "Google Maps" sont blacklistés ; les alertes de sécurité Google sont conservées
- **PayPal :** pas dans la blacklist — les transactions réelles sont conservées
- **Colruyt / collègues :** toujours conservés (hors marketing Colruyt Group / Spar)

## 🔄 Mise à jour

Quand de nouveaux expéditeurs récurrents apparaissent dans les non-lus (3+ occurrences),
ajouter ici puis relancer `scripts/cleanup-icloud.py`. Éditer aussi le script
`scripts/cleanup-icloud.py` pour y ajouter les patterns si nécessaire.
