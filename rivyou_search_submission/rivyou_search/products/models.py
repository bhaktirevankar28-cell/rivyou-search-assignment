from django.db import models


class Product(models.Model):
    """
    A single catalog item. Tags are stored as a comma separated string
    in the DB (keeps the CSV import simple) but everywhere else in the
    code we treat them as a list - see `tag_list` below.
    """

    product_name = models.CharField(max_length=255)
    product_description = models.TextField(blank=True)
    category = models.CharField(max_length=100, db_index=True)
    tags = models.CharField(max_length=500, blank=True, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']
        indexes = [
            models.Index(fields=['category']),
            models.Index(fields=['tags']),
        ]

    def __str__(self):
        return f"{self.product_name} ({self.category})"

    @property
    def tag_list(self):
        if not self.tags:
            return []
        return [t.strip().lower() for t in self.tags.split(',') if t.strip()]
