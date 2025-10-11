from django.urls import path
from . import views

urlpatterns = [

    path('session/start/',views.startSession.as_view(), name='startSession'),
    path('session/generate-qr/',views.generateQRCode.as_view(), name='generateQRCode'),
    path('session/status/',views.sessionStatus.as_view(), name='sessionStatus'),
    path('session/active/list/',views.activeSessionsList.as_view(), name='activeSessionsList'),
    path('session/list/',views.getSessionsList.as_view(), name='getSessionsList'),
    path('session/terminate/',views.terminateSession.as_view(), name='terminateSession'),
    path('terminateAllSession/',views.terminateAllSession.as_view(), name='terminateAllSession'),
    path('session/restart/',views.restartSession.as_view(), name='restartSession'),
    path('session/health/',views.get_session_health, name='get_session_health'),
    
    path('getOldChats/',views.getOldChats.as_view(), name='getOldChats'),
    path('chats/list/',views.getChats.as_view(), name='getChats'),
    path('chat/messages/',views.getGroupsMsg.as_view(), name='getGroupsMsg'),
    path('chat/messages/sync/',views.syncGroupMessages.as_view(), name='syncGroupMessages'),

    path('message/send/',views.send_whatsapp_message, name='sendMessage'),
    path('group/members/list/',views.get_group_members, name='get_group_members'),
    path('get-media/',views.get_media.as_view(), name='getS3PresignedUrl'),

    path('getContacts/',views.getContacts.as_view(), name='getContacts'),
    path('downloadMedia/',views.downloadMedia.as_view(), name='downloadMedia'),
    path('webhook/',views.webhook.as_view(), name='webhook'),
    
]