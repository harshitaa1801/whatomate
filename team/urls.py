from django.urls import path
from . import views

urlpatterns = [
    # Organisation CRUD
    path('organisation/', views.OrganisationView.as_view(), name='organisation_list_create'),
    path('organisation/<int:organisation_id>/', views.OrganisationDetailView.as_view(), name='organisation_detail'),

    # Organisation Members
    path('organisation/<int:organisation_id>/members/', views.OrganisationMemberView.as_view(), name='organisation_members'),
    path('organisation/<int:organisation_id>/members/<int:user_id>/', views.OrganisationMemberView.as_view(), name='organisation_member_detail'),
    path('organisation/<int:organisation_id>/leave/', views.LeaveOrganisationView.as_view(), name='leave_organisation'),

    # Invitations
    path('organisation/<int:organisation_id>/invitations/', views.OrganisationInvitationView.as_view(), name='organisation_invitations'),
    path('organisation/<int:organisation_id>/invitations/<int:invitation_id>/', views.OrganisationInvitationView.as_view(), name='organisation_invitation_detail'),
    path('invitation/<uuid:token>/validate/', views.ValidateInvitationView.as_view(), name='validate_invitation'),
    path('invitation/<uuid:token>/accept/', views.AcceptInvitationView.as_view(), name='accept_invitation'),
]
