from django.contrib.auth.decorators import (
    login_required,
    permission_required,
    user_passes_test,
)

from django.contrib import messages
from django.shortcuts import render, HttpResponse
from django.shortcuts import render, redirect
from .forms import UserNotificationForm
import requests
import firebase_admin
from firebase_admin import credentials, firestore, messaging
import boto3
from django.conf import settings
from rest_framework import viewsets
from .models import UserNotification
from module.models import Industry
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.core.files.storage import FileSystemStorage
from rest_framework.decorators import (
    api_view,
    parser_classes,
    permission_classes,
    renderer_classes,
)
from rest_framework.permissions import AllowAny, DjangoModelPermissions

import datetime
import re
import os
import pathlib
from django.conf import settings
from pathlib import Path
from org.models import Student,Institution,Dept
from django.db.models import Q
from django.http import JsonResponse
from django.utils.html import format_html
import logging
logger = logging.getLogger(__name__)
from datetime import datetime, timezone
BASE_DIR = Path(__file__).resolve().parent.parent

cred = None

# Fire base credentials
if not firebase_admin._apps:
    cred = credentials.Certificate(settings.FIREBASE_JSON)
    firebase_admin.initialize_app(cred)
db = firestore.client()


## Saving in fire base
# def firebase(user, data):
#     if user:
#         logger.info(user)
#         logger.info(data)
#         existing_data = db.collection("notifications").document(user.roll_no).get().to_dict()
#         if existing_data:
#             logger.info("Existing Data")
#             existing_data.update(data)
#             db.collection("notifications").document(user.roll_no).update(existing_data)
#         else:
#             doc_ref = db.collection("notifications").document(user.roll_no)
#             doc_ref.set(data)

def firebase(user, data):
    try:
        # Ensure user exists
        if user:
            logger.info(f"User: {user.roll_no}")
            logger.info(f"Data to store: {data}")
            
            # Reference to the user's notifications document
            doc_ref = db.collection("notifications").document(user.roll_no)
            
            # Fetch the existing document
            existing_data = doc_ref.get().to_dict()
            
            if existing_data:
                logger.info("Existing Data Found")
                # Sanitize keys and update existing data
                sanitized_data = sanitize_data(data)
                existing_data.update(sanitized_data)
                doc_ref.update(existing_data)  # Update existing document with new data
            else:
                logger.info("No existing data. Creating new document.")
                # Sanitize and create new document
                sanitized_data = sanitize_data(data)
                doc_ref.set(sanitized_data)
            logger.info(f"Data successfully stored for user: {user.roll_no}")
        else:
            logger.error("No user provided!")
    except Exception as e:
        logger.error(f"Error updating Firestore: {e}")

def sanitize_data(data):
    """Helper function to sanitize data keys to ensure they are Firestore compatible."""
    sanitized_data = {}
    for key, value in data.items():
        # Sanitize each key by removing invalid characters (non-alphanumeric)
        sanitized_key = re.sub(r'[^a-zA-Z0-9]', '', key)
        sanitized_data[sanitized_key] = value
    return sanitized_data

def load_domains(request):
    institution_ids = request.GET.getlist('institution_ids[]')  
    if institution_ids:
        domains = Dept.objects.filter(institution_id__in=institution_ids).select_related('domain').distinct('domain_id')
        domain_list = [{'id': domain.domain.id, 'title': domain.domain.title} for domain in domains]
        return JsonResponse(domain_list, safe=False)
        
    return JsonResponse([], safe=False)

def load_students(request):
    institution_ids = request.GET.getlist('institution_ids[]')
    domain_ids = request.GET.getlist('domain_ids[]')
    expiry_date = request.GET.get('expiry_date')
 
    if institution_ids:
        students = Student.objects.filter(institution_id__in=institution_ids)
        if domain_ids:
            students = students.filter(dept__domain_id__in=domain_ids)
        if expiry_date:
            expiry_date = datetime.strptime(expiry_date, "%Y-%m-%d").date()
            students = students.filter(end_dt__lte=expiry_date)
 
        student_list = [{'id': student.id, 'roll': student.roll_no, 'fullname': student.full_name} for student in students]
        return JsonResponse(student_list, safe=False)
        
    return JsonResponse([], safe=False)

