import jwt
from datetime import datetime, timedelta
from django.conf import settings

from team.models import Organisation, OrganisationMember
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
        from team.models import OrganisationInvitation, OrganisationMember
        from django.db import transaction

        form = SignUpForm(request.data)
        invitation_token = request.data.get('invitation_token')
        organisation_joined = None

        if form.is_valid():
            with transaction.atomic():
                user = form.save()
                RegistrationType(user=user, registration_type='Email').save()

                # Handle invitation token if provided
                if invitation_token:
                    try:
                        invitation = OrganisationInvitation.objects.select_related('organisation').get(token=invitation_token)

                        # Validate invitation
                        if invitation.status == 'pending' and invitation.expires_at > timezone.now():
                            
                            if invitation.email and invitation.email != user.email:
                                return Response({'message': 'Invitation email does not match registered email.'}, status=status.HTTP_400_BAD_REQUEST)

                            # Create organisation member
                            OrganisationMember.objects.create(
                                organisation=invitation.organisation,
                                user=user,
                                role=invitation.role,
                                invited_by=invitation.invited_by
                            )
                            profile, created = Profile.objects.get_or_create(user=user)
                            profile.is_onboarded = True
                            profile.save()

                            # Update invitation
                            invitation.status = 'accepted'
                            invitation.accepted_by = user
                            invitation.accepted_at = timezone.now()
                            invitation.save()

                            organisation_joined = {
                                'id': invitation.organisation.id,
                                'name': invitation.organisation.name,
                                'role': invitation.role
                            }
                    except OrganisationInvitation.DoesNotExist:
                        pass  # Invalid token, ignore and continue with registration

                # Generate JWT tokens
                refresh = RefreshToken.for_user(user)
                access_token = str(refresh.access_token)
                refresh_token = str(refresh)

                log_token = TokenLogs(access_token=access_token, user=user, refresh_token=refresh_token, created_at=timezone.now())
                log_token.save()

                response_data = {
                    'message': 'Registration success',
                    'access_token': access_token,
                    'refresh_token': refresh_token
                }

                if organisation_joined:
                    response_data['organisation_joined'] = organisation_joined

                return Response(response_data, status=status.HTTP_201_CREATED)

        return Response({'message': 'Registration failed', 'details': form.errors}, status=status.HTTP_400_BAD_REQUEST)


