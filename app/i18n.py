"""English / Myanmar (Burmese) labels for the Village Bank (Phase 4).

Honest scope: only the main navigation and the dashboard stat
cards are translated — every other page stays in English, and
the toggle says so. The dictionary lives in one file so a
translator can extend it without touching the templates.

Language is stored in the login session (see routes/language.py);
"en" is the default.
"""

SUPPORTED = ("en", "my")
DEFAULT = "en"

STRINGS = {
    "en": {
        "dashboard": "Dashboard",
        "customers": "Customers",
        "loans": "Loans",
        "transactions": "Transactions",
        "reports": "Reports",
        "audit_log": "Audit Log",
        "post_interest": "Post Interest",
        "new_customer": "New Customer",
        "new_account": "New Account",
        "new_loan": "New Loan",
        "change_password": "Change Password",
        "logout": "Logout",
        "search": "Search",
        "search_placeholder": "Search name, village, phone, account…",
        "stat_customers": "Customers",
        "stat_total_savings": "Total Savings",
        "stat_active_loans": "Active Loans",
        "stat_outstanding": "Loan Outstanding",
    },
    "my": {
        "dashboard": "ဒက်ရှ်ဘုတ်",
        "customers": "ဖောက်သည်များ",
        "loans": "ချေးငွေများ",
        "transactions": "ငွေလွှဲမှတ်တမ်းများ",
        "reports": "အစီရင်ခံစာများ",
        "audit_log": "စစ်ဆေးရေးမှတ်တမ်း",
        "post_interest": "အတိုးပေးရန်",
        "new_customer": "ဖောက်သည်အသစ်",
        "new_account": "အကောင့်အသစ်",
        "new_loan": "ချေးငွေအသစ်",
        "change_password": "စကားဝှက်ပြောင်းရန်",
        "logout": "ထွက်ရန်",
        "search": "ရှာဖွေရန်",
        "search_placeholder": "နာမည်၊ ရွာ၊ ဖုန်း၊ အကောင့်ဖြင့် ရှာပါ…",
        "stat_customers": "ဖောက်သည်များ",
        "stat_total_savings": "စုစုပေါင်းစုငွေ",
        "stat_active_loans": "လက်ရှိချေးငွေများ",
        "stat_outstanding": "ကျန်ရှိချေးငွေ",
    },
}


def translate(lang, key):
    """One label in `lang` ("en" or "my"). Unknown languages
    and unknown keys fall back to English, never to a crash."""
    lang = lang if lang in SUPPORTED else DEFAULT
    return STRINGS[lang].get(key, STRINGS["en"].get(key, key))
