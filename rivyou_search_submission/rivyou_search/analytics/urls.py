from django.urls import path
from analytics.views import MySearchHistoryView

urlpatterns = [
    path("history", MySearchHistoryView.as_view(), name="search-history"),
]
