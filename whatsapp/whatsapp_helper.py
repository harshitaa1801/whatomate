import os
import tempfile
from services.aws import upload_media_to_s3
from whatsapp_chat_viewer_backend.settings import CHAT_IDS_TO_BE_SKIPPED, MESSAGE_TYPES_TO_BE_SKIPPED
from .models import Conversation, Message, Session_Data, Session_Status
from datetime import datetime
import pytz
from .utils import format_mobile_number_return_with_plus
from django.db import IntegrityError, transaction

import mimetypes
import base64
import time
import ffmpeg

class MessageParser:
# media types: image, video, ptt
    @staticmethod
    def parse_message_create(session, message):
        msg = message.get('message')
        _data = msg.get('_data')
        full_quoted_msg = message.get('fullQuotedMsg', {})
        media = message.get('messageMedia', {})
        contact = message.get('contact', {})
        media_path = None

        if _data.get('type') in ['notification_template', "e2e_notification", "gp2"]:
            return None

        if media:
            print("Media found in message:", media)
            media_path = write_media_to_s3(msg["from"], media, session.session_id)

        quoted_msg_data =  _data.get('quotedMsg', {})
        quoted_msg = {
            'type': quoted_msg_data.get('type', None),
            'body': quoted_msg_data.get('body', None)
        }
        parsed_message = {
            'msg_id': _data.get('id', {}).get('_serialized', None),
            'from_user': msg.get('from', None),
            'to_user': msg.get('to', None),
            'author': f"+{(contact.get('number'))}",
            'author_name': (contact.get('pushname')),
            'body': msg.get('body', None),
            'message_type': msg.get('type', None),
            'timestamp': datetime.fromtimestamp(msg.get('timestamp', None), tz=pytz.utc) if msg.get('timestamp') else None,
            'has_media': msg.get('hasMedia', False),
            'media_base64': _data.get('body', None) if msg.get('hasMedia', False) else None,
            'from_me': msg.get('fromMe', False),
            'has_quoted_msg': msg.get('hasQuotedMsg', False),
            'quoted_msg_id': full_quoted_msg.get('id', {}).get('_serialized') if full_quoted_msg else None,
            'quoted_msg': quoted_msg,
            'vcards': msg.get('vCards', []),
            'is_gif': msg.get('isGif', False),
            'session': session,
            'group_id': _data.get('id', {}).get('remote', None),
            'group_name': message.get('groupName', None),
            'media_path': media_path
        }
        return parsed_message

    @staticmethod
    def parse_message_old_data(session, msg):
        # Exclude messages with types "e2e_notification" and "gp2"
        placeholder_image = """iVBORw0KGgoAAAANSUhEUgAAADwAAAAhCAMAAACyajgFAAAAPFBMVEXu7u5+fn7b29vNzc3t7e3z8/Pj4+MAAAD19fXx8fFfX1/Hx8e2trZXV1f8/PyMjIyjo6NmZmbT09NqampFzY1mAAAAe0lEQVQ4y+3T0QrFIAiA4Vrasqm17f3fdbHBTpfH7gb94OUHgujWX+6vejDxxMMYusyY8I3MeOkyYooc7o42HMmIN20LJzoc6mbHBEQYhNENYEy1amwrpwGsVTKrchnAocq5Z+YsxYoBvOSnXTwY7wzFvxUznv888cfxBZcuGH4iDPGDAAAAAElFTkSuQmCC"""
        if msg.get("type") in MESSAGE_TYPES_TO_BE_SKIPPED:
            return None

        _data = msg.get("_data")
        quoted_msg_data = _data.get("quotedMsg", {})
        quoted_msg = {
            'type': quoted_msg_data.get('type', None),
            'body': quoted_msg_data.get('body', None)
        }
        parsed_message = {
            'msg_id': _data.get("id", {}).get("_serialized", None),
            'from_user': msg.get("from", None),
            'to_user': msg.get("to", None),
            'author': format_mobile_number_return_with_plus(msg.get('author')) if msg.get('author') else None,
            'author_name': None,
            'body': msg.get("body", None),
            'message_type': msg.get("type", None),
            'timestamp': datetime.fromtimestamp(msg.get('timestamp', None), tz=pytz.utc) if msg.get('timestamp') else None,
            'has_media': msg.get("hasMedia", False),
            'media_base64': placeholder_image if msg.get("type") != "chat" else None,
            'from_me': msg.get("fromMe", False),
            'has_quoted_msg': msg.get("hasQuotedMsg", False),
            'quoted_msg_id': _data.get("quotedStanzaID", None),
            'quoted_msg': quoted_msg,
            'vcards': msg.get('vCards', []),
            'is_gif': msg.get("isGif", False),
            'session': session,
            'group_id': _data.get("id", {}).get("remote", None)
        }

        return parsed_message

    @classmethod
    def save_parsed_message_create(cls, parsed_data, session):
        print("Saving message to database...")
        if parsed_data.get('msg_id') is not None:
            print(f"Message ID: {parsed_data['msg_id']}")
            conv = Conversation.objects.update_or_create(
                conversation_id=parsed_data['group_id'],
                session=session,
                defaults={
                    'conversation_name': parsed_data.get('group_name'),
                    'is_group': parsed_data['group_id'].endswith('@g.us'),
                    'last_message_at': parsed_data.get('timestamp')
                }
            )

            print(f"Conversation: {conv[0]}")

            parsed_data['conversation'] = conv[0]
            print("Creating message record...")

            try:
                del parsed_data['group_name']

                # Check if message already exists (using session and msg_id combination)
                msg_id = parsed_data.get('msg_id')
                existing_message = Message.objects.filter(session=session, msg_id=msg_id).first()

                if existing_message:
                    if existing_message.status == Message.Status.SYNCED:
                        print(f"Message with session {session.session_id} and msg_id {msg_id} already exists with SYNCED status, skipping.")
                        return
                    elif existing_message.status in [Message.Status.PENDING, Message.Status.SENT]:
                        # Update PENDING message to SYNCED
                        for key, value in parsed_data.items():
                            setattr(existing_message, key, value)
                        existing_message.status = Message.Status.SYNCED
                        existing_message.save()
                        print(f"Message updated from PENDING to SYNCED: {existing_message}")
                        return

                # Create new message with SYNCED status
                parsed_data['status'] = Message.Status.SYNCED
                message = Message.objects.create(**parsed_data)
                print(f"Message created with SYNCED status: {message}")
            except IntegrityError as e:
                print(f"IntegrityError: {e}")
            except Exception as e:
                print(f"Error creating message: {e}")
                print(f"Parsed data keys: {parsed_data.keys()}")

    @classmethod
    def save_parsed_message_create_with_dup_check(cls, parsed_data, dry_run=False):
        if parsed_data.get('msg_id') is not None:
            msg_id = parsed_data['msg_id']
            session = parsed_data.get('session')
            # Try to create a new record, but if it already exists, handle the case (using session and msg_id)
            if not dry_run:
                message, created = Message.objects.get_or_create(
                    session=session, 
                    msg_id=msg_id, 
                    defaults=parsed_data
                )
                if created:
                    print(f"Message with session {session.session_id if session else 'None'} and msg_id {msg_id} inserted successfully.")
                else:
                    print(f"Message with session {session.session_id if session else 'None'} and msg_id {msg_id} already exists in the database.")
            else:
                print(f"Message with session {session.session_id if session else 'None'} and msg_id {msg_id} will be inserted.")

    @classmethod
    def bulk_create_conversations_from_chats(cls, session, chats_data):
        """
        Bulk create conversations from chats API response
        Returns a dict mapping conversation_id to Conversation object
        """
        try:
            # Extract conversation data from chats
            conversation_data = {}
            for chat in chats_data:
                chat_id = chat.get('id', {}).get('_serialized', None)
                if chat_id in CHAT_IDS_TO_BE_SKIPPED:
                    continue
                if chat_id and chat_id not in conversation_data:
                    if chat.get('lastMessage', {}).get('type') in MESSAGE_TYPES_TO_BE_SKIPPED:
                        last_msg_timestamp = None   
                    else:
                        last_msg_timestamp = chat.get('lastMessage', {}).get('timestamp')
                    conversation_data[chat_id] = {
                        'conversation_id': chat_id,
                        'session': session,
                        'is_group': chat.get('isGroup', False),
                        'conversation_name': chat.get('name', chat_id),
                        'last_message_at': datetime.fromtimestamp(last_msg_timestamp, tz=pytz.utc) if last_msg_timestamp else None,
                    }

            # Fetch existing conversations
            existing_conversations = {
                conv.conversation_id: conv
                for conv in Conversation.objects.filter(
                    session=session,
                    conversation_id__in=conversation_data.keys()
                )
            }

            # Create new conversations
            conversations_to_create = [
                Conversation(**data)
                for conv_id, data in conversation_data.items()
                if conv_id not in existing_conversations
            ]

            if conversations_to_create:
                created = Conversation.objects.bulk_create(
                    conversations_to_create,
                    ignore_conflicts=True
                )
                print(f"Created {len(created)} new conversations")

            # Update existing conversations with latest data
            conversations_to_update = []
            for conv_id, existing_conv in existing_conversations.items():
                new_data = conversation_data[conv_id]
                # Update name and last_message_at if changed
                if (existing_conv.conversation_name != new_data['conversation_name'] or
                    existing_conv.last_message_at != new_data['last_message_at']):
                    existing_conv.conversation_name = new_data['conversation_name']
                    existing_conv.last_message_at = new_data['last_message_at']
                    existing_conv.updated_at = datetime.now(tz=pytz.utc)
                    conversations_to_update.append(existing_conv)

            if conversations_to_update:
                Conversation.objects.bulk_update(
                    conversations_to_update,
                    ['conversation_name', 'last_message_at', 'updated_at']
                )
                print(f"Updated {len(conversations_to_update)} existing conversations")

            # Re-fetch to get complete mapping including newly created
            all_conversations = {
                conv.conversation_id: conv
                for conv in Conversation.objects.filter(
                    session=session,
                    conversation_id__in=conversation_data.keys()
                )
            }

            return all_conversations

        except Exception as e:
            print(f"Error in bulk_create_conversations_from_chats: {e}")
            # Return empty dict, messages will be saved without conversation reference
            return {}

    @classmethod
    def bulk_save_parsed_messages(cls, parsed_messages_list, conversation_map, dry_run=False, batch_size=100):
        """
        Bulk save messages with duplicate checking and batching for fault tolerance
        """
        if dry_run:
            print(f"{len(parsed_messages_list)} messages will be inserted.")
            return

        try:
            # Get the session from the first message (all messages in a batch should have the same session)
            batch_session = parsed_messages_list[0].get('session') if parsed_messages_list else None
            
            # Get existing message IDs and their statuses for this session
            msg_ids = [msg.get('msg_id') for msg in parsed_messages_list if msg.get('msg_id')]
            existing_messages = Message.objects.filter(
                session=batch_session, 
                msg_id__in=msg_ids
            ).values('msg_id', 'status')
            existing_msg_map = {msg['msg_id']: msg['status'] for msg in existing_messages}

            # Prepare messages to create and update
            messages_to_create = []
            messages_to_update = []
            
            # Track which conversations had messages in this batch
            affected_conversations = set()

            for parsed_data in parsed_messages_list:
                msg_id = parsed_data.get('msg_id')
                if not msg_id:
                    continue

                # Add conversation reference
                group_id = parsed_data.get('group_id')
                if group_id and group_id in conversation_map:
                    parsed_data['conversation'] = conversation_map[group_id]
                    affected_conversations.add(group_id)

                # Check if message exists and handle based on status
                if msg_id in existing_msg_map:
                    existing_status = existing_msg_map[msg_id]
                    if existing_status == Message.Status.SYNCED:
                        # Skip if already synced
                        continue
                    elif existing_status == Message.Status.PENDING:
                        # Queue for update from PENDING to SYNCED
                        messages_to_update.append(msg_id)
                else:
                    # New message, set status to SYNCED
                    parsed_data['status'] = Message.Status.SYNCED
                    messages_to_create.append(Message(**parsed_data))

            # Update PENDING messages to SYNCED (filter by session and msg_id)
            if messages_to_update:
                updated_count = Message.objects.filter(
                    session=batch_session,
                    msg_id__in=messages_to_update
                ).update(status=Message.Status.SYNCED)
                print(f"Updated {updated_count} messages from PENDING to SYNCED")

            # Bulk create in batches for fault tolerance
            if messages_to_create:
                total_created = 0
                for i in range(0, len(messages_to_create), batch_size):
                    batch = messages_to_create[i:i + batch_size]
                    try:
                        with transaction.atomic():
                            created = Message.objects.bulk_create(batch, ignore_conflicts=True)
                            total_created += len(created)
                            print(f"Batch {i//batch_size + 1}: Inserted {len(created)} messages")
                    except Exception as e:
                        print(f"Error in batch {i//batch_size + 1}: {e}")
                        # Try individual inserts for failed batch
                        for msg in batch:
                            try:
                                Message.objects.get_or_create(
                                    session=msg.session,
                                    msg_id=msg.msg_id,
                                    defaults={field.name: getattr(msg, field.name)
                                             for field in msg._meta.fields if field.name != 'id'}
                                )
                                total_created += 1
                            except Exception as inner_e:
                                print(f"Failed to save message {msg.msg_id}: {inner_e}")

                print(f"Total: Bulk inserted {total_created} messages successfully.")
            else:
                print("No new messages to insert.")

            # Update conversation.last_message_at by fetching the latest message from database
            if affected_conversations:
                conversations_to_update = []
                for group_id in affected_conversations:
                    if group_id in conversation_map:
                        conversation = conversation_map[group_id]
                        # Fetch the latest message for this conversation from the database
                        latest_message = Message.objects.filter(
                            conversation=conversation
                        ).order_by('-timestamp').first()
                        
                        if latest_message and latest_message.timestamp:
                            # Only update if this timestamp is newer than existing one
                            if conversation.last_message_at is None or latest_message.timestamp > conversation.last_message_at:
                                conversation.last_message_at = latest_message.timestamp
                                conversation.updated_at = datetime.now(tz=pytz.utc)
                                conversations_to_update.append(conversation)
                
                if conversations_to_update:
                    Conversation.objects.bulk_update(
                        conversations_to_update,
                        ['last_message_at', 'updated_at']
                    )
                    print(f"Updated last_message_at for {len(conversations_to_update)} conversations")

        except Exception as e:
            print(f"Critical error in bulk_save_parsed_messages: {e}")
            raise

    
    @staticmethod
    def parse_chats_data(chats_data):
        parsed_chats = []
        for chat in chats_data:
            print(chat.get('name'))
            if chat.get('isGroup') == True:
                parsed_chats.append({
                    'isGroup': chat.get('isGroup', False),
                    'group_data': {
                        'group_id': chat.get('groupMetadata', {}).get('id', {}).get('_serialized', None),
                        'group_name': chat.get('name', None),
                    },
                    'pinned': chat.get('pinned', False),
                    'unread_count': chat.get('unreadCount', 0),
                    'last_message': {
                        'body': chat.get('lastMessage', {}).get('body', None),
                        'timestamp': datetime.fromtimestamp(chat.get('lastMessage', {}).get('timestamp', None), tz=pytz.utc) if chat.get('lastMessage', {}).get('timestamp') else None,
                        'from_user': chat.get('lastMessage', {}).get('from', None),
                        'message_type': chat.get('lastMessage', {}).get('type', None)
                    }
                })
            else:

                parsed_chats.append({
                    'user_data': {
                        'user_id': chat.get('id', {}).get('_serialized', None),
                        'user_name': chat.get('name', None)
                    },
                    'is_group': chat.get('isGroup', False),
                    'pinned': chat.get('pinned', False),
                    'unread_count': chat.get('unreadCount', 0),
                    'last_message': {
                        'body': chat.get('lastMessage', {}).get('body', None),
                        'timestamp': datetime.fromtimestamp(chat.get('lastMessage', {}).get('timestamp', None), tz=pytz.utc) if chat.get('lastMessage', {}).get('timestamp') else None,
                        'from_user': chat.get('lastMessage', {}).get('from', None),
                        'message_type': chat.get('lastMessage', {}).get('type', None)
                    }
                })
        return parsed_chats



