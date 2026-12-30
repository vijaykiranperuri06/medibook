from django.urls import path

from .views import AssistantChatView, AssistantConfigView

urlpatterns = [
    path("assistant/config/", AssistantConfigView.as_view()),
    path("assistant/chat/", AssistantChatView.as_view()),
]
