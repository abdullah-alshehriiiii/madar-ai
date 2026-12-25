"""وكيل التقرير — يحوّل ملاحظات الفحص إلى تقرير اكتمال مبرَّر وقرار موصى به."""

LEVEL_ICON = {"ok": "✅", "missing": "❌", "warning": "⚠️", "conflict": "⛔"}
LEVEL_LABEL = {"ok": "مكتمل", "missing": "ناقص", "warning": "يحتاج تصحيح", "conflict": "تعارض"}


def build_report(service: dict, findings: list) -> dict:
    blocking = [f for f in findings if f["level"] in ("missing", "conflict")]
    warnings = [f for f in findings if f["level"] == "warning"]

    if blocking:
        status = "incomplete"
        recommendation = "إيقاف المعاملة — غير مكتملة"
    elif warnings:
        status = "needs_review"
        recommendation = "مكتملة مع ملاحظات — تحتاج مراجعة بشرية"
    else:
        status = "complete"
        recommendation = "جاهزة للتقديم"

    return {
        "service": service.get("service_name_ar", service.get("service_id")),
        "status": status,                 # complete | needs_review | incomplete
        "recommendation": recommendation, # توصية مدار (القرار النهائي للإنسان)
        "findings": findings,
        "summary": {
            "blocking": len(blocking),
            "warnings": len(warnings),
            "total": len(findings),
        },
    }


def render_text(report: dict) -> str:
    """تمثيل نصّي للتقرير (للطباعة أو السجل)."""
    lines = [f"تقرير اكتمال — {report['service']}",
             f"الحالة: {report['status']} · التوصية: {report['recommendation']}", ""]
    if not report["findings"]:
        lines.append("✅ لا ملاحظات — كل المتطلبات مستوفاة.")
    for f in report["findings"]:
        icon = LEVEL_ICON.get(f["level"], "•")
        lines.append(f"{icon} [{LEVEL_LABEL.get(f['level'], f['level'])}] {f['item']} — {f['reason']}")
    return "\n".join(lines)
