from celery import shared_task
import time

from whatsapp.models import Session_Data
from whatsapp.wa_gateway_utils import WhatsappGatewayHelper
from whatsapp.whatsapp_helper import MessageParser


@shared_task
def sync_chats(session_id, user_id):
    wg_client = WhatsappGatewayHelper()

    try:
        response_obj = wg_client.get_chats(session_id=session_id)
        print("Response from get_chats:", response_obj)
        response = response_obj.json()
    except Exception as e:
        print(f"Error fetching chats for session {session_id}: {e}")
        return

    try:
        session = Session_Data.objects.get(user_id=user_id, session_id=session_id, is_active=True)
        print(f"Session found: {session}")
    except Session_Data.DoesNotExist:
        print(f"Session {session_id} does not exist or is inactive.")
        return

    chats_data = response.get("chats", [])

    # Bulk create/update all conversations upfront from chats data
    print(f"Creating conversations for {len(chats_data)} chats")
    conversation_map = MessageParser.bulk_create_conversations_from_chats(session, chats_data)

    count = 0
    total_synced = 0

    for chat in chats_data:
        print(chat.get('name'))
        if count ==5:
            break
        chat_id = chat.get('id', {}).get('_serialized', None)
        if chat_id:
            try:
                print(f"Fetching messages for chat_id: {chat_id}")
                messages_response = wg_client.get_messages(session_id=session_id, chat_id=chat_id)
                # Process messages_response as needed
                time.sleep(1)  # To avoid hitting rate limits

                print("Messages response:", messages_response)
                print(messages_response.text)  # For demonstration purposes

                # Collect all parsed messages for this chat
                parsed_messages = []
                for m in messages_response.json().get("messages", []):
                    try:
                        parsed_data = MessageParser.parse_message_old_data(
                            session=session, msg=m)
                        if parsed_data is not None:
                            parsed_messages.append(parsed_data)
                    except Exception as e:
                        print(f"Error parsing message: {e}")
                        continue

                # Bulk save messages using pre-created conversations
                if parsed_messages:
                    MessageParser.bulk_save_parsed_messages(parsed_messages, conversation_map, dry_run=False)
                    total_synced += len(parsed_messages)

            except Exception as e:
                print(f"Error processing chat {chat_id}: {e}")
                # Continue with next chat instead of failing entire task
                continue

        count += 1

    print(f"Sync completed: Processed {count} chats, synced {total_synced} messages")
    return 