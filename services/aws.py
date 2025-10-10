import boto3


def upload_media_to_s3(file_name, file_bytes, mimetype):
    s3_client = boto3.client('s3', region_name='ap-south-1')
    WHATSAPP_MEDIA_BUCKET = "gh-private-contents"

    # Upload to S3
    s3_client.put_object(
        Bucket=WHATSAPP_MEDIA_BUCKET,
        Key=file_name,
        Body=file_bytes,
        ContentType=mimetype
    )

    print(f"Successfully uploaded {file_name} to {WHATSAPP_MEDIA_BUCKET}/{file_name}")
    

def generate_presigned_url(file_name, expiration=360):
    s3_client = boto3.client('s3', region_name='ap-south-1')
    WHATSAPP_MEDIA_BUCKET = "gh-private-contents"
    try:
        response = s3_client.generate_presigned_url('get_object',
                                                    Params={'Bucket': WHATSAPP_MEDIA_BUCKET,
                                                            'Key': file_name},
                                                    ExpiresIn=expiration)
    except Exception as e:
        print(f"Error generating presigned URL: {e}")
        return None
    
    return response