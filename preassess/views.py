from django.shortcuts import render
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
import logging
from django.db.models import Avg, Sum, Count
from django.utils import timezone
import base64
from io import BytesIO
import os
import requests
import time
from django.conf import settings
import re
import json
from django.db.models import Q
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse, Http404
from rest_framework.parsers import FormParser, MultiPartParser
from .models import (
    StuPreAssess, 
    StuPreAssProg, 
    PreAssQuestionsMaster,
    PreAssQuestionResponse, 
    PreAssSectionScores, 
    PreAssLsrwScores,
)
from .serializers import NewStuPreAssessSerializer
from org.models import (
    Student,
    StuFileUpload,
)
from org.serializers import (
    StuFileUploadSerializer,
    StuNewFileUploadSerializer,
)
logger = logging.getLogger(__name__)
from decimal import Decimal
from rest_framework.decorators import (
    api_view,
    parser_classes,
    permission_classes,
    renderer_classes,
)

LEMONFOX_API_URL = os.getenv("LEMONFOX_API_URL")
LEMONFOX_API_KEY = os.getenv("LEMONFOX_API_KEY")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
import anthropic


# Create your views here.
def calculate_and_store_lpa_scores(student, assessment):
    """
    Calculates section scores, LSRW scores and updates assessment
    """
    # STEP 1: SECTION SCORE CALCULATION

    total_questions_map = dict(
        PreAssQuestionsMaster.objects
        .filter(is_active=True)
        .values_list("section")
        .annotate(cnt=Count("id"))
    )
    section_data = (
        PreAssQuestionResponse.objects
        .filter(
            assessment=assessment,
            student=student,
            processing_status="completed",
            question_score__isnull=False
        )
        .values(
            "question__section",
            "question__section_title"
        )
        .annotate(
            avg_score=Avg("question_score"),
            total_score=Sum("question_score"), 
            questions_attempted=Count("id",
                filter=Q(question_score__isnull=False)
            )
        )
    )

    section_score_map = {}

    for sec in section_data:
        section = sec["question__section"]
        raw_total_score = sec.get("total_score", 0)
        total_score = Decimal(raw_total_score) if raw_total_score is not None else Decimal("0")
        total_questions = total_questions_map.get(section, 0)

        # Avoid division by zero
        if total_questions > 0:
            section_score = (total_score / Decimal(total_questions)).quantize(
                Decimal("0.01")
            )
        else:
            section_score = Decimal("0.00")
        
        section_score_map[section] = section_score

        PreAssSectionScores.objects.update_or_create(
            assessment=assessment,
            student=student,
            section=section,
            defaults={
                "section_title": sec["question__section_title"],
                "section_score": section_score,
                "total_questions": total_questions,
                "questions_attempted": sec["questions_attempted"],
                "updated_at": timezone.now()
            }
        )

    # STEP 2: SECTION LOOKUP HELPER FUNCTION

    def S(code):
        return section_score_map.get(code, Decimal("0"))

    A = S("A")
    B = S("B")
    C = S("C")
    D = S("D")
    E = S("E")
    F = S("F")
    G = S("G")
    H = S("H")

    # STEP 3: LSRW FORMULA CALCULATION

    listening = (
        (A * 10) + (B * 8) + (C * 10) + (E * Decimal("7.5")) + (H * Decimal("2.5"))
    ) / Decimal("38")

    speaking = (
        (A * 10) + (B * 8) + (C * 10) + (G * 3)
    ) / Decimal("31")

    reading = (
        (D * 4) + (F * 5) + (G * 3)
    ) / Decimal("12")

    writing = (
        (D * 4) + (E * Decimal("7.5")) + (F * 5) + (H * Decimal("2.5"))
    ) / Decimal("19")

    listening = listening.quantize(Decimal("0.01"))
    speaking = speaking.quantize(Decimal("0.01"))
    reading = reading.quantize(Decimal("0.01"))
    writing = writing.quantize(Decimal("0.01"))

    overall_score = (
        (listening * Decimal("0.38")) +
        (speaking  * Decimal("0.31")) +
        (reading   * Decimal("0.12")) +
        (writing   * Decimal("0.19"))
    )

    overall_score = overall_score.quantize(Decimal("0.01"))

    def calculate_cefr(overall_score):
        """
        overall_score expected in range 0–100
        """

        score = Decimal(overall_score)

        if score <= 30:
            return "A1"
        elif score <= 50:
            return "A2"
        elif score <= 70:
            return "B1"
        elif score <= 80:
            return "B2"
        elif score <= 90:
            return "C1"
        else:
            return "C2"
        
    cefr_grade = calculate_cefr(overall_score)

    # STEP 4: SAVE LSRW SCORES

    PreAssLsrwScores.objects.update_or_create(
        assessment=assessment,
        student=student,
        defaults={
            "listening_score": listening,
            "speaking_score": speaking,
            "reading_score": reading,
            "writing_score": writing,
            "overall_score": overall_score,
            "cefr_grade": cefr_grade
        }
    )

    assessment.status = "completed"
    assessment.scoring_status = "completed"
    assessment.completed_at = timezone.now()
    assessment.overall_score = overall_score
    assessment.cefr_grade = cefr_grade
    assessment.save()


