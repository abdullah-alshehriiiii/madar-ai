"""وكيل الفحص — يقارن الطلب بمتطلبات الخدمة ويكشف النواقص والتعارضات.

القواعد مبنية على البيانات (data-driven): كل خدمة تعرّف قواعدها في ملف JSON
بنوع (type) ومعاملات، فإضافة خدمة جديدة لا تحتاج تعديل الكود.

وضعان: «وضع العرض التجريبي» (قواعد، بلا إنترنت) و«الوضع الذكي» (طبقة دلالية
عند توفّر مفتاح النموذج اللغوي).
"""
from datetime import date


def _pd(s):
    try:
        return date.fromisoformat(str(s))
    except Exception:
        return None


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def check(service: dict, request: dict, mode: str = "demo") -> list:
    findings = []
    fields = request.get("fields", {})
    docs = request.get("documents", {})

    # 1) الحقول المطلوبة
    for f in service.get("required_fields", []):
        v = fields.get(f["key"])
        if v is None or str(v).strip() == "":
            findings.append({"level": "missing", "item": f["label_ar"],
                             "reason": "حقل مطلوب غير معبّأ"})

    # 2) المستندات المطلوبة
    for d in service.get("required_documents", []):
        doc = docs.get(d["key"], {})
        if not doc.get("present", False):
            findings.append({"level": "missing", "item": d["label_ar"],
                             "reason": "مستند مطلوب غير مرفوع"})
        elif doc.get("quality") == "poor":
            findings.append({"level": "warning", "item": d["label_ar"],
                             "reason": "جودة المستند منخفضة — يُنصح بإعادة الرفع"})

    # 3) قواعد الاتساق (data-driven)
    for rule in service.get("consistency_rules", []):
        fn = _RULES.get(rule.get("type"))
        if fn:
            res = fn(rule, fields, docs)
            if res:
                findings.append(res)

    # 4) طبقة دلالية اختيارية (الوضع الذكي)
    if mode == "smart":
        try:
            from agents.llm_client import semantic_findings
            findings += semantic_findings(service, request)
        except Exception:
            pass

    return findings


# ---- أنواع القواعد ----

def _date_in_range(rule, fields, docs):
    d = _pd(fields.get(rule["date"]))
    s = _pd(fields.get(rule["start"]))
    e = _pd(fields.get(rule["end"]))
    if d and s and e and not (s <= d <= e):
        return {"level": "conflict", "item": rule["label_ar"],
                "reason": f"التاريخ {d} خارج فترة السريان (من {s} إلى {e})"}


def _positive(rule, fields, docs):
    v = _num(fields.get(rule["field"]))
    if v is not None and v <= 0:
        return {"level": "conflict", "item": rule["label_ar"],
                "reason": f"قيمة غير منطقية: {v}"}


def _date_order(rule, fields, docs):
    a = _pd(fields.get(rule["before"]))
    b = _pd(fields.get(rule["after"]))
    if a and b and not (a < b):
        return {"level": "conflict", "item": rule["label_ar"],
                "reason": f"ترتيب زمني غير صحيح: {a} يجب أن يسبق {b}"}


def _fields_equal(rule, fields, docs):
    a = str(fields.get(rule["a"], "")).strip()
    b = str(fields.get(rule["b"], "")).strip()
    if a and b and a != b:
        return {"level": "conflict", "item": rule["label_ar"],
                "reason": f"عدم تطابق: «{a}» لا يساوي «{b}»"}


def _amounts_match(rule, fields, docs):
    a = _num(fields.get(rule["a"]))
    b = _num(fields.get(rule["b"]))
    if a is not None and b is not None and abs(a - b) > 0.009:
        return {"level": "conflict", "item": rule["label_ar"],
                "reason": f"المبلغ {a} لا يطابق {b}"}


def _match_doc_name(rule, fields, docs):
    fval = str(fields.get(rule["field"], "")).strip()
    nod = str(docs.get(rule["doc"], {}).get("name_on_doc", "")).strip()
    if fval and nod and fval != nod:
        return {"level": "conflict", "item": rule["label_ar"],
                "reason": f"«{fval}» لا يطابق الاسم في المستند «{nod}»"}


def _match_doc_field(rule, fields, docs):
    fval = str(fields.get(rule["field"], "")).strip()
    dval = str(docs.get(rule["doc"], {}).get(rule["doc_key"], "")).strip()
    if fval and dval and fval != dval:
        return {"level": "conflict", "item": rule["label_ar"],
                "reason": f"القيمة في الطلب «{fval}» لا تطابق المستند «{dval}»"}


_RULES = {
    "date_in_range": _date_in_range,
    "positive": _positive,
    "date_order": _date_order,
    "fields_equal": _fields_equal,
    "amounts_match": _amounts_match,
    "match_doc_name": _match_doc_name,
    "match_doc_field": _match_doc_field,
}
