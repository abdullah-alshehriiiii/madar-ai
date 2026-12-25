"""اختبارات مدار — تتأكد أن وكيل الفحص يكشف الحالات بدقة.
التشغيل:  pytest -q
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from agents.requirements_agent import load_service, load_sample, list_services, list_samples
from agents.checker_agent import check
from agents.reporter_agent import build_report


def _report(sample_file):
    r = load_sample(sample_file)
    svc = load_service(r["service_id"])
    findings = check(svc, r)
    return svc, findings, build_report(svc, findings)


# ---- اكتمال: كل الحالات المكتملة تمر ----
def test_complete_requests_pass():
    for f in ["ins_01_complete.json", "fin_01_complete.json",
              "aid_01_complete.json", "lic_01_complete.json", "job_01_complete.json"]:
        _, _, r = _report(f)
        assert r["status"] == "complete", f"{f} يجب أن يكون مكتملًا"
        assert r["summary"]["blocking"] == 0
        assert r["recommendation"] == "جاهزة للتقديم"


# ---- نقص مرفقات ----
def test_missing_document_detected():
    _, findings, r = _report("ins_02_missing.json")
    assert any("تقرير الحادث" in f["item"] for f in findings)
    assert r["status"] == "incomplete"


def test_poor_quality_doc_warns():
    _, findings, _ = _report("ins_02_missing.json")
    assert any(f["level"] == "warning" for f in findings)


# ---- حالة مركّبة: عدة أخطاء في طلب واحد ----
def test_compound_conflicts_detected():
    _, findings, r = _report("ins_03_compound.json")
    conflicts = [f for f in findings if f["level"] == "conflict"]
    assert len(conflicts) >= 3   # تاريخ خارج السريان + اسم غير مطابق + مبلغ سالب
    assert r["status"] == "incomplete"


# ---- تعارض تواريخ (ترتيب غير صحيح) ----
def test_date_order_conflict():
    _, findings, r = _report("lic_02_dates.json")
    assert any(f["level"] == "conflict" and "الإصدار" in f["item"] for f in findings)
    assert r["status"] == "incomplete"


# ---- عدم تطابق هوية ----
def test_identity_mismatch_detected():
    _, findings, _ = _report("fin_03_identity.json")
    assert any(f["level"] == "conflict" for f in findings)


# ---- مبلغ غير منطقي ----
def test_illogical_amount_detected():
    _, findings, _ = _report("fin_02_amount.json")
    assert any("موجب" in f["item"] or "منطقية" in f["item"] for f in findings)


# ---- مطابقة المؤهل ----
def test_degree_mismatch_detected():
    _, findings, r = _report("job_02_degree.json")
    assert r["status"] == "incomplete"


# ---- سلامة الفهرسة ----
def test_catalog_counts():
    assert len(list_services()) == 5
    assert len(list_samples()) >= 10
    # كل عينة تشير إلى خدمة موجودة
    ids = {s["id"] for s in list_services()}
    for s in list_samples():
        assert s["service_id"] in ids