@permission_classes([AllowAny])
class LoginView(APIView):
    def post(self, request, *args, **kwargs):
        from team.models import OrganisationInvitation, OrganisationMember
        from django.db import transaction

        username = request.data.get('username')
        password = request.data.get('password')
        invitation_token = request.data.get('invitation_token')
        organisation_joined = None

        # Check if the user exists
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            return Response({'message': 'User does not exist'}, status=status.HTTP_404_NOT_FOUND)

        # User exists, now try to authenticate
        user = authenticate(request, username=username, password=password)

        if user is not None:
            with transaction.atomic():
                # Handle invitation token if provided
                if invitation_token:
                    try:
                        invitation = OrganisationInvitation.objects.select_related('organisation').get(token=invitation_token)

                        # Validate invitation
                        if invitation.status == 'pending' and invitation.expires_at > timezone.now():
                            if invitation.email and invitation.email != user.email:
                                return Response({'message': 'Invitation email does not match registered email.'}, status=status.HTTP_400_BAD_REQUEST)

                            # Check if user is not already a member
                            if not OrganisationMember.objects.filter(
                                organisation=invitation.organisation,
                                user=user,
                                is_active=True
                            ).exists():
                                # Create organisation member
                                OrganisationMember.objects.create(
                                    organisation=invitation.organisation,
                                    user=user,
                                    role=invitation.role,
                                    invited_by=invitation.invited_by
                                )

                                profile, created = Profile.objects.get_or_create(user=user)
                                if not profile.is_onboarded:
                                    profile.is_onboarded = True
                                    profile.save()

                                # Update invitation
                                invitation.status = 'accepted'
                                invitation.accepted_by = user
                                invitation.accepted_at = timezone.now()
                                invitation.save()

                                organisation_joined = {
                                    'id': invitation.organisation.id,
                                    'name': invitation.organisation.name,
                                    'role': invitation.role
                                }
                    except OrganisationInvitation.DoesNotExist:
                        pass  # Invalid token, ignore and continue with login

                # Authentication successful, generate tokens
                refresh = RefreshToken.for_user(user)
                access_token = str(refresh.access_token)
                refresh_token = str(refresh)

                log_token = TokenLogs(access_token=access_token, user=user, refresh_token=refresh_token, created_at=timezone.now())
                log_token.save()

                response_data = {
                    'message': 'Login Successful',
                    'access_token': access_token,
                    'refresh_token': refresh_token
                }

                if organisation_joined:
                    response_data['organisation_joined'] = organisation_joined

                return Response(response_data, status=status.HTTP_200_OK)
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
        from team.models import OrganisationInvitation, OrganisationMember
        from django.db import transaction

        try:
            token_id = request.data.get('credential')
            invitation_token = request.data.get('invitation_token')
            organisation_joined = None

            idinfo = id_token.verify_oauth2_token(token_id, grequests.Request())
            email = idinfo['email']
            first_name = idinfo['given_name']
            last_name = idinfo['family_name']
            
            with transaction.atomic():
                # Check if user exists or create new user
                try:
                    user = User.objects.get(username=email)
                    is_new_user = False
                except User.DoesNotExist:
                    user = User.objects.create(username=email, email=email, first_name=first_name, last_name=last_name)
                    RegistrationType(user=user, registration_type='Gmail').save()
                    is_new_user = True

                # Handle invitation token if provided
                if invitation_token:
                    try:
                        invitation = OrganisationInvitation.objects.select_related('organisation').get(token=invitation_token)

                        # Validate invitation
                        if invitation.status == 'pending' and invitation.expires_at > timezone.now():
                            if invitation.email and invitation.email != user.email:
                                return Response({'message': 'Invitation email does not match Google account email.'}, status=status.HTTP_400_BAD_REQUEST)

                            # Check if user is not already a member (for existing users)
                            if not OrganisationMember.objects.filter(
                                organisation=invitation.organisation,
                                user=user,
                                is_active=True
                            ).exists():
                                # Create organisation member
                                OrganisationMember.objects.create(
                                    organisation=invitation.organisation,
                                    user=user,
                                    role=invitation.role,
                                    invited_by=invitation.invited_by
                                )

                                profile, created = Profile.objects.get_or_create(user=user)
                                if not profile.is_onboarded:
                                    profile.is_onboarded = True
                                    profile.save()

                                # Update invitation
                                invitation.status = 'accepted'
                                invitation.accepted_by = user
                                invitation.accepted_at = timezone.now()
                                invitation.save()

                                organisation_joined = {
                                    'id': invitation.organisation.id,
                                    'name': invitation.organisation.name,
                                    'role': invitation.role
                                }
                    except OrganisationInvitation.DoesNotExist:
                        pass  # Invalid token, ignore and continue with Google login

                # Generate JWT tokens
                refresh = RefreshToken.for_user(user)
                access_token = str(refresh.access_token)
                refresh_token = str(refresh)
            
                log_token = TokenLogs(access_token=access_token, user=user, refresh_token=refresh_token, created_at=timezone.now())
                log_token.save()

                response_data = {
                    'message': 'Login Successful',
                    'access_token': access_token,
                    'refresh_token': refresh_token
                }

                if organisation_joined:
                    response_data['organisation_joined'] = organisation_joined

                return Response(response_data, status=status.HTTP_200_OK)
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
                'is_onboarded': profile.is_onboarded            
                }
        except Exception as e:
            profile_data = {}

        user_data = {
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'organisation': [
                {
                    'id': member.organisation.id,
                    'name': member.organisation.name,
                    'role': member.role
                }
                for member in user.organisation_memberships.filter(is_active=True)
            ],
            'is_onboarded': profile_data.get('is_onboarded', False)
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
        profile.is_onboarded = True

        profile.save()

        if data.get('organisation_name'):
            try:
                organisation = Organisation.objects.create(
                    name=data.get('organisation_name'),
                    created_by=user
                )
            except Exception as e:
                return Response({'error': 'Organisation with this name already exists for this user.'}, status=status.HTTP_400_BAD_REQUEST)

            OrganisationMember.objects.create(
                organisation=organisation,
                user=user,
                role='admin',
            )

        return Response({'message': 'Profile updated successfully'}, status=status.HTTP_200_OK)