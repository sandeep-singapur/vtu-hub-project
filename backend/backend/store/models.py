from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.core.exceptions import ValidationError
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone


class userinfo(models.Model):
    username = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile"
    )
    email = models.EmailField(max_length=100,unique=True)
    password = models.CharField(max_length=100)

    def __str__(self):
        return str(self.username)


class PendingRegistration(models.Model):
    """Short lived registration state; OTP and password are stored hashed."""
    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(max_length=254, unique=True)
    password_hash = models.CharField(max_length=128)
    otp_hash = models.CharField(max_length=128)
    otp_expires_at = models.DateTimeField()
    resend_available_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.email


class Semseter(models.Model):
    number = models.PositiveIntegerField(unique=True)
    def __str__(self):
        return f"sem {self.number}"

class Subject(models.Model):
    
    subject_code = models.CharField(max_length=150,unique=True)
   

    def __str__(self):
        return self.subject_code


class Module(models.Model):
    module_number = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('module_number',)
        constraints = [models.UniqueConstraint(fields=('module_number',), name='unique_module_number')]

    def clean(self):
        super().clean()
        if not 1 <= self.module_number <= 5:
            raise ValidationError({'module_number': 'Module number must be between 1 and 5.'})

    def __str__(self):
        return f"Module {self.module_number}"



class Branch(models.Model):
    name = models.CharField(max_length=150)

    def __str__(self):
        return self.name

def validate_file_size(value):
    max_size = 10 * 1024 * 1024  # 10 MB

    if value.size > max_size:
        raise ValidationError(
            "File size cannot exceed 10 MB."
        )


class Notes(models.Model):
    title = models.CharField(max_length=200)
    subject_name = models.CharField(max_length=150, default='', blank=True)
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name='notes',
    )
    module = models.ForeignKey('Module', on_delete=models.SET_NULL, related_name='notes', null=True, blank=True)


  
    
    branch_name = models.ForeignKey(
        Branch,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    description = models.TextField(blank=True)
    file = models.FileField(
        upload_to='notes/',
        blank=True,
        null=True,
       validators=[
        FileExtensionValidator(
            allowed_extensions=['pdf', 'doc', 'docx']
        ),
        validate_file_size,
    ],)
    semseter = models.ForeignKey(
        Semseter,
        on_delete=models.CASCADE,
        related_name='notes',
        null=True,
        blank=True,
    )
    uploaded_by = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.CASCADE,
    related_name='uploaded_notes'
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
    max_length=20,
    choices=[
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ],
    default='approved'
    )
    view_count = models.PositiveIntegerField(default=0)
    download_count = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.title

class NoteView(models.Model):
    note = models.ForeignKey(
        Notes,
        on_delete=models.CASCADE,
        related_name='views'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('note', 'user')

    def __str__(self):
        return f"{self.user} viewed {self.note.title}"


# 1. LIKE MODEL
class NoteLike(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="note_likes"
    )

    note = models.ForeignKey(
        "Notes",
        on_delete=models.CASCADE,
        related_name="likes"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "note"],
                name="unique_user_note_like"
            )
        ]

    def __str__(self):
        return f"{self.user} liked {self.note}"


# 2. RATING MODEL
class NoteRating(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="note_ratings"
    )

    note = models.ForeignKey(
        "Notes",
        on_delete=models.CASCADE,
        related_name="ratings"
    )

    rating = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5)
        ]
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "note"],
                name="unique_user_note_rating"
            )
        ]

    def __str__(self):
        return f"{self.note} - {self.rating} stars"


# 3. COMMENT MODEL
class NoteComment(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="note_comments"
    )

    note = models.ForeignKey(
        "Notes",
        on_delete=models.CASCADE,
        related_name="comments"
    )

    comment = models.TextField(max_length=1000)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user}: {self.comment[:30]}"


# 4. REPORT MODEL
class NoteReport(models.Model):

    REASONS = [
        ("spam", "Spam"),
        ("wrong", "Incorrect notes"),
        ("copyright", "Copyright issue"),
        ("inappropriate", "Inappropriate content"),
        ("other", "Other"),
    ]

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("reviewed", "Reviewed"),
        ("resolved", "Resolved"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="note_reports"
    )

    note = models.ForeignKey(
        "Notes",
        on_delete=models.CASCADE,
        related_name="reports"
    )

    reason = models.CharField(
        max_length=20,
        choices=REASONS
    )

    description = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "note"],
                name="unique_user_note_report"
            )
        ]

    def __str__(self):
        return f"{self.user} reported {self.note}"






