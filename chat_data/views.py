from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import UserChatData
from rest_framework.parsers import MultiPartParser, FormParser
import os
import zipfile
import tempfile
import shutil
from .utils import WhatsappChatParser, get_user_id_from_token
import boto3
from botocore.exceptions import ClientError
from whatsapp_chat_viewer_backend.settings import S3_TMP_BUCKET_NAME,S3_TMP_BUCKET_ACCESS_KEY, S3_TMP_BUCKET_SECRET_KEY,S3_TMP_BUCKET_REGION
from .models import UserChatData
from .serializers import getSavedChatListSerializer
import json

class SaveDataView(APIView):
    def post(self, request, *args, **kwargs):
        try:
            data = request.data
            user = request.user
            chat_name = data.get('chat_name')
            if chat_name is None:
                return Response({'error': 'chat name not provided'}, status=status.HTTP_400_BAD_REQUEST)
            new_data = json.dumps(data)
            UserChatData.objects.create(user=user, json_data=new_data,chat_name=chat_name)

            return Response({'success': 'data saved successfully'}, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

class FileUploadView(APIView):
    parser_classes = (MultiPartParser, FormParser)

    def post(self, request, *args, **kwargs):
        uploaded_files = list(request.FILES.values())
        if len(uploaded_files) > 1:
            return Response({'error': 'uploading multiple files not supported'}, status=status.HTTP_400_BAD_REQUEST)

        file_uploaded = request.data.get('file_uploaded')

        if file_uploaded:
            file_extension = os.path.splitext(file_uploaded.name)[1].lower()

            if file_extension == '.zip':
                # Handle zip file
                response = self._handle_zip_file(file_uploaded)
                if response is not None:
                    return response
            elif file_extension == '.txt':
                # Handle text file
                response = self._handle_text_file(file_uploaded)
                if response is not None:
                    return response
            else:
                return Response({'error': 'Unsupported file type'}, status=status.HTTP_400_BAD_REQUEST)

            return Response({'message': 'File uploaded successfully'}, status=status.HTTP_201_CREATED)
        else:
            return Response({'error': 'No file uploaded'}, status=status.HTTP_400_BAD_REQUEST)

    def _handle_zip_file(self, zip_file):
        # Extract the contents of the zip file
        tmp_dir = tempfile.mkdtemp(dir="/tmp")
        with zipfile.ZipFile(zip_file, 'r') as zip_ref:
            zip_ref.extractall(tmp_dir)
        
        tmp_chat_dir = self._search_text_file(tmp_dir)[0]
        if tmp_chat_dir is None:
            shutil.rmtree(tmp_dir)
            return Response({'error': 'invalid zip file.'}, status=status.HTTP_400_BAD_REQUEST)
        
        text_file_path = self._search_text_file(tmp_chat_dir)[1]
        messages = WhatsappChatParser(file_path=text_file_path,tmp_chat_dir=tmp_chat_dir)
        
        clean_response = {
            'data': messages.data,
            'total_msgs': len(messages),
            'unique_authors': messages.authors
        }
        shutil.rmtree(tmp_dir)
        return Response(clean_response,status=status.HTTP_200_OK)

    def _handle_text_file(self, text_file):
        tmp_dir = tempfile.mkdtemp(dir="/tmp")
        with open(tmp_dir + "/" + text_file.name, 'wb') as destination:
            for chunk in text_file.chunks():
                destination.write(chunk)

        tmp_chat_text_file = tmp_dir + "/" + text_file.name
        messages = WhatsappChatParser(tmp_chat_text_file)
        clean_response = {
            'data': messages.data,
            'total_msgs': len(messages),
            'unique_authors': messages.authors
        }
        shutil.rmtree(tmp_dir)
        return Response(clean_response,status=status.HTTP_200_OK)
        
    def _search_text_file(self, directory):
        for root, dirs, files in os.walk(directory):
            for file in files:
                if file.lower() == "_chat.txt" or (file.startswith("WhatsApp Chat with") and file.lower().endswith(".txt")):
                    text_file_path = os.path.join(root, file)
                    # Print or return the path of the found text file
                    return [root, text_file_path]
        # file_prefix = "WhatsApp Chat with"
        # for filename in os.listdir(directory):
        #     if filename.startswith(file_prefix) and filename.endswith('.txt'):
        #         return os.path.join(directory, filename)
        return None

class getS3PresignedUrl(APIView):
    def post(self, request, *args, **kwargs):
        """Generate a presigned URL to share an S3 object

        :param bucket_name: string
        :param object_name: string
        :param expiration: Time in seconds for the presigned URL to remain valid
        :return: Presigned URL as string. If error, returns None.
        """
        # Generate a presigned URL for the S3 object
        bucket_name = S3_TMP_BUCKET_NAME
        object_name = request.data.get('object_name')
        expiration = request.data.get('expiration',36000)
        s3_client = boto3.client('s3',
                                aws_access_key_id=S3_TMP_BUCKET_ACCESS_KEY,
                                aws_secret_access_key=S3_TMP_BUCKET_SECRET_KEY,
                                region_name=S3_TMP_BUCKET_REGION)
        try:
            response = s3_client.generate_presigned_url('get_object',
                                                        Params={'Bucket': bucket_name,
                                                                'Key': object_name},
                                                        ExpiresIn=expiration)
        except ClientError as e:
            print(e)
            return None

        return Response(response,status=status.HTTP_200_OK)
    
class getSavedChatList(APIView):
    def post(self, request, *args, **kwargs):
        user_id = get_user_id_from_token(request)
        if user_id is not None:
            chat_list_data = UserChatData.objects.filter(user_id=user_id).values_list('id','chat_name','created_at')
            chat_list = [
                {'chat_id': chat_id, 'chat_name': chat_name, 'created_at': created_at}
                for chat_id, chat_name, created_at in chat_list_data
            ]
            serializer = getSavedChatListSerializer(data={'chat_list': chat_list, 'chat_count': len(chat_list)})
            serializer.is_valid(raise_exception=True)

            return Response(serializer.data, status.HTTP_200_OK)
        else:
            return Response("Bad Request", status.HTTP_400_BAD_REQUEST)
    
class getSavedChat(APIView):
    def post(self, request, *args, **kwargs):
        user_id = get_user_id_from_token(request)
        chat_id = request.data.get('chat_id', None)

        if user_id is not None and chat_id is not None:
            try:
                chat_data = UserChatData.objects.filter(user_id=user_id, id=chat_id).values_list('json_data')
                chat_data_json = chat_data[0][0]
                resp = json.loads(chat_data_json)
                return Response(resp, status=status.HTTP_200_OK)
            except IndexError:
                return Response({"error": "Chat data not found"}, status=status.HTTP_404_NOT_FOUND)
            except json.JSONDecodeError:
                return Response({"error": "Invalid JSON data in the database"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        else:
            return Response({"error": "Bad Request"}, status=status.HTTP_400_BAD_REQUEST)