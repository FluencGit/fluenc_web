import firebase_admin
from firebase_admin import auth
from django.contrib.auth.models import User
from django.contrib.auth.backends import BaseBackend
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.authentication import BaseAuthentication
from django.core.exceptions import ObjectDoesNotExist
from .models import NewUser
from org.models import Student
class FirebaseBackend(BaseAuthentication):
    def authenticate(self, request):
        auth_header = request.headers.get('Authorization')

        if not auth_header:
            return None

        # Check if the header starts with 'Bearer'
        if not auth_header.startswith('Token '):
            raise AuthenticationFailed('Invalid token header.')

        # Extract the token
        id_token = auth_header.split('Token ')[1]

        try:
            # Verify the ID token with Firebase
            decoded_token = auth.verify_id_token(id_token)
            uid = decoded_token['uid']
            phone_number = decoded_token.get('phone_number')
            email = decoded_token.get('email')
            # print(f"{phone_number}")
            # print(f"{decoded_token}")
            if phone_number:
                user = Student.objects.get(ph=phone_number)
            elif email:
                user = Student.objects.get(email=email)
            else:
                raise AuthenticationFailed('Phone number or email is required for authentication.')
            return (user.user, None)
            # Here, we only validate the token without fetching the user
            # return (None, None)  # No user is returned
        except Student.DoesNotExist:
            raise AuthenticationFailed('User not found.')
        except Exception as e:
            # Log or print the exception for debugging
            print(f"Token validation error: {e}")
            raise AuthenticationFailed('Invalid Firebase token.')
    
    def authenticate_header(self, request):
        # This method is required to provide the WWW-Authenticate header on 401 responses
        return 'Token'