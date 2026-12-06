from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render

from .cache_partie import lire_partie, oublier_partie
from .damier import contexte_zone
from .models import salleDeJeu
from .salleDeJeu import jeu


def accueil(request):
    if request.user.is_authenticated:
        return redirect("lobby")
    erreur = ""

    if request.method == "POST":
        pseudo = request.POST.get("pseudo")
        mdp = request.POST.get("mdp")

        utilisateur = authenticate(request, username=pseudo, password=mdp)
        if utilisateur != None:
            login(request, utilisateur)
            return redirect("lobby")
        else:
            erreur = "Pseudo ou mot de passe incorrect"
    return render(request, "accueil.html", {"erreur": erreur})


def prevenir_le_salon(token):

    # Depuis chaquevue le channel-layer appelle maj_salon dans le consumer de chaque joueur
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)("salon_" + token, {"type": "maj_salon"})


def inscription(request):
    erreur = ""
    if request.method == "POST":
        pseudo = request.POST.get("pseudo", "")
        mdp = request.POST.get("mdp", "")
        mdp2 = request.POST.get("mdp2", "")
        if pseudo == "":
            erreur = "Il faut mettre un pseudo"
        elif len(pseudo) > 10:
            erreur = "Le pseudo doit faire 10 caractères maximum"
        elif User.objects.filter(username=pseudo).exists():
            erreur = "Ce pseudo est déjà pris"
        elif mdp == "":
            erreur = "Il faut mettre un mot de passe"
        elif mdp != mdp2:
            erreur = "Les deux mots de passe ne sont pas pareils"
        else:
            utilisateur = User.objects.create_user(
                username=pseudo, password=mdp
            )  # create_user enregistre le mot de passe chiffré
            login(request, utilisateur)
            return redirect("lobby")
    return render(request, "inscription.html", {"erreur": erreur})


def deconnexion(request):
    if request.method == "POST":
        logout(request)
    return redirect("accueil")


@login_required
def lobby(request):
    return render(request, "lobby.html")


@login_required
def creer_salon(request):
    if request.method == "POST":
        nouveau_salon = salleDeJeu()
        nouveau_salon.user1Pseudo = request.user.username
        nouveau_salon.plateau = jeu.plateau_depart()
        nouveau_salon.save()
        return redirect("salon", token=nouveau_salon.token)
    return redirect("lobby")


@login_required
def salon(request, token):
    le_salon = get_object_or_404(salleDeJeu, token=token)
    pseudo = request.user.username
    if le_salon.user1Pseudo != pseudo and le_salon.isFull() == False:
        le_salon.user2Pseudo = pseudo
        le_salon.save()

        # on vide le cache du salon, puis on prévient le joueur1
        oublier_partie(le_salon.token)
        prevenir_le_salon(le_salon.token)

    if le_salon.estJoueur(pseudo) == False:
        return render(
            request,
            "lobby.html",
            {"erreur": "Ce salon est déjà plein (2 joueurs max)"},
        )
    if len(le_salon.plateau) == 0:
        le_salon.plateau = jeu.plateau_depart()
        le_salon.save()
        oublier_partie(le_salon.token)
    partie = lire_partie(le_salon.token)

    lien = request.build_absolute_uri()

    contexte = contexte_zone(partie, pseudo, lien)
    return render(request, "salon.html", contexte)


@login_required
def rejoindre(request):
    if request.method == "POST":
        lien = request.POST.get("lien", "")

        morceaux = lien.strip().strip("/").split("/")
        # Comme le lien finit par salon/<token> le dernier morceau est letoken
        token = morceaux[len(morceaux) - 1]
        if salleDeJeu.objects.filter(token=token).exists() == False:
            return render(request, "lobby.html", {"erreur": "Ce lien n'est pas valide"})
        return redirect("salon", token=token)
    return redirect("lobby")
