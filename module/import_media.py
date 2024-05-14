import re
import os
from pathlib import Path

from django.core.files import File

from module.models import ModuleMedia
import logging

logger = logging.getLogger(__name__)

# TODO: media files upload for final assessment

# https://developer.mozilla.org/en-US/docs/Web/Media/Formats/Image_types
"""
Abbreviation    File format     MIME type   File extension(s)   Summary
APNG    Animated Portable Network Graphics  image/apng  .apng   Good choice for lossless animation sequences (GIF is less performant). AVIF and WebP have better performance but less broad browser support.
Supported: Chrome, Edge, Firefox, Opera, Safari.
AVIF    AV1 Image File Format   image/avif  .avif   

Good choice for both images and animated images due to high performance and royalty free image format. It offers much better compression than PNG or JPEG with support for higher color depths, animated frames, transparency, etc. Note that when using AVIF, you should include fallbacks to formats with better browser support (i.e. using the <picture> element).
Supported: Chrome, Edge, Firefox (still images only: animated images not implemented), Opera, Safari.
GIF     Graphics Interchange Format     image/gif   .gif    Good choice for simple images and animations. Prefer PNG for lossless and indexed still images, and consider WebP, AVIF or APNG for animation sequences.
Supported: Chrome, Edge, Firefox, IE, Opera, Safari.
JPEG    Joint Photographic Expert Group image   image/jpeg  .jpg, .jpeg, .jfif, .pjpeg, .pjp    

Good choice for lossy compression of still images (currently the most popular). Prefer PNG when more precise reproduction of the image is required, or WebP/AVIF if both better reproduction and higher compression are required.
Support: Chrome, Edge, Firefox, IE, Opera, Safari.
PNG     Portable Network Graphics   image/png   .png    

PNG is preferred over JPEG for more precise reproduction of source images, or when transparency is needed. WebP/AVIF provide even better compression and reproduction, but browser support is more limited.
Support: Chrome, Edge, Firefox, IE, Opera, Safari.
SVG     Scalable Vector Graphics    image/svg+xml   .svg    Vector image format; ideal for user interface elements, icons, diagrams, etc., that must be drawn accurately at different sizes.
Support: Chrome, Edge, Firefox, IE, Opera, Safari.
WebP    Web Picture format  image/webp  .webp   Excellent choice for both images and animated images. WebP offers much better compression than PNG or JPEG with support for higher color depths, animated frames, transparency etc. AVIF offers slightly better compression, but is not quite as well-supported in browsers and does not support progressive rendering.
Support: Chrome, Edge, Firefox, Opera, Safari 



Abbreviation    File format     MIME type   File extension(s)   Supported browsers
BMP     Bitmap file     image/bmp   .bmp    Chrome, Edge, Firefox, IE, Opera, Safari
ICO     Microsoft Icon  image/x-icon    .ico, .cur  Chrome, Edge, Firefox, IE, Opera, Safari
TIFF    Tagged Image File Format    image/tiff  .tif, .tiff     Safari

"""
media_img_formats = [
    ".avif",
    ".gif",
    ".jpg",
    ".jpeg",
    ".jfif",
    ".pjpeg",
    ".pjp",
    ".png",
    ".svg",
    ".webp",
    ".bmp",
    ".ico",
    ".cur",
    ".tif",
    ".tiff",
]

# https://developer.mozilla.org/en-US/docs/Web/Media/Formats/Containers

