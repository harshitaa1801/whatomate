from rest_framework import serializers
class activeSessionsListSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    user_id = serializers.IntegerField()
    sessionId = serializers.UUIDField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()

class getActiveSessionsListSerializer(serializers.Serializer):
    session_list = activeSessionsListSerializer(many=True)
    session_count = serializers.IntegerField()


class sessionsListSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    user_id = serializers.IntegerField()
    sessionId = serializers.UUIDField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()
    is_active = serializers.BooleanField()
    session_name = serializers.CharField(allow_null=True)
    description = serializers.CharField(allow_null=True)
    phone_number = serializers.CharField(allow_null=True)

class getSessionsListSerializer(serializers.Serializer):
    session_list = sessionsListSerializer(many=True)
    session_count = serializers.IntegerField()