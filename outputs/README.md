# e-resak@ — Django

Application web mobile-first pour faciliter les consultations entre patients sourds ou malentendants et professionnels de santé. Cette version utilise Python/Django, SQLite et des modèles HTML accessibles, avec un peu de JavaScript natif pour la caméra et les fonctions vocales.

## Démarrer en local

Python 3.10+ est recommandé. Depuis le dossier du projet :

```bash
python -m venv .venv
# Windows : .venv\Scripts\activate
# macOS/Linux : source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Ouvrez `http://127.0.0.1:8000/`. Le compte créé avec `createsuperuser` permet d’ouvrir l’espace professionnel. Pour créer une consultation de démonstration, ouvrez `/admin/`, ajoutez une consultation, puis indiquez son code à 6 caractères sur la page patient.

Dans l’admin, créez d’abord un établissement, puis un profil professionnel. Le formulaire du profil demande maintenant le nom d’utilisateur et deux fois le mot de passe, et crée le compte correspondant. Le soignant se connecte ensuite avec ce nom d’utilisateur, sans adresse e-mail. Pour modifier un mot de passe plus tard, ouvrez le compte dans **Authentification et autorisations → Utilisateurs**.

### Préparer une démo de pitch

Après `migrate`, créez un compte et une consultation de démo avec un mot de passe temporaire :

```bash
python manage.py seed_demo --password "Pitch-Eresaka-2026"
python manage.py runserver
```

Sur un appareil, ouvrez l’accueil, choisissez l’espace patient et entrez **PITCH6**. Ouvrez le mode « Langue des signes », activez la caméra et montrez une main entière. MediaPipe affiche les 21 repères en direct et reconnaît quelques formes génériques. Pour l’espace soignant, connectez-vous avec le nom d’utilisateur `demo-soignant` et le mot de passe choisi lors de la création. Depuis le tableau professionnel, **Nouvelle consultation** crée une session ; développez **Afficher le QR patient** pour le montrer au téléphone.

Pour utiliser la caméra **depuis un téléphone**, servez temporairement Django en HTTPS avec un tunnel. Par exemple, avec ngrok :

1. Lancez `ngrok http 8000` dans un terminal et copiez l’adresse HTTPS affichée.
2. Dans le terminal Django, définissez `DJANGO_ALLOWED_HOSTS` avec le nom d’hôte de cette adresse (sans `https://`), `DJANGO_CSRF_TRUSTED_ORIGINS` avec l’adresse HTTPS complète, et `DJANGO_TRUST_PROXY_SSL=True`.
3. Redémarrez `python manage.py runserver 0.0.0.0:8000`, puis ouvrez l’adresse HTTPS sur le téléphone.

Le navigateur demandera l’autorisation de la caméra. Le téléphone et le PC n’ont pas besoin d’être sur le même Wi‑Fi avec un tunnel. L’adresse publique du tunnel donne accès à votre serveur local : gardez-la pour le pitch et arrêtez le tunnel après la démo. L’accès caméra est limité aux contextes sécurisés comme HTTPS ou `localhost`; une adresse LAN en `http://192.168…` suffit pour voir la page, mais pas pour lancer la caméra.

Copiez `.env.example` vers `.env` et définissez `DJANGO_SECRET_KEY`, `DJANGO_DEBUG` et `DJANGO_ALLOWED_HOSTS` avant tout déploiement. En production, utilisez HTTPS : les navigateurs l’exigent pour l’accès caméra/microphone. Configurez également les cookies sécurisés et une base de données administrée adaptée à votre hébergement.

## Parcours inclus

- Accueil avec choix patient / soignant, inspiré des références fournies.
- Accès patient par code de consultation; affichage de conversation et envoi de messages.
- Mode de saisie écrite et mode caméra/signaux avec validation avant envoi.
- Tableau de bord professionnel, connexion Django et consultation des messages.
- Création des comptes soignants par nom d’utilisateur et mot de passe depuis l’admin.
- Rédaction, enregistrement et impression d’une ordonnance depuis l’écran professionnel.
- Dictée/transcription des réponses avec l’API vocale native de Chrome.
- Modèles pour établissements, profils professionnels, consultations et messages.
- Réglages locaux de taille de texte et contraste, et lecture vocale du texte quand le navigateur le permet.

## Limites du prototype

MediaPipe détecte les mains et suit les 21 repères dans le navigateur. Le classifieur de démonstration distingue quelques formes (main ouverte, poing fermé, index pointé, pouce levé); il ne traduit pas une vraie langue des signes et ne doit pas guider des soins. Les modules WASM et le modèle sont chargés depuis jsDelivr et Google au premier lancement, donc la démo nécessite une connexion Internet. Aucun flux audio/vidéo n’est enregistré. Les conversations sont conservées dans SQLite; le déploiement réel devra définir les durées de conservation et les protections adaptées aux données de santé.

Le professionnel peut afficher un QR contenant le code patient. Le scanner accepte le code brut à six caractères ou une URL e-resak@ avec le code de consultation. Le lecteur QR charge jsQR depuis jsDelivr pour fonctionner aussi sur les navigateurs mobiles sans `BarcodeDetector`.

