from django.urls import path
from . import views

urlpatterns = [
    path('saveChatData/',views.SaveDataView.as_view(), name='saveChatData'),
    path('uploadfile/',views.FileUploadView.as_view(), name='FileUploadView'),
    path('getS3PresignedUrl/',views.getS3PresignedUrl.as_view(), name='getS3PresignedUrl'),
    path('getSavedChatList/',views.getSavedChatList.as_view(), name='getSavedChatList'),
    path('getSavedChat/',views.getSavedChat.as_view(), name='getSavedChat')
    
]