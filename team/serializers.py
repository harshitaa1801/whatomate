from rest_framework import serializers
from .models import Organisation, OrganisationMember, OrganisationInvitation
from django.contrib.auth.models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']


class OrganisationSerializer(serializers.ModelSerializer):
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)

    class Meta:
        model = Organisation
        fields = ['id', 'name', 'created_by', 'created_by_username', 'created_at', 'updated_at', 'is_active']
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']


class OrganisationMemberSerializer(serializers.ModelSerializer):
    user_info = UserSerializer(source='user', read_only=True)
    invited_by_username = serializers.CharField(source='invited_by.username', read_only=True)
    organisation_name = serializers.CharField(source='organisation.name', read_only=True)

    class Meta:
        model = OrganisationMember
        fields = ['id', 'organisation', 'organisation_name', 'user', 'user_info', 'role', 'invited_by', 'invited_by_username', 'joined_at', 'is_active']
        read_only_fields = ['id', 'joined_at']


class OrganisationDetailSerializer(serializers.ModelSerializer):
    members = OrganisationMemberSerializer(many=True, read_only=True)
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)

    class Meta:
        model = Organisation
        fields = ['id', 'name', 'created_by', 'created_by_username', 'created_at', 'updated_at', 'is_active', 'members']


class OrganisationInvitationSerializer(serializers.ModelSerializer):
    invited_by_username = serializers.CharField(source='invited_by.username', read_only=True)
    organisation_name = serializers.CharField(source='organisation.name', read_only=True)
    accepted_by_username = serializers.CharField(source='accepted_by.username', read_only=True)
    invitation_link = serializers.SerializerMethodField()

    class Meta:
        model = OrganisationInvitation
        fields = ['id', 'organisation', 'organisation_name', 'invited_by', 'invited_by_username', 'role', 'token',
                  'status', 'email', 'created_at', 'expires_at', 'accepted_by', 'accepted_by_username',
                  'accepted_at', 'invitation_link']
        read_only_fields = ['id', 'token', 'status', 'created_at', 'accepted_by', 'accepted_at']

    def get_invitation_link(self, obj):
        request = self.context.get('request')
        if request:
            # Generate full URL with domain
            return request.build_absolute_uri(f'/invite/{obj.token}')
        return f'/invite/{obj.token}'


class OrganisationListSerializer(serializers.Serializer):
    organisations = OrganisationSerializer(many=True)
    count = serializers.IntegerField()
