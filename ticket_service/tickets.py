from .models import WhatsappTickets, WhatsappTicketsConversations
from django.utils import timezone
from django.shortcuts import get_object_or_404
from django.db.models import Count

class TicketService:
    @staticmethod
    def create_ticket(customer, message,sender_name,user_id,group_id):
        # Create a new ticket
        open_tickets = WhatsappTickets.objects.filter(customer=customer, status='open')
        if open_tickets.exists():
            open_tickets.update(last_message=message,updated_at=timezone.now(),group_id=group_id)
            ticket = open_tickets.first()
        else:
            ticket = WhatsappTickets.objects.create(customer=customer, last_message=message, user_id=user_id,group_id=group_id)
        
        WhatsappTicketsConversations.objects.create(
            ticket_id=ticket,
            sender=customer,
            sender_name = sender_name,
            message=message,
            )
        return ticket
    
    @staticmethod
    def reply_ticket(business_number, customer, message, sender_name,user_id,group_id):
        ticket_status = ['open', 'in_progress']
        open_tickets = WhatsappTickets.objects.filter(customer=customer, status__in=ticket_status)
        if open_tickets.exists():
            ticket = open_tickets.first()
            if message.lower() == "closed":
                open_tickets.update(updated_at=timezone.now(), status="closed",group_id=group_id)
            else:
                open_tickets.update(last_message=message,updated_at=timezone.now(), status="in_progress",group_id=group_id)
        else:
            ticket = WhatsappTickets.objects.create(customer=customer, last_message=message,user_id=user_id,group_id=group_id)
        
        WhatsappTicketsConversations.objects.create(
            ticket_id=ticket,
            sender=business_number,
            is_business = True,
            sender_name = sender_name,
            message=message,
            )
        return ticket

    # @staticmethod
    # def close_ticket(ticket_id):
    #     # Close an existing ticket
    #     ticket = WhatsappTickets.objects.get(pk=ticket_id)
    #     ticket.status = 'Closed'
    #     ticket.save()

    @staticmethod
    def get_open_tickets(limit,user_id):
        # Get all open tickets
        tickets = WhatsappTickets.objects.filter(status='open',user_id=user_id).order_by('-id')[:int(limit)]
        return tickets
    
    @staticmethod
    def get_closed_tickets(limit,user_id):
        # Get all closed tickets
        tickets = WhatsappTickets.objects.filter(status='closed',user_id=user_id).order_by('-id')[:int(limit)]
        return tickets

    @staticmethod
    def get_in_progress_tickets(limit,user_id):
        # Get all in_progress tickets
        tickets = WhatsappTickets.objects.filter(status='in_progress',user_id=user_id).order_by('-id')[:int(limit)]
        return tickets
    
    @staticmethod
    def get_all_tickets(limit,user_id):
        # Get all tickets
        tickets = WhatsappTickets.objects.filter(user_id=user_id).order_by('-id')[:int(limit)]
        return tickets
    
    @staticmethod
    def get_ticket_details(ticket_id):
        # Fetch ticket details
        ticket = get_object_or_404(WhatsappTickets, pk=ticket_id)
        ticket_details = {
            "ticket_id": ticket.id,
            "status": ticket.status,
            "created_at": ticket.created_at,
            "updated_at": ticket.updated_at,
            "customer": ticket.customer,
        }

        # Fetch conversations related to the ticket
        conversations = WhatsappTicketsConversations.objects.filter(ticket_id=ticket_id).values(
            "id", "sender", "sender_name", "is_business", "message", "created_at"
        )

        # Construct the response object
        ticket_details_obj = {
            "ticket_id": ticket_details['ticket_id'],
            "status": ticket_details['status'],
            "created_at": ticket_details['created_at'],
            "updated_at": ticket_details['updated_at'],
            "customer": ticket_details['customer'],
            "conversations": list(conversations),
        }

        return ticket_details_obj

    @staticmethod
    def get_ticket_stats(user_id):
        # Retrieve ticket counts based on status for the given user_id
        ticket_stats = WhatsappTickets.objects.filter(user_id=user_id).values('status').annotate(count=Count('id'))
        # sample of ticket_stats object
        # ticket_stats = [
        #     {'status': 'open', 'count': 25},
        #     {'status': 'closed', 'count': 15},
        #     {'status': 'in_progress', 'count': 10}
        # ]

        # Initialize counts for open, closed, and in_progress and total
        open_count = 0
        closed_count = 0
        in_progress_count = 0
        total_count = 0

        # Loop through ticket stats and update counts
        for stat in ticket_stats:
            status = stat['status']
            count = stat['count']
            if status == 'open':
                open_count += count
            elif status == 'close':
                closed_count += count
            elif status == 'in_progress':
                in_progress_count += count
            total_count += count

        # Create JSON response with ticket stats
        ticket_stats_json = {
            'open': open_count,
            'closed': closed_count,
            'in_progress': in_progress_count,
            'total': total_count
        }

        return ticket_stats_json
    
    @staticmethod
    def update_ticket(ticket_id,new_state):
        try:
            # Fetch ticket details
            ticket = get_object_or_404(WhatsappTickets, pk=ticket_id)

            # Update ticket status with the new state
            ticket.status = new_state

            # Save the changes to the database
            ticket.save()
            return True
        except:
            return False