#  Sending firebase notifications
@permission_required("notification.add_usernotification", raise_exception=True)
@login_required
def send_notification(request):
    roll_ids = request.GET.getlist("roll")  # Students from chart click
    expiry_count = request.GET.get("expiry_count")  # Optional: show count on page
    title = request.GET.get("title", "")           # Optional: pre-fill title
    message = request.GET.get("message", "")       # Optional: pre-fill message
    institution_id = request.GET.get("institution_id")

    initial_data = {
        "title": title,
        "message": message,
    }
    institution_ids = domain_ids = None

    if roll_ids:
        initial_students = Student.objects.filter(id__in=roll_ids)
        initial_data["roll"] = initial_students

        institution_ids = list(initial_students.values_list("institution_id", flat=True).distinct())
        domain_ids = list(initial_students.values_list("dept__domain_id", flat=True).distinct())

        # 👇 Add these so form auto-selects them
        initial_data["institution"] = institution_ids
        initial_data["domain"] = domain_ids
    


    if request.method == "POST":
        institution_ids = request.POST.getlist('institution')
        domain_ids = request.POST.getlist('domain')
        roll_numbers = request.POST.getlist('roll')  # Updated to get list of roll numbers
        expiry_date = request.POST.get("expiry_date")  # Get expiry date from the form
        form = UserNotificationForm(request.POST, request.FILES, institution_ids=institution_ids, domain_ids=domain_ids)
        # Firebase and DigitalOcean settings
        if form.is_valid():
            title = request.POST.get("title")
            message = request.POST.get("message")
            file = request.FILES.get("image_url")
            # Upload image if present
            image_url = None
            if file:
                file_name = file.name
                fs = FileSystemStorage()
                filename = fs.save(file.name, file)
                file_path = os.path.join(BASE_DIR, "mediafiles", file_name)
                pathlib.Path(file_path).touch()
                image_url = digital_ocean_image_upload(file_path, file_name)
            # Build the filter conditions based on selected values
            filter_conditions = Q()
            if institution_ids:
                filter_conditions &= Q(institution__id__in=institution_ids)
            if domain_ids:
                filter_conditions &= Q(dept__domain_id__in=domain_ids)
            if roll_numbers:
                filter_conditions &= Q(id__in=roll_numbers)
            if expiry_date:
                expiry_date_parsed = datetime.strptime(expiry_date, "%Y-%m-%d").date()
                filter_conditions &= Q(end_dt__lte=expiry_date_parsed)
            # Fetch students based on the combined filter
            userslist = Student.objects.filter(filter_conditions)
            fcm_tokens = userslist.values_list('device_token', flat=True)
            success_count = 0
            failure_count = 0
            # Send Firebase notification and store each notification ID in Firestore
            for token, user in zip(fcm_tokens, userslist):
                notification_id = send_firebase_notification(token, title, message, image_url)
                if notification_id:
                    success_count += 1
                    data = {
                        notification_id: {
                            "subject": title,
                            "message": message,
                            "image_url": image_url,
                            "read_status": False,
                            "date_and_time": datetime.now(timezone.utc),
                        }
                    }
                    logger.info(f"Storing notification data: {data} for user: {user}")
                    firebase(user, data)
                else:
                    failure_count += 1
                    logger.error(f"Failed to send notification to user: {user}")
            # messages.success(request, "Notifications sent successfully.")
            # return redirect("home")
            if failure_count == 0:
                messages.success(request, f"Notifications sent successfully to {success_count} users.")
            else:
                messages.error(request, f"Failed to send notifications to {failure_count} users out of {success_count + failure_count}.")

            if roll_ids:
                return redirect("detail_institution", pk=institution_id )
            else:
                return redirect("home")
    else:
        # form = UserNotificationForm()
        form = UserNotificationForm(initial=initial_data, institution_ids=institution_ids, domain_ids=domain_ids)
    return render(request, "notification/notification.html", {"form": form})

