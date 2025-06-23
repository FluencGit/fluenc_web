from django.db import transaction
from django.core.paginator import Paginator
import django_filters
from django.contrib import messages
from django.http import HttpResponse, HttpResponseRedirect

import yaml

from django import forms
from django.contrib.auth.decorators import (
    login_required,
    permission_required,
    user_passes_test,
)
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, reverse, redirect
from django.views.decorators.csrf import csrf_exempt
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from org.views import get_pass_percent
from org.models import PassPercent
# from .mod_json import build_mod_json

# Create your views here.
from .models import (
    ModTmpl,
    ModuleMedia,
    ModTmplUpload,
    ModTmplUploadFile,
    ModTmplDownloadHist,
    ModQues
)
from .serializers import ModTmplSerializer
import random

import logging

logger = logging.getLogger(__name__)


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            result = [single_file_clean(d, initial) for d in data]
        else:
            result = single_file_clean(data, initial)
        return result


class FileFieldForm(forms.Form):
    file_field = MultipleFileField(label="Yaml files")

    description = forms.CharField(max_length=255)

    def clean(self):
        cleaned_data = super().clean()
        file_field = cleaned_data.get("file_field")

        if not file_field:
            raise forms.ValidationError("No File to upload.")

        for file in file_field:
            if not file.name.endswith("yaml"):
                raise forms.ValidationError("invalid file--{}".format(file.name))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


from .import_media import (
    import_media_files,
    get_file_ext,
    media_img_formats,
    media_video_formats,
    media_audio_formats,
)

media_formats = media_img_formats + media_audio_formats + media_video_formats


class MediaFileFieldForm(forms.Form):
    file_field = MultipleFileField(label="Media files")

    # TODO: only look for media files (possible file extensions ??)

    def clean(self):
        cleaned_data = super().clean()
        file_field = cleaned_data.get("file_field")

        if not file_field:
            raise forms.ValidationError("No File to upload.")

        for file in file_field:
            ext = get_file_ext(file.name)

            if not (ext in media_formats):
                raise forms.ValidationError(
                    "invalid file format--{} for file--{}".format(ext, file.name)
                )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


class DownloadMod(forms.Form):
    # TODO: Define form fields here

    uniq_id = forms.CharField()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


@permission_required("module.view_modtmpl", raise_exception=True)
@login_required
def download_mod(request):
    if request.method == "POST":
        form = DownloadMod(request.POST)
        if form.is_valid():
            uniq_id = form.cleaned_data["uniq_id"]

            try:
                modtmpl = ModTmpl.objects.get(mod_uniq_id=uniq_id)

                ModTmplDownloadHist.objects.create(
                    mod_uniq_id=uniq_id, user=request.user
                )

                response = HttpResponse(
                    content_type="text/yaml",
                    headers={
                        "Content-Disposition": f'attachment; filename="{uniq_id}.yaml"'
                    },
                )
                yaml.dump(
                    modtmpl.tmpl,
                    response,
                    sort_keys=False,
                    default_flow_style=False,
                    width=4096,
                )
                return response
            except ModTmpl.DoesNotExist:
                messages.error(request, "invalid module id")
    else:
        form = DownloadMod()
    return render(request, "module/download_mod.html", {"form": form})


@permission_required("module.view_modtmpl", raise_exception=True)
@login_required
def download_mod2(request, pk):
    # if request.method == "POST":
    #     form = DownloadMod(request.POST)
    #     if form.is_valid():
    #         uniq_id = form.cleaned_data["uniq_id"]

    #         try:
    #             modtmpl = ModTmpl.objects.get(pk=pk)
    #             response = HttpResponse(
    #                 content_type="text/yaml",
    #                 headers={
    #                     "Content-Disposition": f'attachment; filename="{uniq_id}.yaml"'
    #                 },
    #             )
    #             yaml.dump(
    #                 modtmpl.tmpl,
    #                 response,
    #                 sort_keys=False,
    #                 default_flow_style=False,
    #                 width=4096,
    #             )
    #             return response
    #         except ModTmpl.DoesNotExist:
    #             messages.error(request, "invalid module id")
    # else:
    #     form = DownloadMod()
    modtmpl = ModTmpl.objects.get(pk=pk)
    response = HttpResponse(
        content_type="text/yaml",
        headers={
            "Content-Disposition": f'attachment; filename="{modtmpl.mod_uniq_id}.yaml"'
        },
    )
    yaml.dump(
        modtmpl.tmpl,
        response,
        sort_keys=False,
        default_flow_style=False,
        width=4096,
    )
    return response

    # return render(request, "module/download_mod.html", {"form": form})