def write_media_to_s3(sender, attachment_data, session_id):
    try:

        sender = sender[:-5]
        file_content = attachment_data["data"]
        mimetype = attachment_data["mimetype"]

        # Determine file extension
        ext = mimetypes.guess_extension(mimetype) or "unknown"

        # Decode base64 data first
        file_bytes = base64.b64decode(file_content)

        if mimetype in ['audio/ogg', 'audio/opus', 'audio/ogg; codecs=opus']:
            file_bytes = convert_ogg_to_mp3(file_bytes)
            ext = '.mp3'
            mimetype = 'audio/mp3'

        file_name = f"whatsapp_hub_media/{session_id}/{sender}-{int(time.time() * 1000)}{ext}"

        upload_media_to_s3(file_name, file_bytes, mimetype)
        return file_name

    except Exception as e:
        print("Error:", e)
        return None
    


def convert_ogg_to_mp3(file_content):
   try:
       with tempfile.NamedTemporaryFile(delete=False) as input_file:
           input_file.write(file_content)
           input_path = input_file.name

       output_path = input_path + '.mp3'

       # Use ffmpeg-python for conversion
       ffmpeg.input(input_path).output(output_path, acodec='libmp3lame').run(overwrite_output=True)

       with open(output_path, 'rb') as output_file:
           converted_content = output_file.read()

       os.unlink(input_path)
       os.unlink(output_path)

       file_content = converted_content
       return file_content

   except Exception as e:
       print(f"Error during audio conversion: {e}")
       return False
   


def save_server_status(session_id, status):

    print("Saving server status : ", session_id)

    session = Session_Data.objects.filter(session_id=session_id).first()
    Session_Status.objects.create(session=session, status=status, created_at=datetime.now())
