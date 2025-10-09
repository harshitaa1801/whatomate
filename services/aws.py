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
    