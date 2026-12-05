from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render

from .cache_partie import lire_partie, oublier_partie
from .damier import contexte_zone
from .models import salleDeJeu
from .salleDeJeu import jeu


from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

def accueil(request):
    if request.user.is_authenticated:
        return redirect("salon")
    erreur = ""

    if request.method == "POST":
        pseudo = request.POST.get("pseudo")
        mdp = request.POST.get("mdp")

        utilisateur = authenticate(request, username=pseudo, password=mdp)
        if utilisateur != None:
            login(request, utilisateur)
            return redirect("salon")
        else:
            erreur = "Pseudo ou mot de passe incorrect"
    return render(request, "accueil.html", {"erreur": erreur})


def prevenir_la_room(token):
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)('room_' + token, {'type': 'maj_room'})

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
            utilisateur = User.objects.create_user(username=pseudo, password=mdp)
            login(request, utilisateur)
            return redirect("salon")
    return render(request, "inscription.html", {"erreur": erreur})


def deconnexion(request):
    if request.method == "POST":
        logout(request)
    return redirect("accueil")


@login_required
def salon(request):
    return render(request, "salon.html")


@login_required
def creer_room(request):
    if request.method == "POST":
        nouvelle_room = salleDeJeu()
        nouvelle_room.user1Pseudo = request.user.username
        nouvelle_room.plateau = jeu.plateau_depart()
        nouvelle_room.save()
        return redirect("room", token=nouvelle_room.token)
    return redirect("salon")


@login_required
def room(request, token):
    la_room = get_object_or_404(salleDeJeu, token=token)
    pseudo = request.user.username
    if la_room.user1Pseudo != pseudo and la_room.isFull() == False:
        la_room.user2Pseudo = pseudo
        la_room.save()
        
        oublier_partie(la_room.token)
        prevenir_la_room(la_room.token)

    if la_room.estJoueur(pseudo) == False:
        return render(
            request,
            "salon.html",
            {"erreur": "Cette room est déjà pleine (2 joueurs max)"},
        )
    if len(la_room.plateau) == 0:
        la_room.plateau = jeu.plateau_depart()
        la_room.save()
        oublier_partie(la_room.token)
    partie = lire_partie(la_room.token)

    lien = request.build_absolute_uri()

    contexte = contexte_zone(partie, pseudo, lien)
    contexte["room"] = la_room
    return render(request, "room.html", contexte)


@login_required
def rejoindre(request):
    if request.method == "POST":
        lien = request.POST.get("lien", "")

        morceaux = lien.strip().strip("/").split("/")
        token = morceaux[len(morceaux) - 1]
        if salleDeJeu.objects.filter(token=token).exists() == False:
            return render(
                request, "salon.html", {"erreur": "Ce lien n'est pas valide"}
            )
        return redirect("room", token=token)
    return redirect("salon")
