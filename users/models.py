from django.db import models
from django.contrib.auth.models import User
from whatsapp_chat_viewer_backend.settings import SIMPLE_JWT



class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    organisation_name = models.CharField(max_length=100, blank=True, null=True)
    profile_picture = models.ImageField(upload_to='profile_pictures/', blank=True, null=True)

    def __str__(self):
        return self.user.username


class TokenLogs(models.Model):
    access_token = models.TextField()
    refresh_token = models.TextField()
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    expiration_date = models.DateTimeField()

    # To view instances in the Django admin interface
    def __str__(self):
        return f'{self.access_token} - {self.username}'
    
    def save(self, *args, **kwargs):
        # Set the expiration_date based on ACCESS_TOKEN_LIFETIME setting
        self.expiration_date = self.created_at + SIMPLE_JWT['ACCESS_TOKEN_LIFETIME']
        super().save(*args, **kwargs)

    class Meta:
        verbose_name_plural = "Token Logs"


class RegistrationType(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True)
    registration_type = models.CharField(max_length=5)
    
    def __str__(self):
        return f'{self.user.username} - {self.registration_type}'
    class Meta:
        verbose_name_plural = "Registration Type"