class ModFilter(django_filters.FilterSet):
    mod_uniq_id = django_filters.CharFilter(
        lookup_expr="icontains", label="Module Unique Id"
    )
    topic_uniq_id = django_filters.CharFilter(
        lookup_expr="icontains", label="Topic Unique Id"
    )

    class Meta:
        model = ModTmpl
        fields = [
            "mod_uniq_id",
            "topic_uniq_id",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for fld in self.form.fields:
            if isinstance(self.form.fields[fld].widget, forms.widgets.SelectMultiple):
                self.form.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            elif isinstance(self.form.fields[fld].widget, forms.widgets.RadioSelect):
                pass
            else:
                self.form.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


@permission_required("module.view_modtmpl", raise_exception=True)
@login_required
def list_mod(request):
    qs = ModTmpl.objects.all().order_by("mod_uniq_id", "topic_uniq_id")

    # filter
    f = ModFilter(request.GET, queryset=qs)

    # pagination
    paginator = Paginator(f.qs, 10)  # Show 10 contacts per page.

    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    # return render(request, "list.html", {"page_obj": page_obj})

    context = {"page_obj": page_obj, "filter": f}

    return render(request, "module/list_mod.html", context)


@permission_required("module.view_modtmplupload", raise_exception=True)
@login_required
def list_modtmplupload(request):
    qs = ModTmplUpload.objects.all().order_by("-created")

    # filter
    # f = ModFilter(request.GET, queryset=qs)

    # pagination
    paginator = Paginator(qs, 20)  # Show 10 contacts per page.

    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    # return render(request, "list.html", {"page_obj": page_obj})

    context = {
        "page_obj": page_obj,
    }

    return render(request, "module/list_modtmplupload.html", context)


@permission_required("module.add_modtmplupload", raise_exception=True)
@permission_required("module.change_modtmplupload", raise_exception=True)
@login_required
def import_mod(request):
    if request.method == "POST":
        form = FileFieldForm(request.POST, request.FILES)
        if form.is_valid():
            files = form.cleaned_data["file_field"]

            #
            upload = ModTmplUpload.objects.create(
                status="new",
                description=form.cleaned_data["description"],
                user=request.user,
            )
            for file in files:
                ModTmplUploadFile.objects.create(upload=upload, file=file)

            #
            # from . import import_mod

            # success, msgs = import_mod.import_yaml_files(files)
            # if success:
            #     for msg in msgs:
            #         messages.success(request, msg)
            #     return HttpResponseRedirect(reverse("list_mod"))
            # else:
            #     for msg in msgs:
            #         messages.error(request, msg)

            return redirect(reverse("list_modtmplupload"))

    else:
        form = FileFieldForm()
    return render(request, "module/import_mod.html", {"form": form})


class ApproveModUploadForm(forms.Form):
    # TODO: Define form fields here
    pass


@permission_required("module.add_modtmplupload", raise_exception=True)
@permission_required("module.change_modtmplupload", raise_exception=True)
@login_required
def approve_mod_upload(request, pk):
    upload = ModTmplUpload.objects.get(pk=pk)
    upload_files = ModTmplUploadFile.objects.filter(upload=upload)

    if request.method == "POST":
        form = ApproveModUploadForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                upload.status = "approved"
                upload.save()

                # files = form.cleaned_data["file_field"]

                # #
                # upload = ModTmplUpload.objects.create(
                #     status="new",
                #     description=form.cleaned_data["description"],
                #     user=request.user,
                # )
                # for file in files:
                #     ModTmplUploadFile.objects.create(upload=upload, file=file)

                #
                from . import import_mod

                success, msgs = import_mod.import_yaml_files(
                    [file.file for file in upload_files]
                )
                if success:
                    for msg in msgs:
                        messages.success(request, msg)

                    return HttpResponseRedirect(reverse("list_modtmplupload"))
                else:
                    for msg in msgs:
                        messages.error(request, msg)

    else:
        form = ApproveModUploadForm()

    context = {"form": form, "upload": upload, "upload_files": upload_files}
    return render(request, "module/approve_mod_upload.html", context)


@permission_required("module.add_modulemedia", raise_exception=True)
@permission_required("module.change_modulemedia", raise_exception=True)
@login_required
def upload_media(request):
    if request.method == "POST":
        form = MediaFileFieldForm(request.POST, request.FILES)
        if form.is_valid():
            files = form.cleaned_data["file_field"]

            msgs = import_media_files(files, request.user)

            # for f in files:
            #     print(f, dir(f))
            #     print(f.file, f.name)
            # raise Exception("asdf")

            for is_success, msg in msgs:
                if is_success:
                    messages.success(request, msg)
                    return HttpResponseRedirect(reverse("list_media"))
                else:
                    messages.error(request, msg)

    else:
        form = MediaFileFieldForm()
    return render(request, "module/upload_media.html", {"form": form})


class MediaFilter(django_filters.FilterSet):
    mod_uniq_id = django_filters.CharFilter(
        lookup_expr="icontains", label="Module Unique Id"
    )
    topic_uniq_id = django_filters.CharFilter(
        lookup_expr="icontains", label="Topic Unique Id"
    )
    section_uniq_id = django_filters.CharFilter(
        lookup_expr="icontains", label="Section Unique Id"
    )
    filename = django_filters.CharFilter(lookup_expr="icontains")

    class Meta:
        model = ModuleMedia
        fields = [
            "mod_uniq_id",
            "topic_uniq_id",
            "section_uniq_id",
            "filename",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for fld in self.form.fields:
            if isinstance(self.form.fields[fld].widget, forms.widgets.SelectMultiple):
                self.form.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            elif isinstance(self.form.fields[fld].widget, forms.widgets.RadioSelect):
                pass
            else:
                self.form.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


@permission_required("module.view_modulemedia", raise_exception=True)
@login_required
def list_media(request):
    qs = ModuleMedia.objects.all().order_by("-modified")

    # filter
    f = MediaFilter(request.GET, queryset=qs)

    # pagination
    paginator = Paginator(f.qs, 10)  # Show 10 contacts per page.

    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    # return render(request, "list.html", {"page_obj": page_obj})

    context = {"page_obj": page_obj, "filter": f}

    return render(request, "module/list_media.html", context)


@api_view(["GET"])
def modtmpl_detail(request, pk):
    """
    Retrieve, update or delete a code snippet.
    """
    tmpl = None

    # 2 usecases
    # 1--require everything
    # 2--override

    # 1--require everything
    from org.models import Student, InstModMap

    stu = Student.objects.get(user=request.user)
    inst = stu.institution


    inst_mod_qs = InstModMap.objects.filter(institution=inst)
    if not inst_mod_qs:
        pass
    else:
        # 2--override
        try:
            inst_mod = InstModMap.objects.get(institution=inst, mod_uniq_id=pk)
        except InstModMap.DoesNotExist:
            # raise e
            return Response(status=status.HTTP_404_NOT_FOUND)

    try:
        tmpl = ModTmpl.objects.get(mod_uniq_id=pk)
    except ModTmpl.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)
    # Serialize the module template
    serializer = ModTmplSerializer(tmpl)
    tmpl_data = serializer.data

    # Override the pass_weightage with the institution-specific value
    # pass_percent = get_pass_percent(stu.institution)
    try:
        pass_percent_obj = PassPercent.objects.get(institution=inst)
        module_pass_percent = pass_percent_obj.module_pass_percent
    except PassPercent.DoesNotExist:
        # Handle fallback for institution=None if needed
        pass_percent_obj = PassPercent.objects.get(institution=None)
        module_pass_percent = pass_percent_obj.module_pass_percent
    if 'assess' in tmpl_data['tmpl']:
        tmpl_data['tmpl']['assess']['pass_weightage'] = module_pass_percent
    # e197b8c3f5eabe2a
    try:
        mods = ModQues.objects.get(uniq_id=pk)
        mods_data = mods.data
        sections = tmpl_data["tmpl"]["assess"]["sections"]
        
        for section in sections:
            section_type =  section.get("type").strip()
            
            if section_type == "radiobox_checkbox_q_a":
                mod_questions = mods_data.get("radiobox_checkbox_q_a")
            elif section_type == "speak_now":
                mod_questions = mods_data.get("speak_now")
            elif section_type == "rearrange-sentence":
                mod_questions = mods_data.get("rearrange-sentence")
            elif section_type == "listen_and_answer_questions":
                mod_questions = mods_data.get("listen_and_answer_questions")
            elif section_type == "fill_in_blanks_ans":
                mod_questions = mods_data.get("fill_in_blanks_ans")
            elif section_type == "form_story":
                mod_questions = mods_data.get("form_story")
            elif section_type == "read-write-corrected-version":
                mod_questions = mods_data.get("read-write-corrected-version")
            elif section_type == "speaking-on-a-topic":
                mod_questions = mods_data.get("speaking-on-a-topic")
            elif section_type == "fill_in_blanks_match_ans":
                mod_questions = mods_data.get("fill_in_blanks_match_ans")
            elif section_type == "q_ans_drop_down":
                mod_questions = mods_data.get("q_ans_drop_down")
            elif section_type == "form_story_using_words":
                mod_questions = mods_data.get("form_story_using_words")
            
            
            try:
                if section_type == "radiobox_checkbox_q_a" and mod_questions:
                   for chunk_index,chunk in enumerate(section.get("chunks")):
                       mod_q = random.choice(mod_questions[chunk_index])
                       section["chunks"][chunk_index] = mod_q                                       
                else:
                    if mod_questions:
                        mod_q = random.choice(mod_questions)
                        section["chunks"]= mod_q["chunks"]
            except Exception as e:
                print("Dynamic questions are not needed for the type: ",section_type)
    except ModQues.DoesNotExist:
        print(f"Dynamic questions for the {pk} has not implemented")            
    except Exception as e:
        print("error: ",e)
    return Response(tmpl_data)
    # serializer = ModTmplSerializer(tmpl)
    # return Response(serializer.data)



    # try:
    #     sections = tmpl_data["tmpl"]["assess"]["sections"]
    #     for section in sections:
    #         section_type = section.get("type")

    #         if section_type == "radiobox_checkbox_q_a":
    #             mod_questions = mods_data.get("radiobox_checkbox_q_a", [])
    #         elif section_type == "speak_now":
    #             mod_questions = mods_data.get("speak_now", [])
    #         elif section_type == "rearrange-sentence":
    #             mod_questions = mods_data.get("rearrange-sentence",[])
    #         elif section_type == "listen_and_answer_questions":
    #             mod_questions = mods_data.get("listen_and_answer_questions",[])
    #         else:
    #             continue


    #         for chunk in section.get("chunks", []):
    #             for content_block in chunk.get("content", []):
    #                 for tmpl_q in content_block.get("questions", []):
    #                     if mod_questions:
    #                         mod_q = random.choice(mod_questions)
    #                         # print(mod_q,"qqqqqqqqqqqqqqqqqqqqqqqq")

    #                         if section_type == "radiobox_checkbox_q_a":
    #                             print("aaaaaaaaaaaaaa")
    #                             mod_questions_true = [q for q in mod_questions if q.get("multiple_ans", False) == True]
    #                             mod_questions_false = [q for q in mod_questions if q.get("multiple_ans", False) == False]
    #                             random.shuffle(mod_questions_true)
    #                             random.shuffle(mod_questions_false)
    #                             multiple_ans = tmpl_q.get("multiple_ans",False)
    #                             print(multiple_ans,"multiple ans")
    #                             if multiple_ans:
    #                                 tmpl_q["instructions_as_text"] = mod_questions_true[0].get("question")
    #                                 tmpl_q["ans"] = mod_questions_true[0].get("ans")
    #                                 tmpl_q["options"] = mod_questions_true[0].get("options")
    #                                 mod_questions.remove(mod_questions_true[0])
    #                             else:
    #                                 tmpl_q["question"] = mod_questions_false[0].get("question")
    #                                 tmpl_q["ans"] = mod_questions_false[0].get("ans")
    #                                 tmpl_q["options"] = mod_questions_false[0].get("options")
    #                                 mod_questions.remove(mod_questions_false[0])

    #                         elif section_type == "speak_now":
    #                             print("bbbbbbbbbbbbbbb")
    #                             tmpl_q["question"] = mod_q.get("question", tmpl_q.get("question"))
    #                             tmpl_q["claude_instruction"] = mod_q.get("claude_instruction", tmpl_q.get("claude_instruction", ""))
    #                             mod_questions.remove(mod_q)
                            
    #                         elif section_type == "rearrange-sentence":
    #                             print("ccccccccccccccccc")
    #                             tmpl_q["question"] = mod_q.get("question", tmpl_q.get("question"))
    #                             tmpl_q["ans"] = mod_q.get("ans", tmpl_q.get("ans", []))
                            
    #                         # elif section_type == "listen_and_answer_questions":
    #                         #     print("dddddddddddddddddddd")
    #                         #     tmpl_q["question"] = mod_q.get("question", tmpl_q.get("question"))
    #                         #     tmpl_q["ans"] = mod_q.get("ans", tmpl_q.get("ans", []))
    #                         #     tmpl_q["options"] = mod_q.get("options", tmpl_q.get("options", []))
                            
    #                         # print(len(mod_questions),"hhhhhhhhhhhhhh")
                            
    # except Exception as e:
    #     print("Error overriding questions from mods:", e)
    
