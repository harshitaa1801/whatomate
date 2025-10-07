from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('users/', include('users.urls')),
    path('v1/', include('chat_data.urls')),
    path('api/', include('whatsapp.urls')),
    path('org/', include('ticket_service.urls')),
    path('healthcheck/', include('healthcheck.urls'))
]
