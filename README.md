# CloudTrail Archiver

This is a IAC which provides a paradigm to archive multiple cloudtrail files into small archive files which can be sent to deep glacier in a cost aware way.

[!WARNING]
This is writen over coffee less then 2 hours has been spent. Use on your own risk.

## What is provided

- A lambda function that runs on a schedule to scan a CloudTrail Bucket and create archive jobs for a worker lambda function. With a job per account day.
- A lambda function that runs based on a job in a sqs queue. Which creates a zip file for the archive day.
- A CloudFormation template which configures the lambda functions, sns topic, sqs queue and the schedule.

## What is NOT provided

- Updating of the CloudTrail Bucket to give access to the Lambda Functions
- Adding a lifecycle policy to send the archive data to glacier/deep glacier
- Any assurance of quality; this is written over coffee less then 2 hours has been spent. Use on your own risk.

## Template Parameters

**CTBucket:** The CloudTrail Bucket to archive from.
**CTPrefix:** The prefix for the cloudtrail logs.
**DAYS:** How many days to keep cloudtrail before archiving them.
**ArtifactBucket:** The bucket where the lambda code artifact lives.
**Artifact:** The lambda code in the bucket
**Cleanup:** Should we cleanup the CloudTrail files that were archived.