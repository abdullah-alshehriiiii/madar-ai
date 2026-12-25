"""سجل التدقيق — توثيق زمني لكل خطوة في مدار (قابل للمراجعة والحوكمة)."""
from datetime import datetime, timezone


class AuditLog:
    def __init__(self):
        self.entries = []

    def record(self, actor: str, action: str, detail: str = "", reasons: str = ""):
        self.entries.append({
            "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "actor": actor,      # "مدار" أو اسم الموظف
            "action": action,    # مثال: "فحص الطلب"، "اعتماد"، "إرجاع"
            "detail": detail,
            "reasons": reasons,  # الأسباب/التعارضات المكتشفة (إن وُجدت)
        })
        return self.entries[-1]

    def as_rows(self):
        return list(self.entries)
