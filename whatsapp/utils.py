import re
import psycopg2
from psycopg2 import Error
from whatsapp_chat_viewer_backend.settings import DATABASES, WHATSAPP_API_BASE_URL, WHATSAPP_API_KEY
import requests
import json
from .models import Session_Data

def validate_mobile_number(phone_number):
    # Regular expression for a mobile number including country code
    # Requires numbers with country code, with mandatory '+' symbol
    pattern = re.compile(r'^\+\d{1,3}[6-9]\d{9}$')

    # Check if the phone number matches the pattern
    if pattern.match(phone_number):
        return True
    else:
        return False
    
def format_mobile_number_return_with_plus(mobile):
    mobile = re.sub("[^\d+]+", "", mobile)

    if len(mobile) == 10 and mobile[0] != '+':
        mobile = "+91" + mobile
        
    if mobile[0] != '+':
        mobile = '+' + mobile

    return mobile
    
def get_default_db_connection():
    # Accessing the database settings
    default_db = DATABASES['default']

    # Extracting individual values
    DATABASE_NAME = default_db['NAME']
    DATABASE_HOST = default_db['HOST']
    DATABASE_PORT = default_db['PORT']
    DATABASE_USER = default_db['USER']
    DATABASE_PASSWORD = default_db['PASSWORD']
    try:
        conn = psycopg2.connect(
            dbname=DATABASE_NAME,
            user=DATABASE_USER,
            password=DATABASE_PASSWORD,
            host=DATABASE_HOST,
            port=DATABASE_PORT,
            sslmode='disable'
        )
        cur = conn.cursor()
        return conn, cur
    except Error as e:
        print(f"Error connecting to the database: {e}")
        return None, None
    

def get_user_number(session_id):
    headers = {
        "accept": "application/json",
        "x-api-key": WHATSAPP_API_KEY,
    }
    PATH = f"client/getClassInfo/{session_id}"
    response = requests.get(f"{WHATSAPP_API_BASE_URL}/{PATH}", headers=headers)
    print(response)
    print(response.text)
    if response.status_code == 200:
        msg = json.loads(response.text)
        is_success = msg["success"]
        if is_success:
            user_number = format_mobile_number_return_with_plus(msg["sessionInfo"]["wid"]["user"])
            return user_number
        else:
            return ''