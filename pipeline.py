"""منسّق مدار — يربط الوكلاء الثلاثة ويُنتج التقرير. قابل للتشغيل مستقلًّا.

التشغيل للتجربة السريعة (بلا واجهة):
    python pipeline.py samples/ins_03_compound.json
"""
import sys
import json

from agents.requirements_agent import load_service
from agents.checker_agent import check
from agents.reporter_agent import build_report, render_text
from core.audit_log import AuditLog


def run(request: dict, mode: str = "demo", audit: AuditLog | None = None) -> dict:
    audit = audit or AuditLog()
    service = load_service(request["service_id"])
    audit.record("مدار", "تحميل المتطلبات", service.get("service_name_ar", ""))
    findings = check(service, request, mode=mode)
    audit.record("مدار", "فحص الطلب", f"عدد الملاحظات: {len(findings)}")
    report = build_report(service, findings)
    audit.record("مدار", "إصدار التقرير", report["recommendation"])
    return {"report": report, "audit": audit}


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "samples/ins_01_complete.json"
    with open(path, encoding="utf-8") as f:
        req = json.load(f)
    result = run(req, mode="demo")
    print(render_text(result["report"]))
    print("\n— سجل التدقيق —")
    for e in result["audit"].as_rows():
        print(f"{e['time']} · {e['actor']} · {e['action']} · {e['detail']}")
