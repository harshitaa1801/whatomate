from celery import shared_task
import time
from django.utils import timezone
from django.core.cache import cache

from whatsapp.models import Session_Data, SyncTask, Message
from whatsapp.wa_gateway_utils import WhatsappGatewayHelper
from whatsapp.whatsapp_helper import MessageParser
from whatsapp_chat_viewer_backend.settings import CHAT_IDS_TO_BE_SKIPPED


@shared_task(bind=True, max_retries=3)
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
        
        # Retry task if not exceeded max retries
        if self.request.retries < self.max_retries:
            raise self.retry(countdown=60, exc=e)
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
        # Don't retry for DoesNotExist - it's not a transient error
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
        if chat_id in CHAT_IDS_TO_BE_SKIPPED:
            continue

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


@shared_task(bind=True, max_retries=3)
def send_message_task(self, message_id, session_id, chat_id, content, media_path=None, reply_to=None, mentions=None):
    """
    Send WhatsApp message with per-session sequential processing
    """
    lock_key = f"whatsapp_send_lock_{session_id}"
    lock_timeout = 30  # Lock expires after 30 seconds

    # Wait for lock (ensures sequential processing per session)
    max_wait_time = 300  # Maximum 5 minutes wait
    start_wait = time.time()

    while cache.get(lock_key):
        if time.time() - start_wait > max_wait_time:
            print(f"Lock timeout for session {session_id}")
            return {"status": "failed", "error": "Lock timeout"}
        time.sleep(0.5)  # Check every 500ms

    # Acquire lock
    cache.set(lock_key, True, timeout=lock_timeout)

    try:
        # Get message from database
        try:
            message = Message.objects.get(id=message_id)
            session = Session_Data.objects.get(session_id=session_id)
        except (Message.DoesNotExist, Session_Data.DoesNotExist) as e:
            print(f"Error: {e}")
            return {"status": "failed", "error": str(e)}

        # Check if already sent
        if message.status in [Message.Status.SENT, Message.Status.SYNCED]:
            print(f"Message {message_id} already sent, skipping")
            return {"status": "skipped", "message": "Already sent"}

        # Update message status to processing (optional intermediate state)
        print(f"Processing message {message_id} for session {session_id}")

        # Send message via WhatsApp Gateway
        wg_client = WhatsappGatewayHelper()
        response_obj = wg_client.send_message(
            session_name=session_id,
            chat_id=chat_id,
            content=content,
            message_id=reply_to,
            mentions=mentions,
            media_path=media_path
        )

        print(f"Response from WhatsApp Gateway: {response_obj}")
        print(f"Response content: {response_obj.content if response_obj else 'No response'}")

        if response_obj is None:
            # Update message status to FAILED
            message.status = Message.Status.FAILED
            message.save()

            # Retry task
            raise self.retry(countdown=60, exc=Exception("WhatsApp Gateway returned None"))

        if response_obj.status_code == 200:
            # Update message with actual WhatsApp message ID
            try:
                response_data = response_obj.json()
                
                # Check if response has a reply structure
                if 'repliedMessage' in response_data:
                    # Handle reply message response
                    replied_msg_data = response_data.get('repliedMessage', {})
                    actual_msg_id = replied_msg_data.get('id', {}).get('_serialized', None)
                    
                    if actual_msg_id:
                        message.msg_id = actual_msg_id
                        message.status = Message.Status.SENT
                        # Use the reply_to parameter that was passed to the task
                        if reply_to:
                            message.quoted_msg_id = reply_to
                            message.has_quoted_msg = True
                        message.save()
                        print(f"Reply message {message_id} sent successfully with msg_id: {actual_msg_id}, reply_to: {reply_to}")
                        return {"status": "success", "msg_id": actual_msg_id, "reply_msg_id": reply_to}
                else:
                    # Handle regular message response
                    actual_msg_id = response_data.get('message', {}).get('_data', {}).get('id', {}).get('_serialized', None)
                    
                    if actual_msg_id:
                        message.msg_id = actual_msg_id
                        message.status = Message.Status.SENT
                        message.save()
                        print(f"Message {message_id} sent successfully with msg_id: {actual_msg_id}")
                        return {"status": "success", "msg_id": actual_msg_id}
            except Exception as e:
                print(f"Error parsing response: {e}")
                # Message sent but couldn't parse ID, webhook will update it
                message.status = Message.Status.SENT
                message.save()
                return {"status": "success", "note": "Sent but couldn't parse msg_id"}
        else:
            # Update message status to FAILED
            message.status = Message.Status.FAILED
            message.save()

            error_msg = f"WhatsApp Gateway error: {response_obj.status_code} - {response_obj.text}"
            print(error_msg)

            # Retry task
            raise self.retry(countdown=60, exc=Exception(error_msg))

    except Exception as e:
        print(f"Error in send_message_task: {e}")
        # Update message status to FAILED
        try:
            message = Message.objects.get(id=message_id)
            message.status = Message.Status.FAILED
            message.save()
        except:
            pass

        # Retry or fail
        if self.request.retries < self.max_retries:
            raise self.retry(countdown=60, exc=e)
        return {"status": "failed", "error": str(e)}

    finally:
        # Always release lock
        cache.delete(lock_key)
        print(f"Released lock for session {session_id}") 


@shared_task
def link_user_number_with_session(session_id):
    wg_client = WhatsappGatewayHelper()
    phone_number = wg_client.get_session_phone_number(session_id)
    
    try:
        session = Session_Data.objects.get(session_id=session_id)
        session.phone_number = phone_number
        session.save()
        print(f"Linked phone number {phone_number} with session {session_id}")
        return True
    except Session_Data.DoesNotExist:
        print(f"Session {session_id} does not exist")
        return False