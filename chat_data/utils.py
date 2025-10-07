import re
import boto3
from botocore.exceptions import ClientError
import os
from whatsapp_chat_viewer_backend.settings import S3_TMP_BUCKET_NAME, S3_TMP_BUCKET_ACCESS_KEY, S3_TMP_BUCKET_SECRET_KEY, S3_TMP_BUCKET_REGION
from rest_framework_simplejwt.tokens import AccessToken

class WhatsappChatParser:

    def __init__(self, file_path, **kwargs):
        self._header = []
        self._tmp_chat_dir = kwargs.get('tmp_chat_dir', None)
        self._messages = self._get_messages_from_file(file_path)

    def _get_messages_from_file(self, file_path):
        messages = []

        with open(file_path) as file:

            for line in file:
                if self._is_start_of_new_message(line):
                    message = self._construct_message(line)
                    messages.append(message)
                elif any(messages):
                    messages[-1]['content'] += f' {line}'
                else:
                    self._header.append(line.strip())

        return messages
    
    def _construct_message(self, line):
        regex_parser = "(?:\u200E|\u200F)*(?:\[?(\d{1,4}\/\d{1,4}\/\d{1,4},\s\d{1,2}:\d{1,2}:?\d{1,2}?\s[APMapm]{2})\]? )\-?\s?(.+?):\s(.+)"
        system_regex_parser = "(?:\u200E|\u200F)*(?:\[?(\d{1,4}\/\d{1,4}\/\d{1,4},\s\d{1,2}:\d{1,2}:?\d{1,2}?\s[APMapm]{2})\]? )\-?\s(.+)"
        result = re.match(regex_parser, line)
        has_attachment = False
        media_type = None
        try:
            if result:
                datetime, author, content = result.groups()
                end_to_end = "end-to-end" in content
                if end_to_end:
                    author = "system"
                filename, extension = self._parse_attchment(content)
                # If filename is not none and self._tmp_chat_dir is not None means it is a zip file and line contains the
                # media atchment. in this setting below properties
                # - has_attachment
                # - media_type
                # - content (replace with the s3 uri)
                if filename is not None and self._tmp_chat_dir is not None:
                    has_attachment = True
                    if extension and self._tmp_chat_dir is not None:
                        file_path = "{}/{}".format(self._tmp_chat_dir,filename)
                        media_type = extension
                        content = self._upload_to_s3(file_path)
                    # doing this as in some cases file extention is missing but it is a media.
                    # so search with file prefix and and the extact filename and upload to s3 and return s3 uri.
                    # exmaple filename in txt file is: DOC-20240113-WA0002.
                    # for same file filename is directory is "DOC-20240113-WA0002_.pdf"
                    else:
                        name_prefix = filename.split('.')[0]
                        directory = self._tmp_chat_dir
                        new_filename = self._search_file(directory=directory, name_prefix=name_prefix)
                        content = self._upload_to_s3(new_filename)
                        media_type = new_filename.split('.')[1]
            else:
                result = re.match(system_regex_parser, line)
                datetime, content = result.groups()
                author = "system"
        except Exception as e:
            print("something went wrong in cronstruct messgae. {}".format(e))

        # has_attachment = False
        # media_type = None
        # # check if content have attachment.
        # if self._tmp_chat_dir is not None and self._has_attachment(content) is not None:
        #     has_attachment = True
        #     file_name = "{}/{}".format(self._tmp_chat_dir,self._has_attachment(content))
        #     media_type = self._has_extentsion(file_name)
        #     if media_type:
        #         content = self._upload_to_s3(file_name)
        #     else:
        #         file_name = self._search_file(file_name)
        #         content = self._upload_to_s3(file_name)
        #         media_type = "unknown"

        return {'datetime': datetime, 'author': author, 'content': content, 'has_attachment': has_attachment, 'media_type': media_type}
        
    @staticmethod
    def _parse_attchment(line):
        attachment_regex = "(?:\u200E|\u200F)*<attached: (.+)>|([A-Z\d-]+(?:\.\w+)?\.?)\s*\(file attached\)"
        result = re.match(attachment_regex, line)
        if result:
            if result.group(1):
                filename = result.group(1)
                extension = filename.split('.')[1]
                return filename, extension
            elif result.group(2):
                filename = result.group(2)
                extension = filename.split('.')[1]
                return filename, extension
        else:
            # print("No media found".format(line))
            return None, None


    
    @staticmethod
    def _is_start_of_new_message(line):
        '''All lines starting with a datetime are considered the beginnig of
        a new messange
        example: 13/11/23, 11:27 pm'''
        if re.match(r'(?:\u200E|\u200F)*(?:\[?(\d{1,4}\/\d{1,4}\/\d{1,4},\s\d{1,2}:\d{1,2}:?\d{1,2}?\s[APMapm]{2})\]?)', line):
            return True
        return False
    
    # @staticmethod
    # def _get_datetime_from_line(line):
    #     '''Extracts datetime data from a line. example: 13/11/23, 11:27 pm'''
    #     datetime = re.findall(r'(\d{1,2}\/\d{2}\/\d{2}, \d{1,2}:\d{2}\s*[apAP][mM])', line)[0]
    #     return datetime
    
    # @staticmethod
    # def _get_author_from_line(line):
    #     '''Extracts author data from a line'''
    #     match = re.search(r'(?<=- )(.*?)(?=:)', line)
    #     if match:
    #         return match.group()
    #     else:
    #         return None
    
    # @staticmethod
    # def _get_content_from_line(line, author):
    #     '''Extracts content data from a line'''
    #     if author:
    #         escaped_author = re.escape(author)
    #         start = re.search(escaped_author, line).span()[1]
    #         content = re.search(r'(?<=:\s).*$', line[start:]).group().strip()
    #         return content
    #     else:
    #         # If author is not present, consider the entire line (excluding datetime) as content
    #         content_match = re.search(r'^\d{1,2}/\d{2}/\d{2}, \d{1,2}:\d{2}\s*[apAP][mM] - (.+)$', line)
    #         if content_match:
    #             return content_match.group(1).strip()
    #         else:
    #             # If the line doesn't match the expected format, return the entire line
    #             return line.strip()
    
    @staticmethod
    def _upload_to_s3(file_name, bucket=S3_TMP_BUCKET_NAME, object_name=None):
        if object_name is None:
            object_name = "{}".format(file_name[1:]).replace(' ','_') # Using this to handle space in file names.
        
        # Upload the file
        s3_client = boto3.client('s3',
                                 aws_access_key_id=S3_TMP_BUCKET_ACCESS_KEY,
                                 aws_secret_access_key=S3_TMP_BUCKET_SECRET_KEY,
                                 region_name=S3_TMP_BUCKET_REGION)
        try:
            response = s3_client.upload_file(file_name, bucket, object_name)
            s3_uri = f'{object_name}'
        except Exception as e:
            print("error while uploading: {}".format(e))
            return False
        return s3_uri

    # @staticmethod 
    # def _has_attachment(content):
    #     file_attachment_match = re.search(r'(.+?) \(file attached\)', content)
    #     if file_attachment_match:
    #         file_name = file_attachment_match.group(1)
    #         return file_name
    #     else:
    #         return None
        
    # @staticmethod
    # def _has_extentsion(file_name):
    #     split_file_name = os.path.splitext(file_name)
    #     file_extension = split_file_name[1]
    #     if file_extension:
    #         return file_extension.replace('.', '')
    #     else:
    #         return False
        
    @staticmethod
    def _search_file(directory, name_prefix):
        #prefix = os.path.basename(name_prefix).replace('&', '_')
        for filename in os.listdir(directory):
            if filename.startswith(name_prefix):
                file_name = os.path.join(directory, filename)
                return file_name
        return None

    @property
    def authors(self):
        '''Returns an array listing all unique authors of all messages'''
        return list(set([msg['author'] for msg in self._messages]))
    
    @property
    def header(self):
        return self._header
    
    @property
    def data(self):
        return (self._messages)
    
    def __len__(self):
        '''Returns total number of messages'''
        return len(self._messages)

def get_user_id_from_token(request):
    authorization_header = request.headers.get('Authorization')

    if not authorization_header:
        return None

    try:
        # Extracting the token from the header
        token = authorization_header.split()[1]

        # Decoding the token to get the payload
        decoded_token = AccessToken(token)

        # Accessing the user ID from the payload
        user_id = decoded_token['user_id']

        return user_id
    except Exception as e:
        # Handle any exceptions that might occur during decoding
        print(f"Error decoding token: {e}")
        return None