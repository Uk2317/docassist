from django.db import models


class Document(models.Model):
    owner = models.ForeignKey("auth.User", on_delete=models.CASCADE, null=True)
    name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)


class Chunk(models.Model):
    document = models.ForeignKey(
        Document, related_name="chunks", on_delete=models.CASCADE
    )
    content = models.TextField()
    page = models.IntegerField(null=True)
    position = models.IntegerField()


class Message(models.Model):
    document = models.ForeignKey(
        Document, related_name="messages", on_delete=models.CASCADE
    )
    question = models.TextField()
    answer = models.TextField()
    sources = models.JSONField(default=list)
    mode = models.CharField(max_length=32)
    created_at = models.DateTimeField(auto_now_add=True)


class DailyUsage(models.Model):
    owner = models.ForeignKey("auth.User", on_delete=models.CASCADE)
    day = models.DateField()
    requests = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "day"], name="unique_user_usage_day"
            )
        ]


class GlobalDailyUsage(models.Model):
    day = models.DateField(unique=True)
    requests = models.PositiveIntegerField(default=0)
