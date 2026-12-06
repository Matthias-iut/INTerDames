from django.urls import path

from . import consumers

websocket_urlpatterns = [
    path("ws/salon/<str:token>/", consumers.SalonConsumer.as_asgi()),
]
