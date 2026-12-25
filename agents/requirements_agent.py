"""وكيل المتطلبات — يحمّل متطلبات الخدمات والطلبات التجريبية."""
import json
import os

BASE = os.path.dirname(__file__)
SERVICES_DIR = os.path.join(BASE, "..", "services")
SAMPLES_DIR = os.path.join(BASE, "..", "samples")


def load_service(service_id: str) -> dict:
    path = os.path.join(SERVICES_DIR, f"{service_id}.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def list_services() -> list:
    out = []
    for fn in sorted(os.listdir(SERVICES_DIR)):
        if fn.endswith(".json"):
            with open(os.path.join(SERVICES_DIR, fn), encoding="utf-8") as f:
                s = json.load(f)
            out.append({"id": s["service_id"],
                        "name": s.get("service_name_ar", s["service_id"])})
    return out


def list_samples(service_id: str = None) -> list:
    """يعيد الطلبات التجريبية (باسمها العربي) مع إمكانية الترشيح حسب الخدمة."""
    out = []
    if not os.path.isdir(SAMPLES_DIR):
        return out
    for fn in sorted(os.listdir(SAMPLES_DIR)):
        if not fn.endswith(".json"):
            continue
        with open(os.path.join(SAMPLES_DIR, fn), encoding="utf-8") as f:
            data = json.load(f)
        if service_id and data.get("service_id") != service_id:
            continue
        out.append({"file": fn,
                    "title_ar": data.get("title_ar", fn),
                    "service_id": data.get("service_id"),
                    "data": data})
    return out


def load_sample(filename: str) -> dict:
    with open(os.path.join(SAMPLES_DIR, filename), encoding="utf-8") as f:
        return json.load(f)