@api_view(["GET", "POST"])
def stupreassess(request):
    """
    List all code snippets, or create a new snippet.
    """
    student = Student.objects.get(user=request.user)

    if request.method == "GET":
        stu_pre_assess_qs = StuPreAssess.objects.filter(student=student)
        stu_pre_assess = stu_pre_assess_qs.order_by("-id").first()
            
        is_completed = stu_pre_assess_qs.exists()
        already_taken = False

        if stu_pre_assess and stu_pre_assess.lpa:
            lpa = stu_pre_assess.lpa

            if isinstance(lpa, list) and lpa:
                last_obj = lpa[-1]
                already_taken = last_obj.get("AlreadyTaken", False)


        return Response(
            {
                "student": student.roll_no,
                "is_completed": is_completed,
                "AlreadyTaken": already_taken,
                "retakeCount": 1 if is_completed else 0,
                "data": stu_pre_assess.lpa if stu_pre_assess_qs else ""
            },
            status=status.HTTP_200_OK
        )
    
    elif request.method == "POST":
        serializer = NewStuPreAssessSerializer(data=request.data)
        if serializer.is_valid():

            with transaction.atomic():
                logger.debug(serializer.validated_data)
                uniq_id = serializer.validated_data["uniq_id"]
                student = serializer.validated_data["student"]
                lpa = serializer.validated_data["lpa"]

                existing_obj = StuPreAssess.objects.filter(
                    uniq_id=uniq_id,
                    student=student
                ).first()
                assessment = StuPreAssProg.objects.filter(student=student).order_by("-id").first()

                if existing_obj is None:
                    last_obj = lpa[-1]
                    if last_obj.get("type") == "end":
                        last_obj["retakeCount"] = 1
                        last_obj["AlreadyTaken"] = True
                else:
                    if isinstance(existing_obj.lpa, list) and lpa:
                        prev_count = existing_obj.lpa[-1].get("retakeCount", 0)
                        last_obj = lpa[-1]
                        if last_obj.get("type") == "end":
                            last_obj["retakeCount"] = prev_count + 1
                            last_obj["AlreadyTaken"] = True
                    
                StuPreAssess.objects.update_or_create(
                    uniq_id=uniq_id,
                    student=student,
                    assessment=assessment,
                    defaults={
                        "lpa": lpa
                    }
                )

                # LPA Score calculations and store
                if last_obj.get("type") == "end":
                    try:
                        assessment = (
                            StuPreAssProg.objects
                            .filter(student=student, status="in_progress")
                            .order_by("-id")
                            .first()
                        )

                        if not assessment:
                            logger.warning(
                                f"No active LPA assessment found for student {student.id}"
                            )
                        else:
                            calculate_and_store_lpa_scores(student, assessment)

                    except Exception as e:
                        logger.exception(
                            f"LPA scoring failed for student {student.id}: {str(e)}"
                        )

                        # OPTIONAL: mark assessment as error state
                        if assessment:
                            assessment.scoring_status = "error"
                            assessment.save(update_fields=["scoring_status"])

            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

