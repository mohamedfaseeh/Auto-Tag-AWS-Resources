import json
import boto3

def lambda_handler(event, context):
    try:
        detail = event["detail"]
        user_arn = detail["userIdentity"]["arn"]

        # Extract resource ARNs (many AWS services use different event structures)
        resource_arns = []

        #  Case 1: Resources listed in the event
        if "resources" in event:
            for r in event["resources"]:
                resource_arns.append(r["ARN"])

        #  Case 2: EC2 -> instance creation
        if detail.get("eventName") == "RunInstances":
            instances = detail["responseElements"]["instancesSet"]["items"]
            for instance in instances:
                instance_id = instance["instanceId"]
                region = event["region"]
                account = event["account"]
                resource_arns.append(f"arn:aws:ec2:{region}:{account}:instance/{instance_id}")

        #  Case 3: S3 -> bucket creation
        if detail.get("eventName") == "CreateBucket":
            bucket_name = detail["requestParameters"]["bucketName"]
            region = event["region"]
            resource_arns.append(f"arn:aws:s3:::{bucket_name}")

        # Tag the collected ARNs
        if resource_arns:
            tagging = boto3.client("resourcegroupstaggingapi")
            tagging.tag_resources(
                ResourceARNList=resource_arns,
                Tags={"CreatedBy": user_arn}
            )
            print(f" Tagged: {resource_arns} with CreatedBy={user_arn}")
        else:
            print(" No taggable resource ARNs detected in event.")

        return {"status": "success"}

    except Exception as e:
        print(" Error:", e)
        return {"status": "error", "details": str(e)}