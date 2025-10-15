from rest_framework import permissions
from .models import OrganisationMember, Organisation
from whatsapp.models import Session_Data


class IsOrganisationAdmin(permissions.BasePermission):
    """
    Permission class to check if user is an admin in the organisation.
    """
    message = "You must be an admin of this organisation to perform this action."

    def has_permission(self, request, view):
        # Get organisation_id from URL kwargs
        organisation_id = view.kwargs.get('organisation_id')
        if not organisation_id:
            return False

        try:
            member = OrganisationMember.objects.get(
                organisation_id=organisation_id,
                user=request.user,
                is_active=True
            )
            return member.role == 'admin'
        except OrganisationMember.DoesNotExist:
            return False


class IsOrganisationMember(permissions.BasePermission):
    """
    Permission class to check if user is a member (any role) in the organisation.
    """
    message = "You must be a member of this organisation to access this resource."

    def has_permission(self, request, view):
        # Get organisation_id from URL kwargs
        organisation_id = view.kwargs.get('organisation_id')
        if not organisation_id:
            return False

        return OrganisationMember.objects.filter(
            organisation_id=organisation_id,
            user=request.user,
            is_active=True
        ).exists()


class CanAccessSession(permissions.BasePermission):
    """
    Permission class to check if user can access a specific session.
    Session can be accessed if:
    - Session belongs to user directly (legacy), OR
    - Session belongs to user's organisation, AND user is active member
    """
    message = "You do not have permission to access this session."

    def has_permission(self, request, view):
        # Get session_id from request data or query params
        session_id = request.data.get('sessionID') or request.data.get('session_id') or request.query_params.get('sessionID')

        if not session_id:
            return False

        try:
            session = Session_Data.objects.get(session_id=session_id)

            # Check if session belongs to user directly
            if session.user == request.user:
                return True

            # Check if session belongs to user's organisation
            if session.organisation:
                return OrganisationMember.objects.filter(
                    organisation=session.organisation,
                    user=request.user,
                    is_active=True
                ).exists()

            return False

        except Session_Data.DoesNotExist:
            return False
