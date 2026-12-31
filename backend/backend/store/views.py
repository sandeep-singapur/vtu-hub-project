import logging
import re
import uuid
import secrets
from datetime import timedelta

import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.contrib.auth.hashers import check_password
from django.utils import timezone
from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.db.models import Q
from django.db.models import F
from django.shortcuts import get_object_or_404
from django.db.models import Avg
from django.http import FileResponse
import mimetypes
from rest_framework.permissions import IsAuthenticated
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.permissions import IsAdminUser
from rest_framework.permissions import AllowAny
from rest_framework.throttling import SimpleRateThrottle

from rest_framework.parsers import (
    MultiPartParser,
    FormParser,
    JSONParser
)

from rest_framework.decorators import (
    api_view,
    parser_classes,
    throttle_classes,
)

from .models import (
    userinfo,
    Branch,
    Semseter, 
    Subject, 
    Module,
    Notes, 
    NoteLike,
    NoteRating,
    NoteComment,
    NoteReport,
    PendingRegistration,
)
from .serializers import (
    LoginSerializer,
    registerSerializer,
    NoteSerializer,
    SemesterSerializer,
    SubjectSerializer,
    ModuleSerializer,
    NoteLikeSerializer,
    NoteRatingSerializer,
    NoteCommentSerializer,
    NoteReportSerializer,
    RegistrationOtpRequestSerializer,
    VerifyRegistrationOtpSerializer,
    ResendRegistrationOtpSerializer
)

logger = logging.getLogger(__name__)

User = get_user_model()

RESEND_EMAILS_URL = 'https://api.resend.com/emails'
RESEND_TIMEOUT_SECONDS = 10


class RegistrationOtpSendThrottle(SimpleRateThrottle):
    scope = 'otp_send'

    def get_cache_key(self, request, view):
        return self.cache_format % {'scope': self.scope, 'ident': self.get_ident(request)}


class GoogleAuthUnavailable(Exception):
    pass


class InvalidGoogleCredential(Exception):
    pass


class ResendEmailDeliveryError(Exception):
    def __init__(self, reason):
        self.reason = reason
        super().__init__(reason)


def send_registration_otp_email(email, otp):
    api_key = settings.RESEND_API_KEY
    sender = settings.DEFAULT_FROM_EMAIL
    if not api_key or not sender:
        raise ResendEmailDeliveryError('not_configured')

    text = f'Your VTUHub verification code is {otp}. It expires in 5 minutes.'
    try:
        response = requests.post(
            RESEND_EMAILS_URL,
            headers={
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json',
            },
            json={
                'from': sender,
                'to': [email],
                'subject': 'Your VTUHub verification code',
                'text': text,
                'html': f'<p>Your VTUHub verification code is <strong>{otp}</strong>. It expires in 5 minutes.</p>',
            },
            timeout=RESEND_TIMEOUT_SECONDS,
        )
    except requests.exceptions.Timeout:
        raise ResendEmailDeliveryError('timeout') from None
    except requests.exceptions.RequestException:
        raise ResendEmailDeliveryError('request_failed') from None

    if not 200 <= response.status_code < 300:
        raise ResendEmailDeliveryError('rejected')


def verify_google_id_token(credential, client_id):
    """Import the optional verifier only when Google sign-in is requested."""
    try:
        from google.auth.exceptions import GoogleAuthError
        from google.auth.transport.requests import Request as GoogleRequest
        from google.oauth2 import id_token
        from requests.exceptions import RequestException
    except ImportError as error:
        raise GoogleAuthUnavailable from error

    try:
        return id_token.verify_oauth2_token(credential, GoogleRequest(), audience=client_id)
    except (ValueError, GoogleAuthError, RequestException) as error:
        raise InvalidGoogleCredential from error










@api_view(['GET'])
@permission_classes([IsAuthenticated])
def show_info(request):
    users = userinfo.objects.filter(username=request.user)
    serializer = registerSerializer(users, many=True)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([RegistrationOtpSendThrottle])
