"""عميل النموذج اللغوي — طبقة موحّدة للمزوّدين (OpenAI / Anthropic / Gemini).

قالب جاهز للربط: يقرأ المزوّد والمفتاح من .env. بدون مفتاح، is_enabled()=False
فيبقى مدار في الوضع mock بأمان. عند تفعيله، استخدمه في
checker_agent._llm_semantic_check لإرسال الطلب والمتطلبات واسترجاع ملاحظات
بصيغة findings.

ملاحظة أمانة: لم يُختبر هذا الملف ضد واجهة حيّة في بيئة الإعداد (لا مفتاح/إنترنت).
اختبِروه عندكم بعد وضع المفتاح؛ الدوال الفعلية للمزوّدين موضّحة أدناه.
"""
import os
import json

PROVIDER = os.getenv("LLM_PROVIDER", "gemini").lower()
_DEFAULT_MODEL = {
    "gemini": "gemini-1.5-flash",
    "openai": "gpt-4o-mini",
    "anthropic": "claude-3-5-haiku-latest",
}
MODEL = os.getenv("LLM_MODEL") or _DEFAULT_MODEL.get(PROVIDER, "gemini-1.5-flash")
API_KEY = os.getenv("LLM_API_KEY", "")


def is_enabled() -> bool:
    return bool(API_KEY)


def _strip_fences(s: str) -> str:
    """يزيل أسوار الكود ```json ... ``` إن وُجدت حول مخرجات النموذج."""
    s = s.strip()
    if s.startswith("```"):
        s = s.split("```", 2)[1] if s.count("```") >= 2 else s.strip("`")
        if s.lstrip().lower().startswith("json"):
            s = s.lstrip()[4:]
    return s.strip()


SYSTEM_AR = (
    "أنت مدقّق امتثال. قارن الطلب بمتطلبات الخدمة واكشف النواقص والتعارضات "
    "التي يصعب التقاطها بالقواعد. أعد النتيجة JSON فقط بالشكل: "
    '{"findings":[{"level":"missing|warning|conflict","item":"...","reason":"..."}]}'
)


def semantic_findings(service: dict, request: dict) -> list:
    """يرجّع قائمة findings من النموذج اللغوي، أو [] إذا غير مفعّل أو عند أي خطأ."""
    if not is_enabled():
        return []
    prompt = (
        f"متطلبات الخدمة:\n{json.dumps(service, ensure_ascii=False)}\n\n"
        f"الطلب المقدّم:\n{json.dumps(request, ensure_ascii=False)}\n\n"
        "اكشف النواقص والتعارضات الدلالية فقط."
    )
    try:
        raw = _call_provider(SYSTEM_AR, prompt)
        data = json.loads(_strip_fences(raw))
        out = []
        for f in data.get("findings", []):
            if f.get("level") in ("missing", "warning", "conflict") and f.get("item"):
                out.append({"level": f["level"], "item": f["item"],
                            "reason": f.get("reason", "")})
        return out
    except Exception:
        # الفشل لا يكسر مدار — يبقى فحص القواعد فعّالًا
        return []


def _call_provider(system: str, user: str) -> str:
    """نداء المزوّد. فعّل الفرع المناسب وثبّت مكتبته في requirements.txt."""
    if PROVIDER == "openai":
        # pip install openai
        from openai import OpenAI
        client = OpenAI(api_key=API_KEY)
        resp = client.chat.completions.create(
            model=MODEL,
            response_format={"type": "json_object"},
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": user}],
        )
        return resp.choices[0].message.content

    if PROVIDER == "anthropic":
        # pip install anthropic
        import anthropic
        client = anthropic.Anthropic(api_key=API_KEY)
        resp = client.messages.create(
            model=MODEL, max_tokens=1024,
            system=system,
            messages=[{"role": "user", "content": user + "\nأعد JSON فقط."}],
        )
        return resp.content[0].text

    if PROVIDER == "gemini":
        prompt = user + "\nأعد JSON فقط."
        # (1) الحزمة الجديدة الموصى بها:  pip install google-genai
        try:
            from google import genai
            from google.genai import types
            client = genai.Client(api_key=API_KEY)
            resp = client.models.generate_content(
                model=MODEL, contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system,
                    response_mime_type="application/json"))
            return resp.text
        except ImportError:
            pass
        # (2) الحزمة القديمة كبديل:  pip install google-generativeai
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # كتم تحذير الإهلاك أثناء العرض
            import google.generativeai as genai
            genai.configure(api_key=API_KEY)
            model = genai.GenerativeModel(
                MODEL, system_instruction=system,
                generation_config={"response_mime_type": "application/json"})
            resp = model.generate_content(prompt)
            return resp.text

    raise ValueError(f"مزوّد غير مدعوم: {PROVIDER}")