def send_firebase_notification(token, title, message, image_url=None):
    """Helper function to send Firebase notification"""
    if not token:
        logger.error("No token provided for notification.")
        return None
    try:
        notification = messaging.Notification(
            title=title,
            body=message,
            image=image_url
        )
        message = messaging.Message(
            notification=notification,
            token=token
        )
        response = messaging.send(message)
        logger.info(f"Successfully sent message: {response}")
        # Extract the message ID (everything after the last '/' in the response)
        notification_id = response.split(':')[-1]
        # Sanitize the notification ID for Firestore (remove invalid characters)
        sanitized_notification_id = re.sub(r'[^a-zA-Z0-9]', '', notification_id)
        return sanitized_notification_id  # return the  notification ID
    except Exception as e:
        logger.error(f"Error sending message: {e}")
        return None
        
# #  Sending notifications
# @permission_required("notification.add_usernotification", raise_exception=True)
# @login_required
# def send_notification(request):
#     if request.method == "POST":
#         form = UserNotificationForm(request.POST, request.FILES)
#         # remove hardcode -- get from settings
#         # One signal app id and api key
#         rest_api_key = "ZjExMjBlODItYTRiMS00NTQ2LTgwOTYtOGYyY2Y5ZjcxYzNj"
#         app_id = "934f8a29-bf5a-4082-84ae-0c5fbd16b3da"

#         if form.is_valid():
#             title = request.POST.get("title")
#             message = request.POST.get("message")
#             institution = request.POST.get("institution")
#             domain = request.POST.get("domain")

#             roll = request.POST.get("roll")
#             rolls = None
#             if roll:
#                 rolls = roll.split(',')
#             file = request.FILES.get("image_url")
#             filters = []

#             inst_id = None
#             domain_id = None
#             dept = None

#             if institution:
#                 try:
#                     inst_id=Institution.objects.get(title =institution,status="onboarded")
#                 except Institution.DoesNotExist:
#                     messages.error(request, "Please enter correct Institution Name")
#                     return redirect(request.path)  

#             if domain:
#                logger.info("Domain is ")
#                logger.info(str(inst_id.id))
#                logger.info(str(domain))
#                try:
#                 domain_id = Industry.objects.get(title=domain)
#                 dept = Dept.objects.get(institution=inst_id.id,domain=domain_id.id)
#                except Dept.DoesNotExist:
#                 messages.error(request, "Please enter both Institution Name and Department Correctly")
#                 return redirect(request.path)
              
#             notification_payload = {
#                 "app_id": app_id,
#                 "contents": {"en": message},
#                 "headings": {"en": title},
#             }
#             logger.info(str(title))
#             logger.info(str(message))
#             logger.info(str(institution))
#             logger.info(str(domain))

#             logger.info(str(roll))
#             logger.info(str(file))
#             if file:
#                 file_name = file.name

#                 fs = FileSystemStorage()
#                 logger.info("ImageURL" + str(fs))
#                 filename = fs.save(file.name, file)
#                 file_path = os.path.join(
#                     os.path.join(BASE_DIR, "mediafiles"), file_name
#                 )
#                 logger.info("ImageURL" + str(file_path))
#                 pathlib.Path(file_path).touch()
#                 image_url = digital_ocean_image_upload(file_path, file_name)
#                 logger.info("ImageURL" + str(image_url))
#                 notification_payload["url"] = image_url
#             else:
#                 image_url = None
#             # here

