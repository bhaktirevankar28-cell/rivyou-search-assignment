from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework import serializers

from analytics.models import SearchLog


class SearchLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = SearchLog
        fields = ["id", "query", "result_count", "created_at"]


class MySearchHistoryView(ListAPIView):
    """GET /api/analytics/history - a user's own past searches, newest first."""
    serializer_class = SearchLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return SearchLog.objects.filter(user=self.request.user)
