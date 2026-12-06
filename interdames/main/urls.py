from django.urls import path

from . import views

urlpatterns = [
    path("", views.accueil, name="accueil"),
    path("inscription/", views.inscription, name="inscription"),
    path("deconnexion/", views.deconnexion, name="deconnexion"),
    path("lobby/", views.lobby, name="lobby"),
    path("salon/creer/", views.creer_salon, name="creer_salon"),
    path("salon/rejoindre/", views.rejoindre, name="rejoindre"),
    path("salon/<str:token>/", views.salon, name="salon"),
]