#             filter_conditions = Q()
#             logg =[]
#             if rolls:
#                 logger.info("Entering the Roll Nos Block")
#                 for roll in rolls:
#                     filters=[]
#                     filter_conditions = Q()
#                     filters.append(
#                             {"field": "tag", "key": "roll", "relation": "=", "value": roll}
#                         )
#                     filter_conditions &= Q(roll_no=roll)
#                     if institution:
#                         filters.append(
#                             {"field": "tag","key": "institute","relation": "=","value": inst_id.id,}
#                         )
#                         filter_conditions &= Q(institution=inst_id.id)
#                     if dept:
#                         filters.append(
#                             {"field": "tag", "key": "domain", "relation": "=", "value": domain.lower()}
#                         )
#                         filter_conditions &= Q(dept=dept.id)
#                     logger.info("filter_conditions")
#                     logger.info(filter_conditions)
#                     notification_payload["filters"] = filters
#                     userslist = Student.objects.filter(filter_conditions)
#                     logger.info("userslist")
#                     logger.info(userslist)
#                     response = requests.post(
#                         "https://onesignal.com/api/v1/notifications",
#                         headers={"Authorization": "Basic {}".format(rest_api_key)},
#                         json=notification_payload,
#                     )
#                     logger.info("Notification Response")
#                     logger.info(response.json())
#                     notification_id = None
#                     if response.status_code == 200:
#                         try :
#                             notification_id = response.json()["id"]
#                             logger.info(notification_id)
#                             notification_id = re.sub(r"\W+", "", notification_id)
#                         except:
#                             logg.append(roll+" Notification ID is Missing")

                        
#                         for user in userslist:
#                             if notification_id:

#                                 data = {
#                                     notification_id: {
#                                         "subject": title,
#                                         "message": message,
#                                         "image_url": image_url,
#                                         "read_status": False,
#                                         "date_and_time": datetime.datetime.now(),
#                                     }
#                                 }
#                                 logger.info("data ---" +str(data))
#                                 logger.info("user-----"+ str(user))
#                                 firebase(user, data)
#                                 logg.append(roll+" Players are subscribed")
#                             else:
#                                 logg.append(roll+" Players are not subscribed")
#                     else:
#                         # error handling in case notification fails
#                         # messages.error("request" , "error message here")
#                         logg.append(roll+" Notification Failed Due ID Not Found.")
                
#                 listToStr = ' '.join([str(elem)+'\n' for elem in logg])
#                 logger.info(str(listToStr))
#                 messages.success(request, listToStr)
#                 return redirect("home")
            
#             else:
#                 logger.info("Entering the else Block")    
#                 if institution:
#                     logger.info("Entering the Institution")    
#                     filters.append(
#                         {
#                             "field": "tag",
#                             "key": "institute",
#                             "relation": "=",
#                             "value": inst_id.id,
#                         }
#                     )
#                     filter_conditions &= Q(institution=inst_id.id)
#                 if dept:
#                     logger.info("Entering the Department")    
#                     filters.append(
#                         {"field": "tag", "key": "domain", "relation": "=", "value": domain.lower()}
#                     )
#                     filter_conditions &= Q(dept=dept.id)

#                 if filters:
#                     logger.info("Entering all Student")
#                     logger.info(filters)
#                     logger.info(filter_conditions)
#                     notification_payload["filters"] = filters
#                     userslist = Student.objects.filter(filter_conditions)
#                     logger.info(userslist)
#                 else:
                    
#                     notification_payload["included_segments"] = ["All"]
#                     userslist = Student.objects.all()

#                 # Send request to send message
#                 logger.info(userslist)
#                 response = requests.post(
#                     "https://onesignal.com/api/v1/notifications",
#                     headers={"Authorization": "Basic {}".format(rest_api_key)},
#                     json=notification_payload,
#                 )
#                 logger.info("Notification Response")
#                 logger.info(response.json())
#                 notification_id = None
#                 if response.status_code == 200:
#                     logger.info("Response")
#                     logger.info(response.json())
#                     try :
#                         notification_id = response.json()["id"]
#                         logger.info(notification_id)
#                         notification_id = re.sub(r"\W+", "", notification_id)
#                     except:
#                         messages.error(request, "Notification ID is Missing")
#                         return redirect(request.path)

                    
#                     list_data = []
#                     for user in userslist:
#                         if notification_id:
#                             data = {
#                                 notification_id: {
#                                     "subject": title,
#                                     "message": message,
#                                     "image_url": image_url,
#                                     "read_status": False,
#                                     "date_and_time": datetime.datetime.now(),
#                                 }
#                             }
#                             logger.info("data ---" +str(data))
#                             logger.info("user-----"+ str(user))
#                             firebase(user, data)
#                         else:
#                             messages.error(request, "Players are not subscribed")
#                             return redirect(request.path)
#                     messages.success(request, "Notification send successfully.")
#                     return redirect("home")

