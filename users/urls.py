from django.urls import path
from . import views

urlpatterns = [
    path('register/',views.RegisterView.as_view(), name='register'),
    path('authcheck/',views.MySecuredView.as_view(), name='authcheck'),
    path('login/',views.LoginView.as_view(), name='login'),
    path('logout/',views.LogoutView.as_view(), name='logout'),
    path('refresh_token/',views.RefreshTokenView.as_view(), name='refresh_token'),
    path('google-login-internal/',views.GoogleLoginView.as_view(), name='google-login-internal'),
    path('third-party-integration/',views.ThirdPartyIntegrationView.as_view(), name='third-party-integration'),

    path('profile/',views.ProfileView.as_view(), name='profile'),
]