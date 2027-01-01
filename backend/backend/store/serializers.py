from django.contrib.auth import authenticate
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from .models import userinfo, Semseter, Subject, Module, Notes, NoteLike,NoteRating,NoteComment,NoteReport


class registerSerializer(serializers.ModelSerializer):
    username = serializers.CharField()

    class Meta:
        model = userinfo
        fields = '__all__'
        extra_kwargs = {
            'password': {'write_only': True},
        }

    def validate_email(self, value):
        if userinfo.objects.filter(email__iexact=value).exists() or User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Email already registered")
        return value

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("Username already registered")
        return value

    @transaction.atomic
    def create(self, validated_data):
        password = validated_data.pop('password')
        username = validated_data.pop('username')
        email = validated_data.pop('email')

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
        )

        return userinfo.objects.create(
            username=user,
            email=email,
            password=make_password(password),
            **validated_data,
        )


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        username = data.get('username').strip()
        password = data.get('password')

        matching_user = User.objects.filter(username__iexact=username).first()
        if matching_user is None:
            raise serializers.ValidationError("Invalid username or password")

        user = authenticate(
            username = matching_user.username,
            password = password
        )

        if user is None:
            raise serializers.ValidationError("Invalid username or password")
        if not user.is_active:
            raise serializers.ValidationError("User account is inactive")
        
        data['user'] = user

        return data


class RegistrationOtpRequestSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_username(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Username is required.")
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("Username already registered.")
        return value

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists() or userinfo.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Unable to register with these details.")
        if value.rsplit('@', 1)[-1] != 'gmail.com':
            raise serializers.ValidationError("Please use a Gmail address.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value


class VerifyRegistrationOtpSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    otp = serializers.RegexField(r'^\d{6}$', error_messages={'invalid': 'Enter the 6-digit code.'})


class ResendRegistrationOtpSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)


class NoteSerializer(serializers.ModelSerializer):
    module_number = serializers.IntegerField(source='module.module_number', read_only=True, allow_null=True)
    subject = serializers.PrimaryKeyRelatedField(queryset=Subject.objects.all(), required=False, allow_null=True)
    subject_other = serializers.CharField(write_only=True, required=False, allow_blank=True, max_length=150)

    class Meta:
        model = Notes
        fields = '__all__'
        read_only_fields = ['uploaded_by', 'uploaded_at', 'status', 'view_count', 'download_count']

    # Add this method inside the serializer class
    def validate_file(self, value):

        if value is None:
            return value

        max_size = 10 * 1024 * 1024  # 10 MB

        if value.size > max_size:
            raise serializers.ValidationError(
                "Maximum file size is 10 MB."
            )

        return value

    def validate(self, attrs):
        subject = attrs.get('subject', getattr(self.instance, 'subject', None))
        module = attrs.get('module', getattr(self.instance, 'module', None))
        subject_other = attrs.get('subject_other', '').strip()
        if not subject and not subject_other:
            raise serializers.ValidationError({'subject': 'Choose a subject or enter a new subject code.'})
        return attrs

    def _resolve_catalog_fields(self, validated_data):
        subject_other = validated_data.pop('subject_other', '').strip()
        if subject_other:
            validated_data['subject'], _ = Subject.objects.get_or_create(subject_code=subject_other)
        return validated_data

    def create(self, validated_data):
        validated_data = self._resolve_catalog_fields(validated_data)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data = self._resolve_catalog_fields(validated_data)
        return super().update(instance, validated_data)

class ModuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Module
        fields = ('id', 'module_number', 'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at')

    def validate_module_number(self, value):
        if not 1 <= value <= 5:
            raise serializers.ValidationError('Module number must be between 1 and 5.')
        return value

class SemesterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Semseter
        fields = '__all__'

class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = '__all__'

class NoteLikeSerializer(serializers.ModelSerializer):
    class Meta:
        model = NoteLike
        fields = ('id', 'user', 'note', 'created_at')
        read_only_fields = ('id', 'created_at')

class NoteRatingSerializer(serializers.ModelSerializer):

    class Meta:
        model = NoteRating
        fields = ['id', 'note', 'rating', 'created_at']
        read_only_fields = ['id', 'note', 'created_at']


class NoteCommentSerializer(serializers.ModelSerializer):

    username = serializers.CharField(
        source='user.username',
        read_only=True
    )

    class Meta:
        model = NoteComment
        fields = [
            'id',
            'note',
            'username',
            'comment',
            'created_at',
            'updated_at'
        ]
        read_only_fields = [
            'id', 'note', 'username',
            'created_at', 'updated_at'
        ]


class NoteReportSerializer(serializers.ModelSerializer):

    class Meta:
        model = NoteReport
        fields = [
            'id',
            'note',
            'reason',
            'description',
            'status',
            'created_at'
        ]

        read_only_fields = [
            'id', 'note', 'status', 'created_at'
        ]