#                 else:
#                     # error handling in case notification fails
#                     # messages.error("request" , "error message here")
#                     pass
#     else:
#         form = UserNotificationForm()
#     return render(request, "notification/notification.html", {"form": form})


# Uploading image to s3 bucket and get that image url
def digital_ocean_image_upload(image_path, object_name):
    s3 = boto3.client(
        "s3",
        endpoint_url="https://fluenc.blr1.digitaloceanspaces.com/Prod/notification",
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        region_name="blr1",
    )
    try:
        # Upload the image file
        s3.upload_file(image_path, settings.AWS_STORAGE_BUCKET_NAME, object_name)
        print("Image uploaded successfully")
        image_url = (
            "https://fluenc.blr1.digitaloceanspaces.com/Prod/notification/"
            + str(settings.AWS_STORAGE_BUCKET_NAME)
            + "/"
            + str(object_name)
        )
        s3.put_object_acl(
            ACL="public-read", Bucket=settings.AWS_STORAGE_BUCKET_NAME, Key=object_name
        )
        return image_url
    except Exception as e:
        print(f"An error occurred: {str(e)}")


@api_view(["GET"])
@permission_classes((AllowAny,))
def user_notification_detail_firestore(request, roll):
    if request.method == "GET":
        doc_ref = db.collection("notifications").document(roll)
        if doc_ref.get().to_dict():
            return Response({"status": 200, "data": doc_ref.get().to_dict()})
        else:
            return Response({"status": 404, "data": "Not found"})
    else:
        return Response({"status": 400, "data": "Bad Request"})


@api_view(["DELETE"])
@permission_classes((AllowAny,))
def user_notification_detail_delete(request, roll, notification):
    notification = re.sub(r"\W+", "", notification)
    if request.method == "DELETE":
        doc_ref = db.collection("notifications").document(roll)
        current_data = doc_ref.get().to_dict()
        if current_data.get(notification):
            doc_ref.update({notification: firestore.DELETE_FIELD})

            return Response({"status": 200, "data": "Record deleted success"})

        return Response({"status": 404, "data": "Invalid Record"})

    else:
        return Response({"status": 400, "data": "Bad Request"})


@api_view(["PUT"])
@permission_classes((AllowAny,))
def user_notification_detail_update(request, roll, notification):
    notification = re.sub(r"\W+", "", notification)
    if request.method == "PUT":
        doc_ref = db.collection("notifications").document(roll)
        current_data = doc_ref.get().to_dict()
        if current_data.get(notification):
            current_data[notification]["read_status"] = True
            db.collection("notifications").document(roll).update(current_data)

            return Response({"status": 200, "data": "Recode Updated success"})

        return Response({"status": 404, "data": "Invalid key"})

    else:
        return Response({"status": 400, "data": "Bad Request"})



@api_view(['DELETE'])
@permission_classes((AllowAny,))  
def user_all_notification_delete(request, roll):
    if request.method == 'DELETE':
        doc_ref = db.collection("notifications").document(roll)
        current_data = doc_ref.get().to_dict()
        
        if current_data:
            # Iterate over all notifications and delete them
            for notification in current_data.keys():
                doc_ref.update({notification: firestore.DELETE_FIELD})
            return Response({"status":200,"data":"Record deleted success"})
        
        return Response({"status":404,"data":"Invalid Record"})
    
    else:
        return Response({"status":400,"data":"Bad Request"})
