from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from chat_data.utils import get_user_id_from_token
from .agents import Agents
from .tickets import TicketService
from whatsapp.utils import validate_mobile_number
from .models import WhatsappTickets
from whatsapp.models import WhatsappGroups



# Create your views here.
class addAgent(APIView):
    def post(self, request, *args, **kwargs):
        try:
            user_id = get_user_id_from_token(request)
            agent_name = request.data.get('agent_name')
            agent_number = request.data.get('agent_number')
            user_type = "agent"
            if not agent_name or not agent_number:
                return Response({"error": "Agent name and number are required."}, status=status.HTTP_400_BAD_REQUEST)
            if not validate_mobile_number(agent_number):
                return Response({"message": "Agent Number is not valid. Add country code."}, status=status.HTTP_400_BAD_REQUEST)
            if Agents.add_agent(user_id, agent_name, agent_number, user_type):
                return Response({"message": "Agent added successfully"}, status=200)
            else:
                return Response({"error": "Failed to add agent. Agent maybe already exists."}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"error": f"An error occurred: {str(e)}"}, status=500)

class removeAgent(APIView):
    def post(self, request, *args, **kwargs):
        try:
            user_id = get_user_id_from_token(request)
            agent_id = request.data.get('agent_id')

            if not agent_id:
                return Response({"error": "Agent id is required."}, status=status.HTTP_400_BAD_REQUEST)
            
            if Agents.remove_agent(user_id, agent_id):
                return Response({"message": "Agent removed successfully"}, status=200)
            else:
                return Response({"error": "Agent does not exist or maybe you're trying to remove Owner."}, status=400)
        except Exception as e:
            return Response({"error": f"An error occurred: {str(e)}"}, status=500)
        
class listAgent(APIView):
    def post(self, request, *args, **kwargs):
        try:
            user_id = get_user_id_from_token(request)
            agents = Agents.list_agents(user_id).values_list('id','created_at','agent_name','agent_number','agent_number','user_type')
            agents_list = [
                {
                    "id": id,
                    "created_at": created_at,
                    "agent_name": agent_name,
                    "agent_number": agent_number,
                    "agent_number": agent_number,
                    "user_type": user_type
                }
                for id,created_at,agent_name,agent_number,agent_number, user_type in agents
            ]
            if agents is not None:
                return Response(agents_list, status=status.HTTP_200_OK)
            else:
                return Response({"error": "Failed to retrieve agents."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        except Exception as e:
            return Response({"error": f"An error occurred: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

class getTickets(APIView):
    def post(self, request, *args, **kwargs):
        data = request.data
        ticket_status = data.get("status", "All")
        limit = data.get("limit", "50")
        user_id = get_user_id_from_token(request)
        try:
            if ticket_status.lower() == "open":
                tickets = TicketService.get_open_tickets(limit,user_id).values_list("id","created_at","updated_at","status","last_message","customer","group_id")
            elif ticket_status.lower() == "closed":
                tickets = TicketService.get_closed_tickets(limit,user_id).values_list("id","created_at","updated_at","status","last_message","customer","group_id")
            elif ticket_status.lower() == "in_progress":
                tickets = TicketService.get_in_progress_tickets(limit,user_id).values_list("id","created_at","updated_at","status","last_message","customer","group_id")
            elif ticket_status.lower() == "all":
                tickets = TicketService.get_all_tickets(limit,user_id).values_list("id","created_at","updated_at","status","last_message","customer","group_id")

            open_tickets = []
            for id, created_at, updated_at, status, last_message, customer, group_id in tickets:
                try:
                    group_name = WhatsappGroups.objects.filter(group_id=group_id).latest('id').group_name
                except WhatsappGroups.DoesNotExist:
                    print(f"Error: WhatsappGroups matching query does not exist for group_id: {group_id}")
                    group_name = None
                ticket = {

                    "id": id,
                    "created_at": created_at,
                    "updated_at": updated_at,
                    "status": status,
                    "last_message": last_message,
                    "customer": customer,
                    "group_name": group_name
                }
                open_tickets.append(ticket)
            return Response(open_tickets, status="200")
        except Exception as e:
            return Response({"error": f"An error occurred: {str(e)}"}, status="500")
        

class getTicketsDetails(APIView):
    def post(self, request, *args, **kwargs):
        data = request.data
        ticket_id = data.get("ticket_id")
        user_id = get_user_id_from_token(request)
        if ticket_id is None:
            return Response({"error": f"one or more parameter is missing."},status=status.HTTP_400_BAD_REQUEST)

        validate_ticket_id_and_user = WhatsappTickets.objects.filter(
                user_id=user_id, id=ticket_id
            ).values_list()
        if not validate_ticket_id_and_user:
            return Response(
                {
                    "success": "false",
                    "error": f"User is not authorized to get ticket details or provided deatils are invalid.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        try:
            ticket_details_obj = TicketService.get_ticket_details(ticket_id=ticket_id)
            return Response(ticket_details_obj, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": f"An error occurred: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class getTicketStats(APIView):
    def post(self, request, *args, **kwargs):
        user_id = get_user_id_from_token(request)
        try:
            ticket_stats_json = TicketService.get_ticket_stats(user_id=user_id)
            return Response(ticket_stats_json, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": f"An error occurred: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

class updateTicketStatus(APIView):
    def post(self, request, *args, **kwargs):
        data = request.data
        ticket_id = data.get("ticket_id")
        new_state = data.get("status")
        user_id = get_user_id_from_token(request)
        if ticket_id is None or new_state is None:
            return Response({"error": f"one or more parameter is missing."},status=status.HTTP_400_BAD_REQUEST)
        
        validate_ticket_id_and_user = WhatsappTickets.objects.filter(
                user_id=user_id, id=ticket_id
            ).values_list()
        if not validate_ticket_id_and_user:
            return Response(
                {
                    "success": "false",
                    "error": f"User is not authorized to update ticket details or provided deatils are invalid.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        
        try:
            update_ticket = TicketService.update_ticket(ticket_id=ticket_id,new_state=new_state)
            return Response(update_ticket, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": f"An error occurred: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
