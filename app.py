"""مدار (MADAR AI) — واجهة المحكّم/المستخدم عبر Streamlit.

التشغيل:
    pip install -r requirements.txt
    streamlit run app.py

الوضع الافتراضي «وضع العرض التجريبي» (يعمل بلا مفتاح/إنترنت).
لتفعيل «الوضع الذكي» (الطبقة الدلالية) ضع LLM_API_KEY في ملف .env.
"""
import os
import re
import html
import json
import streamlit as st

# تحميل متغيرات .env (المفتاح يبقى محليًا — لا يُرفع ولا يُطبع)
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

from agents.requirements_agent import load_service, list_services, list_samples
from agents.checker_agent import check
from agents.reporter_agent import build_report, LEVEL_ICON, LEVEL_LABEL
from core.audit_log import AuditLog
from core.approval_gate import ApprovalGate

# ===== الهوية البصرية =====
NAVY, CYAN, GREEN, AMBER, RED = "#0F294A", "#06B6D4", "#10B981", "#D98A0B", "#C0392B"
STATUS_COLOR = {"complete": GREEN, "needs_review": CYAN, "incomplete": RED}
LEVEL_COLOR = {"ok": GREEN, "missing": RED, "warning": AMBER, "conflict": RED}

# «وضع العرض التجريبي» (قواعد) أو «الوضع الذكي» (طبقة دلالية عند توفّر مفتاح)
SMART = bool(os.getenv("LLM_API_KEY"))
MODE = "smart" if SMART else "demo"
MODE_LABEL = "الوضع الذكي 🧠" if SMART else "وضع العرض التجريبي 🧪"

st.set_page_config(page_title="مدار — مدقّق الطلبات الذكي", page_icon="✅", layout="centered")

st.markdown(f"""
<style>
 .stApp {{ direction: rtl; }}
 h1,h2,h3,h4,p,div,label,span {{ text-align: right; }}
 .block-container {{ padding-top: 2rem; }}
 /* بطاقة التوصية */
 .badge {{ color:#fff; padding:6px 16px; border-radius:8px; font-weight:800; display:inline-block; }}
 /* صف ملاحظة */
 .finding {{ background:#F2F6FC; border-right:6px solid {NAVY}; border-radius:8px;
             padding:10px 14px; margin:8px 0; direction:rtl; line-height:1.9; }}
 .finding b {{ color:{NAVY}; }}
 bdi {{ unicode-bidi: isolate; white-space: nowrap; }}
 div[data-testid="stButton"] button {{ font-weight:700; }}
 /* زر الاعتماد (الأخضر): نص أبيض واضح على أرضية زمردية */
 div[data-testid="stButton"] button[kind="primary"] {{ font-weight:800; }}
 /* جدول سجل التدقيق */
 table.audit {{ width:100%; border-collapse:collapse; direction:rtl; font-size:0.9rem; }}
 table.audit th {{ background:{NAVY}; color:#fff; padding:8px; text-align:center; }}
 table.audit td {{ border-bottom:1px solid #E3E9F2; padding:8px; text-align:center; }}
 table.audit tr:nth-child(even) td {{ background:#F7FAFF; }}
 /* إخفاء نصوص الرفع الإنجليزية وإظهار عربية */
 [data-testid="stFileUploaderDropzoneInstructions"] {{ display:none; }}
 [data-testid="stFileUploaderDropzone"] button {{ color:transparent; position:relative; }}
 [data-testid="stFileUploaderDropzone"] button::after {{
     content:"اختيار ملف"; color:#fff; position:absolute; inset:0;
     display:flex; align-items:center; justify-content:center; }}
</style>
""", unsafe_allow_html=True)


# ===== معالجة اتجاه الأرقام/التواريخ (RTL/LTR) =====
_NUMTOK = re.compile(r"[0-9][0-9/:.\-]*")

def bidi(s: str) -> str:
    """يحيط التواريخ والأرقام بعزل LTR حتى تظهر في سطر واحد مرتّب مع النص العربي."""
    s = html.escape(str(s))
    return _NUMTOK.sub(lambda m: f'<bdi>{m.group(0)}</bdi>', s)


# ===== الترويسة =====
LOGO = os.path.join(os.path.dirname(__file__), "assets", "madar-logo.png")
if os.path.exists(LOGO):
    c = st.columns([1, 2, 1])
    c[1].image(LOGO, width='stretch')
else:  # بديل نصّي في حال غياب الشعار
    st.markdown(
        f"<h1 style='color:{NAVY};margin-bottom:0'>مدار</h1>"
        f"<p style='color:#475569;margin-top:2px;font-size:1.05rem;font-weight:600'>"
        f"MADAR AI — مدقّق الطلبات الذكي</p>",
        unsafe_allow_html=True)

st.markdown(
    f"<p style='color:#5b6b82;text-align:center;margin-top:-4px'>طبقة التدقيق والحوكمة "
    f"الذكية التي تعمل خلف الكواليس — تفحص اكتمال الطلب وتكشف التعارضات قبل وصوله "
    f"للموظف المختص · <b style='color:{NAVY}'>{MODE_LABEL}</b></p>",
    unsafe_allow_html=True)

if "audit" not in st.session_state:
    st.session_state.audit = AuditLog()

# ===== اختيار الخدمة =====
services = list_services()
svc = st.selectbox("الخدمة الحكومية / المؤسسية", services,
                   format_func=lambda s: s["name"])

