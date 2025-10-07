from django.db import models
from django.utils import timezone

# Create your models here.
class WhatsappAgents(models.Model):
    id = models.AutoField(primary_key=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(default=timezone.now)
    agent_name = models.CharField()
    agent_number = models.CharField()
    user_type = models.CharField()
    user_id = models.CharField()

    def __str__(self):
        return f'{self.id} - {self.agent_name}'
    
    class Meta:
        verbose_name_plural = "Whatsapp Agents"

class WhatsappTickets(models.Model):
    STATUS_CHOICES = (
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('closed', 'Closed'),
    )
    id = models.AutoField(primary_key=True)
    customer = models.CharField(max_length=255)
    last_message = models.TextField()
    status = models.CharField(max_length=50,choices=STATUS_CHOICES, default='open')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(default=timezone.now)
    user_id = models.IntegerField(null=True, default=None)
    group_id = models.CharField(max_length=255,null=True, default=None)

    def __str__(self):
        return f'{self.pk} - {self.customer}'
    

class WhatsappTicketsConversations(models.Model):
    id = models.AutoField(primary_key=True)
    ticket_id = models.ForeignKey(WhatsappTickets, on_delete=models.SET_NULL, null=True, db_column='ticket_id')
    sender = models.CharField(max_length=255)
    sender_name = models.CharField(max_length=255)
    message = models.TextField()
    is_business = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.pk} - {self.ticket_id}'