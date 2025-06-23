#
#
#
import logging

logger = logging.getLogger(__name__)

# json
import json
from pathlib import Path

from django.conf import settings

from module.models import (  # Module,; ModAssess,; Topic,; Section,; TopicAssess,
    Industry,
    IntroVideo,
    ModTmpl,
    ModQues,
)

# yaml
from yaml import dump, load

try:
    from yaml import CDumper as Dumper
    from yaml import CLoader as Loader
except ImportError:
    from yaml import Dumper, Loader

# pprint
from pprint import pprint


def import_yaml_files(files):
    msgs = []
    msg = ""
    from module.models import Industry

    eng, _ = Industry.objects.get_or_create(title="Engineering", defaults={})
    health, _ = Industry.objects.get_or_create(title="Healthcare", defaults={})
    mgmt, _ = Industry.objects.get_or_create(title="Management", defaults={})
    agri, _ = Industry.objects.get_or_create(title="agriculture", defaults={})

    domains = ["engineering", "healthcare", "management"]
    dom_dict = {
        "engineering": eng,
        "healthcare": health,
        "management": mgmt,
        "agriculture": agri,
    }

    mods = [
        "mod1",
        "mod2",
        "mod3",
        "mod4",
        "mod5",
        "mod6",
        "mod7",
        "mod8",
        "mod9",
        "mod10",
    ]

    import yaml

    try:
        mod_json = {"topics": []}
        # for path in Path(mod_dir_path).glob("*.yaml"):
        #     print(path.name)
        #     # print(dir(path))
        #     tmp_json = load(path.read_text(encoding="UTF-8"), Loader=Loader)
        for file in files:
            msg = "importing data for - {}".format(file.name)
            msgs.append(msg)
            tmp_json = load(file.read(), Loader=Loader)
            # tmp_json = json.loads(path.read_text(encoding="UTF-8"))
            # print(dir(file))
            if "_pv" in file.name or "_topic" in file.name:
                mod_json["topics"].extend(tmp_json["topics"])
            elif "_questions" not in file.name:
                mod_json.update(tmp_json)

            # ⬇️ Process "question" YAML files and save to ModQues
            if "questions" in file.name.lower():
                print(file.name,"nnnnnameeee")
                uniq_id = tmp_json.get("uniq_id")
                if uniq_id:
                    ModQues.objects.update_or_create(
                        uniq_id=uniq_id,
                        defaults={
                            "file_name": file.name,
                            "data": tmp_json,
                        },
                    )
                    msgs.append(f"ModQues updated for {uniq_id} from {file.name}")
                else:
                    msgs.append(f"Skipped {file.name}: 'uniq_id' not found.")
        try:
            mod_json["topics"] = sorted(mod_json["topics"], key=lambda d: d["order"])
        except Exception as e:
            pass
            # raise e
        if mod_json:
            # print("done with ", files)
            uniq_id = mod_json.get("uniq_id")
            # dom = dom_dict.get(domain)
            ModTmpl.objects.update_or_create(
                mod_uniq_id=uniq_id,
                defaults={
                    "tmpl": mod_json,
                    "domain": eng,
                },
            )
            # ModTmpl.objects.update_or_create(
            #     mod_uniq_id=uniq_id, domain=dom, defaults={"tmpl": mod_json}
            # )

            msg = "data updated."

            msgs.append(msg)

            return True, msgs
            print("data updated.")
        else:
            msg = "no data updated."
            msgs.append(msg)
            return True, msgs
            print("no data updated.")

    except Exception as e:
        # raise e
        logger.exception("error import yaml files")
        msg = str(e)
        msgs.append(msg)
        return False, msgs