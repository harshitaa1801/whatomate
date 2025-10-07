from django.db import models
from django.contrib.auth.models import User

# Create your models here.
class UserChatData(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    json_data = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
    chat_name = models.CharField(max_length=100)

    def __str__(self):
        return f'{self.user.username} - {self.chat_name}'
    
    class Meta:
        verbose_name_plural = "User Chat Data"