from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('users/', include('users.urls')),
    path('api/', include('whatsapp.urls')),
    path('healthcheck/', include('healthcheck.urls')),
    path('team/', include('team.urls')),
]
