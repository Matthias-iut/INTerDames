from django.contrib import admin
from .models import salleDeJeu
from .cache_partie import oublier_partie




class SalleDeJeuAdmin(admin.ModelAdmin):
    list_display = ['token', 'user1Pseudo', 'user2Pseudo', 'active', 'tour', 'gagnant', 'dateCreation']
    list_filter = ['active']
    
    
    search_fields = ['user1Pseudo', 'user2Pseudo']

    def save_model(self, requete, objet, formulaire, modification):
        
        super().save_model(requete, objet, formulaire, modification)
        
        oublier_partie(objet.token)




admin.site.register(salleDeJeu, SalleDeJeuAdmin)