def create_info(request):
    serializer = RegistrationOtpRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    if not all((settings.RESEND_API_KEY, settings.DEFAULT_FROM_EMAIL)):
        return Response(
            {'detail': 'Email delivery is not configured. Set RESEND_API_KEY and DEFAULT_FROM_EMAIL on the backend.'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    values = serializer.validated_data
    email = values['email']
    now = timezone.now()
    PendingRegistration.objects.filter(otp_expires_at__lte=now).delete()
    pending = PendingRegistration.objects.filter(email=email).first()
    username_claim = PendingRegistration.objects.filter(username__iexact=values['username']).exclude(email=email).first()
    if username_claim:
        return Response({'username': ['Username is already being registered.']}, status=status.HTTP_409_CONFLICT)
    if pending and pending.resend_available_at > now:
        wait = max(1, int((pending.resend_available_at - now).total_seconds()))
        return Response({'detail': 'Please wait before requesting another code.', 'retry_after': wait}, status=status.HTTP_429_TOO_MANY_REQUESTS)

    otp = f"{secrets.randbelow(1_000_000):06d}"
    if pending:
        pending.username = values['username']
        pending.password_hash = make_password(values['password'])
        pending.otp_hash = make_password(otp)
        pending.otp_expires_at = now + timedelta(minutes=5)
        pending.resend_available_at = now + timedelta(seconds=60)
        pending.attempts = 0
        pending.save()
    else:
        if User.objects.filter(username__iexact=values['username']).exists():
            return Response({'username': ['Username already registered.']}, status=status.HTTP_400_BAD_REQUEST)
        pending = PendingRegistration.objects.create(
            username=values['username'], email=email,
            password_hash=make_password(values['password']), otp_hash=make_password(otp),
            otp_expires_at=now + timedelta(minutes=5),
            resend_available_at=now + timedelta(seconds=60),
        )
    try:
        send_registration_otp_email(email, otp)
    except ResendEmailDeliveryError as error:
        logger.warning('Resend did not accept registration verification email (%s)', error.reason)
        pending.delete()
        return Response({'detail': 'Could not send the verification email. Please try again later.'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    return Response({'detail': 'Verification code sent. Check your inbox.'}, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([AllowAny])
@transaction.atomic
def verify_registration_otp(request):
    serializer = VerifyRegistrationOtpSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    email = serializer.validated_data['email'].strip().lower()
    otp = serializer.validated_data['otp']
    try:
        pending = PendingRegistration.objects.select_for_update().get(email=email)
    except PendingRegistration.DoesNotExist:
        return Response({'detail': 'Verification session not found. Request a new code.'}, status=status.HTTP_400_BAD_REQUEST)
    if pending.otp_expires_at <= timezone.now():
        return Response({'detail': 'Code expired. Request a new code.'}, status=status.HTTP_410_GONE)
    if pending.attempts >= 5:
        return Response({'detail': 'Too many incorrect attempts. Request a new code.'}, status=status.HTTP_429_TOO_MANY_REQUESTS)
    if not check_password(otp, pending.otp_hash):
        pending.attempts += 1
        pending.save(update_fields=['attempts'])
        remaining = max(0, 5 - pending.attempts)
        return Response({'detail': 'Incorrect code.', 'attempts_remaining': remaining}, status=status.HTTP_400_BAD_REQUEST)

    try:
        with transaction.atomic():
            if User.objects.filter(Q(username__iexact=pending.username) | Q(email__iexact=email)).exists() or userinfo.objects.filter(email__iexact=email).exists():
                pending.delete()
                return Response({'detail': 'Unable to complete registration with these details.'}, status=status.HTTP_409_CONFLICT)
            user = User(username=pending.username, email=email, password=pending.password_hash, is_active=True)
            user.save()
            userinfo.objects.create(username=user, email=email, password=pending.password_hash)
            pending.delete()
    except IntegrityError:
        return Response({'detail': 'Unable to complete registration with these details.'}, status=status.HTTP_409_CONFLICT)
    return Response({'detail': 'Email verified. Account created successfully.'}, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([RegistrationOtpSendThrottle])
def resend_registration_otp(request):
    serializer = ResendRegistrationOtpSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    email = serializer.validated_data['email'].strip().lower()
    pending = PendingRegistration.objects.filter(email=email).first()
    # Keep the response indistinguishable for unknown addresses.
    if pending is None:
        return Response({'detail': 'If a registration is pending, a new code will be sent when allowed.'}, status=status.HTTP_200_OK)
    if not all((settings.RESEND_API_KEY, settings.DEFAULT_FROM_EMAIL)):
        return Response(
            {'detail': 'Email delivery is not configured. Set RESEND_API_KEY and DEFAULT_FROM_EMAIL on the backend.'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    now = timezone.now()
    if pending.resend_available_at > now:
        wait = max(1, int((pending.resend_available_at - now).total_seconds()))
        return Response({'detail': 'Please wait before requesting another code.', 'retry_after': wait}, status=status.HTTP_429_TOO_MANY_REQUESTS)
    otp = f"{secrets.randbelow(1_000_000):06d}"
    try:
        send_registration_otp_email(email, otp)
    except ResendEmailDeliveryError as error:
        logger.warning('Resend did not accept registration verification email (%s)', error.reason)
        return Response({'detail': 'Could not send the verification email. Please try again later.'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    pending.otp_hash = make_password(otp)
    pending.otp_expires_at = now + timedelta(minutes=5)
    pending.resend_available_at = now + timedelta(seconds=60)
    pending.attempts = 0
    pending.save(update_fields=['otp_hash', 'otp_expires_at', 'resend_available_at', 'attempts'])
    return Response({'detail': 'Verification code sent. Check your inbox.'}, status=status.HTTP_200_OK)

@api_view(['POST'])
@permission_classes([AllowAny])
def login_info(request):
    serializer = LoginSerializer(data = request.data)

    if serializer.is_valid():
        user = serializer.validated_data['user']
        refresh = RefreshToken.for_user(user)

        return Response({
            'message':"login succesfull",
            'username':user.username,
            'refresh':str(refresh),
            'access':str(refresh.access_token)
        },status=status.HTTP_200_OK)

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )


@api_view(['POST'])
@permission_classes([AllowAny])
def google_login(request):
    """Verify a Google ID token and issue the app's regular SimpleJWT pair."""
    client_id = getattr(settings, 'GOOGLE_CLIENT_ID', '').strip()
    credential = request.data.get('credential')
    if not client_id or client_id.lower().startswith('your-'):
        return Response(
            {'detail': 'Google sign-in is not configured on the server.'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    if not isinstance(credential, str) or not credential or len(credential) > 8192:
        return Response({'detail': 'A valid Google credential is required.'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        claims = verify_google_id_token(credential, client_id)
    except GoogleAuthUnavailable:
        return Response({'detail': 'Google sign-in dependencies are not installed on the server.'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    except InvalidGoogleCredential:
        return Response({'detail': 'Google could not verify this sign-in. Please try again.'}, status=status.HTTP_401_UNAUTHORIZED)

    email_claim = claims.get('email')
    if not isinstance(email_claim, str) or not email_claim.strip() or claims.get('email_verified') is not True:
        return Response({'detail': 'Google must provide a verified email address.'}, status=status.HTTP_401_UNAUTHORIZED)
    email = email_claim.strip().lower()

    try:
        with transaction.atomic():
            existing_user = User.objects.select_for_update().filter(email__iexact=email).first()
            profile = userinfo.objects.select_for_update().filter(email__iexact=email).first()

            if existing_user and profile and profile.username_id != existing_user.id:
                return Response({'detail': 'This email is linked to conflicting accounts. Contact support to resolve it.'}, status=status.HTTP_409_CONFLICT)

            user = existing_user or (profile.username if profile else None)
            if user is None:
                base_username = re.sub(r'[^a-zA-Z0-9@.+_-]', '', email.split('@', 1)[0])[:120] or 'student'
                username = base_username
                if User.objects.filter(username=username).exists():
                    username = f'{base_username[:125]}-{uuid.uuid4().hex[:12]}'
                user = User.objects.create_user(username=username, email=email, password=None)
                user.first_name = str(claims.get('given_name') or '')[:150]
                user.last_name = str(claims.get('family_name') or '')[:150]
                user.save(update_fields=['first_name', 'last_name'])
            elif not user.is_active:
                return Response({'detail': 'This account is inactive. Contact support for help.'}, status=status.HTTP_403_FORBIDDEN)

            if profile is None:
                profile = userinfo.objects.select_for_update().filter(username=user).first()
            if profile and profile.username_id != user.id:
                return Response({'detail': 'This email is linked to a different account.'}, status=status.HTTP_409_CONFLICT)
            if profile is None:
                userinfo.objects.create(username=user, email=email, password=make_password(None))
            else:
                if userinfo.objects.filter(email__iexact=email).exclude(pk=profile.pk).exists():
                    return Response({'detail': 'This email is linked to a different account.'}, status=status.HTTP_409_CONFLICT)
                if profile.email.lower() != email:
                    profile.email = email
                    profile.save(update_fields=['email'])
                if user.email.lower() != email:
                    user.email = email
                    user.save(update_fields=['email'])

            refresh = RefreshToken.for_user(user)
            return Response({
                'message': 'login succesfull',
                'username': user.username,
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }, status=status.HTTP_200_OK)
    except IntegrityError:
        return Response({'detail': 'An account with this email already exists. Please try signing in again.'}, status=status.HTTP_409_CONFLICT)


@api_view(['GET'])
def Notelist(request):
    notes = Notes.objects.filter(status='approved').select_related('module').order_by('-uploaded_at')
    module_id = request.GET.get('module')
    if module_id:
        notes = notes.filter(module_id=module_id)
    serializer = NoteSerializer(notes,many=True)
    return Response(serializer.data)



@api_view(['GET'])
@permission_classes([AllowAny])
def notes_open(request, pk):

    # Only approved notes can be previewed publicly
    note = get_object_or_404(
        Notes,
        id=pk,
        status='approved'
    )

    if not note.file:
        return Response({"error": "File not found"}, status=status.HTTP_404_NOT_FOUND)

    content_type = mimetypes.guess_type(note.file.name)[0] or 'application/octet-stream'
    if content_type != 'application/pdf':
        return Response(
            {"error": "Only PDF files can be previewed. Download this file instead."},
            status=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE
        )

    try:
        file_handle = note.file.open('rb')
    except (OSError, ValueError):
        return Response({"error": "Unable to open file"}, status=status.HTTP_404_NOT_FOUND)

    # Count actual PDF previews, including visitors who are not signed in.
    Notes.objects.filter(id=pk).update(view_count=F('view_count') + 1)

    response = FileResponse(
        file_handle,
        content_type='application/pdf',
        as_attachment=False,
        filename=note.file.name.split('/')[-1]
    )

    return response



@api_view(['GET'])
def popular_notes(request):

    notes = Notes.objects.filter(
        status='approved'
    ).order_by('-view_count')[:10]

    serializer = NoteSerializer(
        notes,
        many=True,
        context={'request': request}
    )

    return Response({
        "message": "Most viewed notes",
        "total": notes.count(),
        "notes": serializer.data
    }, status=status.HTTP_200_OK)




@api_view(['GET'])
def note_detail(request, pk):

    try:
        note = get_object_or_404(Notes,id=pk,status='approved')

    except Notes.DoesNotExist:
        return Response(
            {"error": "Note not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = NoteSerializer(note)

    return Response(serializer.data)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
@parser_classes([
    MultiPartParser,
    FormParser,
    JSONParser
])
def UploadNotes(request):
    serializer = NoteSerializer(data = request.data)

    if not request.FILES.get('file'):
        return Response({'file': 'Please attach a notes file.'}, status=status.HTTP_400_BAD_REQUEST)

    if serializer.is_valid():
        serializer.save(
            uploaded_by=request.user,
            status='pending'
            )
        return Response(serializer.data,status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([AllowAny])
def modules_list(request):
    modules = Module.objects.order_by('module_number')
    return Response(ModuleSerializer(modules, many=True).data)




@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
@parser_classes([
    MultiPartParser,
    FormParser,
    JSONParser
])

def update_note(request, pk):

    try:
        note = get_object_or_404(Notes,id=pk,status='approved')

    except Notes.DoesNotExist:
        return Response(
            {"error": "Note not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    if note.uploaded_by_id != request.user.id and not request.user.is_staff:
        return Response({'detail': 'You cannot update this note.'}, status=status.HTTP_403_FORBIDDEN)

    serializer = NoteSerializer(
        note,
        data=request.data,
        partial=True
    )

    if serializer.is_valid():
        serializer.save(status='pending')
        return Response(serializer.data)

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_note(request,pk):
    try:
        notes = Notes.objects.get(id=pk,status='approved')
    except Notes.DoesNotExist:
        return Response(
            {"error":"Note not found"},
            status=status.HTTP_404_NOT_FOUND
        )
    if notes.uploaded_by_id != request.user.id and not request.user.is_staff:
        return Response({'detail': 'You cannot delete this note.'}, status=status.HTTP_403_FORBIDDEN)
    notes.delete()

    return Response(
        {"message":"Note deleted successfully"},
        status=status.HTTP_200_OK
    )



@api_view(['GET'])
def download_note(request, pk):
    note = get_object_or_404(
        Notes,
        id=pk,
        status='approved'
    )

    if not note.file:
        return Response(
            {"error": "File not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    try:
        file_handle = note.file.open('rb')
    except (OSError,ValueError):
        return Response(
            {"error": "Unable to open file"},
            status=status.HTTP_404_NOT_FOUND
        )

    Notes.objects.filter(id=pk).update(
        download_count=F('download_count') + 1
    )


    return FileResponse(
        file_handle,
        as_attachment=True,
        filename=note.file.name.split('/')[-1],
        content_type=mimetypes.guess_type(note.file.name)[0] or 'application/octet-stream'
    )

@api_view(['GET'])
def most_downloaded_notes(request):

    notes = Notes.objects.filter(
        status='approved'
    ).order_by('-download_count')[:10]

    serializer = NoteSerializer(
        notes,
        many=True,
        context={'request': request}
    )

    return Response({
        "message": "Most downloaded notes",
        "total": notes.count(),
        "notes": serializer.data
    })


from django.db.models import Q



@api_view(['GET'])
def search_notes(request):
    notes = Notes.objects.filter(status='approved').select_related(
        'subject', 'branch_name', 'semseter'
    )

    search = request.GET.get('search', '').strip()
    if search:
        notes = notes.filter(
            Q(title__icontains=search) |
            Q(subject_name__icontains=search) |
            Q(subject__subject_code__icontains=search) |
            Q(description__icontains=search)
        )

    semester = request.GET.get('semester', '').strip()
    if semester:
        try:
            semester_number = int(semester)
        except (TypeError, ValueError):
            return Response(
                {'semester': 'Semester must be a number.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        notes = notes.filter(semseter__number=semester_number)

    branch = request.GET.get('branch', '').strip()
    if branch:
        notes = notes.filter(branch_name__name__iexact=branch)

    subject_code = request.GET.get('subject_code', '').strip()
    if subject_code:
        notes = notes.filter(subject__subject_code__iexact=subject_code)

    serializer = NoteSerializer(notes.order_by('-uploaded_at'), many=True)
    return Response(serializer.data)

@api_view(['POST'])
@permission_classes([IsAuthenticated])

def like_note(request, pk):

    note = get_object_or_404(Notes, id=pk,status='approved')

    like, created = NoteLike.objects.get_or_create(
        user=request.user,
        note=note
    )

    if not created:
        return Response(
            {"message": "You already liked this note"},
            status=status.HTTP_200_OK
        )

    return Response(
        {"message": "Note liked successfully"},
        status=status.HTTP_201_CREATED
    )


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def unlike_note(request, pk):

    note = get_object_or_404(Notes, id=pk,status='approved')

    deleted, _ = NoteLike.objects.filter(
        user=request.user,
        note=note
    ).delete()

    if not deleted:
        return Response(
            {"message": "You haven't liked this note"},
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(
        {"message": "Like removed successfully"},
        status=status.HTTP_200_OK
    )

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def rate_note(request, pk):

    note = get_object_or_404(Notes, id=pk,status='approved')

    serializer = NoteRatingSerializer(
        data=request.data
    )

    if serializer.is_valid():
        rating, created = NoteRating.objects.update_or_create(
            user=request.user,
            note=note,
            defaults={
                'rating': serializer.validated_data['rating']
            }
        )

        return Response(
            {
                "message": "Rating submitted successfully",
                "rating": rating.rating
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )


@api_view(['GET'])
def note_rating(request, pk):

    note = get_object_or_404(Notes, id=pk,status = 'approved')

    ratings = NoteRating.objects.filter(note=note)

    average = ratings.aggregate(
        avg_rating=Avg('rating')
    )['avg_rating']

    return Response({
        "average_rating": round(average, 2) if average is not None else None,
        "total_ratings": ratings.count()
    })

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def report_note(request, pk):

    note = get_object_or_404(Notes, id=pk, status='approved')

    serializer = NoteReportSerializer(
        data=request.data
    )

    if serializer.is_valid():

        if NoteReport.objects.filter(
            user=request.user,
            note=note
        ).exists():
            return Response(
                {"message": "You already reported this note"},
                status=status.HTTP_409_CONFLICT
            )

        serializer.save(
            user=request.user,
            note=note
        )

        return Response(
            {"message": "Note reported successfully"},
            status=status.HTTP_201_CREATED
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticatedOrReadOnly])
def note_comments(request, pk):

    note = get_object_or_404(Notes, id=pk, status='approved')

    if request.method == 'POST':

        if not request.user.is_authenticated:
            return Response(
                {"error": "Please login to comment"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        serializer = NoteCommentSerializer(
            data=request.data
        )

        if serializer.is_valid():
            serializer.save(
                user=request.user,
                note=note
            )

            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    comments = NoteComment.objects.filter(
        note=note
    ).order_by('-created_at')

    serializer = NoteCommentSerializer(
        comments,
        many=True
    )

    return Response(serializer.data)

@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def update_comment(request, pk):

    try:
        comment = NoteComment.objects.get(pk=pk)
    except NoteComment.DoesNotExist:
        return Response(
            {"error": "Comment not found"},
            status=404
        )

    if comment.user != request.user:
        return Response(
            {"error": "You cannot edit this comment"},
            status=403
        )

    serializer = NoteCommentSerializer(
        comment,
        data=request.data,
        partial=True
    )

    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)

    return Response(serializer.errors, status=400)

@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_comment(request, pk):

    try:
        comment = NoteComment.objects.get(pk=pk)
    except NoteComment.DoesNotExist:
        return Response(
            {"error": "Comment not found"},
            status=404
        )

    if comment.user != request.user:
        return Response(
            {"error": "You cannot delete this comment"},
            status=403
        )

    comment.delete()

    return Response(
        {"message": "Comment deleted successfully"},
        status=200
    )


@api_view(['PATCH'])
@permission_classes([IsAdminUser])
def approve_note(request, pk):
    permission_classes = [IsAdminUser]

    note = get_object_or_404(Notes, id=pk)

    note.status = 'approved'
    note.save(update_fields=['status'])

    return Response(
        {"message": "Note approved successfully"},
        status=status.HTTP_200_OK
    )

@api_view(['PATCH'])
@permission_classes([IsAdminUser])
def reject_note(request, pk):

    note = get_object_or_404(Notes, id=pk)

    note.status = 'rejected'
    note.save(update_fields=['status'])

    return Response(
        {"message": "Note rejected successfully"},
        status=status.HTTP_200_OK
    )


@api_view(['GET'])
@permission_classes([AllowAny])
def catalog(request):
    """Return reference data used by the search filters and upload form."""
    return Response({
        'subjects': list(Subject.objects.order_by('subject_code').values('id', 'subject_code')),
        'semesters': list(Semseter.objects.order_by('number').values('id', 'number')),
        'branches': list(Branch.objects.order_by('name').values('id', 'name')),
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def student_dashboard(request):
    profile = userinfo.objects.filter(username=request.user).first()
    notes = Notes.objects.filter(uploaded_by=request.user).select_related(
        'subject', 'branch_name', 'semseter'
    ).order_by('-uploaded_at')
    return Response({
        'student': {
            'username': request.user.username,
            'email': profile.email if profile else request.user.email,
        },
        'notes': NoteSerializer(notes, many=True).data,
    })
