import json

from django.core.cache import cache

from .models import salleDeJeu


def cle_cache(token):
    return "partie_" + token


def salon_vers_partie(le_salon):

    partie = {}
    partie["token"] = le_salon.token
    partie["joueur1"] = le_salon.user1Pseudo
    partie["joueur2"] = le_salon.user2Pseudo
    partie["plateau"] = le_salon.plateau
    partie["tour"] = le_salon.tour
    partie["active"] = le_salon.active
    partie["gagnant"] = le_salon.gagnant
    return partie


def lire_partie(token):

    # on cherche dabord dans le cache sinon dans postgre, puis après on remplit le cache
    texte = cache.get(cle_cache(token))
    if texte != None:
        return json.loads(texte)
    le_salon = salleDeJeu.objects.filter(token=token).first()
    if le_salon == None:
        return None
    partie = salon_vers_partie(le_salon)
    cache.set(cle_cache(token), json.dumps(partie), 3000)
    return partie


def enregistrer_partie(partie):

    # toujours la base d'abord (la vraie sauvegarde), le cache après
    le_salon = salleDeJeu.objects.get(token=partie["token"])
    le_salon.plateau = partie["plateau"]
    le_salon.tour = partie["tour"]
    le_salon.active = partie["active"]
    le_salon.gagnant = partie["gagnant"]
    le_salon.save()

    cache.set(cle_cache(partie["token"]), json.dumps(partie), 3000)


def oublier_partie(token):

    cache.delete(cle_cache(token))


def statut_partie(partie):

    if partie["active"] == False:
        return "finie"
    if partie["joueur2"] == "":
        return "attente"
    return "en_cours"
