from django.urls import path

from .views import FollowListView, ToggleFollowView

urlpatterns = [
    path("follows/", FollowListView.as_view(), name="follows"),
    path("follows/toggle/", ToggleFollowView.as_view(), name="follow-toggle"),
]
