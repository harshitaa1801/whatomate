from celery import shared_task
import time

from whatsapp.models import Session_Data
from whatsapp.wa_gateway_utils import WhatsappGatewayHelper
from whatsapp.whatsapp_helper import MessageParser


@shared_task
def sync_chats(session_id, user_id):
    wg_client = WhatsappGatewayHelper()
    response_obj = wg_client.get_chats(session_id=session_id)
    print("Response from get_chats:", response_obj)

    response = response_obj.json()
    
    try:
        session = Session_Data.objects.get(user_id=user_id, session_id=session_id, is_active=True)
        print(f"Session found: {session}")
    except Session_Data.DoesNotExist:
        print(f"Session {session_id} does not exist or is inactive.")

    chats_data = response.get("chats", [])
    count = 0
    for chat in chats_data:
        print(chat.get('name'))
        if count ==5:
            break
        chat_id = chat.get('id', {}).get('_serialized', None)
        if chat_id:
            print(f"Fetching messages for chat_id: {chat_id}")
            messages_response = wg_client.get_messages(session_id=session_id, chat_id=chat_id)
            # Process messages_response as needed
            time.sleep(1)  # To avoid hitting rate limits    

            print("Messages response:", messages_response)
            print(messages_response.text)  # For demonstration purposes

            for m in messages_response.json().get("messages"):
                parsed_data = MessageParser.parse_message_old_data(
                    session=session, msg=m)
                if parsed_data is not None:
                    MessageParser.save_parsed_message_create_with_dup_check(parsed_data,dry_run=False)

        count += 1

    return 