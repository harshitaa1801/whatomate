from .models import WhatsappAgents


class Agents:
    def add_agent(user_id, agent_name, agent_number, user_type):
        try:
            # Check if the agent with the given number already exists for the user
            existing_agent = WhatsappAgents.objects.filter(agent_number=agent_number, user_id=user_id).exists()
            if existing_agent:
                print("Agent with the same number already exists for this user.")
                return False
            
            # Create a new WhatsappAgents object
            agent = WhatsappAgents.objects.create(
                agent_name=agent_name,
                agent_number=agent_number,
                user_id=user_id,
                user_type=user_type,
            )
            return True
        except Exception as e:
            print(f"Error adding agent: {e}")
            return False

    def remove_agent(user_id, agent_id):
        try:
            # Get the agent to be removed
            agent = WhatsappAgents.objects.get(id=agent_id, user_id=user_id)
            # Check if the agent is the owner
            if agent.user_type == "owner":
                print("Owner cannot be removed.")
                return False

            agent.delete()
            return True
        except WhatsappAgents.DoesNotExist:
            print("Agent not found.")
            return False
        except Exception as e:
            print(f"Error removing agent: {e}")
            return False

    def list_agents(user_id):
        try:
            agents = WhatsappAgents.objects.filter(user_id=user_id)
            
            return agents
        except Exception as e:
            print(f"Error listing agents: {e}")
            return None