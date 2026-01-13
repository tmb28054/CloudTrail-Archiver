""" I work archive jobs
"""

import json
import io
import zipfile


import boto3
import os


S3_CLIENT = boto3.client('s3')


def archive_s3_objects(bucket, object_keys, archive_key):
    """
    Combine multiple S3 objects into a single ZIP archive and upload back to S3.

    bucket: S3 bucket name
    object_keys: list of object keys to include in the archive
    archive_key: key of the resulting archive in S3
    """

    # Create an in-memory bytes buffer for the ZIP archive
    zip_buffer = io.BytesIO()

    # Create ZIP in memory
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for key in object_keys:
            print(f'Adding {key} to archive...')
            # Read the object from S3
            obj = S3_CLIENT.get_object(Bucket=bucket, Key=key)
            data = obj['Body'].read()

            # Add it to the ZIP; keep original filename
            filename = key.split('/')[-1]
            zip_file.writestr(filename, data)

    # Seek back to start so we can upload
    zip_buffer.seek(0)

    # Upload the ZIP archive to S3
    dest_key = f'archive/{archive_key}'
    S3_CLIENT.put_object(Bucket=bucket, Key=dest_key, Body=zip_buffer.getvalue())
    print(f'Archive uploaded to s3://{bucket}/{dest_key}')


def read_json_from_s3(bucket: str, key: str):
    """ Read a json object from s3

    Args:
        bucket (_type_): bucket to read from
        key (_type_): object to read

    Returns:
        dict/list: json of the object data
    """
    response = S3_CLIENT.get_object(Bucket=bucket, Key=key)
    content = response['Body'].read().decode('utf-8')
    return json.loads(content)

def handler(event, _):
    """ lambda handler
    """
    print(json.dumps(event))
    job_file = event['Records'][0]['body']
    scratch_bucket = os.getenv('SCRATCH_BUCKET')
    bucket = os.getenv('BUCKET')
    job = read_json_from_s3(scratch_bucket, job_file)
    archive_s3_objects(
        bucket,
        job,
        job_file.replace('.json', '.zip')
    )
    print(f'Deleting: s3://{scratch_bucket}/{job_file}')
    S3_CLIENT.delete_object(Bucket=os.getenv('SCRATCH_BUCKET'), Key=job_file)
    if os.getenv('CLEANUP', 'No') == 'Yes':
        for key in job:
            print(f'Deleting: s3://{bucket}/{key}')
            S3_CLIENT.delete_object(Bucket=bucket, Key=key)
