from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.decorators import permission_classes
from django.utils import timezone
from django.db import transaction
from .models import Organisation, OrganisationMember, OrganisationInvitation
from .serializers import (
    OrganisationSerializer, OrganisationDetailSerializer,
    OrganisationMemberSerializer, OrganisationInvitationSerializer,
    OrganisationListSerializer
)
from .permissions import IsOrganisationAdmin, IsOrganisationMember

from django.contrib.auth.models import User

class OrganisationView(APIView):
    """
    Handles Organisation CRUD operations:
    - GET: List all organisations for the user
    - POST: Create a new organisation
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """List all organisations where user is a member"""
        try:
            memberships = OrganisationMember.objects.filter(
                user=request.user,
                is_active=True
            ).select_related('organisation')

            organisations_data = []
            for membership in memberships:
                org_data = OrganisationSerializer(membership.organisation, context={'request': request}).data
                org_data['user_role'] = membership.role
                organisations_data.append(org_data)

            serializer = OrganisationListSerializer(data={
                'organisations': organisations_data,
                'count': len(organisations_data)
            })
            serializer.is_valid(raise_exception=True)

            return Response({
                'success': True,
                'organisations': serializer.data['organisations'],
                'count': serializer.data['count']
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response(
                {'success': False, 'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def post(self, request):
        """Create a new organisation"""
        try:
            name = request.data.get('name')
            if not name:
                return Response(
                    {'success': False, 'error': 'Organisation name is required'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            with transaction.atomic():
                # Create organisation
                organisation = Organisation.objects.create(
                    name=name,
                    created_by=request.user
                )

                # Add creator as admin member
                OrganisationMember.objects.create(
                    organisation=organisation,
                    user=request.user,
                    role='admin',
                    invited_by=None
                )

            serializer = OrganisationDetailSerializer(organisation, context={'request': request})
            return Response({
                'success': True,
                'organisation': serializer.data
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response(
                {'success': False, 'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class OrganisationDetailView(APIView):
    """
    Handles individual Organisation operations:
    - GET: Get organisation details
    - PUT: Update organisation
    - DELETE: Delete organisation
    """

    def get_permissions(self):
        if self.request.method == 'GET':
            return [IsAuthenticated(), IsOrganisationMember()]
        elif self.request.method == 'PUT':
            return [IsAuthenticated(), IsOrganisationAdmin()]
        elif self.request.method == 'DELETE':
            return [IsAuthenticated()]
        return [IsAuthenticated()]

    def get(self, request, organisation_id):
        """Get organisation details"""
        try:
            organisation = Organisation.objects.get(id=organisation_id, is_active=True)
            serializer = OrganisationDetailSerializer(organisation, context={'request': request})

            # Get current user's role
            member = OrganisationMember.objects.get(
                organisation=organisation,
                user=request.user,
                is_active=True
            )

            response_data = serializer.data
            response_data['user_role'] = member.role

            return Response({
                'success': True,
                'organisation': response_data
            }, status=status.HTTP_200_OK)

        except Organisation.DoesNotExist:
            return Response(
                {'success': False, 'error': 'Organisation not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'success': False, 'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, organisation_id):
        """Update organisation"""
        try:
            organisation = Organisation.objects.get(id=organisation_id, is_active=True)
            name = request.data.get('name')

            if name:
                organisation.name = name
                organisation.save()

            serializer = OrganisationSerializer(organisation, context={'request': request})
            return Response({
                'success': True,
                'organisation': serializer.data
            }, status=status.HTTP_200_OK)

        except Organisation.DoesNotExist:
            return Response(
                {'success': False, 'error': 'Organisation not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'success': False, 'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, organisation_id):
        """Delete organisation (only creator can delete)"""
        try:
            organisation = Organisation.objects.get(id=organisation_id, is_active=True)

            # Only creator can delete
            if organisation.created_by != request.user:
                return Response(
                    {'success': False, 'error': 'Only the organisation creator can delete it'},
                    status=status.HTTP_403_FORBIDDEN
                )

            # Soft delete
            organisation.is_active = False
            organisation.save()

            # Deactivate all members
            OrganisationMember.objects.filter(organisation=organisation).update(is_active=False)

            return Response({
                'success': True,
                'message': 'Organisation deleted successfully'
            }, status=status.HTTP_200_OK)

        except Organisation.DoesNotExist:
            return Response(
                {'success': False, 'error': 'Organisation not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'success': False, 'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class OrganisationMemberView(APIView):
    """
    Handles Organisation Member operations:
    - GET: List all members
    - PUT: Update member role (admin only)
    - DELETE: Remove member (admin only)
    """

    def get_permissions(self):
        if self.request.method == 'GET':
            return [IsAuthenticated(), IsOrganisationMember()]
        else:
            return [IsAuthenticated(), IsOrganisationAdmin()]

    def get(self, request, organisation_id, user_id=None):
        """List all organisation members"""
        try:
            members = OrganisationMember.objects.filter(
                organisation_id=organisation_id,
                is_active=True
            ).select_related('user', 'invited_by', 'organisation')

            serializer = OrganisationMemberSerializer(members, many=True, context={'request': request})

            return Response({
                'success': True,
                'members': serializer.data,
                'count': len(serializer.data)
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response(
                {'success': False, 'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, organisation_id, user_id):
        """Update member role"""
        try:
            role = request.data.get('role')
            if role not in ['admin', 'member']:
                return Response(
                    {'success': False, 'error': 'Invalid role. Must be "admin" or "member"'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            member = OrganisationMember.objects.get(
                organisation_id=organisation_id,
                user_id=user_id,
                is_active=True
            )

            # Cannot demote self if only admin
            if member.user == request.user and role == 'member':
                admin_count = OrganisationMember.objects.filter(
                    organisation_id=organisation_id,
                    role='admin',
                    is_active=True
                ).count()
                if admin_count == 1:
                    return Response(
                        {'success': False, 'error': 'Cannot demote yourself. Assign another admin first.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            member.role = role
            member.save()

            serializer = OrganisationMemberSerializer(member, context={'request': request})
            return Response({
                'success': True,
                'member': serializer.data
            }, status=status.HTTP_200_OK)

        except OrganisationMember.DoesNotExist:
            return Response(
                {'success': False, 'error': 'Member not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'success': False, 'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, organisation_id, user_id):
        """Remove member from organisation"""
        try:
            organisation = Organisation.objects.get(id=organisation_id, is_active=True)
            member = OrganisationMember.objects.get(
                organisation_id=organisation_id,
                user_id=user_id,
                is_active=True
            )

            # Cannot remove creator
            if member.user == organisation.created_by:
                return Response(
                    {'success': False, 'error': 'Cannot remove organisation creator'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Cannot remove self if only admin
            if member.user == request.user:
                admin_count = OrganisationMember.objects.filter(
                    organisation_id=organisation_id,
                    role='admin',
                    is_active=True
                ).count()
                if admin_count == 1:
                    return Response(
                        {'success': False, 'error': 'Cannot remove yourself. Assign another admin first.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            member.is_active = False
            member.save()

            return Response({
                'success': True,
                'message': 'Member removed successfully'
            }, status=status.HTTP_200_OK)

        except Organisation.DoesNotExist:
            return Response(
                {'success': False, 'error': 'Organisation not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except OrganisationMember.DoesNotExist:
            return Response(
                {'success': False, 'error': 'Member not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'success': False, 'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class LeaveOrganisationView(APIView):
    """Allow user to leave an organisation"""
    permission_classes = [IsAuthenticated, IsOrganisationMember]

    def post(self, request, organisation_id):
        try:
            organisation = Organisation.objects.get(id=organisation_id, is_active=True)
            member = OrganisationMember.objects.get(
                organisation_id=organisation_id,
                user=request.user,
                is_active=True
            )

            # Cannot leave if creator
            if organisation.created_by == request.user:
                return Response(
                    {'success': False, 'error': 'Organisation creator cannot leave. Delete the organisation instead.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # If admin, check if there are other admins
            if member.role == 'admin':
                admin_count = OrganisationMember.objects.filter(
                    organisation_id=organisation_id,
                    role='admin',
                    is_active=True
                ).count()
                if admin_count == 1:
                    return Response(
                        {'success': False, 'error': 'You are the only admin. Assign another admin before leaving.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            member.is_active = False
            member.save()

            return Response({
                'success': True,
                'message': 'Successfully left the organisation'
            }, status=status.HTTP_200_OK)

        except Organisation.DoesNotExist:
            return Response(
                {'success': False, 'error': 'Organisation not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except OrganisationMember.DoesNotExist:
            return Response(
                {'success': False, 'error': 'You are not a member of this organisation'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'success': False, 'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class OrganisationInvitationView(APIView):
    """
    Handles Organisation Invitation operations:
    - GET: List all invitations for an organisation (admin only)
    - POST: Create new invitation (admin only)
    - DELETE: Cancel invitation (admin only)
    """

    def get_permissions(self):
        return [IsAuthenticated(), IsOrganisationAdmin()]

    def get(self, request, organisation_id, invitation_id=None):
        """List all invitations for the organisation"""
        try:
            invitations = OrganisationInvitation.objects.filter(
                organisation_id=organisation_id
            ).select_related('organisation', 'invited_by', 'accepted_by').order_by('-created_at')

            serializer = OrganisationInvitationSerializer(invitations, many=True, context={'request': request})

            return Response({
                'success': True,
                'invitations': serializer.data,
                'count': len(serializer.data)
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response(
                {'success': False, 'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def post(self, request, organisation_id):
        """Create new invitation"""
        try:
            role = request.data.get('role', 'member')
            email = request.data.get('email')  

            if not email:
                return Response(
                    {'success': False, 'error': 'Email is required to send an invitation'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if role not in ['admin', 'member']:
                return Response(
                    {'success': False, 'error': 'Invalid role. Must be "admin" or "member"'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if OrganisationMember.objects.filter(
                user__email=email,
                is_active=True
            ).exists():
                return Response(
                    {'success': False, 'error': 'User is already a member of another organisation'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            organisation = Organisation.objects.get(id=organisation_id, is_active=True)

            # Create invitation
            invitation = OrganisationInvitation.objects.create(
                organisation=organisation,
                invited_by=request.user,
                role=role,
                email=email
            )

            serializer = OrganisationInvitationSerializer(invitation, context={'request': request})

            return Response({
                'success': True,
                'invitation': serializer.data
            }, status=status.HTTP_201_CREATED)

        except Organisation.DoesNotExist:
            return Response(
                {'success': False, 'error': 'Organisation not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'success': False, 'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, organisation_id, invitation_id):
        """Cancel invitation"""
        try:
            invitation = OrganisationInvitation.objects.get(
                id=invitation_id,
                organisation_id=organisation_id
            )

            if invitation.status != 'pending':
                return Response(
                    {'success': False, 'error': f'Cannot cancel invitation with status: {invitation.status}'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            invitation.status = 'cancelled'
            invitation.save()

            return Response({
                'success': True,
                'message': 'Invitation cancelled successfully'
            }, status=status.HTTP_200_OK)

        except OrganisationInvitation.DoesNotExist:
            return Response(
                {'success': False, 'error': 'Invitation not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'success': False, 'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ValidateInvitationView(APIView):
    """Validate invitation token (public endpoint)"""
    permission_classes = [AllowAny]

    def get(self, request, token):
        try:
            invitation = OrganisationInvitation.objects.select_related('organisation', 'invited_by').get(token=token)

            # Check if already accepted
            if invitation.status == 'accepted':
                return Response({
                    'valid': False,
                    'error': 'Invitation already used'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Check if cancelled
            if invitation.status == 'cancelled':
                return Response({
                    'valid': False,
                    'error': 'Invitation cancelled'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Check if expired
            if invitation.expires_at < timezone.now():
                invitation.status = 'expired'
                invitation.save()
                return Response({
                    'valid': False,
                    'error': 'Invitation expired'
                }, status=status.HTTP_400_BAD_REQUEST)

            invited_user = User.objects.filter(email=invitation.email).first()

            return Response({
                'valid': True,
                'organisation_name': invitation.organisation.name,
                'role': invitation.role,
                'invited_by': invitation.invited_by.username,
                'email': invitation.email,
                'user_id': invited_user.id if invited_user else None,
                'expires_at': invitation.expires_at
            }, status=status.HTTP_200_OK)

        except OrganisationInvitation.DoesNotExist:
            return Response({
                'valid': False,
                'error': 'Invalid invitation'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'valid': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AcceptInvitationView(APIView):
    """Accept invitation for logged-in users"""
    permission_classes = [IsAuthenticated]

    def post(self, request, token):
        try:
            invitation = OrganisationInvitation.objects.select_related('organisation').get(token=token)

            # Validate invitation
            if invitation.status != 'pending':
                return Response({
                    'success': False,
                    'error': f'Invitation is {invitation.status}'
                }, status=status.HTTP_400_BAD_REQUEST)

            if invitation.expires_at < timezone.now():
                invitation.status = 'expired'
                invitation.save()
                return Response({
                    'success': False,
                    'error': 'Invitation expired'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Check if user is already a member
            if OrganisationMember.objects.filter(
                organisation=invitation.organisation,
                user=request.user,
                is_active=True
            ).exists():
                return Response({
                    'success': False,
                    'error': 'You are already a member of this organisation'
                }, status=status.HTTP_400_BAD_REQUEST)

            with transaction.atomic():
                # Create member
                OrganisationMember.objects.create(
                    organisation=invitation.organisation,
                    user=request.user,
                    role=invitation.role,
                    invited_by=invitation.invited_by
                )

                # Update invitation
                invitation.status = 'accepted'
                invitation.accepted_by = request.user
                invitation.accepted_at = timezone.now()
                invitation.save()

            return Response({
                'success': True,
                'organisation': {
                    'id': invitation.organisation.id,
                    'name': invitation.organisation.name,
                    'role': invitation.role
                }
            }, status=status.HTTP_200_OK)

        except OrganisationInvitation.DoesNotExist:
            return Response({
                'success': False,
                'error': 'Invalid invitation'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
