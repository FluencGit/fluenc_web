import random 
import string
import os
import boto3
from botocore.exceptions import ClientError
from dotenv import load_dotenv
class EmailService():
    def generate_otp(self):
        return str(random.randint(100000, 999999))
    def __init__(self):
        self.ses_client = boto3.client('ses', region_name=os.getenv("AWS_SES_REGION"),
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY"),
            aws_secret_access_key=os.getenv("AWS_SECRET_KEY"),
            )
        self.sender_email = os.getenv("AWS_SES_VERIFIED_MAIL")
    def send_email(self, to_email, subject, body,  html_body=None):
        if not html_body:
            html_body = body
        # Create a MIME message
        message = {
            'Subject': {'Data': subject},
            # 'Body': {'Text': {'Data': body}},
            'Body': {
                'Text': {'Data': body},  # Plain text version
                'Html': {'Data': html_body}  # HTML version
            }
        }
        try:
            # Send the email
            response = self.ses_client.send_email(
                 Source=self.sender_email,
                 Destination={'ToAddresses': [to_email]},
                 Message=message
            )
            print(response["MessageId"])
            return response["MessageId"]
        except ClientError as e:
            raise Exception(f"Email sending failed: {str(e)}")