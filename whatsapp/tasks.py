from celery import shared_task
import time
from django.utils import timezone

from whatsapp.models import Session_Data, SyncTask
from whatsapp.wa_gateway_utils import WhatsappGatewayHelper
from whatsapp.whatsapp_helper import MessageParser


@shared_task(bind=True)
def sync_chats(self, session_id, user_id):
    wg_client = WhatsappGatewayHelper()
    sync_task = None

    # Get the SyncTask record using the Celery task ID
    try:
        sync_task = SyncTask.objects.get(task_id=self.request.id)
        sync_task.status = SyncTask.Status.IN_PROGRESS
        sync_task.save()
    except SyncTask.DoesNotExist:
        print(f"Warning: SyncTask not found for task_id {self.request.id}")

    try:
        response_obj = wg_client.get_chats(session_id=session_id)
        response = response_obj.json()
    except Exception as e:
        error_message = f"Error fetching chats for session {session_id}: {e}"
        print(error_message)
        if sync_task:
            sync_task.status = SyncTask.Status.FAILED
            sync_task.error_message = error_message
            sync_task.completed_at = timezone.now()
            sync_task.save()
        return

    try:
        session = Session_Data.objects.get(user_id=user_id, session_id=session_id, is_active=True)
        print(f"Session found: {session}")
    except Session_Data.DoesNotExist:
        error_message = f"Session {session_id} does not exist or is inactive."
        print(error_message)
        if sync_task:
            sync_task.status = SyncTask.Status.FAILED
            sync_task.error_message = error_message
            sync_task.completed_at = timezone.now()
            sync_task.save()
        return

    chats_data = response.get("chats", [])

    # Update total_chats count
    if sync_task:
        sync_task.total_chats = len(chats_data)
        sync_task.save()

    # Bulk create/update all conversations upfront from chats data
    print(f"Creating conversations for {len(chats_data)} chats")
    conversation_map = MessageParser.bulk_create_conversations_from_chats(session, chats_data)

    count = 0
    total_synced = 0

    for chat in chats_data:
        print(chat.get('name'))

        chat_id = chat.get('id', {}).get('_serialized', None)
        if chat_id:
            try:
                print(f"Fetching messages for chat_id: {chat_id}")
                messages_response = wg_client.get_messages(session_id=session_id, chat_id=chat_id)
                # Process messages_response as needed
                time.sleep(1)  # To avoid hitting rate limits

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

        # Update synced_chats progress
        if sync_task:
            sync_task.synced_chats = count
            sync_task.save()

    print(f"Sync completed: Processed {count} chats, synced {total_synced} messages")

    # Mark task as completed
    if sync_task:
        sync_task.status = SyncTask.Status.COMPLETED
        sync_task.completed_at = timezone.now()
        sync_task.save()

    return 