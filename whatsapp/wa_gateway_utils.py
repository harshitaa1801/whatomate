import json
import requests

from whatsapp_chat_viewer_backend import settings
import logging

logger = logging.getLogger(__name__)


class WhatsappGatewayHelper:
    def _send_request(self, endpoint, request_type, payload=None, query_params=None, timeout=10):
        headers = {
            "accept": "application/json",
            "x-api-key": settings.WHATSAPP_API_KEY,
        }

        url = f"{settings.WHATSAPP_API_BASE_URL}/{endpoint}"

        try:
            if request_type == 'POST':
                response = requests.post(
                    url, headers=headers, json=payload
                )

            elif request_type == 'GET':
                response = requests.get(
                    url, headers=headers, params=query_params
                )

            if response.status_code in [200, 201]:
                return response
            else:
                logger.error(f"Failed to send request to Whatsapp Gateway. Status Code: {response.status_code}, Response: {response.text}")
                return None

        except Exception as e:
            logger.error(f"Error occured while processing request to Whatsapp Gateway: {e}")
            return None

    def _get_payload_to_send_message(self, session_name, content, group_id, message_id, mentions, media_path=None):
        """Build payload and URL for sending a WhatsApp message."""
        from .models import Message

        message_url = None
        payload = {
            "chatId": group_id,
            "contentType": "string",
        }
        
        if message_id:
            reply_msg_id = None
            message_url = f'message/reply/{session_name}/'
            if message_id:
                try:
                    message_obj = Message.objects.get(id=message_id)
                    reply_msg_id = message_obj.msg_id
                except Message.DoesNotExist:
                    logger.error(f"WhatsappMessage with id {message_id} does not exist")
                    return None, None
            payload.update({
                "content": content,
                "messageId": reply_msg_id
            })
        else:
            message_url = f'client/sendMessage/{session_name}/'
            payload.update({
                "content": content
            })

        if mentions:
            print("Mentions received:", mentions)
            payload['options'] = {
                "mentions": mentions
            }

        if media_path:
            if 'options' not in payload:
                payload['options'] = {}
            payload['options']['caption'] = content
            payload.update({
                "contentType": "MessageMediaFromURL",
                "content": media_path
            })

        return payload, message_url


    def start_session(self, session_id):
        endpoint = f"session/start/{session_id}/"
        return self._send_request(endpoint, 'GET', timeout=10)

    def generate_qr_code(self, session_id):
        endpoint = f"session/qr/{session_id}/image"
        return self._send_request(endpoint, 'GET', timeout=10)

    def check_status(self, session_id):
        endpoint = f"session/status/{session_id}"
        return self._send_request(endpoint, 'GET', timeout=10)

    def terminate_session(self, session_id):
        endpoint = f"session/terminate/{session_id}/"
        return self._send_request(endpoint, 'GET', timeout=10)

    def get_chats(self, session_id):
        endpoint = f"client/getChats/{session_id}/"
        return self._send_request(endpoint, 'GET', timeout=60)

    def get_messages(self, session_id, chat_id):
        payload = {
            'chatId': f'{chat_id}',
            'searchOptions': {
                'limit': f'{settings.WHATSAPP_MSG_SYNC_LIMIT}',
            },
        }
        endpoint = f"chat/fetchMessages/{session_id}"
        return self._send_request(endpoint, 'POST', payload=payload, timeout=60)

    def restart_session(self, session_id):
        endpoint = f"session/restart/{session_id}/"
        return self._send_request(endpoint, 'GET', timeout=10)
    
    def send_message(self, session_name, chat_id, content, message_id=None, mentions=None, media_path=None):
        """Send a WhatsApp message through the gateway."""
        payload, message_url = self._get_payload_to_send_message(
            session_name, content, chat_id, message_id, mentions, media_path
        )

        print("Payload to send:", payload)
        print("Message URL:", message_url)

        if not payload:
            logger.error("Unable to form payload for sending message")
            return None

        return self._send_request(message_url, 'POST', payload=payload, timeout=10)

    def get_group_members(self, session_id, group_id):
        endpoint = f"groupChat/getClassInfo/{session_id}"
        data = {
            "chatId": group_id
            }
        
        return self._send_request(endpoint, 'POST', payload=data, timeout=10)

    def download_media(self, session_id, chat_id, message_id):
        """Download media from a WhatsApp message."""
        endpoint = f"message/downloadMedia/{session_id}"
        payload = {
            "chatId": chat_id,
            "messageId": message_id,
        }
        
        return self._send_request(endpoint, 'POST', payload=payload, timeout=30)

    def get_session_phone_number(self, session_id):
        endpoint = f"client/getClassInfo/{session_id}"
        response = self._send_request(endpoint, 'GET', timeout=10)
        
        if response and response.status_code == 200:
            msg = response.json()
            if msg.get("success"):
                user_number = msg.get("sessionInfo", {}).get("wid", {}).get("user")
                return user_number
            else:
                logger.error(f"Failed to get user number: {msg}")
                return None
        else:
            logger.error(f"Failed to get user number, invalid response")
            return None