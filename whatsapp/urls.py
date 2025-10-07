from django.urls import path
from . import views

urlpatterns = [

    path('startSession/',views.startSession.as_view(), name='startSession'),
    path('generateQRCode/',views.generateQRCode.as_view(), name='generateQRCode'),
    path('sessionStatus/',views.sessionStatus.as_view(), name='sessionStatus'),
    path('activeSessionsList/',views.activeSessionsList.as_view(), name='activeSessionsList'),
    path('getSessionsList/',views.getSessionsList.as_view(), name='getSessionsList'),
    path('terminateSession/',views.terminateSession.as_view(), name='terminateSession'),
    path('terminateAllSession/',views.terminateAllSession.as_view(), name='terminateAllSession'),
    path('restartSession/',views.restartSession.as_view(), name='restartSession'),
    
    path('getOldChats/',views.getOldChats.as_view(), name='getOldChats'),
    path('getChats/',views.getChats.as_view(), name='getChats'),

    path('getContacts/',views.getContacts.as_view(), name='getContacts'),
    path('getGroups/',views.getGroups.as_view(), name='getGroups'),
    path('getGroupsMsg/',views.getGroupsMsg.as_view(), name='getGroupsMsg'),
    path('downloadMedia/',views.downloadMedia.as_view(), name='downloadMedia'),
    path('webhook/',views.webhook.as_view(), name='webhook'),
    path('syncOldMsgs/',views.syncOldMsgs.as_view(), name='syncOldMsgs')
    
]