"""
Container format name   Audio   Video
MIME type   Extension(s)    Browser support     MIME type   Extension(s)    Browser support
3GP     audio/3gpp  .3gp    Firefox     video/3gpp  .3gp    Firefox
ADTS (Audio Data Transport Stream)  audio/aac   .aac    Firefox     —   —   —
FLAC    audio/flac  .flac   Firefox     —   —   —
MPEG-1 / MPEG-2 (MPG or MPEG)   audio/mpeg  .mpg
.mpeg   Firefox     video/mpeg  .mpg
.mpeg   Firefox
audio/mp3   .mp3    Firefox
MPEG-4 (MP4)    audio/mp4   .mp4
.m4a    Firefox     video/mp4   .mp4
.m4v
.m4p    Firefox
Ogg     audio/ogg   .oga
.ogg    Firefox     video/ogg   .ogv
.ogg    Firefox
QuickTime Movie (MOV)   —   —   —   video/quicktime     .mov    Safari
WAV (Waveform Audiofile)    audio/wav   .wav    Firefox     —   —   —
WebM    audio/webm  .webm   Firefox     video/webm  .webm   Firefox
"""
media_audio_formats = [
    ".3gp",
    ".aac",
    ".flac",
    ".mpg",
    ".mpeg",
    ".mp3",
    ".mp4",
    ".m4a",
    ".oga",
    ".ogg",
    ".wav",
    ".webm",
]
media_video_formats = [
    ".3gp",
    ".mpg",
    ".mpeg",
    ".mp4",
    ".m4v",
    ".m4p",
    ".ogv",
    ".ogg",
    ".mov",
    ".webm",
]


def get_file_ext(file_name):
    try:
        ext = "." + file_name.split(".")[-1]
        return ext.lower()
    except Exception as e:
        return ""


def import_media_files(files, user):
    msgs = []
    for f in files:
        try:
            ext = get_file_ext(f.name)

            img = None
            audio = None
            video = None
            if ext in media_img_formats:
                img = f
            elif ext in media_video_formats:
                video = f
            elif ext in media_audio_formats:
                audio = f
            else:
                raise Exception(f"this extension-{ext} is not supported.")

            mod_uniq_id = None
            topic_uniq_id = None
            section_uniq_id = None

            # m1 = re.search(r"Module F\d{1,2}", str(path))
            # m2 = re.search(r"(Topic \d|T\d|PV)", str(path))
            # m3 = re.search(r"(Engineering|Management|Healthcare)", str(path))
            # print(m1, m2, m3)

            mod_topic_pattern = r"(E|M|H)?(M\s*\d{1,2}\s*)(T\d)"
            mod_pattern = r"(Mod\s*\d{1,2})"
            fa_pattern = r"(E|M|H)?(FA\s*)"

            if re.search(mod_topic_pattern, f.name):
                m = re.search(mod_topic_pattern, f.name)
                logger.info("%s %s", mod_topic_pattern, m.groups())

                dom, mod_uniq_id, topic_uniq_id = m.groups()

                #
                mod_uniq_id = mod_uniq_id.strip().replace(" ", "").lower()
                if dom:
                    dom = dom.strip().replace(" ", "").lower()
                    mod_uniq_id = f"{dom}{mod_uniq_id}"

                topic_uniq_id = topic_uniq_id.strip().replace(" ", "").lower()
                topic_uniq_id = f"{mod_uniq_id}{topic_uniq_id}"

            elif re.search(mod_pattern, f.name):
                m = re.search(mod_pattern, f.name)
                logger.info("%s %s", mod_pattern, m.groups())
                if m.groups():
                    mod_uniq_id = (
                        m.groups()[0]
                        .strip()
                        .replace(" ", "")
                        .lower()
                        .replace("mod", "m")
                    )
            elif re.search(fa_pattern, f.name):
                m = re.search(fa_pattern, f.name)
                logger.info("%s %s", fa_pattern, m.groups())

                dom, mod_uniq_id = m.groups()
                mod_uniq_id = mod_uniq_id.strip().replace(" ", "").lower()
                if dom:
                    dom = dom.strip().replace(" ", "").lower()
                    mod_uniq_id = f"{dom}{mod_uniq_id}"

            else:
                logger.info(
                    f"could not figure out mod/topic/final assessment unique ids, since, filename-{f.name} did not match any pattern."
                )

            mod_media, created = ModuleMedia.objects.update_or_create(
                mod_uniq_id=mod_uniq_id,
                topic_uniq_id=topic_uniq_id,
                section_uniq_id=section_uniq_id,
                filename=f.name,
                defaults={
                    "img": img,
                    "audio": audio,
                    "video": video,
                    "upload_by": user,
                },
            )

            msg = f"{f.name} uploaded successfully."
            msgs.append((True, msg))
        except Exception as e:
            # raise e
            msg = f"Error uploading media file-{f.name}. Error message --{e}"
            logger.exception(msg)
            msgs.append((False, msg))

    return msgs
