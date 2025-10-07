from django.contrib import admin
from .models import TokenLogs, RegistrationType

# Register your models here.
admin.site.register(TokenLogs)
admin.site.register(RegistrationType)
