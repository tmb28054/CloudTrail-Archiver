''' I archive s3 objects
'''


import json
import os
import gzip
import base64
from datetime import date, timedelta
from io import BytesIO

import boto3


S3_CLIENT = boto3.client('s3')


def gzip_and_base64_encode(text: str) -> str:
    """Compress a string with gzip (max compression) and return Base64 string."""
    data = text.encode('utf-8')

    buffer = BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode='wb', compresslevel=9) as gz_buffer:
        gz_buffer.write(data)

    compressed_bytes = buffer.getvalue()
    return base64.b64encode(compressed_bytes).decode('utf-8')


def base64_and_gzip_decode(encoded: str) -> str:
    """Decode Base64 string and decompress gzip back into original string."""
    compressed_bytes = base64.b64decode(encoded)

    buffer = BytesIO(compressed_bytes)
    with gzip.GzipFile(fileobj=buffer, mode='rb') as gz_buffer:
        return gz_buffer.read().decode('utf-8')


class ArchiveCloudTrail:
    """ archive class for finding and building lists of files to put in archives
    """
    def __init__(self, bucket_name, prefix_path):
        self.bucket = bucket_name
        self.scratch_bucket = os.getenv(
            'SCRATCH_BUCKET', 'aws-cloudtrail-logs-058293780801-15caccfe')
        self.prefix = prefix_path
        self.assignments = {}

    def create_jobs(self):
        """ I queue the jobs to SQS
        """
        sqs = boto3.client('sqs')
        for archive, data in self.assignments.items():
            job = f'{archive}.json'
            S3_CLIENT.put_object(
                Bucket=self.scratch_bucket,
                Key=job,
                Body=json.dumps(data)
            )
            response = sqs.send_message(
                QueueUrl=os.getenv('SQS_URL'),
                MessageBody=job
            )
            print(
                json.dumps(
                    [
                        archive,
                        response['MessageId']
                    ]
                )
            )

    def assign(self, archive: str, data: dict):
        """ I assign the archive
        """
        print(f'adding {archive}')
        if archive not in self.assignments:
            self.assignments[archive] = []
        self.assignments[archive].append(data)

    def dump(self):
        """ I dump the assignments
        """
        print(json.dumps(self.assignments, indent=2))

    def archive_size_mangement(self):
        """ I re-process the archive assignments for max archive size management
        """
        max_size = int(os.getenv('MAX_SIZE', '10000000000'))  # 10GB
        assignments = {}
        count = 1
        for archive, data in self.assignments.items():
            assignments_list = []
            total_size = 0
            for rec in data:
                if total_size + rec['size'] > max_size:
                    assignments[f'{archive}-{count}'] = assignments_list
                    assignments_list = []
                    total_size = 0
                    count += 1
                total_size += rec['size']
                assignments_list.append(rec['key'])
            assignments[f'{archive}-{count}'] = assignments_list
        self.assignments = assignments

    def find_objects(self):
        """ find objects in s3 bucket
        """
        days_to_skip = date.today() - timedelta(days=int(os.getenv('SKIP_DAYS', '-1')))
        keep_after = str(days_to_skip.strftime('%Y-%m-%d'))
        paginator = S3_CLIENT.get_paginator('list_objects_v2')
        for page in paginator.paginate(Bucket=self.bucket, Prefix=self.prefix):
            if 'Contents' not in page:
                continue

            for obj in page['Contents']:
                key = obj['Key']
                size = obj['Size']  # size in bytes
                if size:
                    key_list = key.split('/')
                    rec = {
                        'account_id': key_list[2],
                        'year': key_list[5],
                        'month': key_list[6],
                        'day': key_list[7],
                        'size': size,
                        'key': key,
                    }
                    file_date = f"{rec['year']}-{rec['month']}-{rec['day']}"
                    if file_date < keep_after:
                        archive = f"{rec['account_id']}/{file_date}"
                        self.assign(archive, rec)

def handler(event, _):
    """ lambda handler
    """
    print(json.dumps(event))
    bucket = os.getenv('BUCKET', 'aws-cloudtrail-logs-058293780801-15caccfe')
    prefix = os.getenv('PREFIX', 'AWSLogs/o-kfs6fqp4ox/')
    my_obj = ArchiveCloudTrail(bucket, prefix)
    my_obj.find_objects()
    my_obj.archive_size_mangement()
    my_obj.dump()
    my_obj.create_jobs()

if __name__ == '__main__':
    # bucket = os.getenv('BUCKET', 'aws-cloudtrail-logs-058293780801-15caccfe')
    # prefix = os.getenv('PREFIX', 'AWSLogs/o-kfs6fqp4ox/')
    # my_obj = ArchiveCloudTrail(bucket, prefix)
    # my_obj.find_objects()
    # my_obj.archive_size_mangement()
    # my_obj.dump()
    # my_obj.create_jobs()
    handler({}, {})
