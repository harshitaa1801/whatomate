from django.urls import path
from . import views

urlpatterns = [
    path('status/',views.healthcheck.as_view(), name='healthcheck')
]