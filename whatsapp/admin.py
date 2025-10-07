from django.contrib import admin
from .models import Session_Data

# Register your models here.

class UserMetaDataAdmin(admin.ModelAdmin):
    list_display = ['id', 'user_id', 'session_id','is_active','created_at','updated_at']
    search_fields = ['session_id','user_id']
    
    list_filter = ['is_active']
    ordering = ('user_id','is_active')


admin.site.register(Session_Data,UserMetaDataAdmin)