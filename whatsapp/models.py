from django.db import models
import uuid
from django.utils import timezone
from django.contrib.auth import get_user_model

User = get_user_model()


class Session_Data(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, db_column='user_id')
    organisation = models.ForeignKey('team.Organisation', on_delete=models.CASCADE, null=True, blank=True, related_name='sessions')
    session_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    session_name = models.CharField(null=True, default=None)
    session_description = models.CharField(null=True, default=None)
    phone_number = models.CharField(null=True, default=None)

    is_active = models.BooleanField(default=True)
    first_connected_at = models.DateTimeField(null=True, default=None)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f'{self.id} - {self.user_id} - {self.session_id}'

    class Meta:
        verbose_name_plural = "User Meta Data"


class WhatsappContacts(models.Model):
    class Role:
        MEMBER = 'member'
        USER = 'user'

    id = models.AutoField(primary_key=True)
    session = models.ForeignKey(Session_Data, on_delete=models.SET_NULL, null=True, db_column='session_id')
    organisation = models.ForeignKey('team.Organisation', on_delete=models.CASCADE, null=True, blank=True, related_name='contacts')
    contact_id = models.CharField()
    username = models.CharField()
    phone_number = models.CharField()
    is_saved = models.BooleanField(default=False)
    saved_name = models.CharField(null=True, default=None)
    profile_pic = models.CharField(null=True, default=None)
    organisation_role = models.CharField(max_length=10, null=True, default=Role.USER)

    def __str__(self):
        return f'{self.contact_id} - {self.username}'
    
    class Meta:
        verbose_name_plural = "Whatsapp Contacts"


class Conversation(models.Model):
    id = models.AutoField(primary_key=True)
    session = models.ForeignKey(Session_Data, on_delete=models.SET_NULL, null=True, db_column='session_id')
    conversation_id = models.CharField()
    conversation_name = models.CharField()
    is_group = models.BooleanField(default=False)
    last_message_at = models.DateTimeField(null=True, default=None)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(default=timezone.now)
    def __str__(self):
        return f'{self.conversation_id} - {self.conversation_name} - {self.session}'
    
    class Meta:
        verbose_name_plural = "Whatsapp Conversations"    
        unique_together = ('session', 'conversation_id')

class Message(models.Model):
    class Status:
        PENDING = 'PENDING'
        SENT = 'SENT'
        SYNCED = 'SYNCED'
        FAILED = 'FAILED'

        CHOICES = [
            (PENDING, 'Pending'),
            (SENT, 'Sent'),
            (SYNCED, 'Synced'),
            (FAILED, 'Failed'),
        ]

    id = models.AutoField(primary_key=True)
    msg_id = models.CharField(max_length=255)
    from_user = models.CharField(max_length=255)
    to_user = models.CharField(max_length=255)
    author = models.CharField(max_length=255,null=True)
    author_name = models.CharField(max_length=255,null=True)
    body = models.TextField()
    message_type = models.CharField(max_length=50)
    timestamp = models.DateTimeField()
    has_media = models.BooleanField(default=False)
    media_base64 = models.TextField(null=True)
    media_path = models.CharField(max_length=512, null=True)
    from_me = models.BooleanField(default=False)
    has_quoted_msg = models.BooleanField(default=False)
    quoted_msg_id = models.CharField(max_length=255, null=True)
    quoted_msg = models.JSONField(default=list, null=True)
    quoted_participant = models.CharField(max_length=255, null=True)
    vcards = models.JSONField(default=list)
    is_gif = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=Status.CHOICES, default=Status.SYNCED)
    created_at = models.DateTimeField(auto_now_add=True)
    session = models.ForeignKey(Session_Data, on_delete=models.SET_NULL, null=True)
    group_id = models.CharField(max_length=255)
    conversation = models.ForeignKey(Conversation, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return self.msg_id

    class Meta:
        verbose_name_plural = "Whatsapp Groups Messages"
        unique_together = ('session', 'msg_id')
        indexes = [
            models.Index(fields=['group_id']),
            models.Index(fields=['quoted_participant']),
            models.Index(fields=['msg_id']),
            models.Index(fields=['session_id']),
            models.Index(fields=['status']),
        ]



class Session_Status(models.Model):
    STATUS_CHOICES = [
        ('connected', 'Connected'),
        ('disconnected', 'Disconnected'),
    ]

    session = models.ForeignKey(Session_Data, on_delete=models.CASCADE, db_column='session_id')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)


class SyncTask(models.Model):
    class Status:
        PENDING = 'PENDING'
        IN_PROGRESS = 'IN_PROGRESS'
        COMPLETED = 'COMPLETED'
        FAILED = 'FAILED'

        CHOICES = [
            (PENDING, 'Pending'),
            (IN_PROGRESS, 'In Progress'),
            (COMPLETED, 'Completed'),
            (FAILED, 'Failed'),
        ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, db_column='user_id')
    session = models.ForeignKey(Session_Data, on_delete=models.CASCADE, db_column='session_id')
    task_id = models.CharField(max_length=255, unique=True)
    status = models.CharField(max_length=20, choices=Status.CHOICES, default=Status.PENDING)
    initiated_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(null=True, blank=True)
    total_chats = models.IntegerField(null=True, blank=True)
    synced_chats = models.IntegerField(default=0)

    def __str__(self):
        return f'{self.user} - {self.session.session_id} - {self.status}'

    class Meta:
        verbose_name_plural = "Sync Tasks"
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['session']),
            models.Index(fields=['task_id']),
            models.Index(fields=['status']),
        ]

