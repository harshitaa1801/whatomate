import jwt
from datetime import datetime, timedelta
from django.conf import settings
from .forms import SignUpForm
from django.contrib.auth import get_user_model, authenticate
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.decorators import permission_classes
from .models import Profile, TokenLogs, RegistrationType
from django.utils import timezone
from google.oauth2 import id_token
from google.auth.transport import requests as grequests
from rest_framework_simplejwt.tokens import AccessToken


User = get_user_model()

@permission_classes([AllowAny])
class RegisterView(APIView):
    def post(self, request, *args, **kwargs):
        form = SignUpForm(request.data)
        if form.is_valid():
            user = form.save()
            RegistrationType(user=user,registration_type='Email').save()

            # Generate JWT tokens
            refresh = RefreshToken.for_user(user)
            access_token = str(refresh.access_token)
            refresh_token = str(refresh)

            log_token = TokenLogs(access_token=access_token, user=user, refresh_token=refresh_token, created_at=timezone.now())
            log_token.save()
            return Response(
                {'message': 'Registration success', 'access_token': access_token, 'refresh_token': refresh_token},
                status=status.HTTP_201_CREATED
            )

        return Response({'message': 'Registration failed', 'details': form.errors}, status=status.HTTP_400_BAD_REQUEST)


@permission_classes([AllowAny])
class LoginView(APIView):
    def post(self, request, *args, **kwargs):
        username = request.data.get('username')
        password = request.data.get('password')

        # Check if the user exists
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            return Response({'message': 'User does not exist'}, status=status.HTTP_404_NOT_FOUND)
        
        # User exists, now try to authenticate
        user = authenticate(request, username=username, password=password)

        if user is not None:
            # Authentication successful, generate tokens
            refresh = RefreshToken.for_user(user)
            access_token = str(refresh.access_token)
            refresh_token = str(refresh)

            log_token = TokenLogs(access_token=access_token, user=user, refresh_token=refresh_token, created_at=timezone.now())
            log_token.save()

            return Response(
                {'message': 'Login Successful', 'access_token': access_token, 'refresh_token': refresh_token},
                status=status.HTTP_200_OK
            )
        else:
            return Response({'message': 'Invalid Credentials'}, status=status.HTTP_401_UNAUTHORIZED)


@permission_classes([AllowAny])
class LogoutView(APIView):

    def post(self, request, *args, **kwargs):
        try:
            refresh_token = request.data.get('refresh_token')

            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({'message': 'Logout Successful'}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'message': 'Error while logout', 'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

@permission_classes([AllowAny])
class RefreshTokenView(APIView):
    def post(self, request, *args, **kwargs):
        try:
            # Get the refresh token from the request data
            refresh_token = request.data.get('refresh_token')

            refresh_token_object = RefreshToken(refresh_token)
            user_id = refresh_token_object.get('user_id')

            # Generate a new access token using the refresh token
            new_access_token = RefreshToken(refresh_token).access_token

            user = User.objects.get(id=user_id)
            log_token = TokenLogs(access_token=new_access_token, user=user, refresh_token=refresh_token, created_at=timezone.now())
            log_token.save()

            return Response({'access_token': str(new_access_token)}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
              
class MySecuredView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        return Response({'message': 'Authenticated successfully!'})

@permission_classes([AllowAny])
class GoogleLoginView(APIView):
    def post(self, request, *args, **kwargs):
        try:
            token_id = request.data.get('credential')
            idinfo = id_token.verify_oauth2_token(token_id, grequests.Request())
            email = idinfo['email']
            first_name = idinfo['given_name']
            last_name = idinfo['family_name']
            try:
                user = User.objects.get(username=email)
            except User.DoesNotExist:
                user = User.objects.create(username=email, email=email, first_name=first_name, last_name=last_name)
                RegistrationType(user=user,registration_type='Gmail').save()

            refresh = RefreshToken.for_user(user)
            access_token = str(refresh.access_token)
            refresh_token = str(refresh)
        
            log_token = TokenLogs(access_token=access_token, user=user, refresh_token=refresh_token, created_at=timezone.now())
            log_token.save()

            return Response(
                {'message': 'Login Successful', 'access_token': access_token, 'refresh_token': refresh_token},
                status=status.HTTP_200_OK
            )
        except Exception as e:
            print(e)
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@permission_classes([AllowAny])
class ThirdPartyIntegrationView(APIView):
    def post(self, request, *args, **kwargs):
        email = request.data.get('email')

        if not email:
            return Response({'error': 'Email is required'}, status=status.HTTP_400_BAD_REQUEST)

        # Check if the user exists or create a new user
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            # If user does not exist, create one
            user = User.objects.create(username=email, email=email)
            RegistrationType(user=user, registration_type='EmailOnly').save()

        # Generate a new access token using the AccessToken class from SimpleJWT
        access_token = AccessToken.for_user(user)

        # Extend the expiration time to 10 years
        access_token.set_exp(lifetime=timedelta(days=365 * 10))

        # Convert token to string for response
        access_token_str = str(access_token)

        # Log the token generation
        log_token = TokenLogs(access_token=access_token_str, user=user, refresh_token='', created_at=timezone.now())
        log_token.save()

        return Response(
            {
                'message': 'Token generated successfully',
                'access_token': access_token_str
            },
            status=status.HTTP_200_OK
        )


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        user = request.user
        try:
            profile = user.profile  # Assuming a OneToOne relationship named 'profile'
            profile_data = {
                'phone_number': profile.phone_number,
                'organisation_name': profile.organisation_name,
            }
        except Exception as e:
            profile_data = {}

        user_data = {
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
        }
        
        user_data.update(profile_data)

        return Response(user_data, status=status.HTTP_200_OK)
    
    def post(self, request, *args, **kwargs):
        user = request.user
        data = request.data

        # Update user fields
        # Not needed right now
        # user.first_name = data.get('first_name', user.first_name)
        # user.last_name = data.get('last_name', user.last_name)
        # user.save()

        # Update or create profile fields
        profile, created = Profile.objects.get_or_create(user=user)
        profile.phone_number = data.get('phone_number', profile.phone_number)
        profile.organisation_name = data.get('organisation_name', profile.organisation_name)

        profile.save()

        return Response({'message': 'Profile updated successfully'}, status=status.HTTP_200_OK)