@api_view(["POST"])
def start_pre_assessment(request):
    """
    Start Pre Assessment:
    - Creates PreAssAssessment
    - Creates PreAssQuestionResponse entries for all questions
    """

    student_roll = request.data.get("student_roll")

    if not student_roll:
        return Response(
            {"error": "student_roll is required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        student = Student.objects.get(roll_no=student_roll)
    except Student.DoesNotExist:
        return Response(
            {"error": "Invalid student_roll"},
            status=status.HTTP_404_NOT_FOUND
        )

    with transaction.atomic():
        # Create Assessment
        assessment, _ = StuPreAssProg.objects.update_or_create(
            student=student,
            defaults={
                "status": "in_progress",
                "scoring_status": "pending",
                # "overall_score": None,
                # "cefr_grade": None,
                "completed_at": None
            }
        )
        
        # Fetch active questions
        questions = PreAssQuestionsMaster.objects.filter(is_active=True)

        # Create or update response records (fresh values every time)
        for question in questions:
            PreAssQuestionResponse.objects.update_or_create(
                assessment=assessment,
                question=question,
                defaults={
                    "student": student,
                    "processing_status": "pending",
                    "user_response_text": None,
                    "user_audio_url": None,
                    "question_score": None,
                    "exact_match_score": 0,
                    "pronunciation_score": 0,
                    "relevance_score": 0,
                    "spelling_score": 0,
                    "puncuations_score": 0,
                    "updated_at": None
                }
            )
        

    return Response(
        {
            "message": "LPA assessment started successfully",
            "assessment_id": assessment.id,
            "total_questions": questions.count(),
            "status": assessment.status,
            "scoring_status": assessment.scoring_status
        },
        status=status.HTTP_201_CREATED
    )


TRANSIENT_STATUS_CODES = {400, 429, 500, 502, 503, 504}
def post_with_retry( url,*,max_retries=3,timeout=60,backoff_factor=1.5,retry_on_status=TRANSIENT_STATUS_CODES,**kwargs):
    """
    Safe POST retry with exponential backoff.
    Retries only transient HTTP failures and network errors.
    """
    for attempt in range(1, max_retries + 1):
        try:
            response = requests.post(url, timeout=timeout, **kwargs)

            if response.status_code < 400:
                return response

            if response.status_code not in retry_on_status:
                logger.error(
                    f"Non-retryable HTTP {response.status_code}: {response.text}"
                )
                return response

            logger.warning(
                f"Retryable HTTP {response.status_code} "
                f"(attempt {attempt}/{max_retries})"
            )

        except requests.exceptions.RequestException as e:
            logger.warning(
                f"Request exception (attempt {attempt}/{max_retries}): {str(e)}"
            )

        if attempt < max_retries:
            time.sleep(backoff_factor ** attempt)

    raise RuntimeError("Max retries exceeded")


def speechace_exactmatch_score_audio(audio_bytes, reference_text,  max_retries=3):
    try:
        files = {
            "user_audio_file": ("audio.wav", audio_bytes, "audio/wav")
        }

        params = {
            "key": settings.SPEECHACE_API_KEY,
            "dialect": "en-us"
        }

        data = {
            "text": reference_text,
            "dialect": "en-us",
            "include_fluency": 1
        }

        response = post_with_retry(
            settings.SPEECHACE_API_URL,
            params=params,
            data=data,
            files=files,
            timeout=60,
            max_retries=max_retries,
        )

        result = response.json()
        # print("SpeechAce response:", result)

        if result.get("status") != "success":
            return 0.0, 0.0

        # Pronunciation score
        pronunciation = (
            result.get("text_score", {})
                  .get("speechace_score", {})
                  .get("pronunciation", 0)
        )

        # Accuracy (derived from word quality)
        words = result.get("text_score", {}).get("word_score_list", [])
        if words:
            accuracy = sum(w.get("quality_score", 0) for w in words) / len(words)
        else:
            accuracy = 0
        
        # transcript = result.get("text_score", {}).get("text", "")
        # print(transcript)
        
        # print(f"Pronunciation: {pronunciation}, Accuracy: {accuracy}")

        return round(float(pronunciation), 2), round(float(accuracy), 2)

    except Exception as e:
        print("SpeechAce Error:", e)
        return 0.0, 0.0


from anthropic._exceptions import APIStatusError, RateLimitError, APIConnectionError
import random

def safe_claude_call(client, prompt, system_msg, max_tokens=500):
    max_retries = 3
    
    for attempt in range(max_retries):
        try:
            response = client.messages.create(
                # model="claude-3-5-sonnet-20240620", #response time good- 7s,performance-good -> NO deprecated
                # model="claude-3-5-sonnet-20241022",  #response time bad- 17s , performance-good  -> No
                # model = "claude-3-7-sonnet-20250219", #response time good- 7s,performance-good, compare to other models less tokens-No
                model = "claude-sonnet-4-20250514", #response time good-8s,performance-good -> Better
                max_tokens=max_tokens,
                temperature=0,
                system=system_msg,
                messages=[{"role": "user", "content": prompt}]
            )
            # print("sonnet-success")
            return response
        except (APIStatusError, RateLimitError, APIConnectionError) as e:
            status = getattr(e, 'status_code', None)
            if status == 429:
                # Retry only on 429 (Too Many Requests)
                if attempt < max_retries:
                    wait_time = (2 ** min(attempt, 6)) + random.uniform(0.5, 1.5)
                    # print(f"Retryable error 429. Waiting {wait_time:.2f}s before retry...")
                    time.sleep(wait_time)
                else:
                    print(f"Sonnet failed after {max_retries} retries due to 429. Falling back to Haiku.")
                    break 
            else:
                # print("Falling back to haiku")
                break  # exit retry loop and fallback
                
        except Exception as unknown_error:
            print("Unknown error:", str(unknown_error))
            break
    
    for attempt in range(max_retries):
        try:
            response = client.messages.create(
                model="claude-3-5-haiku-20241022",
                max_tokens=max_tokens,
                temperature=0,
                system=system_msg,
                messages=[{"role": "user", "content": prompt}]
            )
            # print("haiku-success")
            return response
        except Exception as e:
            logger.error({"error": str(e)})
            if attempt < max_retries-1:
                wait_time = (2 ** min(attempt, 6)) + random.uniform(0.5, 1.5)
                time.sleep(wait_time)
            else :
                # print(f"Haiku failed after {max_retries} retries. Returning error response.")
                return JsonResponse({"error": "Retry after a minute"}, status=500, headers={"Retry-After": "60"})



def claude_relevance_score(question, user_answer, sec_name):
    """
    Uses Claude to evaluate relevance score (0–100)
    based on section type:
    - C->conversations
    - D->sentence builds
    """

    # Extract conversation & question safely
    conversation = ""
    question = question
    if sec_name == "C" and "Question_key:" in question:
        parts = question.split("Question_key:", 1)
        conversation = parts[0].replace("Conversation:", "").strip()
        question = parts[1].strip()

        relevance_prompt = f"""
        You are an English examiner.

        Conversation:
        {conversation}

        Question:
        {question}

        Student Answer:
        "{user_answer}"

        Evaluate how well the student's answer correctly responds
        to the question based on the conversation.

        Give a score between 0 and 100:
        - 100 = fully correct and relevant
        - 50 = partially correct
        - 0 = irrelevant or incorrect or no user answer

        Respond ONLY in valid JSON:
        {{
            "relevance_score": <number>
        }}
        """
    elif sec_name == "D": 
        relevance_prompt = f"""
        You are an English language examiner.

        Sentence with blank:
        "{question}"

        Student Answer (word for blank):
        "{user_answer}"

        Tasks:
        1. Evaluate whether the word fits grammatically and semantically.
        2. Evaluate spelling quality realistically.

        Relevance scoring (0–100):
        - 100 = perfect grammatical + semantic fit
        - 80 = correct meaning, slightly awkward
        - 50 = partially correct
        - 0 = incorrect meaning or grammar or no user answer

        Spelling scoring (0–100):
        - 100 = perfect spelling
        - 85–95 = minor typo (1 character missing/extra)
        - 70–85 = phonetically correct but misspelled
        - 40–70 = multiple spelling errors
        - 0–40 = incorrect or unrelated word or no user answer

        Important:
        - Do NOT be binary.
        - Penalize gently for small spelling mistakes.
        - Consider real learner mistakes.

        Respond ONLY in valid JSON:
        {{
            "relevance_score": <number>,
            "spelling_score": <number>
        }}
        """
    elif sec_name == "E":
        relevance_prompt = f"""
        You are an English language examiner.

        Reference sentence:
        "{question}"

        Student answer:
        "{user_answer}"

        Tasks:
        1. Check if the student sentence matches the reference sentence.
        2. Evaluate spelling accuracy realistically.
        3. Evaluate punctuation accuracy realistically.

        Scoring rules:

        Exact match score (0 or 100):
        Exact match score:
        - 100 = same sentence (ignore case, punctuation, articles like "the")
        - 80 = same meaning with minor grammar differences
        - 50 = partially same meaning
        - 0 = different meaning or no user answer

        Spelling score (0–100):
        - 100 = no spelling mistakes
        - 85–95 = 1 minor typo
        - 70–85 = few spelling errors but understandable
        - 40–70 = many spelling errors
        - 0–40 = unreadable or unrelated or no user answer

        Punctuation score (0–100):
        - 100 = punctuation exactly matches
        - 80–90 = 1 minor punctuation mistake
        - 50–80 = multiple punctuation mistakes
        - 0–50 = punctuation mostly incorrect or missing or no user answer

        Important:
        - Penalize gently for small mistakes
        - Do NOT be overly strict
        - Consider real learner writing

        Respond ONLY in valid JSON:
        {{
            "exact_match_score": <number>,
            "spelling_score": <number>,
            "puncuations_score": <number>
        }}
        """
    elif sec_name == "F":
        relevance_prompt = f"""
        You are an English language examiner evaluating a REWRITE task.

        Reference paragraph:
        "{question}"

        Student response:
        "{user_answer}"

        Evaluation criteria:

        1. Relevance / Meaning score (0–100):
        - 100 = meaning fully preserved, very clear
        - 80–90 = meaning preserved with minor clarity issues
        - 60–75 = meaning mostly preserved but some ideas unclear
        - 40–55 = partial understanding
        - 0–30 = meaning incorrect or missing or no user answer

        2. Spelling score (0–100):
        - 100 = no spelling mistakes
        - 90–95 = 1 very minor typo
        - 75–90 = few spelling mistakes but readable
        - 50–75 = many spelling mistakes
        - 0–50 = hard to understand due to spelling or no user answer

        3. Punctuation score (0–100):
        - 100 = punctuation correct and natural
        - 85–95 = 1–2 minor punctuation errors
        - 65–85 = multiple punctuation errors
        - 0–65 = punctuation mostly incorrect or missing or no user answer

        Important instructions:
        - Do NOT expect exact wording.
        - Focus on meaning and clarity.
        - Penalize gently for small mistakes.
        - Think like a real English examiner.

        Respond ONLY in valid JSON:
        {{
            "relevance_score": <number>,
            "spelling_score": <number>,
            "puncuations_score": <number>
        }}
        """
    elif sec_name == "G":
        relevance_prompt = f"""
        You are an English language examiner.

        Task type:
        Topic-based speaking response.

        Topic given to the student:
        "{question}"

        Student spoken answer (transcribed):
        "{user_answer}"

        Evaluation guidelines:

        1. Relevance score (0–100):
        - 100 = Fully on topic, clear ideas, logically structured
        - 80–95 = On topic, minor missing details or repetition
        - 60–80 = Mostly on topic but shallow or unclear in parts
        - 30–60 = Partially related to topic
        - 0–30 = Mostly or completely off-topic or no user answer

        2. Spelling score (0–100):
        - 100 = No spelling errors
        - 90–99 = 1 very minor spelling error
        - 75–90 = Few spelling errors but meaning clear
        - 40–75 = Multiple spelling errors
        - 0–40 = Meaning unclear due to spelling or no user answer

        Note:
        - Ignore capitalization mistakes.
        - Do NOT penalize punctuation here.

        3. Punctuation score (0–100):
        - 100 = Correct punctuation and sentence separation
        - 85–95 = 1–2 minor punctuation or spacing issues
        - 60–85 = Several punctuation issues
        - 0–60 = Very poor or missing punctuation or no user answer

        Important rules:
        - Do NOT require exact wording.
        - Judge meaning, clarity, and relevance.
        - Penalize gently for minor mistakes.
        - Assume this is learner English.

        Respond ONLY in valid JSON:

        Respond ONLY in valid JSON:
        {{
            "relevance_score": <number>,
            "spelling_score": <number>,
            "puncuations_score": <number>
        }}

        """
    elif sec_name == "H":
        relevance_prompt = f"""
        You are an English language examiner.

        Reference activities (heard by the student):
        {question}

        Student answer (typed by the student):
        {user_answer}

        Task:
        1. Treat each reference activity as one scoring unit (10 marks each).
        2. Identify how many reference activities are correctly recalled by the student.
        3. Compare meaning, not formatting.

        Scoring rules (Exact Match – Content Recall):
        # - Total score = (Number of correctly recalled activities × 10)
        - 100 = all activities correctly recalled (ignore case, commas, order)
        - Maximum score = 100
        - Deduct 10 marks for each missing or incorrect activity.

        Matching rules:
        - Ignore capitalization, commas, quotes, dots, and spacing.
        - Ignore order of activities.
        - Accept minor spelling mistakes if the word is clearly recognizable.
        - Do NOT penalize punctuation differences.

        Spelling score (0–100):
        - 100 = all words spelled correctly
        - 90 = 1 minor spelling mistake
        - 80 = 2 minor spelling mistakes
        - 60 = multiple spelling mistakes but still understandable
        - 0 = many incorrect or unreadable words or no user answer

        Important:
        - Be fair and learner-friendly.
        - Do NOT be overly strict.
        - Penalize only for missing, incorrect, or unrecognizable activities.

        Respond ONLY in valid JSON:
        {{
        "exact_match_score": <number>,
        "spelling_score": <number>
        }}
        """
    else:
        return 0.0
    
    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

        response = safe_claude_call(
            client,
            relevance_prompt.strip(),
            system_msg="You are a strict evaluator. Return ONLY JSON.",
            max_tokens=100
        )

        if isinstance(response, JsonResponse):
            if sec_name == "D" or sec_name == "H":
                return 0.0, 0.0
            elif sec_name == "E" or sec_name == "F" or sec_name == "G":
                return 0.0, 0.0, 0.0
            return 0.0

        raw = response.content[0].text.strip()

        # Cleanup if Claude wraps JSON
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1:
            raw = raw[start:end + 1]

        data = json.loads(raw)
        # print(data,"relevance score")
        if sec_name == "D":
            return float(data.get("relevance_score", 0.0)), float(data.get("spelling_score", 0.0))
        elif sec_name == "E":
            return (
                float(data.get("exact_match_score", 0.0)),
                float(data.get("spelling_score", 0.0)),
                float(data.get("puncuations_score", 0.0)),
            )
        elif sec_name == "F" or sec_name == "G":
            return (
                float(data.get("relevance_score", 0.0)),
                float(data.get("spelling_score", 0.0)),
                float(data.get("puncuations_score", 0.0)),
            )
        elif sec_name == "H":
            return float(data.get("exact_match_score", 0.0)), float(data.get("spelling_score", 0.0))
        return float(data.get("relevance_score", 0.0))

    except Exception as e:
        logger.error(f"Claude relevance scoring failed: {str(e)}")
        return 0.0

def isEnglish(s):
    return s.isascii()

# Pre-Assessment handling Speak type exercises
@api_view(["GET", "POST"])
@parser_classes([FormParser, MultiPartParser])       
def pre_assess_speak_resp(request):
    student = Student.objects.get(user=request.user)

    if request.method == "GET":
        file_uploads = StuFileUpload.objects.filter(student=student).order_by("-created")
        serializer = StuFileUploadSerializer(file_uploads, many=True)
        return Response(serializer.data)

    elif request.method == "POST":
        serializer = StuNewFileUploadSerializer(data=request.data)
        if serializer.is_valid():
            validated_data = serializer.validated_data
            file_data = validated_data.pop("file_data")
            mod_uniq_id = validated_data.get("mod_uniq_id", None)
            topic_uniq_id = validated_data.get("topic_uniq_id", None)
            section_uniq_id = validated_data.get("section_uniq_id", None)
            audio_stream = None
            # Update LPA score responses
            pronunciation_score = 0
            accuracy_score = 0
            final_score = 0

            relevance_score = 0
            spelling_score = 0
            puncuations_score = 0   
            try:
                # Decode the audio file once
                audio_bytes = base64.b64decode(file_data.split(",")[1])
                audio_stream = BytesIO(audio_bytes)

                # Send the audio to LemonFox API for transcription
                headers = {"Authorization": f"Bearer {LEMONFOX_API_KEY}"}
                response = post_with_retry(
                    LEMONFOX_API_URL,
                    headers=headers,
                    files={"file": ("audio.aac", audio_stream, "audio/aac")},
                    data={"language": "english"},
                    timeout=120,
                    max_retries=3,
                )

                if response.status_code == 200:
                    transcription_result = response.json()
                    transcription_text = transcription_result.get("text", "").strip()

                    # Validate transcription language
                    if isEnglish(transcription_text):
                        transcription_text = re.sub(r"(\.{1,5})", ".", transcription_text)
                    else:
                        transcription_text = ""
                else:
                    logger.error(f"LemonFox API Error: {response.status_code} {response.text}")
                    return Response({"error": "Transcription failed via API"}, status=500)

            except Exception as e:
                logger.error(f"Transcription failed: {str(e)}")
                return Response({"error": "Transcription failed"}, status=500)

            finally:
                # Close the audio stream
                if audio_stream:
                    audio_stream.close()

            with transaction.atomic():

                # EPAS → Replace
                file_upload = (
                    StuFileUpload.objects
                    .filter(
                        student=student,
                        mod_uniq_id=mod_uniq_id, 
                        topic_uniq_id=topic_uniq_id,
                        section_uniq_id=section_uniq_id,
                    )
                    .order_by("-modified")
                    .first()
                )

                if file_upload:
                    file_upload.replace_audio_file(audio_bytes, file_data)
                else:
                    file_upload = StuFileUpload(student=student, **validated_data)
                    file_upload.upload_audio_file(audio_bytes, file_data)
                
                # Storing LPA Audio response in LpaQuestionResponse table
                try:
                    # Get active assessment
                    assessment = StuPreAssProg.objects.filter(
                        student=student,
                        status="in_progress"
                    ).order_by("-started_at").first()

                    if assessment:
                        # Get matching question
                        question = PreAssQuestionsMaster.objects.filter(
                            question_uniq_id=section_uniq_id,
                            is_active=True
                        ).first()

                        if question:
                            # Question data
                            question_uniq_id = question.question_uniq_id
                            section_name = question.section
                            scoring_type = question.scoring_type
                            question_text = question.question_text
                            correct_ans_text = question.correct_answer
                            exact_match_weight = question.exact_match_weight
                            pronounciation_weight = question.pronunciation_weight
                            relevance_weight = question.relevance_weight
                            spelling_weight = question.spelling_weight
                            puncuations_weight = question.puncuations_weight
                            
                            # Sections A & B score handling
                            if section_name == "A":
                                pronunciation_score, accuracy_score = speechace_exactmatch_score_audio(
                                    audio_bytes,
                                    question_text
                                )

                                final_score = (
                                    (accuracy_score * float(exact_match_weight)) +
                                    (pronunciation_score * float(pronounciation_weight))
                                ) / max(
                                    float(exact_match_weight + pronounciation_weight), 1
                                )
                            if section_name == "B":
                                pronunciation_score, accuracy_score = speechace_exactmatch_score_audio(
                                    audio_bytes,
                                    correct_ans_text
                                )

                                final_score = (
                                    (accuracy_score * float(exact_match_weight)) +
                                    (pronunciation_score * float(pronounciation_weight))
                                ) / max(
                                    float(exact_match_weight + pronounciation_weight), 1
                                )

                            if section_name == "C":
                                conversation_full_text = question_text
                                
                                relevance_score = claude_relevance_score(
                                    question = question_text,
                                    user_answer = transcription_text,
                                    sec_name = section_name
                                )

                                pronunciation_score, accuracy_score = speechace_exactmatch_score_audio(
                                    audio_bytes,
                                    transcription_text
                                )
                                accuracy_score = 0  # ignore accuracy for section C

                                final_score = (
                                    (relevance_score * float(relevance_weight)) +
                                    (pronunciation_score * float(pronounciation_weight))
                                ) / max(
                                    float(relevance_weight + pronounciation_weight), 1
                                )

                            if section_name == "G":
                                relevance_score, spelling_score, puncuations_score = claude_relevance_score(
                                    question = question_text,
                                    user_answer = transcription_text,
                                    sec_name = section_name
                                )
                                final_score = (
                                    (relevance_score * float(relevance_weight)) +
                                    (spelling_score * float(spelling_weight)) +
                                    (puncuations_score * float(puncuations_weight)) 
                                ) / max(
                                    float(relevance_weight + spelling_weight + puncuations_weight), 1
                                )

                            # Update user response in LpaQuestionResponse table
                            PreAssQuestionResponse.objects.filter(
                                assessment=assessment,
                                question=question,
                                student=student
                            ).update(
                                user_audio_url=file_upload.audio if file_upload.audio else None,
                                user_response_text=transcription_text,
                                exact_match_score = accuracy_score,
                                pronunciation_score = pronunciation_score,
                                relevance_score = relevance_score,
                                spelling_score = spelling_score,
                                puncuations_score = puncuations_score,
                                question_score=round(final_score, 2),
                                processing_status="completed",
                                updated_at=timezone.now()
                            )

                except Exception as e:
                    logger.error(f"LPA response update failed: {str(e)}")

            # Prepare the response
            response_data = StuFileUploadSerializer(file_upload).data
            response_data["transcription"] = transcription_text
            response_data["lpa_pronounciation_score"] = round(pronunciation_score, 2)
            response_data["lpa_accuracy_score"] = round(accuracy_score, 2)
            response_data["lpa_relevance_score"] = round(relevance_score, 2)
            response_data["lpa_spelling_score"] = round(spelling_score, 2)
            response_data["lpa_puncuations_score"] = round(puncuations_score, 2)
            response_data["lpa_audio_final_score"] = round(final_score, 2)
                
            return Response(response_data, status=201)
        else:
            logger.error(serializer.errors)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        

# Pre-Assessment handling write type exercises
@api_view(["POST"])
def pre_assess_write_resp(request):
    try:
        student_roll = request.data.get("student_roll")
        question_id = request.data.get("question_uniq_id")
        user_ans = request.data.get("user_ans")

        # Update LPA score responses
        pronunciation_score = 0
        exact_match_score = 0
        relevance_score = 0
        spelling_score = 0
        puncuations_score = 0   
        final_score = 0

        if not student_roll or not question_id:
            return Response(
                {"error": "student_roll and question_uniq_id are required."},
                status=status.HTTP_400_BAD_REQUEST
            )
        student = Student.objects.get(roll_no=student_roll)      
        assessment = StuPreAssProg.objects.filter(
            student=student,
            # status="in_progress"
        ).order_by("-started_at").first()

        if assessment:
            question = PreAssQuestionsMaster.objects.filter(
                question_uniq_id=question_id,
                is_active=True
            ).first()

            if question:
                # Question data
                question_uniq_id = question.question_uniq_id
                section_name = question.section
                scoring_type = question.scoring_type
                question_text = question.question_text
                exact_match_weight = question.exact_match_weight
                pronounciation_weight = question.pronunciation_weight
                relevance_weight = question.relevance_weight
                spelling_weight = question.spelling_weight
                puncuations_weight = question.puncuations_weight

                if section_name == "D":
                    relevance_score, spelling_score = claude_relevance_score(
                        question = question_text,
                        user_answer = user_ans,
                        sec_name = section_name
                    )

                    final_score = (
                        (relevance_score * float(relevance_weight)) +
                        (spelling_score * float(spelling_weight))
                    ) / max(
                        float(relevance_weight + spelling_weight), 1
                    )
                elif section_name == "E":
                    exact_match_score, spelling_score, puncuations_score = claude_relevance_score(
                        question = question_text,
                        user_answer = user_ans,
                        sec_name = section_name
                    )
                    final_score = (
                        (exact_match_score * float(exact_match_weight)) +
                        (spelling_score * float(spelling_weight)) +
                        (puncuations_score * float(puncuations_weight))
                    ) / max(
                        float(exact_match_weight + spelling_weight + puncuations_weight), 1
                    )
                elif section_name == "F":
                    relevance_score, spelling_score, puncuations_score = claude_relevance_score(
                        question = question_text,
                        user_answer = user_ans,
                        sec_name = section_name
                    )
                    final_score = (
                        (relevance_score * float(relevance_weight)) +
                        (spelling_score * float(spelling_weight)) +
                        (puncuations_score * float(puncuations_weight))
                    ) / max(
                        float(relevance_weight + spelling_weight + puncuations_weight), 1
                    )
                elif section_name == "H":
                    exact_match_score, spelling_score = claude_relevance_score(
                        question = question_text,
                        user_answer = user_ans, 
                        sec_name = section_name
                    )
                    final_score = (
                        (exact_match_score * float(exact_match_weight)) +
                        (spelling_score * float(spelling_weight))
                    ) / max(
                        float(exact_match_weight + spelling_weight), 1
                    )

                else: 
                    return Response(
                        {"error": "Invalid section name."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                PreAssQuestionResponse.objects.filter(
                    assessment=assessment,
                    question=question,
                    student=student
                ).update(
                    user_audio_url= None,
                    user_response_text=user_ans,
                    exact_match_score = exact_match_score,
                    pronunciation_score = pronunciation_score,
                    relevance_score = relevance_score,
                    spelling_score = spelling_score,
                    puncuations_score = puncuations_score,
                    question_score=round(final_score, 2),
                    processing_status="completed",
                    updated_at=timezone.now()
                )
                return Response(
                    {
                        "status": "success",
                        "student": student_roll,
                        "question": question_text,
                        "user_ans": user_ans,
                        "lpa_pronounciation_score": pronunciation_score,
                        "lpa_accuracy_score": exact_match_score,
                        "lpa_relevance_score": relevance_score,
                        "lpa_spelling_score": spelling_score,
                        "lpa_puncuations_score": puncuations_score,
                        "lpa_final_score": round(final_score, 2)
                    },
                    status=status.HTTP_201_CREATED
                )
            else:
                return Response(
                    {"error": "Question not found."},
                    status=status.HTTP_404_NOT_FOUND
                )
        else:
            return Response(
                {"error": "This student have already completed the assessment or assessment not found."},
                status=status.HTTP_404_NOT_FOUND
            )
    except Student.DoesNotExist:
        return Response(
            {"error": "Invalid student_roll"},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        logger.error(f"Error in stu_lpa_write_api: {str(e)}")
        return Response(
            {"error": "An error occurred while processing the request."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

def get_level_from_grade(grade):
    return {
        "A1": "Beginner",
        "A2": "Elementary",
        "B1": "Intermediate",
        "B2": "Competent",
        "C1": "Advanced",
        "C2": "Proficient",
    }.get(grade, "NA")

def build_claude_prompt(lsrw):
    return f"""
    You are an English language assessment expert.

    CEFR to Level mapping (DO NOT CHANGE):
    A1 = Beginner
    A2 = Elementary
    B1 = Intermediate
    B2 = Competent
    C1 = Advanced
    C2 = Proficient

    Student scores:
    Listening: {lsrw.listening_score}
    Speaking: {lsrw.speaking_score}
    Reading: {lsrw.reading_score}
    Writing: {lsrw.writing_score}
    CEFR Grade: {lsrw.cefr_grade}

    Rules:
    1. Use ONLY the CEFR mapping above.
    2. Give ONE strength (best skill or skills) and why it works
    3. Give ONE improvement (weakest skill) its real-world impact and a concrete strategy.
    4. Keep all messages VERY short and crisp.
    5. Do NOT mention scores, CEFR labels, or levels.
    6. Output STRICT JSON only.
    7. Follow the exact structure below.

    Required response format:
    {{
    "feedback": {{
        "strengths": [
        {{
            "type": "success",
            "message": "<short strength message (max 12 words)>"
        }}
        ],
        "improvements": [
        {{
            "type": "warning",
            "message": "<short improvement message (max 12 words)>"
        }}
        ]
    }},
    "summary": "<short summary (max 12 words)>"
    }}
    """

def generate_ai_feedback(lsrw):
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    prompt = build_claude_prompt(lsrw)

    response = safe_claude_call(
        client,
        prompt.strip(),
        system_msg="You are an English assessment expert. STRICTLY return JSON only.",
        max_tokens=350
    )

    if response is None or hasattr(response, "status_code"):
        return None, None

    raw_text = response.content[0].text.strip()

    # --- JSON cleanup (important for Claude) ---
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`")
        if raw_text.lower().startswith("json"):
            raw_text = raw_text[4:].strip()

    start = raw_text.find("{")
    end = raw_text.rfind("}")
    raw_text = raw_text[start:end + 1]

    data = json.loads(raw_text)

    return data.get("feedback", {}), data.get("summary", "")


@api_view(["GET"])
def get_pre_assess_scores(request):
    try:
        student_roll = request.query_params.get("student_roll")

        if not student_roll:
            return Response(
                {"error": "student_roll is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        student = Student.objects.get(roll_no=student_roll)

        # Get latest assessment (completed or latest)
        assessment = (
            StuPreAssProg.objects
            .filter(student=student)
            .order_by("-started_at")
            .first()
        )

        if not assessment:
            return Response(
                {"error": "No assessment found for this student"},
                status=status.HTTP_404_NOT_FOUND
            )

        # Get LSRW scores
        try:
            lsrw = PreAssLsrwScores.objects.get(
                student=student,
                assessment=assessment
            )
        except PreAssLsrwScores.DoesNotExist:
            return Response(
                {"error": "Assessment scoring not completed yet"},
                status=status.HTTP_409_CONFLICT
            )

        # Get section scores
        sections = (
            PreAssSectionScores.objects
            .filter(student=student, assessment=assessment)
            .order_by("id")
        )

        detailed_sections = [
            {
                "name": section.section_title,
                "score": float(section.section_score),
                "maxScore": 100
            }
            for section in sections
        ]

        # Feedback & summary
        feedback, summary = generate_ai_feedback(lsrw)

        # Final response
        response_data = {
            "userId": student.roll_no,
            "overall": {
                "score": float(lsrw.overall_score),
                "maxScore": 100,
                "grade": lsrw.cefr_grade,
                "level": get_level_from_grade(lsrw.cefr_grade),
                "summary": summary,
            },
            "skills": {
                "listening": {"score": float(lsrw.listening_score), "maxScore": 100},
                "speaking": {"score": float(lsrw.speaking_score), "maxScore": 100},
                "reading": {"score": float(lsrw.reading_score), "maxScore": 100},
                "writing": {"score": float(lsrw.writing_score), "maxScore": 100},
            },
            "detailedSections": detailed_sections,
            "feedback": feedback
        }

        return Response(response_data, status=status.HTTP_200_OK)

    except Student.DoesNotExist:
        return Response(
            {"error": "Invalid student_roll"},
            status=status.HTTP_404_NOT_FOUND
        )

    except Exception as e:
        logger.error(f"Error in get_lpa_assessment_result: {str(e)}")
        return Response(
            {"error": "An error occurred while fetching assessment results"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
