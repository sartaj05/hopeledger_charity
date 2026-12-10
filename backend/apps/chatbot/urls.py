from django.urls import path

from .views import ChatbotAskAPIView


app_name = "chatbot"

urlpatterns = [
    path("ask/", ChatbotAskAPIView.as_view(), name="ask"),
]
