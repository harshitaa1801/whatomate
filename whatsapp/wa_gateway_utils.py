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

    def restart_session(self, session_id):
        endpoint = f"session/restart/{session_id}/"
        return self._send_request(endpoint, 'GET', timeout=10)