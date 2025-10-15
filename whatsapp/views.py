from datetime import datetime, timedelta
import uuid
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from services.aws import generate_presigned_url, upload_media_to_s3
from whatsapp.tasks import link_user_number_with_session, sync_chats
from whatsapp_chat_viewer_backend.settings import (
    WHATSAPP_API_BASE_URL,
    WHATSAPP_API_KEY,
    WHATSAPP_MSG_SYNC_LIMIT
)
import requests
import time
import mimetypes
import os
from .models import (
    Conversation,
    Message,
    Session_Data,
    Session_Status,
    SyncTask,
    WhatsappContacts,
)
from users.models import Profile
from django.http import HttpResponse, JsonResponse
from django.db.models import F
import json
from django.core.exceptions import ObjectDoesNotExist
from .serializers import getActiveSessionsListSerializer, getSessionsListSerializer
from django.utils import timezone
from rest_framework.permissions import AllowAny
from rest_framework.decorators import permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated

from .utils import get_default_db_connection
from .whatsapp_helper import MessageParser, save_server_status
from .sql import get_group_msg_sql
from .wa_gateway_utils import WhatsappGatewayHelper

from django.contrib.auth.models import User

class startSession(APIView):
    permission_classes = [IsAuthenticated]


    def _get_valid_session(self, session: Session_Data):
        wg_client = WhatsappGatewayHelper()
        
        last_session_status = wg_client.check_status(session_id=session.session_id)
        if last_session_status and last_session_status.json().get('message') == 'session_not_found':
            wg_client.start_session(session_id=session.session_id)
        return session.session_id

    def post(self, request, *args, **kwargs):
        from team.models import Organisation, OrganisationMember

        try:
            user = request.user

            organisation_id = request.data.get('organisation_id')  # Optional
            organisation = None

            # If organisation_id is provided, validate user is admin
            if organisation_id:
                try:
                    organisation = Organisation.objects.get(id=organisation_id, is_active=True)
                    member = OrganisationMember.objects.get(
                        organisation=organisation,
                        user=user
                    )
                    if member.role != 'admin':
                        return Response(
                            {"success": "false", "error": "Only organisation admins can create sessions"},
                            status=status.HTTP_403_FORBIDDEN
                        )

                    # Check organisation session limit (2 per organisation)
                    if Session_Data.objects.filter(organisation=organisation).count() >= 5:
                        last_session = Session_Data.objects.filter(organisation=organisation).first()
                        session_id = self._get_valid_session(last_session)
                        return Response(
                            {
                                "success": "true",
                                "sessionID": session_id,
                            },
                            status=status.HTTP_200_OK,
                        )
                except Organisation.DoesNotExist:
                    return Response(
                        {"success": "false", "error": "Organisation not found"},
                        status=status.HTTP_404_NOT_FOUND
                    )
                except OrganisationMember.DoesNotExist:
                    return Response(
                        {"success": "false", "error": "You are not a member of this organisation"},
                        status=status.HTTP_403_FORBIDDEN
                    )
            else:
                # Personal session - check user limit
                if Session_Data.objects.filter(user=user, organisation__isnull=True).count() >= 5:
                    last_session = Session_Data.objects.filter(user=user, organisation__isnull=True).first()
                    session_id = self._get_valid_session(last_session)
                    return Response(
                        {
                            "success": "true",
                            "sessionID": session_id,
                        },
                        status=status.HTTP_200_OK,
                    )

            session_uuid = uuid.uuid4()

            while True:
                if Session_Data.objects.filter(session_id=session_uuid).exists():
                    print(f"UUID {session_uuid} already exists, generating a new one.")
                    session_uuid = uuid.uuid4()
                else:
                    break

            session_id = Session_Data.objects.create(
                user=user,
                organisation=organisation,
                session_id=session_uuid
            ).session_id

            wg_client = WhatsappGatewayHelper()
            response = wg_client.start_session(session_id=session_id)
            if not response:
                return Response({"success": "false", "message": "Failed to connect to Whatsapp Gateway"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            response = response.json()
            response["sessionID"] = session_id

            return Response(response, status=200)
        except Exception as e:
            msg = {"success": "false", "error": str(e)}
            return Response(msg, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class generateQRCode(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):

        try:
            data = request.data
            session_id = data.get("sessionID")

            wg_client = WhatsappGatewayHelper()
            response = wg_client.generate_qr_code(session_id=session_id)
            return HttpResponse(
                response, status=response.status_code, content_type = response.headers.get('content-type')
            )
        except Exception as e:
            return Response(
                {"success": "false", "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class sessionStatus(APIView):
    permission_classes = [IsAuthenticated]

    def check_user_session_status(user_id, session_id):

        wg_client = WhatsappGatewayHelper()
        response_obj = wg_client.check_status(session_id=session_id)
        if not response_obj:
            return False, Response({"success": "false", "message": "Failed to connect to Whatsapp Gateway"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        response = response_obj.json()
        is_already_synced = False
        print(response)
        print(user_id)

        if response["success"]:

            session = Session_Data.objects.filter(session_id=session_id).first()
            if session:
                session.session_id=session_id
                session.is_active=True
                session.first_connected_at=timezone.now()
                session.updated_at=timezone.now()
                session.save()

                Session_Status.objects.create(
                    session=session,
                    status=response.get("state", '').lower(),
                    created_at=timezone.now()
                )
                    
                if SyncTask.objects.filter(session=session).exclude(status=SyncTask.Status.FAILED).exists():
                    is_already_synced = True

            try:
                link_user_number_with_session.apply_async(args=[session_id], countdown=4)
            except Exception as e:
                print(f"Error in linking user number with session: {e}")

            response['is_already_synced'] = is_already_synced
            return True, Response(response, status=response_obj.status_code)
        else:
            response['is_already_synced'] = is_already_synced
            return False, Response(response, status=response_obj.status_code)

    def post(self, request, *args, **kwargs):
        try:
            user = request.user
            user_id = user.id
            data = request.data
            session_id = data.get("sessionID")
            is_valid, response = sessionStatus.check_user_session_status(
                user_id, session_id
            )
            print(response)
            return response
        except ObjectDoesNotExist:
            return Response(
                {
                    "success": "false",
                    "state": "null",
                    "message": "Session ID does not exist.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        except Exception as e:
            print(e)
            return Response(
                {"success": "false", "state": "null", "message": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )



class restartSession(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        try:
            user = request.user
            data = request.data
            session_id = data.get("sessionID")

            wg_client = WhatsappGatewayHelper()
            response_obj = wg_client.restart_session(session_id=session_id)
            if not response_obj:
                return Response({"success": "false", "message": "Failed to connect to Whatsapp Gateway"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            response = response_obj.json()

            is_success = response["success"]
            if is_success == True:
                response.update({"sessionID": session_id})
                
                return Response(response, status=200)
            else:
                if response.get("message") == "session_not_found":
                    wg_client.start_session(session_id=session_id)
                    response['success'] = True
                    response.update({"sessionID": session_id})
                else:
                    wg_client.terminate_session(session_id=session_id)
                    wg_client.start_session(session_id=session_id)
                    response['success'] = True
                    response.update({"sessionID": session_id})

                return Response(response, status=200)
        except ObjectDoesNotExist:
            return Response(
                {"success": "false", "error": "Session ID does not exist."},
                status=status.HTTP_404_NOT_FOUND,
            )
        except Exception as e:
            return Response(
                {"success": "false", "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
class activeSessionsList(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        from team.models import OrganisationMember
        from django.db.models import Q

        try:
            user = request.user

            # Get user's organisations
            user_organisations = OrganisationMember.objects.filter(
                user=user
            ).values_list('organisation_id', flat=True)

            # Get sessions: personal sessions OR organisation sessions
            sessions = Session_Data.objects.filter(
                Q(user=user, organisation__isnull=True) |  # Personal sessions
                Q(organisation_id__in=user_organisations)   # Organisation sessions
            ).filter(is_active=True).select_related('organisation')

            session_list = []
            for session in sessions:
                session_data = {
                    "id": session.id,
                    "user_id": session.user_id,
                    "created_at": session.created_at,
                    "sessionId": session.session_id,
                    "updated_at": session.updated_at,
                    "is_active": session.is_active,
                    "session_name": session.session_name,
                    "description": session.session_description,
                    "phone_number": session.phone_number,
                    "organisation_id": session.organisation_id if session.organisation else None,
                    "organisation_name": session.organisation.name if session.organisation else None,
                }
                session_list.append(session_data)

            serializer = getActiveSessionsListSerializer(
                data={"session_list": session_list, "session_count": len(session_list)}
            )
            serializer.is_valid(raise_exception=True)
            return Response(
                {
                    "success": "true",
                    "session_list": serializer.data["session_list"],
                    "session_count": serializer.data["session_count"],
                },
                status=status.HTTP_200_OK,
            )
        except ObjectDoesNotExist:
            return Response(
                {"success": "false", "error": "Session ID does not exist."},
                status=status.HTTP_404_NOT_FOUND,
            )
        except Exception as e:
            return Response(
                {"success": "false", "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class getSessionsList(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        from team.models import OrganisationMember
        from django.db.models import Q, OuterRef, Subquery
        from datetime import timedelta
        from whatsapp.models import Session_Status

        try:
            user = request.user

            # Get user's organisations
            user_organisations = OrganisationMember.objects.filter(
                user=user
            ).values_list('organisation_id', flat=True)

            # Get sessions: personal sessions OR organisation sessions
            sessions = Session_Data.objects.filter(
                Q(user=user, organisation__isnull=True) |  # Personal sessions
                Q(organisation_id__in=user_organisations)   # Organisation sessions
            ).filter(first_connected_at__isnull=False).select_related('organisation')

            # Fetch all latest status entries for sessions in a single query
            latest_status_subquery = Session_Status.objects.filter(
                session=OuterRef('pk')
            ).order_by('-created_at').values('status', 'created_at')[:1]
            
            sessions = sessions.annotate(
                latest_status=Subquery(latest_status_subquery.values('status')),
                latest_status_time=Subquery(latest_status_subquery.values('created_at'))
            )

            session_list = []
            current_time = timezone.now()
            
            for session in sessions:
                # Determine the status based on latest status entry
                if session.latest_status and session.latest_status_time:
                    time_difference = current_time - session.latest_status_time
                    if time_difference > timedelta(minutes=5):
                        session_status = 'disconnected'
                    else:
                        session_status = session.latest_status
                else:
                    session_status = 'disconnected'  # No status entry found
                
                session_data = {
                    "id": session.id,
                    "user_id": session.user_id,
                    "created_at": session.created_at,
                    "sessionId": session.session_id,
                    "updated_at": session.updated_at,
                    "is_active": session.is_active,
                    "session_name": session.session_name,
                    "description": session.session_description,
                    "phone_number": session.phone_number,
                    "organisation_id": session.organisation_id if session.organisation else None,
                    "organisation_name": session.organisation.name if session.organisation else None,
                    "status": session_status,
                }
                session_list.append(session_data)

            serializer = getSessionsListSerializer(
                data={"session_list": session_list, "session_count": len(session_list)}
            )
            serializer.is_valid(raise_exception=True)
            return Response(
                {
                    "success": "true",
                    "session_list": serializer.data["session_list"],
                    "session_count": serializer.data["session_count"],
                },
                status=status.HTTP_200_OK,
            )
        except ObjectDoesNotExist:
            return Response(
                {"success": "false", "error": "Session ID does not exist."},
                status=status.HTTP_404_NOT_FOUND,
            )
        except Exception as e:
            return Response(
                {"success": "false", "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class terminateSession(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        try:
            user = request.user
            data = request.data
            session_id = data.get("sessionID")

            wg_client = WhatsappGatewayHelper()
            response_obj = wg_client.terminate_session(session_id=session_id)
            if not response_obj:
                return Response({"success": "false", "message": "Failed to connect to Whatsapp Gateway"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            response = response_obj.json()

            is_success = response["success"]
            if is_success == True:
                session = Session_Data.objects.filter(
                    user=user, session_id=session_id
                ).first()
                session.is_active=False
                session.updated_at=timezone.now()
                session.save()
                Session_Status.objects.create(
                    session=session,
                    status="disconnected",
                    created_at=timezone.now()
                )
                return Response(response, status=200)
            else:
                if response.get('message') == 'session_not_found':
                    session = Session_Data.objects.filter(
                        user=user, session_id=session_id
                    )
                    session.is_active=False
                    session.updated_at=timezone.now()
                    session.save()
                    Session_Status.objects.create(
                        session=session,
                        status="disconnected",
                        created_at=timezone.now()
                    )
                    response['success'] = True
                    return Response(response, status=200)
                return Response(response, status=500)
        except ObjectDoesNotExist:
            return Response(
                {"success": "false", "error": "Session ID does not exist."},
                status=status.HTTP_404_NOT_FOUND,
            )
        except Exception as e:
            return Response(
                {"success": "false", "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class terminateAllSession(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        terminated_uuid_list = {}
        try:
            wg_client = WhatsappGatewayHelper()
            user = request.user
            session_ids = Session_Data.objects.filter(
                user=user
            ).values_list("session_id", flat=True)
            for uuid in session_ids:
                try:
                    response_obj = wg_client.terminate_session(session_id=uuid)
                    if not response_obj:
                        terminated_uuid_list[uuid] = "Failed to connect to Whatsapp Gateway"
                        continue
                    response = response_obj.json()
                    is_success = response["success"]
                    if is_success == True:
                        terminated_uuid_list[uuid] = "Terminated"
                    elif is_success == False:
                        if response["message"] == "session_not_found":
                            terminated_uuid_list[uuid] = "Terminated"
                        else:
                            terminated_uuid_list[uuid] = response["message"]

                except Exception as e:
                    terminated_uuid_list[uuid] = str(e)

            Session_Data.objects.filter(
                user=user, session_id__in=list(terminated_uuid_list.keys())
            ).update(is_active=False, updated_at=timezone.now())

        except Exception as e:
            terminated_uuid_list[uuid] = str(e)

        return Response(
            {"success": "false", "message": terminated_uuid_list},
            status=status.HTTP_200_OK,
        )



class getOldChats(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        user = request.user
        session_id = request.data.get("sessionID")

        try:
            session = Session_Data.objects.get(user=user, session_id=session_id, is_active=True)
        except Session_Data.DoesNotExist:
            return Response(
                {"success": "false", "error": "Invalid session ID or session is not active."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            task = sync_chats.delay(session_id, user_id=user.id)

            # Create SyncTask record
            from .models import SyncTask
            sync_task = SyncTask.objects.create(
                user=user,
                session=session,
                task_id=task.id,
                status=SyncTask.Status.IN_PROGRESS
            )

            return Response({
                "message": "Messages are syncing in background",
                "sync_task_id": sync_task.id,
                "task_id": task.id
            }, status=status.HTTP_200_OK)

        except Exception as e:
            print(f"Error in triggering sync task: {e}")
            return Response(
                {"success": "false", "error": "Failed to trigger chat sync."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class getSyncStatus(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        user = request.user
        sync_task_id = request.query_params.get("sync_task_id")
        session_id = request.query_params.get("session_id")

        from .models import SyncTask

        try:
            if sync_task_id:
                sync_task = SyncTask.objects.get(id=sync_task_id, user=user)
            elif session_id:
                # Get the latest sync task for this session
                sync_task = SyncTask.objects.filter(
                    session__session_id=session_id,
                    user=user
                ).order_by('-initiated_at').first()

                if not sync_task:
                    return Response(
                        {"success": False, "error": "No sync task found for this session."},
                        status=status.HTTP_404_NOT_FOUND,
                    )
            else:
                return Response(
                    {"success": False, "error": "Either sync_task_id or session_id is required."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            response_data = {
                "success": True,
                "sync_task_id": sync_task.id,
                "status": sync_task.status,
                "initiated_at": sync_task.initiated_at,
                "completed_at": sync_task.completed_at,
                "error_message": sync_task.error_message,
                "progress": {
                    "total": sync_task.total_chats,
                    "synced": sync_task.synced_chats
                }
            }

            return Response(response_data, status=status.HTTP_200_OK)

        except SyncTask.DoesNotExist:
            return Response(
                {"success": False, "error": "Sync task not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        except Exception as e:
            print(f"Error fetching sync status: {e}")
            return Response(
                {"success": False, "error": "Failed to fetch sync status."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class getContacts(APIView):
    def post(self, request, *args, **kwargs):
        user = request.user
        try:
            data = request.data
            session_id = data.get("sessionID")
            user_metadata = Session_Data.objects.get(
                session_id=session_id, user=user
            )
            contacts = WhatsappContacts.objects.filter(session_id=user_metadata)
            if contacts.exists():
                contact_list = []
                for contact in contacts:
                    contact_info = {
                        "contact_id": contact.contact_id,
                        "name": contact.name,
                        "number": contact.number,
                    }
                    contact_list.append(contact_info)
                return JsonResponse(
                    {
                        "success": "true",
                        "contacts": contact_list,
                        "contacts_count": len(contact_list),
                    }
                )
            else:
                return JsonResponse(
                    {
                        "success": "false",
                        "error": "No Contacts found for the provided session ID",
                    }
                )
        except Session_Data.DoesNotExist:
            return JsonResponse(
                {
                    "success": "false",
                    "error": "User data not found for the provided session ID",
                },
                status=404,
            )
        except Exception as e:
            msg = {"success": "false", "error": str(e)}
            return Response(msg, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class getGroupsMsg(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        conn, cur = get_default_db_connection()
        try:
            user = request.user
            user_id = user.id
            data = request.data
            group_id = data.get("group_id")
            if not group_id:
                group_id = data.get('user_id')

            session_id = data.get("session_id")
            cursor = data.get("cursor")
            direction = data.get("direction", "prev")
            limit = data.get("limit", 100)

            if direction not in ["prev", "next"]:
                return Response(
                    {"success": "false", "message": "direction is invalid. Must be 'prev' or 'next'."},
                    status=status.HTTP_400_BAD_REQUEST)

            if not user_id or not group_id or not session_id:
                return Response(
                    {"success": "false", "error": "one or more fields not provided."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            validate_group_and_user = Session_Data.objects.filter(
                user_id=user_id, session_id=session_id
            ).values_list()
            if not validate_group_and_user:
                return Response(
                    {
                        "success": "false",
                        "error": f"User is not authorized to get messages from the group or provided deatils are invalid.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            id = Session_Data.objects.filter(session_id=session_id,phone_number__isnull=False).values_list('id', flat=True).first()

            sql = get_group_msg_sql(
                group_id=group_id,
                session_id=id,
                user_id=user_id,
                cursor=cursor,
                direction=direction,
                limit=limit
            )

            cur.execute(sql)
            msg = cur.fetchall()
            messages = msg[::-1]
            messages_list = [
                {
                    "id": id,
                    "msg_id": msg_id,
                    "from_user": from_user,
                    "to_user": to_user,
                    "author": author,
                    "author_name": author_name,
                    "body": body,
                    "message_type": message_type,
                    "timestamp": timestamp,
                    "has_media": has_media,
                    "media_base64": media_base64,
                    "media_path": media_path,
                    "from_me": from_me,
                    "has_quoted_msg": has_quoted_msg,
                    "quoted_msg_id": quoted_msg_id,
                    "quoted_msg": quoted_msg,
                    "quoted_participant": quoted_participant,
                    "quoted_participant_name": quoted_participant_name,
                    "vcards": vcards,
                    "is_gif": is_gif,
                    "status": msg_status,
                }
                for id, msg_id, from_user, to_user, author, author_name, body, message_type, timestamp, has_media, media_base64, media_path, from_me, has_quoted_msg, quoted_msg_id, quoted_msg, quoted_participant, quoted_participant_name, vcards, is_gif, msg_status in messages
            ]
            return Response({"data": messages_list}, status=status.HTTP_200_OK)
        except Exception as e:
            print(f"error in getGroupMsg {e}")
            return Response(
                {"success": "false", "error": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        finally:
            if conn:
                conn.close()


@permission_classes([AllowAny])
class webhook(APIView):
    def post(self, request, *args, **kwargs):
        data = request.data
        dataType = data.get("dataType")
        message = data.get("data")
        session_id = data.get("sessionId")

        print("webhook received: ", data)
        if dataType in ["message_create", "message_create_media"]:
            try:
                session = Session_Data.objects.get(session_id=session_id,phone_number__isnull=False)
            except Session_Data.DoesNotExist:
                return Response(
                    {"success": "false", "message": "session_id is does not exists"},
                    status=status.HTTP_404_NOT_FOUND,
                )
            print("session:", session)
            
            parsed_data = MessageParser.parse_message_create(
                session=session, message=message
            )
            if not parsed_data:
                print("No parsable data found in message, skipping.")
                return Response("ok")
            groups_to_exclude = ["status@broadcast"]
            # Check if parsed_data.get("group_id") is in the list
            for name in groups_to_exclude:
                if parsed_data.get("group_id") == name:
                    print(f"This message is in exclued group: {name}. not saving.")
                    return Response("ok")


            print("Saving message to database...")

            MessageParser.save_parsed_message_create(parsed_data, session)
            
            print("Saved message from webhook to database.")
            
        if dataType in ['message_create', 'message_create_media', 'message', 'group_leave', 'group_join']:
            save_server_status(session_id, 'connected')
        elif dataType in ['disconnected']:
            save_server_status(session_id, dataType)

        return Response("ok")


class getChats(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        try:
            user = request.user
            data = request.data
            session_id = data.get("sessionID")

            try:
                Session_Data.objects.get(user=user, session_id=session_id)
            except Session_Data.DoesNotExist:
                return Response(
                    {"success": "false", "error": "Invalid session ID or session is not active."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            
            conversations = Conversation.objects.filter(
                session_id__session_id=session_id
                ).values(
                    'conversation_id', 'is_group', 'session_id__session_name', 'conversation_name'
                    ).order_by(F('last_message_at').desc(nulls_last=True))


            conversation_ids = [conv['conversation_id'] for conv in conversations]
            latest_msgs = (
                Message.objects.filter(conversation__conversation_id__in=conversation_ids)
                .order_by('conversation__conversation_id', '-timestamp')
                .distinct('conversation__conversation_id')
                .values('conversation__conversation_id', 'body', 'timestamp')
            )
            latest_msg_map = {msg['conversation__conversation_id']: {'last_message': msg['body'], 'timestamp': msg['timestamp']} for msg in latest_msgs}
            parsed_data = []
            for conv in conversations:
                parsed_data.append({
                    'isGroup': conv['is_group'],
                    'group_data': {
                        'group_id': conv['conversation_id'],
                        'group_name': conv['conversation_name'],
                    } if conv['is_group'] else None,
                    'user_data': {
                        'user_id': conv['conversation_id'],
                        'user_name': conv['conversation_name'],
                    } if not conv['is_group'] else None,
                    'session_name': conv['session_id__session_name'],
                    'last_message': {
                        'body': latest_msg_map.get(conv['conversation_id'], {}).get('last_message', None),
                        'timestamp': latest_msg_map.get(conv['conversation_id'], {}).get('timestamp', None),
                    } if conv['conversation_id'] in latest_msg_map else {'body': None, 'timestamp': None}
                })


            return Response({"data": parsed_data}, status=status.HTTP_200_OK)
        except Exception as e:    
            print(f"error in getChats {e}")
            return Response(
                {"success": "false", "error": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )



@api_view(['POST'])
def send_whatsapp_message(request):
    content = request.data.get('content')
    chat_id = request.data.get('chat_id')
    message_id = request.data.get('message_id', None)
    mentions = request.data.get('mentions', None)
    session_id = request.data.get('sessionID', None)
    media_file = request.FILES.get('media_file', None)

    if not session_id:
        return Response({'message': 'sessionID is required'}, status=status.HTTP_400_BAD_REQUEST)

    if not chat_id:
        return Response({'message': 'Missing Chat id is required'}, status=status.HTTP_400_BAD_REQUEST)

    if not content and not media_file:
        return Response({'message': 'Either content or media_file is required'}, status=status.HTTP_400_BAD_REQUEST)
    try:
        active_session = Session_Data.objects.get(session_id=session_id)
    except Session_Data.DoesNotExist:
        return Response({'message': 'No active session found'}, status=status.HTTP_404_NOT_FOUND)

    # Handle media file if present
    presigned_url = None
    if media_file:
        try:
            # Read the file content
            file_content = media_file.read()

            # Get the mimetype
            mimetype = media_file.content_type or mimetypes.guess_type(media_file.name)[0] or 'application/octet-stream'

            # Determine file extension
            ext = mimetypes.guess_extension(mimetype) or os.path.splitext(media_file.name)[1] or '.unknown'

            # Generate file name following the existing pattern
            file_name = f"whatsapp_hub_media/{active_session.session_id}/{chat_id}-{int(time.time() * 1000)}{ext}"

            # Upload to S3
            upload_media_to_s3(file_name, file_content, mimetype)

            # Generate presigned URL (expires in 6 minutes = 360 seconds)
            presigned_url = generate_presigned_url(file_name, expiration=360)

            if not presigned_url:
                return Response(
                    {"success": "false", "error": "Failed to generate presigned URL for media file."},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

            print(f"Media file uploaded to S3: {file_name}")
            print(f"Presigned URL generated: {presigned_url}")

        except Exception as e:
            return Response(
                {"success": "false", "error": f"Failed to upload media file: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    # Create conversation and message BEFORE queueing
    try:
        # Get or create conversation
        conversation, created = Conversation.objects.get_or_create(
            session=active_session,
            conversation_id=chat_id,
            defaults={
                'conversation_name': chat_id,
                'is_group': chat_id.endswith('@g.us')
            }
        )

        # Generate temporary message ID (will be replaced with actual ID from WhatsApp)
        temp_msg_id = f"temp_{active_session.session_id}_{int(time.time() * 1000000)}"

        # Create message with PENDING status
        pending_message = Message.objects.create(
            msg_id=temp_msg_id,
            from_user=active_session.phone_number or '',
            to_user=chat_id,
            body=content or '',
            message_type='chat',
            timestamp=timezone.now(),
            has_media=bool(media_file),
            media_path=file_name if media_file else None,
            from_me=True,
            session=active_session,
            group_id=chat_id,
            conversation=conversation,
            status=Message.Status.PENDING
        )

    except Exception as e:
        print(f"Error creating message in database: {e}")
        return Response(
            {"success": "false", "error": "Failed to create message record."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    # Queue the message for sending
    from whatsapp.tasks import send_message_task

    task = send_message_task.delay(
        message_id=pending_message.id,
        session_id=str(session_id),
        chat_id=chat_id,
        content=content,
        media_path=presigned_url,
        reply_to=message_id,
        mentions=mentions
    )

    return Response({
        'message': 'Message queued for sending',
        'message_id': pending_message.id,
        'task_id': task.id
    }, status=status.HTTP_200_OK)





@api_view(['POST'])
def get_group_members(request):
    group_id=request.data.get('group_id', None)
    session_id = request.data.get('sessionID', None)

    if not group_id:
        return Response({'message': 'No input provided'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        session = Session_Data.objects.get(session_id=session_id)
    except Session_Data.DoesNotExist:
        return Response({'message': 'Invalid session ID or session is not active.'}, status=status.HTTP_404_NOT_FOUND)

    print(session.session_name)

    group_members=[]
    try:
        wg_client = WhatsappGatewayHelper()
        response = wg_client.get_group_members(session.session_id, group_id)

        group_data = response.json()
        print(group_id)
        if 'chat' in group_data and 'groupMetadata' in group_data['chat']:

            participants_data = group_data['chat']['groupMetadata']['participants']
            
            for participant in participants_data:
                user_mobile = participant['id']['user']
                print(user_mobile)

                group_members.append({
                    "name": user_mobile,        # TODO to be changed later to contact name
                    "phone_number": user_mobile
                })
        else:
            print('Invalid format')

    except requests.exceptions.Timeout:
        return Response({'message':'Request timed out'}, status=status.HTTP_408_REQUEST_TIMEOUT)

    return Response({"data":group_members}, status=status.HTTP_200_OK)



class get_media(APIView):
    def post(self, request, *args, **kwargs):
        """Generate a presigned URL to share an S3 object

        :param message_id: string - ID of the message to fetch media for (NEW - PREFERRED)
        :param file_name: string - S3 file path (DEPRECATED - for backward compatibility)
        :param session_id: string - Session ID
        :param expiration: Time in seconds for the presigned URL to remain valid
        :return: Presigned URL as string. If error, returns None.
        """
        import base64
        
        # Get parameters from request
        message_id = request.data.get('message_id')
        file_name = request.data.get('file_name')  # DEPRECATED: Remove after frontend migration
        session_id = request.data.get('session_id')
        expiration = request.data.get('expiration', 900)

        if not session_id:
            return Response({'message': 'Session id is required'}, status=status.HTTP_400_BAD_REQUEST)

        # Validate session
        session = Session_Data.objects.filter(session_id=session_id, user=request.user).first()
        if not session:
            return Response({'message': 'Invalid session ID or session is not active.'}, status=status.HTTP_404_NOT_FOUND)
        
        # ============================================================================
        # DEPRECATED: OLD FLOW - REMOVE THIS BLOCK AFTER FRONTEND MIGRATION
        # This block supports the old file_name parameter for backward compatibility
        # TODO: Remove this entire block once frontend is updated to use message_id
        # ============================================================================
        if file_name and not message_id:
            # Legacy flow: Generate presigned URL directly from file_name
            file_content = file_name.split('/')
            if len(file_content) > 1 and file_content[1] != str(session.session_id):
                return Response({'message': 'You are not authorized to access this file.'}, status=status.HTTP_403_FORBIDDEN)

            response = generate_presigned_url(file_name, expiration)
            return Response({'temp_url': response}, status=status.HTTP_200_OK)
        # ============================================================================
        # END OF DEPRECATED BLOCK
        # ============================================================================

        # NEW FLOW: Using message_id (PREFERRED)
        if not message_id:
            return Response({'message': 'message_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Fetch message from database
        try:
            message = Message.objects.get(id=message_id, session=session)
        except Message.DoesNotExist:
            return Response({'message': 'Message not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Check if message has media
        if not message.has_media:
            return Response({'message': 'Message does not contain media'}, status=status.HTTP_400_BAD_REQUEST)
        
        # If media_path exists, use existing flow
        if message.media_path:
            # Validate that the media belongs to this session
            file_content = message.media_path.split('/')
            if len(file_content) > 1 and file_content[1] != str(session.session_id):
                return Response({'message': 'You are not authorized to access this file.'}, status=status.HTTP_403_FORBIDDEN)
            
            presigned_url = generate_presigned_url(message.media_path, expiration)
            response = Response({'temp_url': presigned_url}, status=status.HTTP_200_OK)
            response['Content-Disposition'] = f'attachment; filename="{os.path.basename(message.media_path)}"'

            return response
        
        # If media_path doesn't exist, download media from WhatsApp Gateway
        if not message.media_base64:
            return Response({'message': 'Media not available for this message'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Download media using WhatsApp Gateway API
        try:
            wg_client = WhatsappGatewayHelper()
            response = wg_client.download_media(
                session_id=session_id,
                chat_id=message.group_id,
                message_id=message.msg_id
            )
            
            if not response or response.status_code != 200:
                return Response(
                    {'message': 'Failed to download media from WhatsApp Gateway', 'error': response.text if response else 'No response from gateway'},
                    status=response.status_code if response else status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            response_data = response.json()
            media_base64 = response_data.get('messageMedia', {}).get('data')
            mimetype = response_data.get('messageMedia', {}).get('mimetype', 'application/octet-stream')
            
            if not media_base64:
                return Response({'message': 'No media data received from WhatsApp Gateway'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            # Decode base64 and upload to S3
            file_bytes = base64.b64decode(media_base64)
            
            # Determine file extension
            ext = mimetypes.guess_extension(mimetype) or '.bin'
            
            # Generate file name
            file_name = f"whatsapp_hub_media/{session.session_id}/{message.group_id}-{int(time.time() * 1000)}{ext}"
            
            # Upload to S3
            upload_media_to_s3(file_name, file_bytes, mimetype)
            
            # Update message record with media_path
            message.media_path = file_name
            message.save(update_fields=['media_path'])
            
            # Generate presigned URL
            presigned_url = generate_presigned_url(file_name, expiration)
            
            if not presigned_url:
                return Response(
                    {'message': 'Failed to generate presigned URL'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            response = Response({'temp_url': response}, status=status.HTTP_200_OK)
            response['Content-Disposition'] = f'attachment; filename="{os.path.basename(message.media_path)}"'
            return response
            
        except Exception as e:
            return Response(
                {'message': 'Error downloading and uploading media', 'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    

@api_view(['GET'])
def get_session_health(request):
    session_id = request.query_params.get('sessionID', None)
    if not session_id:
        return Response({'message': 'sessionID is required'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        session = Session_Data.objects.get(session_id=session_id)
        last_status = Session_Status.objects.filter(session=session).order_by('-created_at').first()
        if not last_status or timezone.now() - last_status.created_at > timedelta(minutes=5):
            wg_client = WhatsappGatewayHelper()
            response_obj = wg_client.check_status(session_id=session_id)
            if not response_obj:
                health_status = 'disconnected'

            response = response_obj.json()
            if response.get('success') and response.get('state') in ['CONNECTED']:
                health_status = 'connected'
            else:
                health_status = 'disconnected'
            save_server_status(session_id, health_status)

        else:
            if last_status.status in ['connected']:
                health_status = 'connected'
            else:
                health_status = 'disconnected'

        return Response({
            'session_id': session_id,
            'health_status': health_status
        }, status=status.HTTP_200_OK)
    except Session_Data.DoesNotExist:
        return Response({'message': 'Invalid session ID'}, status=status.HTTP_404_NOT_FOUND)


class syncGroupMessages(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        user = request.user
        data = request.data
        session_id = data.get("sessionID")
        group_id = data.get("group_id")

        if not session_id or not group_id:
            return Response(
                {"success": "false", "error": "session_id and group_id are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            session = Session_Data.objects.get(
                user=user, session_id=session_id, is_active=True
            )
        except Session_Data.DoesNotExist:
            return Response(
                {"success": "false", "error": "Invalid session ID or session is not active."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            wg_client = WhatsappGatewayHelper()

            # Fetch messages for the specified group
            print(f"Fetching messages for group_id: {group_id}")
            messages_response = wg_client.get_messages(session_id=session_id, chat_id=group_id)

            if not messages_response:
                return Response(
                    {"success": "false", "error": "Failed to fetch messages from WhatsApp Gateway."},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

            messages_data = messages_response.json().get("messages", [])

            # Create or update conversation for this group
            conversation = Conversation.objects.update_or_create(
                conversation_id=group_id,
                session=session,
                defaults={
                    'is_group': group_id.endswith('@g.us'),
                }
            )[0]

            conversation_map = {group_id: conversation}

            # Parse and save messages
            parsed_messages = []
            for msg in messages_data:
                try:
                    parsed_data = MessageParser.parse_message_old_data(
                        session=session, msg=msg
                    )
                    if parsed_data is not None:
                        parsed_messages.append(parsed_data)
                except Exception as e:
                    print(f"Error parsing message: {e}")
                    continue

            # Bulk save messages
            if parsed_messages:
                MessageParser.bulk_save_parsed_messages(
                    parsed_messages, conversation_map, dry_run=False
                )

                return Response(
                    {
                        "success": "true",
                        "message": f"Successfully synced {len(parsed_messages)} messages for group {group_id}",
                        "messages_count": len(parsed_messages)
                    },
                    status=status.HTTP_200_OK,
                )
            else:
                return Response(
                    {
                        "success": "true",
                        "message": "No new messages to sync.",
                        "messages_count": 0
                    },
                    status=status.HTTP_200_OK,
                )

        except Exception as e:
            print(f"Error in syncGroupMessages: {e}")
            return Response(
                {"success": "false", "error": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )