from django.db import models
from django_extensions.db.models import TimeStampedModel
from simple_history.models import HistoricalRecords
from org.models import Student

# Create your models here.

class PreAssQuestionsMaster(models.Model):
    SECTION_CHOICES = [(c, c) for c in "ABCDEFGH"]

    section = models.CharField(max_length=1, choices=SECTION_CHOICES, db_index=True)
    section_title = models.CharField(max_length=100)
    question_uniq_id = models.CharField(max_length=10)
    question_text = models.TextField()
    correct_answer = models.TextField(null=True, blank=True)

    scoring_type = models.CharField(max_length=50)

    exact_match_weight = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    pronunciation_weight = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    relevance_weight = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    spelling_weight = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    puncuations_weight = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "PreAss Question Master"
        verbose_name_plural = "PreAss Questions Master"

class StuPreAssProg(models.Model):
    STATUS_CHOICES = [
        ('in_progress', 'In Progress'),
        ('completed', 'Completed')
    ]

    SCORING_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('error', 'Error')
    ]

    student = models.ForeignKey('org.Student', on_delete=models.CASCADE, null=True, blank=True, related_name="stu_pre_ass_prog")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='in_progress', db_index=True)
    scoring_status = models.CharField(max_length=20, choices=SCORING_CHOICES, default='pending', db_index=True)

    overall_score = models.DecimalField(max_digits=5, decimal_places=2, null=True)
    cefr_grade = models.CharField(max_length=2, null=True)

    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True)

    class Meta:
        verbose_name = "Student Pre Assessment Progress"
        verbose_name_plural = "Student Pre Assessment Progress"

class PreAssQuestionResponse(models.Model):
    PROCESSING_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('error', 'Error')
    ]

    assessment = models.ForeignKey(
        StuPreAssProg,
        on_delete=models.CASCADE,
        related_name='responses'
    )
    student = models.ForeignKey('org.Student', on_delete=models.CASCADE, null=True, blank=True, related_name="pre_ass_questionresponse")
    question = models.ForeignKey(PreAssQuestionsMaster, on_delete=models.CASCADE)

    user_response_text = models.TextField(null=True, blank=True)
    user_audio_url = models.CharField(max_length=500, null=True, blank=True)
    exact_match_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    pronunciation_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    relevance_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    spelling_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    puncuations_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    question_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    processing_status = models.CharField(
        max_length=20,
        choices=PROCESSING_CHOICES,
        default='pending',
        db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(null=True)

    class Meta:
        verbose_name = "PreAss Question Response"
        verbose_name_plural = "PreAss Question Response"

class PreAssSectionScores(models.Model):
    student = models.ForeignKey('org.Student', on_delete=models.CASCADE, null=True, blank=True, related_name="pre_ass_section_scores")
    assessment = models.ForeignKey(StuPreAssProg, on_delete=models.CASCADE)
    section = models.CharField(max_length=1)
    section_title = models.CharField(max_length=100)
    section_score = models.DecimalField(max_digits=5, decimal_places=2)
    total_questions = models.IntegerField()
    questions_attempted = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "PreAss Section Score"
        verbose_name_plural = "PreAss Section Score"

class PreAssLsrwScores(models.Model):
    student = models.ForeignKey('org.Student', on_delete=models.CASCADE, null=True, blank=True, related_name="pre_ass_lsrw_scores")
    assessment = models.OneToOneField(StuPreAssProg, on_delete=models.CASCADE)

    listening_score = models.DecimalField(max_digits=5, decimal_places=2)
    speaking_score = models.DecimalField(max_digits=5, decimal_places=2)
    reading_score = models.DecimalField(max_digits=5, decimal_places=2)
    writing_score = models.DecimalField(max_digits=5, decimal_places=2)

    overall_score = models.DecimalField(max_digits=5, decimal_places=2)
    cefr_grade = models.CharField(max_length=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        verbose_name = "PreAss LSRW Score"
        verbose_name_plural = "PreAss LSRW Score"

class StuPreAssess(TimeStampedModel):
    student = models.ForeignKey(
        Student,
        related_name="pre_assess",
        blank=True,
        null=True,
        on_delete=models.CASCADE,
    )
    assessment = models.ForeignKey(StuPreAssProg, on_delete=models.CASCADE, null=True, blank=True)
    uniq_id = models.CharField(max_length=50, blank=True, null=True)

    lpa = models.JSONField(blank=True, null=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = "Student Pre Assessment"
        verbose_name_plural = "Student Pre Assessment"