from rest_framework import serializers

class ChatListSerializer(serializers.Serializer):
    chat_id = serializers.IntegerField()
    chat_name = serializers.CharField()
    created_at = serializers.DateTimeField()

class getSavedChatListSerializer(serializers.Serializer):
    chat_list = ChatListSerializer(many=True)
    chat_count = serializers.IntegerField()