# INTerDames

L'objectif est de faire un Jeu de Dames à l'image de Chess.com pour les échecs, qui n'existe pas actuellement pour les passionnés du jeu.

On crée une partie, on envoie le lien à son adversaire et on joue en ligne en suivant les règles officielles (damier 10x10, prise obligatoire, prise du plus grand nombre, promotion, dame volante).
Les coups arrivent tout de suite chez l'adversaire grâce aux WebSocket (Django Channels et HTMX).


# Lancer le projet

Il faut avoir Docker. Depuis la racine du dépôt :


```bash
./run.sh  ou  docker compose up -d --build       
```


Le site est sur **http://localhost:8080**

Pour arrêter : `docker compose down` (ajouter `-v` pour effacer la base de données).


Docker lance 4 conteneurs : PostgreSQL (`db`), Redis pour le cache et les WebSocket (`redis`), Django avec gunicorn et des workers uvicorn (`web`) et nginx sur le port 8080 (`nginx`). Au démarrage, `entrypoint.sh` fait les migrations, copie les fichiers static et crée le compte admin.



# Compte par défaut

| Identifiant | Mot de passe | Rôle |
|---|---|---|
| admin | projetinfo2a | administrateur (http://localhost:8080/admin/) |



# Tester le projet


1. Ouvrir http://localhost:8080 et créer un compte (pseudo de 10 caractères maximum).
2. Dans le lobby, cliquer sur **Creer un salon** puis copier le lien affiché 
3. Ouvrir une fenêtre de navigation privée, créer un 2e compte et coller le lien dans **Rejoindre un salon**. La page du joueur 1 se met à jour toute seule.
4. Les blancs commencent : cliquer sur un pion, les ronds verts montrent où il peut aller, cliquer sur un rond pour jouer.  
5. Un 3e compte qui ouvre le lien est refusé : le salon est plein.


Lancer les tests :


```bash
docker compose exec web python manage.py test
```


# Développer en local (sans Docker)


Il faut PostgreSQL avec une base vide `interdames_db` (utilisateur `postgres`, mot de passe `sql`),
créée dans pgAdmin (clic droit sur Databases > Create > Database).
Redis n'est pas nécessaire en local.


```bash
python -m venv venv
venv\Scripts\Activate.ps1      # PowerShell ; sous Linux / macOS : source venv/bin/activate
python -m pip install -r interdames/requirements.txt

cd interdames                  # manage.py est dans ce dossier
python manage.py migrate
python manage.py runserver
```


Une fois le venv activé, utiliser `python` (et pas `py -3.13`, qui lance le Python de l'ordinateur sans les paquets du venv).


Les migrations se font **en local** avec `python manage.py makemigrations`, puis on les commit (jamais dans Docker).


# RoadMap

- [x] Ce qui a déjà été fait 
- [ ] Ce qu'il reste à faire
      


- [x] Prise d'un pion
- [x] Prise de plusieurs pions
- [x] Transformation d'un pion en dame
- [x] Prise obligatoire
- [x] Affichage des coups possibles
- [x] Mise en évidence des pions dans l'obligation de jouer
- [x] Système d'authentification
- [x] Création du salon
- [x] Bloquer le salon à 2 joueurs
- [x] Début de partie
- [x] Fin de partie
- [x] Création du damier
- [x] Cliquer sur un pion et le déplacer
- [x] Correction des pages d'erreur (404 et 500)
- [x] Salons visibles dans l'admin
- [x] Dockerfile + gunicorn
- [x] Pouvoir coller et envoyer des URLs
- [x] Boutons de connexion / déconnexion
- [x] Page d'inscription
- [x] Jeu en temps réel avec les WebSocket (Django Channels + HTMX, sans JavaScript écrit à la main)
- [x] Cache Redis : la partie est lue en JSON dans le cache, la base PostgreSQL reste la sauvegarde
- [x] Nginx sur le port 8080
- [x] Healthcheck du conteneur web
- [x] Intégration continue GitHub Actions (format, tests, image Docker)
- [x] Renommage : lobby (page d'attente) et salon (partie)

- [ ] Lot 1 : chronomètre
- [ ] Lot 2 : mode Blitz
- [ ] Lot 3 : historique des coups
- [ ] Lot 4 : retour arrière
- [ ] Adversaire artificiel (IA)



# Modèle de donnée


Une seule table à nous : `salleDeJeu`. Les joueurs sont repérés par leur pseudo (celui du compte Django `User`, sans clé étrangère)
et le plateau est rangé en JSON dans la salle (liste de 10 lignes de 10 cases : `""`, `"b"`, `"n"`, `"B"`, `"N"`).


Une copie de chaque partie en cours est aussi gardée en JSON dans le cache Redis, sous le nom `partie_<token>`
(voir `main/cache_partie.py`) : les consumers la lisent à chaque clic sans aller dans la base.


```mermaid
erDiagram
    User ||--o{ salleDeJeu : "user1Pseudo / user2Pseudo"
    User {
        int id
        string username "pseudo, 10 caractères max"
        string password
    }
    salleDeJeu {
        int id
        string token "unique, dans l'URL du salon"
        string user1Pseudo "joueur 1, les blancs"
        string user2Pseudo "joueur 2, les noirs (vide au début)"
        datetime dateCreation
        bool active "False quand la partie est finie"
        json plateau "10 x 10 cases"
        string tour "blanc ou noir"
        string gagnant "pseudo du gagnant"
    }
```


# Décisions


- **WebSockets via HTMX (sans JS pour le jeu)** : HTMX ouvre le WebSocket depuis `salon.html` et envoie les coups en JSON au consumer via `ws-send` et `hx-vals` (uniquement un court script JS pour copier le lien du salon).
- **Un consumer par joueur** (`main/consumers.py`) : il vérifie avec le moteur (`main/salleDeJeu/jeu.py`, fonctions `coups_max` et `tour_joueur`) que le coup est permis et que c'est bien son tour, puis renvoie le HTML du damier (`zone_jeu.html`), que HTMX remplace dans la page.
- **La channel layer prévient chaque consumer** : après un coup ou l'arrivée du joueur 2, `group_send` appelle `maj_salon` dans le consumer de chaque joueur. Celui dont c'est le tour reçoit ses pions cliquables, l'autre reçoit « C'est au tour de l'adversaire... » sans aucun bouton.
- **Cache Redis** : la partie est transcrite en JSON dans le cache, lu à chaque clic ; on écrit toujours d'abord dans PostgreSQL puis dans le cache. Redis relie aussi les workers de gunicorn (channel layer). En local, sans `REDIS_HOST`, le cache et la channel layer sont en mémoire.
- **daphne** dans `INSTALLED_APPS` pour que `runserver` gère les WebSocket en local ; en production c'est gunicorn avec des workers uvicorn, derrière nginx.
- **Le token du salon** vient de `secrets.token_urlsafe` : impossible à deviner.




# Règles choisies

Règles du Jeu de Dames

Règle générale
Le jeu se pratique sur un damier de 10 cases sur 10, orienté avec une case foncée en bas à gauche. Chaque joueur possède 20 pions, placés sur les cases foncées des 4 premières rangées.
Les joueurs jouent chacun leur tour. Les blancs commencent toujours. 
Le but du jeu est de capturer tous les pions adverses. Si un joueur ne peut plus bouger, même s'il lui reste des pions, il perd la partie. Chaque pion peut se déplacer d'une case vers l'avant en diagonale. Un pion arrivant sur la dernière rangée et s'y arrêtant est promu en « dame ». Il est alors doublé (on pose dessus un deuxième pion de sa couleur). La dame se déplace sur une même diagonale d'autant de cases qu'elle le désire, en avant et en arrière.

La prise par un pion
Un pion peut en prendre un autre en sautant par dessus le pion adverse pour se rendre sur la case vide située derrière celui-ci. Le pion sauté est retiré du jeu. La prise peut également s'effectuer en arrière. La prise est obligatoire. Si, après avoir pris un premier pion, vous vous retrouvez de nouveau en position de prise, vous devez continuer, jusqu'à ce que cela ne soit plus possible. Les pions doivent être enlevés à la fin de la prise et non pas un par un au fur et à mesure.

La prise majoritaire
Lorsque plusieurs prises sont possibles, il faut toujours prendre du côté du plus grand nombre de pièces. Cela signifie que si on peut prendre une dame ou deux pions, il faut prendre les deux pions.

La prise par la dame
Puisque la dame a une plus grande marge de manœuvre, elle a aussi de plus grandes possibilités pour les prises. La dame doit prendre tout pion situé sur sa diagonale (s'il y a une case libre derrière) et doit changer de direction à chaque fois qu'une  nouvelle prise est possible. On ne peut passer qu'une seule fois sur un même pion. En revanche, on peut passer deux fois sur la même case.
