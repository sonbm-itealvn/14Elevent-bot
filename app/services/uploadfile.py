import os
import uuid
import boto3
from fastapi import UploadFile, HTTPException
from dotenv import load_dotenv

load_dotenv()

# AWS S3 Configuration
s3_client = boto3.client(
    's3',
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
    region_name=os.getenv("AWS_REGION", "ap-southeast-1")
)

BUCKET_NAME = os.getenv("AWS_S3_BUCKET_NAME")

def upload_image_to_s3(file: UploadFile, folder: str = "chat-images") -> str:
    """
    Upload ảnh lên S3 và trả về URL
    """
    try:
        # Kiểm tra file có phải là ảnh không
        if not file.content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail="File phải là ảnh")
        
        # Tạo tên file unique
        file_extension = file.filename.split('.')[-1] if '.' in file.filename else 'jpg'
        unique_filename = f"chat-log-img/original/{folder}/{uuid.uuid4()}.{file_extension}"
        
        # Upload lên S3
        s3_client.upload_fileobj(
            file.file,
            BUCKET_NAME,
            unique_filename,
            ExtraArgs={
                'ContentType': file.content_type,
                'ACL': 'public-read'
            }
        )
        
        # Tạo URL public
        image_url = f"https://{BUCKET_NAME}.s3.{os.getenv('AWS_REGION', 'ap-southeast-1')}.amazonaws.com/{unique_filename}"
        
        return image_url
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi upload ảnh: {str(e)}")