# ===== اختيار الطلب (بالعربي، مُرشَّح حسب الخدمة) =====
st.subheader("الطلب الوارد للفحص")
st.caption("هذه شاشة الموظف/المدقّق. في النظام الحقيقي يصل الطلب تلقائيًا من المنصة "
           "(أبشر/ناجز) عبر API؛ وهنا نختار طلبًا للعرض.")
samples = list_samples(svc["id"])
options = [{"title_ar": "— اختر طلبًا —", "data": None}] + samples
pick = st.selectbox(f"طلبات هذه الخدمة ({len(samples)})", options,
                    format_func=lambda o: o["title_ar"])

request = pick["data"]

with st.expander("أو ارفع طلبًا حقيقيًا من ملف (JSON) — اختياري"):
    st.caption("لإثبات أن مدار يستقبل طلبات حقيقية مُصدَّرة كبيانات، وليس الأمثلة فقط.")
    uploaded = st.file_uploader("ملف الطلب بصيغة JSON", type=["json"],
                                label_visibility="collapsed")
    if uploaded is not None:
        request = json.load(uploaded)

if request:
    with st.expander("📄 عرض بيانات الطلب المختار"):
        st.json(request, expanded=True)

# ===== تدقيق الطلب =====
if request and st.button("🔎 تدقيق الطلب", type="primary", width='stretch'):
    service = load_service(request["service_id"])
    st.session_state.audit.record("مدار", "تحميل المتطلبات",
                                  service.get("service_name_ar", ""))
    findings = check(service, request, mode=MODE)
    st.session_state.audit.record("مدار", "فحص الطلب",
                                  f"عدد الملاحظات: {len(findings)}")
    report = build_report(service, findings)
    st.session_state.audit.record("مدار", "إصدار التقرير", report["recommendation"])
    st.session_state.report = report
    st.session_state.pop("decided", None)

# ===== عرض التقرير =====
if "report" in st.session_state:
    r = st.session_state.report
    color = STATUS_COLOR[r["status"]]
    st.markdown("### تقرير الاكتمال")
    st.markdown(f"<span class='badge' style='background:{color}'>{r['recommendation']}</span>",
                unsafe_allow_html=True)
    s = r["summary"]
    st.caption(f"الإجمالي: {s['total']} · حاجب: {s['blocking']} · تنبيه: {s['warnings']}")

    if not r["findings"]:
        st.markdown(
            f"<div class='finding' style='border-right-color:{GREEN}'>"
            f"✅ <b>كل المتطلبات مستوفاة</b> — الطلب مكتمل ومطابق، ومُوصى بتمريره.</div>",
            unsafe_allow_html=True)
    for f in r["findings"]:
        icon = LEVEL_ICON.get(f["level"], "•")
        col = LEVEL_COLOR.get(f["level"], NAVY)
        st.markdown(
            f"<div class='finding' style='border-right-color:{col}'>"
            f"{icon} <b>{html.escape(f['item'])}</b> — {bidi(f['reason'])}</div>",
            unsafe_allow_html=True)

    # ===== بوابة الموافقة البشرية =====
    st.divider()
    st.subheader("🧑‍⚖️ بوابة الموافقة البشرية")
    st.caption("القرار النهائي بيد الموظف المخوّل دائمًا — مدار يوصي ولا يقرّر.")
    emp = st.text_input("اسم الموظف", "موظف تجريبي")
    note = st.text_input("ملاحظة (اختياري)", "")
    reasons_txt = " | ".join(f"{f['item']}: {f['reason']}" for f in r["findings"]) or "لا ملاحظات"
    gate = ApprovalGate(st.session_state.audit)
    c1, c2 = st.columns(2)
    if c1.button("✅ اعتماد الطلب", type="primary", width='stretch'):
        gate.human_decide(emp, "approved", note, reasons=reasons_txt)
        st.session_state.decided = "approved"
    if c2.button("↩️ إرجاع للمراجعة", width='stretch'):
        gate.human_decide(emp, "returned", note, reasons=reasons_txt)
        st.session_state.decided = "returned"

    if st.session_state.get("decided") == "approved":
        st.success("تم الاعتماد وتوثيقه في سجل التدقيق أدناه.")
    elif st.session_state.get("decided") == "returned":
        st.warning("تم الإرجاع للمراجعة وتوثيقه في سجل التدقيق أدناه.")

# ===== سجل التدقيق الزمني (بارز) =====
st.divider()
st.subheader("📜 سجل التدقيق الزمني")
st.caption("توثيق كامل غير قابل للتلاعب — لكل خطوة طابع زمني وجهة ونتيجة.")

rows = st.session_state.audit.as_rows()
if not rows:
    st.info("لا توجد أحداث بعد — اختر طلبًا واضغط «تدقيق الطلب».")
else:
    html_rows = ""
    for e in reversed(rows):  # الأحدث أولًا
        reasons = bidi(e["reasons"]) if e.get("reasons") else "—"
        detail = bidi(e["detail"]) if e.get("detail") else "—"
        html_rows += (
            f"<tr><td><bdi>{html.escape(e['time'])}</bdi></td>"
            f"<td>{html.escape(e['actor'])}</td>"
            f"<td>{html.escape(e['action'])}</td>"
            f"<td style='text-align:right'>{reasons}</td>"
            f"<td>{detail}</td></tr>")
    st.markdown(
        "<table class='audit'><tr>"
        "<th>الطابع الزمني</th><th>الجهة</th><th>الإجراء</th>"
        "<th>الأسباب / التعارضات</th><th>ملاحظة</th></tr>"
        f"{html_rows}</table>",
        unsafe_allow_html=True)
