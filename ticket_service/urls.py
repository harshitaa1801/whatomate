from django.urls import path
from . import views

urlpatterns = [

    path('addAgent/',views.addAgent.as_view(), name='addAgent'),
    path('removeAgent/',views.removeAgent.as_view(), name='removeAgent'),
    path('listAgent/',views.listAgent.as_view(), name='listAgent'),
    path('getTickets/',views.getTickets.as_view(), name='getTickets'),
    path('getTicketsDetails/',views.getTicketsDetails.as_view(), name='getTicketsDetails'),
    path('getTicketStats/',views.getTicketStats.as_view(), name='getTicketStats'),
    path('updateTicketStatus/',views.updateTicketStatus.as_view(), name='updateTicketStatus'),
    
    
]