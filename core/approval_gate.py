"""بوابة الموافقة البشرية — القرار النهائي بيد الإنسان دائمًا.

مدار يوصي فقط؛ لا تُعتمد أي معاملة أو تُرفض إلا بقرار موظف مخوّل،
ويُسجّل القرار في سجل التدقيق.
"""


class ApprovalGate:
    def __init__(self, audit_log):
        self.audit = audit_log
        self.decision = None  # None | "approved" | "returned"

    def human_decide(self, employee: str, decision: str, note: str = "", reasons: str = ""):
        assert decision in ("approved", "returned")
        self.decision = decision
        action = "اعتماد" if decision == "approved" else "إرجاع للمراجع"
        self.audit.record(actor=employee, action=action, detail=note, reasons=reasons)
        return self.decision
