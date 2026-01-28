import os
import uuid
from flask import current_app
from werkzeug.utils import secure_filename
import boto3

def ensure_upload_dir():
    """Ensure local upload directory exists (for dev only)"""
    upload_dir = os.path.join(current_app.root_path, current_app.config['UPLOAD_FOLDER'])
    if not os.path.exists(upload_dir):
        os.makedirs(upload_dir)
    return upload_dir

def upload_member_file(file, field_name, username):
    """Upload a file, to local folder (dev) or DigitalOcean Spaces (prod)"""
    filename = secure_filename(f"{username}_{field_name}_{uuid.uuid4().hex}{os.path.splitext(file.filename)[1]}")

    if current_app.config["ENV"] == "development":
        upload_dir = ensure_upload_dir()
        path = os.path.join(upload_dir, filename)
        file.save(path)
        # Serve from local static URL
        return f"/static/uploads/{filename}"
    else:
        # Upload to DigitalOcean Spaces
        session = boto3.session.Session()
        client = session.client('s3',
            region_name=current_app.config['SPACES_REGION'],
            endpoint_url=current_app.config['SPACES_ENDPOINT'],
            aws_access_key_id=current_app.config['SPACES_KEY'],
            aws_secret_access_key=current_app.config['SPACES_SECRET']
        )

        bucket = current_app.config['SPACES_BUCKET']
        key = f"members/{filename}"

        client.put_object(
            Bucket=bucket,
            Key=key,
            Body=file,
            ACL='public-read',
            ContentType=file.mimetype
        )
        return f"{current_app.config['SPACES_ENDPOINT']}/{bucket}/{key}"
