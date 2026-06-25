from django.db import models
from django.conf import settings


class SearchLog(models.Model):
    """
    One row per search request. Kept deliberately simple (sync write) -
    the problem statement mentions Celery/Redis for async logging, but
    for the volume here a direct write is fine and one less moving part
    to deploy. Easy to swap for a Celery task later if it ever needs to
    scale (queue search_logged.delay(...) instead of .create()).
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="search_logs")
    query = models.CharField(max_length=255)
    result_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} searched '{self.query}' ({self.result_count} results)"
