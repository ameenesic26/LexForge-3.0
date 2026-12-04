"""
LexForge: Cross-Jurisdictional Regulatory Conflict Resolver (MVP)
==================================================================
Zero-external-API compliance-engineering prototype using Python & Streamlit.
Disclaimer:
    This is a compliance-engineering prototype, not legal advice.
    Results require review by qualified legal professionals.
"""

from __future__ import annotations

import csv
import datetime as dt
import html
import io
import json
import re
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import streamlit as st

st.set_page_config(
    page_title="LexForge | Regulatory Conflict Resolver",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

PROMINENT_DISCLAIMER = (
    "This is a compliance-engineering prototype, not legal advice. "
    "Results require review by qualified legal professionals."
)

REQUIRED_CORPUS_FIELDS = (
    "source_id",
    "jurisdiction",
    "law_name",
    "provision",
    "exact_text",
    "topic",
    "effective_date",
)

STANDARD_TOPICS = [
    "data_storage",
    "cross_border_transfers",
    "consent",
    "deletion",
    "audit_access",
    "security",
]

TOPIC_LABELS = {
    "data_storage": "Data Storage & Residency",
    "cross_border_transfers": "Cross-Border Transfers",
    "consent": "Consent & Transparency",
    "deletion": "Deletion & Retention",
    "audit_access": "Audit & Regulatory Access",
    "security": "Security & Encryption",
}

CLASSIFICATION_ORDER = {
    "Direct Contradiction": 0,
    "Potential Operational Tension": 1,
    "No Detected Conflict": 2,
}

# Built-in demonstration corpus: strictly fictional provisions tagged SYNTHETIC DEMO DATA.
SYNTHETIC_DEMO_CORPUS: List[Dict[str, str]] = [
    {
        "source_id": "SYN-AUR-001",
        "jurisdiction": "Aurelia (SYNTHETIC DEMO)",
        "law_name": "Aurelia Digital Sovereignty & Localization Act [SYNTHETIC DEMO DATA]",
        "provision": "Section 14(1) — Domestic Storage & Transfer Restriction",
        "exact_text": (
            "[SYNTHETIC DEMO DATA] Regulated platforms shall store all customer identity "
            "verification records and primary transaction logs exclusively on physical servers "
            "located within the territory of Aurelia. Platforms must not transmit, replicate, "
            "or permit unredacted remote inspection of such records outside Aurelia unless an "
            "explicit domestic regulatory exemption has been granted in writing."
        ),
        "topic": "data_storage",
        "effective_date": "2025-01-15",
        "source_url": "",
    },
    {
        "source_id": "SYN-AUR-002",
        "jurisdiction": "Aurelia (SYNTHETIC DEMO)",
        "law_name": "Aurelia Digital Sovereignty & Localization Act [SYNTHETIC DEMO DATA]",
        "provision": "Section 18(2) — Cross-Border Transfer Gate",
        "exact_text": (
            "[SYNTHETIC DEMO DATA] Any cross-border transfer of personal or financial records "
            "from Aurelia is prohibited unless the receiving jurisdiction holds a valid Aurelia "
            "adequacy designation or the data is irreversibly anonymized prior to leaving "
            "domestic infrastructure."
        ),
        "topic": "cross_border_transfers",
        "effective_date": "2025-01-15",
        "source_url": "",
    },
    {
        "source_id": "SYN-AUR-003",
        "jurisdiction": "Aurelia (SYNTHETIC DEMO)",
        "law_name": "Aurelia Cyber Resilience Standard [SYNTHETIC DEMO DATA]",
        "provision": "Rule 7(a) — Cryptographic Protection & Access Control",
        "exact_text": (
            "[SYNTHETIC DEMO DATA] Data controllers must encrypt sensitive personal and "
            "transaction datasets at rest using industry-standard authenticated encryption and "
            "enforce role-based access controls with logged authorization events."
        ),
        "topic": "security",
        "effective_date": "2025-03-01",
        "source_url": "",
    },
    {
        "source_id": "SYN-BOR-001",
        "jurisdiction": "Boreal Federation (SYNTHETIC DEMO)",
        "law_name": "Boreal Supervisory Audit & Oversight Code [SYNTHETIC DEMO DATA]",
        "provision": "Article 9(3) — Mandatory Overseas Audit Access",
        "exact_text": (
            "[SYNTHETIC DEMO DATA] Any service provider offering financial or identity-enabled "
            "software to residents of the Boreal Federation must grant Boreal supervisory "
            "auditors direct remote read access and downloadable unredacted audit snapshots of "
            "relevant transaction and identity logs within 72 hours of a formal inspection "
            "notice, regardless of server location."
        ),
        "topic": "audit_access",
        "effective_date": "2024-11-01",
        "source_url": "",
    },
    {
        "source_id": "SYN-BOR-002",
        "jurisdiction": "Boreal Federation (SYNTHETIC DEMO)",
        "law_name": "Boreal Financial Integrity & Recordkeeping Act [SYNTHETIC DEMO DATA]",
        "provision": "Section 22(1) — Mandatory Five-Year Log Retention",
        "exact_text": (
            "[SYNTHETIC DEMO DATA] Service providers shall retain immutable billing ledgers, "
            "fraud-audit logs, and consent-verification receipts for a minimum period of five (5) "
            "years from account closure and are prohibited from purging or destroying those "
            "records prior to expiration of the retention window."
        ),
        "topic": "deletion",
        "effective_date": "2024-06-01",
        "source_url": "",
    },
    {
        "source_id": "SYN-BOR-003",
        "jurisdiction": "Boreal Federation (SYNTHETIC DEMO)",
        "law_name": "Boreal Supervisory Audit & Oversight Code [SYNTHETIC DEMO DATA]",
        "provision": "Article 12(1) — Cross-Border Regulatory Reporting",
        "exact_text": (
            "[SYNTHETIC DEMO DATA] Entities operating across borders must transmit quarterly "
            "compliance summaries and requested investigative datasets to the Boreal Financial "
            "Oversight Authority; localization rules in foreign territories do not excuse failure "
            "to produce mandated audit evidence."
        ),
        "topic": "cross_border_transfers",
        "effective_date": "2024-11-01",
        "source_url": "",
    },
    {
        "source_id": "SYN-BOR-004",
        "jurisdiction": "Boreal Federation (SYNTHETIC DEMO)",
        "law_name": "Boreal Cyber Hygiene Directive [SYNTHETIC DEMO DATA]",
        "provision": "Clause 4(2) — Encryption & Immutable Audit Trails",
        "exact_text": (
            "[SYNTHETIC DEMO DATA] Regulated software systems shall protect stored personal and "
            "financial records with strong encryption at rest and in transit, and maintain "
            "tamper-evident access logs for all administrative queries."
        ),
        "topic": "security",
        "effective_date": "2025-02-01",
        "source_url": "",
    },
    {
        "source_id": "SYN-CAL-001",
        "jurisdiction": "Caldera Union (SYNTHETIC DEMO)",
        "law_name": "Caldera Individual Data Autonomy & Erasure Act [SYNTHETIC DEMO DATA]",
        "provision": "Article 17(1) — Mandatory Right to Erasure",
        "exact_text": (
            "[SYNTHETIC DEMO DATA] Data subjects have a mandatory right to request immediate "
            "erasure of their personal profile data, behavioral logs, and historical account "
            "records. Controllers must permanently delete all such personal data without undue "
            "delay and within 30 calendar days, except strictly to the extent necessary to comply "
            "with a binding statutory obligation applicable in the Caldera Union."
        ),
        "topic": "deletion",
        "effective_date": "2025-04-01",
        "source_url": "",
    },
    {
        "source_id": "SYN-CAL-002",
        "jurisdiction": "Caldera Union (SYNTHETIC DEMO)",
        "law_name": "Caldera Individual Data Autonomy & Erasure Act [SYNTHETIC DEMO DATA]",
        "provision": "Article 7(2) — Explicit Affirmative Consent",
        "exact_text": (
            "[SYNTHETIC DEMO DATA] Processing of personal data for analytics, cross-border "
            "synchronization, or secondary audit profiling requires prior, explicit, opt-in "
            "consent from the user, and users have the right to withdraw consent at any time "
            "with effect as simple as granting it."
        ),
        "topic": "consent",
        "effective_date": "2025-04-01",
        "source_url": "",
    },
    {
        "source_id": "SYN-CAL-003",
        "jurisdiction": "Caldera Union (SYNTHETIC DEMO)",
        "law_name": "Caldera Individual Data Autonomy & Erasure Act [SYNTHETIC DEMO DATA]",
        "provision": "Article 5(1) — Data Minimization & Storage Limitation",
        "exact_text": (
            "[SYNTHETIC DEMO DATA] Personal data shall be limited to what is strictly necessary "
            "for the stated purpose and must not be stored in identifiable form longer than "
            "needed for active service delivery unless an explicit statutory exception applies."
        ),
        "topic": "data_storage",
        "effective_date": "2025-04-01",
        "source_url": "",
    },
]

DEMO_SCENARIOS: Dict[str, Dict[str, Any]] = {
    "scenario_1": {
        "label": "Demo 1: Local Storage & Overseas Audit Access (SYNTHETIC)",
        "feature": (
            "Store customer identity verification records and primary transaction logs "
            "exclusively on domestic servers located in Aurelia, while granting our compliance "
            "team and external regulators in Boreal Federation direct remote read access and "
            "downloadable unredacted audit snapshots within 72 hours."
        ),
        "jurisdictions": ["Aurelia (SYNTHETIC DEMO)", "Boreal Federation (SYNTHETIC DEMO)"],
        "topics": ["data_storage", "cross_border_transfers", "audit_access", "security"],
    },
    "scenario_2": {
        "label": "Demo 2: Data Deletion Request vs. Retention (SYNTHETIC)",
        "feature": (
            "Implement an automated self-service 'Delete Account & All Data' endpoint that "
            "permanently purges all user profile records, behavioral logs, consent-verification "
            "receipts, and billing transaction ledgers across all global databases within 24 hours "
            "of a user erasure request."
        ),
        "jurisdictions": ["Caldera Union (SYNTHETIC DEMO)", "Boreal Federation (SYNTHETIC DEMO)"],
        "topics": ["deletion", "consent", "data_storage", "audit_access"],
    },
    "scenario_3": {
        "label": "Demo 3: Insufficient Evidence Check (SYNTHETIC)",
        "feature": (
            "Introduce biometric voiceprint consent verification for customer support calls "
            "between Aurelia and Boreal Federation."
        ),
        "jurisdictions": ["Aurelia (SYNTHETIC DEMO)", "Boreal Federation (SYNTHETIC DEMO)"],
        "topics": ["consent"],
    },
}

SAMPLE_AMENDMENT_PRESET = {
    "source_id": "SYN-AMD-2026-01",
    "jurisdiction": "Caldera Union (SYNTHETIC DEMO)",
    "law_name": "Caldera Cross-Border Audit Harmonization Amendment [SYNTHETIC DEMO DATA]",
    "provision": "Section 17(4)(b) — Mutual Financial Retention Carve-Out",
    "exact_text": (
        "[SYNTHETIC DEMO DATA] Notwithstanding Article 17(1), controllers shall retain "
        "anonymized billing ledger hashes and fraud-audit logs for five (5) years where "
        "required by an accredited international financial oversight regime, provided all "
        "directly identifying user profile fields are permanently deleted within 30 days."
    ),
    "topic": "deletion",
    "effective_date": "2026-05-01",
    "source_url": "",
}


@dataclass
class CorpusRecord:
    """Normalized corpus provision with verbatim source text preserved."""
    source_id: str
    jurisdiction: str
    law_name: str
    provision: str
    exact_text: str
    topic: str
    effective_date: str
    source_url: str = ""
    origin: str = "SYNTHETIC DEMO DATA"
    is_amended: bool = False
    relevance_score: float = 0.0
    match_reasons: List[str] = field(default_factory=list)


@dataclass
class ProvisionSignals:
    """Transparent lexical & deontic signals extracted from a provision."""
    mandates: List[str] = field(default_factory=list)
    prohibitions: List[str] = field(default_factory=list)
    mandatory_rights: List[str] = field(default_factory=list)
    exceptions: List[str] = field(default_factory=list)
    axes: Dict[str, List[str]] = field(default_factory=dict)


@dataclass
class ConflictFinding:
    """Explainable pairwise cross-jurisdictional comparison result."""
    finding_id: str
    classification: str
    rule_id: str
    rule_name: str
    record_a: CorpusRecord
    record_b: CorpusRecord
    excerpt_a: str
    excerpt_b: str
    interaction_rationale: str
    confidence_status: str
    unresolved_questions: List[str]
    mandatory_rights_involved: List[str] = field(default_factory=list)


@dataclass
class EngineeringControl:
    """Suggested technical control explicitly marked as needing legal review."""
    control_id: str
    category: str
    title: str
    description: str
    triggered_by: List[str]
    validation_status: str = "Engineering Option — Requires Legal Validation"


@dataclass
class AnalysisResult:
    """Complete output of a single LexForge analysis run."""
    timestamp_utc: str
    feature_description: str
    selected_jurisdictions: List[str]
    selected_topics: List[str]
    corpus_mode_label: str
    total_corpus_records: int
    retrieved_records: List[CorpusRecord]
    signals_by_id: Dict[str, ProvisionSignals]
    missing_jurisdictions: List[str]
    insufficient_evidence: bool
    insufficiency_reason: str
    mandatory_rights_summary: List[Dict[str, str]]
    conflicts: List[ConflictFinding]
    recommendations: List[EngineeringControl]
    limitations: List[str]


def inject_custom_css() -> None:
    """Apply dark-navy legal-tech theme styling with WCAG AA contrast and keyboard focus."""
    st.markdown(
        """
        <style>
        [data-testid="stAppViewContainer"] { background-color: #070B14; color: #E2E8F0; font-family: 'Inter', 'Segoe UI', system-ui, sans-serif; }
        [data-testid="stHeader"] { background-color: rgba(7, 11, 20, 0.92); backdrop-filter: blur(8px); }
        [data-testid="stSidebar"] { background-color: #0B1120; border-right: 1px solid #334155; }
        h1, h2, h3, h4 { color: #F8FAFC !important; letter-spacing: -0.015em; }
        p, li, label, .stMarkdown, [data-testid="stCaptionContainer"] p { color: #E2E8F0; }
        code { background-color: #1E293B; color: #F1F5F9; padding: 2px 5px; border-radius: 4px; }
        .stTextArea textarea, .stTextInput input, .stSelectbox div[data-baseweb="select"],
        .stMultiSelect div[data-baseweb="select"] {
            background-color: #0F172A !important; color: #F8FAFC !important;
            border-color: #475569 !important; border-radius: 8px !important;
        }
        .stButton > button, .stDownloadButton > button {
            background-color: #1E293B; color: #F8FAFC; border: 1px solid #475569;
            border-radius: 8px; font-weight: 500; transition: all 0.15s ease;
        }
        .stButton > button:hover, .stDownloadButton > button:hover {
            border-color: #93C5FD; color: #FFFFFF; background-color: #273449;
        }
        .stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
            background: linear-gradient(135deg, #1D4ED8 0%, #4338CA 100%);
            border: 1px solid #60A5FA; color: #FFFFFF; font-weight: 600;
        }
        .stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover {
            background: linear-gradient(135deg, #1E40AF 0%, #3730A3 100%);
            border-color: #BFDBFE;
        }
        .stButton > button:focus-visible, .stDownloadButton > button:focus-visible,
        button:focus-visible, a:focus-visible, summary:focus-visible,
        .stTextArea textarea:focus-visible, .stTextInput input:focus-visible,
        .stSelectbox div[data-baseweb="select"]:focus-within,
        .stMultiSelect div[data-baseweb="select"]:focus-within,
        .stCheckbox input:focus-visible + div,
        [data-testid="stFileUploader"] section:focus-within,
        [data-testid="stFileUploader"] button:focus-visible,
        .stTabs [data-baseweb="tab"]:focus-visible {
            outline: 3px solid #93C5FD !important;
            outline-offset: 2px !important;
            box-shadow: 0 0 0 4px rgba(147, 197, 253, 0.35) !important;
        }
        .stTabs [data-baseweb="tab-list"] {
            gap: 6px; background-color: #0B1120; padding: 6px;
            border-radius: 10px; border: 1px solid #334155;
        }
        .stTabs [data-baseweb="tab"] { border-radius: 7px; color: #CBD5E1; font-weight: 500; padding: 8px 16px; }
        .stTabs [aria-selected="true"] {
            background-color: #1E293B !important; color: #FFFFFF !important;
            border-bottom: 2px solid #93C5FD !important;
        }
        [data-testid="stMetric"] {
            background-color: #0F172A; border: 1px solid #334155;
            border-radius: 10px; padding: 14px 16px;
        }
        [data-testid="stMetricLabel"] { color: #CBD5E1 !important; font-size: 0.85rem !important; }
        [data-testid="stMetricValue"] { color: #FFFFFF !important; }
        .lf-hero {
            background: linear-gradient(135deg, #0F172A 0%, #131C38 60%, #1A1635 100%);
            border: 1px solid #334155; border-radius: 14px; padding: 20px 24px; margin-bottom: 14px;
        }
        .lf-brand-title { font-size: 1.75rem; font-weight: 700; color: #FFFFFF; margin: 0; }
        .lf-brand-sub { color: #CBD5E1; font-size: 0.96rem; margin: 4px 0 0 0; }
        .lf-disclaimer {
            background-color: #1F1A0E; border: 1px solid #F59E0B;
            border-left: 4px solid #F59E0B; border-radius: 8px; padding: 11px 16px;
            color: #FEF3C7; font-size: 0.90rem; font-weight: 500; margin-bottom: 16px;
        }
        .lf-card {
            background-color: #0F172A; border: 1px solid #334155; color: #E2E8F0;
            border-radius: 12px; padding: 16px 18px; margin-bottom: 12px;
        }
        .lf-quote {
            background-color: #090E1A; border-left: 3px solid #818CF8; padding: 10px 14px;
            border-radius: 6px; color: #F1F5F9; font-family: 'Georgia', serif;
            font-size: 0.92rem; line-height: 1.5; margin: 8px 0;
        }
        .lf-badge {
            display: inline-block; padding: 3px 10px; border-radius: 999px;
            font-size: 0.78rem; font-weight: 600; margin: 0 6px 4px 0;
        }
        .lf-badge-direct { background-color: #3B151A; color: #FECACA; border: 1px solid #F87171; }
        .lf-badge-tension { background-color: #33240B; color: #FDE68A; border: 1px solid #FBBF24; }
        .lf-badge-none { background-color: #0B2E24; color: #A7F3D0; border: 1px solid #34D399; }
        .lf-badge-right { background-color: #231942; color: #EDE9FE; border: 1px solid #A78BFA; }
        .lf-badge-synth { background-color: #0C293D; color: #BAE6FD; border: 1px solid #38BDF8; }
        .lf-badge-primary { background-color: #122645; color: #BFDBFE; border: 1px solid #60A5FA; }
        .lf-badge-amend { background-color: #3B132B; color: #FBCFE8; border: 1px solid #F472B6; }
        .lf-muted { color: #CBD5E1; font-size: 0.85rem; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def classification_badge_html(classification: str) -> str:
    safe_label = html.escape(classification)
    if classification == "Direct Contradiction":
        return f'<span class="lf-badge lf-badge-direct"><span aria-hidden="true">⛔</span> {safe_label}</span>'
    if classification == "Potential Operational Tension":
        return f'<span class="lf-badge lf-badge-tension"><span aria-hidden="true">⚠️</span> {safe_label}</span>'
    return f'<span class="lf-badge lf-badge-none"><span aria-hidden="true">✅</span> {safe_label}</span>'


def origin_badge_html(record: CorpusRecord) -> str:
    badges = []
    if record.is_amended:
        badges.append('<span class="lf-badge lf-badge-amend">SIMULATED AMENDMENT</span>')
    if "SYNTHETIC" in record.origin.upper() or "SYNTHETIC DEMO DATA" in record.exact_text:
        badges.append('<span class="lf-badge lf-badge-synth">SYNTHETIC DEMO DATA</span>')
    else:
        badges.append('<span class="lf-badge lf-badge-primary">SUPPLIED CORPUS</span>')
    return "".join(badges)


def normalize_topic(raw_topic: str) -> str:
    cleaned = raw_topic.strip().lower().replace("-", "_").replace(" ", "_")
    alias_map = {
        "data_residency": "data_storage",
        "localization": "data_storage",
        "storage": "data_storage",
        "cross_border": "cross_border_transfers",
        "cross_border_transfer": "cross_border_transfers",
        "transfers": "cross_border_transfers",
        "erasure": "deletion",
        "retention": "deletion",
        "audit": "audit_access",
        "regulatory_access": "audit_access",
        "encryption": "security",
    }
    return alias_map.get(cleaned, cleaned)


def validate_and_build_records(
    raw_items: List[Dict[str, Any]], origin_label: str
) -> Tuple[List[CorpusRecord], List[str]]:
    """Validate schema and preserve `exact_text` strictly verbatim."""
    records: List[CorpusRecord] = []
    errors: List[str] = []
    if not isinstance(raw_items, list) or not raw_items:
        return [], ["Uploaded corpus must contain a non-empty list of provision records."]

    for idx, item in enumerate(raw_items, start=1):
        if not isinstance(item, dict):
            errors.append(f"Row {idx}: Expected a JSON object / CSV row dictionary.")
            continue
        missing = [
            f for f in REQUIRED_CORPUS_FIELDS
            if item.get(f) is None or (isinstance(item.get(f), str) and item.get(f).strip() == "")
        ]
        if missing:
            errors.append(
                f"Row {idx} (source_id={item.get('source_id', 'UNKNOWN')}): "
                f"Missing required field(s): {', '.join(missing)}"
            )
            continue

        exact_text_raw = item["exact_text"]
        if not isinstance(exact_text_raw, str):
            exact_text_raw = str(exact_text_raw)
        url_val = "" if item.get("source_url") is None else str(item.get("source_url")).strip()

        records.append(
            CorpusRecord(
                source_id=str(item["source_id"]).strip(),
                jurisdiction=str(item["jurisdiction"]).strip(),
                law_name=str(item["law_name"]).strip(),
                provision=str(item["provision"]).strip(),
                exact_text=exact_text_raw,
                topic=normalize_topic(str(item["topic"])),
                effective_date=str(item["effective_date"]).strip(),
                source_url=url_val,
                origin=origin_label,
                is_amended=bool(item.get("is_amended", False)),
            )
        )
    return records, errors


def parse_uploaded_corpus(filename: str, file_bytes: bytes) -> Tuple[List[CorpusRecord], List[str]]:
    """Parse uploaded JSON or CSV corpus with validation errors."""
    lower_name = filename.lower()
    try:
        decoded = file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            decoded = file_bytes.decode("latin-1")
        except UnicodeDecodeError:
            return [], ["Could not decode file. Please upload a UTF-8 JSON or CSV file."]

    if lower_name.endswith(".json"):
        try:
            parsed = json.loads(decoded)
        except json.JSONDecodeError as exc:
            return [], [f"Invalid JSON syntax at line {exc.lineno}, column {exc.colno}: {exc.msg}"]
        if isinstance(parsed, dict):
            for key in ("records", "provisions", "corpus", "data", "items"):
                if key in parsed and isinstance(parsed[key], list):
                    parsed = parsed[key]
                    break
            else:
                return [], [
                    "JSON root object must be an array or contain a list under "
                    "'records', 'provisions', 'corpus', or 'data'."
                ]
        if not isinstance(parsed, list):
            return [], ["JSON file must contain a list of provision objects."]
        return validate_and_build_records(parsed, origin_label=f"Uploaded JSON ({filename})")

    if lower_name.endswith(".csv"):
        reader = csv.DictReader(io.StringIO(decoded))
        if not reader.fieldnames:
            return [], ["CSV file appears empty or is missing a header row."]
        headers = {h.strip() for h in reader.fieldnames if h}
        missing_cols = [f for f in REQUIRED_CORPUS_FIELDS if f not in headers]
        if missing_cols:
            return [], [
                f"CSV header missing required column(s): {', '.join(missing_cols)}. "
                f"Required: {', '.join(REQUIRED_CORPUS_FIELDS)} (optional: source_url)."
            ]
        rows = [{(k.strip() if k else ""): (v if v is not None else "") for k, v in row.items()} for row in reader]
        return validate_and_build_records(rows, origin_label=f"Uploaded CSV ({filename})")

    return [], ["Unsupported file format. Please upload a .json or .csv file."]


def build_synthetic_demo_records() -> List[CorpusRecord]:
    recs, _ = validate_and_build_records(SYNTHETIC_DEMO_CORPUS, origin_label="SYNTHETIC DEMO DATA")
    return recs


STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "within", "all",
    "any", "are", "was", "were", "have", "has", "will", "shall", "must", "may",
    "can", "not", "only", "their", "such", "under", "about", "our", "your",
    "they", "them", "been", "being", "than", "then", "also", "when", "where",
}


def tokenize_text(text: str) -> List[str]:
    return [t for t in re.findall(r"[a-z0-9]{3,}", text.lower()) if t not in STOPWORDS]


def search_corpus(
    corpus: List[CorpusRecord],
    feature_description: str,
    selected_jurisdictions: List[str],
    selected_topics: List[str],
    keyword_query: str = "",
) -> List[CorpusRecord]:
    """Deterministic search over active corpus preserving exact_text verbatim."""
    query_tokens = set(tokenize_text(feature_description))
    if keyword_query.strip():
        query_tokens |= set(tokenize_text(keyword_query))

    retrieved: List[CorpusRecord] = []
    for rec in corpus:
        if selected_jurisdictions and rec.jurisdiction not in selected_jurisdictions:
            continue
        reasons: List[str] = []
        score = 0.0
        if selected_topics and rec.topic in selected_topics:
            score += 3.0
            reasons.append(f"Selected topic match ({rec.topic})")

        rec_tokens = set(tokenize_text(f"{rec.law_name} {rec.provision} {rec.exact_text}"))
        direct_overlap = sorted(query_tokens & rec_tokens)
        if direct_overlap:
            score += min(len(direct_overlap) * 0.75, 5.0)
            reasons.append("Feature keyword overlap: " + ", ".join(direct_overlap[:6]))

        if not selected_topics or rec.topic in selected_topics or len(direct_overlap) >= 3:
            if keyword_query.strip():
                manual_tokens = set(tokenize_text(keyword_query))
                manual_overlap = sorted(manual_tokens & rec_tokens)
                if not manual_overlap and keyword_query.lower().strip() not in rec.exact_text.lower():
                    continue
                if manual_overlap:
                    score += 2.0
                    reasons.append("Search filter match: " + ", ".join(manual_overlap[:5]))

            if score >= 3.0 or (not selected_topics and score > 0):
                retrieved.append(
                    CorpusRecord(
                        source_id=rec.source_id, jurisdiction=rec.jurisdiction,
                        law_name=rec.law_name, provision=rec.provision,
                        exact_text=rec.exact_text, topic=rec.topic,
                        effective_date=rec.effective_date, source_url=rec.source_url,
                        origin=rec.origin, is_amended=rec.is_amended,
                        relevance_score=round(score, 2), match_reasons=reasons,
                    )
                )
    retrieved.sort(key=lambda r: (-r.relevance_score, r.jurisdiction, r.source_id))
    return retrieved


MANDATE_PATTERNS = [
    r"\bshall\b(?!\s+not)", r"\bmust\b(?!\s+not)", r"\brequired\s+to\b",
    r"\bmandatory\b", r"\bobligated\s+to\b",
    r"\bwithin\s+\d+\s+(?:hours?|days?|calendar\s+days?)\b", r"\bminimum\s+period\b",
]
PROHIBITION_PATTERNS = [
    r"\bprohibited\b", r"\bshall\s+not\b", r"\bmust\s+not\b", r"\bforbidden\b",
    r"\bmay\s+not\b", r"\bcannot\b", r"\brestricted\s+from\b", r"\bnot\s+excuse\b",
]
MANDATORY_RIGHT_PATTERNS = [
    r"\bmandatory\s+right\b",
    r"\bright\s+to\s+(?:request\s+)?(?:immediate\s+)?(?:erasure|deletion|withdraw|access|portability|object)\b",
    r"\bdata\s+subjects?\s+(?:have|has)\s+(?:a|the)\s+(?:mandatory\s+)?right\b",
    r"\busers?\s+(?:have|has)\s+(?:a|the)\s+right\b",
    r"\bwithdraw\s+consent\s+at\s+any\s+time\b",
]
EXCEPTION_PATTERNS = [
    r"\bunless\b", r"\bexcept\b", r"\bsubject\s+to\b", r"\bprovided\s+(?:that|all)\b",
    r"\bnotwithstanding\b", r"\bexemption\b", r"\bcarve[- ]out\b", r"\banonymized\b",
]

OPERATIONAL_AXIS_PATTERNS: Dict[str, List[str]] = {
    "residency_local_only": [
        r"\bexclusively\s+on\s+(?:physical\s+)?servers\s+located\s+within\b",
        r"\bwithin\s+the\s+territory\b", r"\bdomestic\s+infrastructure\b",
        r"\bdomestic\s+servers?\b", r"\blocal\s+storage\b", r"\bmust\s+not\s+transmit\b",
        r"\bcross[- ]border\s+transfer.*?\bprohibited\b", r"\bunredacted\s+remote\s+inspection\b",
    ],
    "cross_border_access_required": [
        r"\bdirect\s+remote\s+read\s+access\b", r"\boverseas\s+audit\b",
        r"\bregardless\s+of\s+server\s+location\b", r"\btransmit\s+.*?\bto\s+the\b",
        r"\bunredacted\s+audit\s+snapshots?\b", r"\brequested\s+investigative\s+datasets?\b",
        r"\bdo\s+not\s+excuse\s+failure\s+to\s+produce\b",
    ],
    "mandatory_erasure_minimization": [
        r"\bpermanently\s+delete\b", r"\bimmediate\s+erasure\b",
        r"\bright\s+to\s+(?:request\s+)?(?:immediate\s+)?erasure\b",
        r"\bnot\s+be\s+stored\s+in\s+identifiable\s+form\s+longer\b",
        r"\bpurge\b", r"\bdata\s+minimization\b",
    ],
    "mandatory_retention": [
        r"\bretain\s+immutable\b",
        r"\bretain\s+.*?\bfor\s+(?:a\s+minimum\s+period\s+of\s+)?\w+\s*(?:\(\d+\))?\s*years?\b",
        r"\bprohibited\s+from\s+purging\b", r"\bdestroying\s+those\s+records\b",
        r"\bprior\s+to\s+expiration\s+of\s+the\s+retention\b", r"\bfive\s*\(5\)\s*years?\b",
    ],
    "strict_opt_in_consent": [
        r"\bexplicit,?\s+opt[- ]in\s+consent\b", r"\bprior,?\s+explicit\b",
        r"\bwithdraw\s+consent\b", r"\brequires\s+prior\b",
    ],
    "mandatory_unconsented_processing": [
        r"\bwithout\s+user\s+consent\b", r"\bregardless\s+of\s+consent\b",
        r"\bno\s+opt[- ]out\b", r"\bmandatory\s+collection\b",
    ],
    "security_controls_aligned": [
        r"\bencrypt\b", r"\bencryption\s+at\s+rest\b", r"\brole[- ]based\s+access\b",
        r"\btamper[- ]evident\s+access\s+logs\b", r"\blogged\s+authorization\b",
    ],
}


def _find_matches(patterns: List[str], text: str) -> List[str]:
    hits: List[str] = []
    for pat in patterns:
        for m in re.finditer(pat, text, flags=re.IGNORECASE):
            snippet = m.group(0).strip()
            if snippet and snippet.lower() not in {h.lower() for h in hits}:
                hits.append(snippet)
    return hits


def extract_provision_signals(record: CorpusRecord) -> ProvisionSignals:
    txt = record.exact_text
    axes = {
        name: matched
        for name, terms in OPERATIONAL_AXIS_PATTERNS.items()
        if (matched := _find_matches(terms, txt))
    }
    return ProvisionSignals(
        mandates=_find_matches(MANDATE_PATTERNS, txt),
        prohibitions=_find_matches(PROHIBITION_PATTERNS, txt),
        mandatory_rights=_find_matches(MANDATORY_RIGHT_PATTERNS, txt),
        exceptions=_find_matches(EXCEPTION_PATTERNS, txt),
        axes=axes,
    )


def feature_engages_axis(feature_text: str, topics: List[str], axis_pair: str) -> bool:
    low = feature_text.lower()
    if axis_pair == "residency_vs_cross_border":
        return bool(set(topics) & {"data_storage", "cross_border_transfers", "audit_access"}) and any(
            w in low for w in ("server", "domestic", "local", "store", "remote", "overseas", "audit", "cross-border", "region", "transfer", "read access", "snapshot")
        )
    if axis_pair == "erasure_vs_retention":
        return bool(set(topics) & {"deletion", "data_storage", "audit_access"}) and any(
            w in low for w in ("delete", "deletion", "erase", "erasure", "purge", "retain", "retention", "ledger", "billing", "receipt", "account", "log")
        )
    if axis_pair == "consent_vs_mandatory":
        return bool(set(topics) & {"consent", "audit_access"}) and any(
            w in low for w in ("consent", "opt-in", "opt-out", "analytics", "profiling", "audit", "sync", "synchronization", "receipt", "biometric")
        )
    return True


def _has_domestic_only_carveout(text: str) -> bool:
    low = text.lower()
    return (
        "except strictly to the extent necessary to comply with a binding statutory obligation applicable in" in low
        or "explicit domestic regulatory exemption" in low
    )


def evaluate_pair(
    rec_a: CorpusRecord, sig_a: ProvisionSignals,
    rec_b: CorpusRecord, sig_b: ProvisionSignals,
    feature_text: str, selected_topics: List[str], finding_idx: int,
) -> Optional[ConflictFinding]:
    """Compare two provisions from DIFFERENT jurisdictions using explainable rules."""
    if rec_a.jurisdiction == rec_b.jurisdiction:
        return None

    rights_notes = []
    if sig_a.mandatory_rights:
        rights_notes.append(f"{rec_a.source_id} ({rec_a.jurisdiction}): {', '.join(sig_a.mandatory_rights)}")
    if sig_b.mandatory_rights:
        rights_notes.append(f"{rec_b.source_id} ({rec_b.jurisdiction}): {', '.join(sig_b.mandatory_rights)}")

    # RULE-01: Residency / Transfer Restriction vs. Cross-Border Audit Mandate
    a_local, b_cross = "residency_local_only" in sig_a.axes, "cross_border_access_required" in sig_b.axes
    b_local, a_cross = "residency_local_only" in sig_b.axes, "cross_border_access_required" in sig_a.axes
    if (a_local and b_cross) or (b_local and a_cross):
        local_rec, local_sig = (rec_a, sig_a) if a_local else (rec_b, sig_b)
        cross_rec, cross_sig = (rec_b, sig_b) if a_local else (rec_a, sig_a)
        if feature_engages_axis(feature_text, selected_topics, "residency_vs_cross_border"):
            explicit_override = any(p in cross_rec.exact_text.lower() for p in ("regardless of server location", "do not excuse", "unredacted"))
            anonymization_path = "anonymized" in local_rec.exact_text.lower()
            unredacted_demand = "unredacted" in cross_rec.exact_text.lower()
            if explicit_override and unredacted_demand and "unredacted" in local_rec.exact_text.lower():
                classification = "Direct Contradiction"
                confidence = "High Rule Signal — Explicit ban on unredacted remote inspection directly clashes with mandatory unredacted remote access regardless of server location."
            elif explicit_override and not anonymization_path:
                classification = "Direct Contradiction"
                confidence = "High Rule Signal — Foreign localization carve-out is explicitly rejected by the oversight mandate."
            elif local_sig.exceptions or anonymization_path:
                classification = "Potential Operational Tension"
                confidence = f"Moderate Rule Signal — Conditional gate detected ({'; '.join(local_sig.exceptions[:3])}). Resolution depends on adequacy, written exemption, or redaction."
            else:
                classification = "Direct Contradiction"
                confidence = "High Rule Signal — Opposing hard obligations without detected carve-out."

            return ConflictFinding(
                finding_id=f"CONF-{finding_idx:03d}", classification=classification,
                rule_id="RULE-01", rule_name="Data Residency Restriction vs. Cross-Border Audit Mandate",
                record_a=local_rec, record_b=cross_rec,
                excerpt_a=local_rec.exact_text, excerpt_b=cross_rec.exact_text,
                interaction_rationale=(
                    f"{local_rec.jurisdiction} ({local_rec.source_id}) restricts cross-border movement or remote unredacted inspection "
                    f"(signals: {', '.join(local_sig.axes['residency_local_only'][:3])}), whereas {cross_rec.jurisdiction} ({cross_rec.source_id}) "
                    f"requires overseas audit access/production (signals: {', '.join(cross_sig.axes['cross_border_access_required'][:3])})."
                ),
                confidence_status=confidence,
                unresolved_questions=[
                    f"Does read-only remote access from {cross_rec.jurisdiction} constitute a prohibited transfer/inspection under {local_rec.source_id}?",
                    f"Can a written regulatory exemption or adequacy determination be obtained in {local_rec.jurisdiction}?",
                    f"Would redacted or aggregated views satisfy {cross_rec.source_id}, or are unredacted PII fields mandatory?",
                ],
                mandatory_rights_involved=rights_notes,
            )

    # RULE-02: Mandatory Erasure / Minimization vs. Statutory Retention Mandate
    a_erase, b_retain = "mandatory_erasure_minimization" in sig_a.axes, "mandatory_retention" in sig_b.axes
    b_erase, a_retain = "mandatory_erasure_minimization" in sig_b.axes, "mandatory_retention" in sig_a.axes
    if (a_erase and b_retain) or (b_erase and a_retain):
        erase_rec, erase_sig = (rec_a, sig_a) if a_erase else (rec_b, sig_b)
        retain_rec, retain_sig = (rec_b, sig_b) if a_erase else (rec_a, sig_a)
        if feature_engages_axis(feature_text, selected_topics, "erasure_vs_retention"):
            domestic_only = _has_domestic_only_carveout(erase_rec.exact_text)
            cross_carveout = bool(erase_sig.exceptions) and not domestic_only and any(
                k in erase_rec.exact_text.lower() for k in ("international", "anonymized", "statutory exception")
            )
            if cross_carveout:
                classification = "Potential Operational Tension"
                confidence = f"Moderate Rule Signal — Erasure/minimization includes an exception or anonymization pathway ({'; '.join(erase_sig.exceptions[:3])})."
            elif domestic_only:
                classification = "Potential Operational Tension"
                confidence = f"High-Tension Rule Signal — Erasure carve-out references ONLY {erase_rec.jurisdiction} law and may not cover {retain_rec.jurisdiction} retention mandates. Mandatory erasure rights cannot be silently waived."
            else:
                classification = "Direct Contradiction"
                confidence = "High Rule Signal — Unconditional deletion mandate clashes with explicit prohibition on purging retained records."

            return ConflictFinding(
                finding_id=f"CONF-{finding_idx:03d}", classification=classification,
                rule_id="RULE-02", rule_name="Mandatory Erasure / Minimization vs. Statutory Retention Mandate",
                record_a=erase_rec, record_b=retain_rec,
                excerpt_a=erase_rec.exact_text, excerpt_b=retain_rec.exact_text,
                interaction_rationale=(
                    f"{erase_rec.jurisdiction} ({erase_rec.source_id}) mandates deletion/minimization "
                    f"(signals: {', '.join(erase_sig.axes['mandatory_erasure_minimization'][:3])}), while {retain_rec.jurisdiction} ({retain_rec.source_id}) "
                    f"requires multi-year retention and prohibits purging (signals: {', '.join(retain_sig.axes['mandatory_retention'][:3])})."
                ),
                confidence_status=confidence,
                unresolved_questions=[
                    f"Which tables (profile PII vs. billing ledgers vs. consent receipts) fall under {retain_rec.source_id} vs. {erase_rec.source_id}?",
                    f"Does irreversible anonymization satisfy permanent deletion under {erase_rec.source_id} while preserving auditability for {retain_rec.source_id}?",
                    f"Does {erase_rec.jurisdiction} recognize foreign statutory retention obligations in {retain_rec.jurisdiction}?",
                ],
                mandatory_rights_involved=rights_notes,
            )

    # RULE-03: Strict Opt-In Consent vs. Mandatory / Unconsented Processing
    a_optin = "strict_opt_in_consent" in sig_a.axes
    b_unconsented = "mandatory_unconsented_processing" in sig_b.axes or ("cross_border_access_required" in sig_b.axes and "cross-border" in rec_a.exact_text.lower())
    b_optin = "strict_opt_in_consent" in sig_b.axes
    a_unconsented = "mandatory_unconsented_processing" in sig_a.axes or ("cross_border_access_required" in sig_a.axes and "cross-border" in rec_b.exact_text.lower())
    if (a_optin and b_unconsented) or (b_optin and a_unconsented):
        consent_rec = rec_a if a_optin else rec_b
        other_rec = rec_b if a_optin else rec_a
        if feature_engages_axis(feature_text, selected_topics, "consent_vs_mandatory"):
            is_hard = "mandatory_unconsented_processing" in (sig_b.axes if a_optin else sig_a.axes)
            return ConflictFinding(
                finding_id=f"CONF-{finding_idx:03d}",
                classification="Direct Contradiction" if is_hard else "Potential Operational Tension",
                rule_id="RULE-03", rule_name="Opt-In Consent & Withdrawal Right vs. Mandatory Processing",
                record_a=consent_rec, record_b=other_rec,
                excerpt_a=consent_rec.exact_text, excerpt_b=other_rec.exact_text,
                interaction_rationale=(
                    f"{consent_rec.jurisdiction} ({consent_rec.source_id}) requires prior opt-in consent and grants a withdrawal right, "
                    f"whereas {other_rec.jurisdiction} ({other_rec.source_id}) mandates processing or regulatory transmission."
                ),
                confidence_status="High Rule Signal — Opt-in right clashes with unconsented mandate." if is_hard else "Moderate Rule Signal — Consent withdrawal right may interact with mandatory supervisory reporting.",
                unresolved_questions=[
                    f"Is supervisory/compliance reporting exempt from consent under {consent_rec.source_id}?",
                    "How should withdrawal of consent be handled when an active audit or retention window is open?",
                ],
                mandatory_rights_involved=rights_notes,
            )

    # RULE-04: Aligned Security Controls
    if "security_controls_aligned" in sig_a.axes and "security_controls_aligned" in sig_b.axes:
        return ConflictFinding(
            finding_id=f"CONF-{finding_idx:03d}", classification="No Detected Conflict",
            rule_id="RULE-04", rule_name="Aligned Security & Cryptographic Safeguards",
            record_a=rec_a, record_b=rec_b,
            excerpt_a=rec_a.exact_text, excerpt_b=rec_b.exact_text,
            interaction_rationale=(
                f"Both {rec_a.jurisdiction} ({rec_a.source_id}) and {rec_b.jurisdiction} ({rec_b.source_id}) "
                f"require compatible safeguards (encryption at rest, access controls, audit logging)."
            ),
            confidence_status="Rule Alignment — Compatible technical mandates detected.",
            unresolved_questions=["Confirm whether key-custody locations or log retention periods differ in subordinate standards."],
            mandatory_rights_involved=rights_notes,
        )

    return None


def generate_engineering_controls(
    conflicts: List[ConflictFinding], retrieved: List[CorpusRecord],
    selected_topics: List[str], mandatory_rights: List[Dict[str, str]],
) -> List[EngineeringControl]:
    controls: List[EngineeringControl] = []
    seen = set()

    def add(cid: str, cat: str, title: str, desc: str, triggers: List[str]) -> None:
        if cid not in seen:
            seen.add(cid)
            controls.append(EngineeringControl(cid, cat, title, desc, triggers))

    rule_ids = {c.rule_id for c in conflicts if c.classification != "No Detected Conflict"}
    if "RULE-01" in rule_ids or ("data_storage" in selected_topics and "cross_border_transfers" in selected_topics):
        add("ENG-01", "Regional Storage & Clean-Room Inspection", "Jurisdiction-Pinned Storage with In-Region Redacted Audit Portal",
            "Store raw identity and transaction payloads in regional shards pinned to local territory; expose a scoped in-region audit portal surfacing masked evidence unless written exemption authorizes unredacted export.",
            ["RULE-01", "data_storage", "cross_border_transfers"])
        add("ENG-02", "Data Minimization & Redaction", "Automated PII Redaction & Irreversible Anonymization Pipeline",
            "Strip direct identifiers from transaction telemetry prior to cross-border compliance summaries to minimize personal data transfer.",
            ["RULE-01", "cross_border_transfers"])

    if "RULE-02" in rule_ids or "deletion" in selected_topics or mandatory_rights:
        add("ENG-03", "Data Segregation", "Decouple Personal Profile Store from Pseudonymous Financial/Audit Ledger",
            "Isolate erasable profile PII from immutable billing/fraud ledgers linked by one-way tokens so profile erasure proceeds promptly while counsel evaluates statutory ledger retention.",
            ["RULE-02", "deletion", "Mandatory Rights Safeguards"])
        add("ENG-04", "Encryption & Cryptographic Erasure", "Per-User Envelope Encryption (Crypto-Shredding Option)",
            "Encrypt erasable user attributes with per-subject Data Encryption Keys in a regional KMS; destroying the DEK renders encrypted backups unreadable.",
            ["RULE-02", "security", "deletion"])

    if "RULE-03" in rule_ids or "consent" in selected_topics:
        add("ENG-05", "Access Control & Consent Enforcement", "Fine-Grained Consent State Gate & Withdrawal Propagation",
            "Enforce versioned purpose-based consent flags at API ingress so consent withdrawal halts optional analytics/sync without breaking lawful security logs.",
            ["RULE-03", "consent"])

    if retrieved:
        add("ENG-06", "Access Control & Audit Logging", "Zero-Standing-Privilege RBAC & Tamper-Evident Audit Trails",
            "Require just-in-time RBAC for admin/auditor queries and write immutable hash-chained access logs without duplicating raw PII into logs.",
            ["audit_access", "security"])

    return controls


def run_conflict_analysis(
    corpus: List[CorpusRecord], feature_description: str,
    selected_jurisdictions: List[str], selected_topics: List[str], corpus_mode_label: str,
) -> AnalysisResult:
    retrieved = search_corpus(corpus, feature_description, selected_jurisdictions, selected_topics)
    signals_by_id = {r.source_id: extract_provision_signals(r) for r in retrieved}
    found_j = {r.jurisdiction for r in retrieved}
    missing_j = [j for j in selected_jurisdictions if j not in found_j]

    insufficient = False
    reason = ""
    if not retrieved:
        insufficient = True
        reason = "Insufficient evidence in the supplied corpus. No provisions matched the selected jurisdictions, topics, and feature keywords."
    elif len(selected_jurisdictions) >= 2 and len(found_j) < 2:
        insufficient = True
        reason = (
            "Insufficient evidence in the supplied corpus for full cross-jurisdictional comparison. "
            f"Matches found only in: {', '.join(sorted(found_j))}. Zero matches in: {', '.join(missing_j)}."
        )

    mandatory_rights_summary = [
        {
            "source_id": r.source_id, "jurisdiction": r.jurisdiction,
            "law_name": r.law_name, "provision": r.provision,
            "detected_rights": ", ".join(signals_by_id[r.source_id].mandatory_rights),
            "exact_text": r.exact_text,
        }
        for r in retrieved if signals_by_id[r.source_id].mandatory_rights
    ]

    conflicts: List[ConflictFinding] = []
    idx = 1
    for i in range(len(retrieved)):
        for j in range(i + 1, len(retrieved)):
            finding = evaluate_pair(
                retrieved[i], signals_by_id[retrieved[i].source_id],
                retrieved[j], signals_by_id[retrieved[j].source_id],
                feature_description, selected_topics, idx,
            )
            if finding is not None:
                conflicts.append(finding)
                idx += 1
    conflicts.sort(key=lambda c: (CLASSIFICATION_ORDER.get(c.classification, 99), c.finding_id))

    recommendations = generate_engineering_controls(conflicts, retrieved, selected_topics, mandatory_rights_summary)
    limitations = [
        "Rule-based prototype: uses deterministic lexical, deontic, and operational-axis patterns rather than legal interpretation.",
        "Corpus-bounded: conclusions reflect only provisions in the active corpus (uploaded JSON/CSV or SYNTHETIC DEMO DATA).",
        "Statutory exceptions, territorial thresholds, and regulatory guidance require review by qualified legal professionals.",
        "Engineering controls are architectural options requiring legal validation prior to production deployment.",
    ]

    return AnalysisResult(
        timestamp_utc=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        feature_description=feature_description,
        selected_jurisdictions=selected_jurisdictions,
        selected_topics=selected_topics,
        corpus_mode_label=corpus_mode_label,
        total_corpus_records=len(corpus),
        retrieved_records=retrieved,
        signals_by_id=signals_by_id,
        missing_jurisdictions=missing_j,
        insufficient_evidence=insufficient,
        insufficiency_reason=reason,
        mandatory_rights_summary=mandatory_rights_summary,
        conflicts=conflicts,
        recommendations=recommendations,
        limitations=limitations,
    )


def compute_amendment_diff(before: AnalysisResult, after: AnalysisResult) -> Dict[str, Any]:
    before_ids = {r.source_id for r in before.retrieved_records}
    after_ids = {r.source_id for r in after.retrieved_records}
    added_provisions = [r for r in after.retrieved_records if r.source_id not in before_ids]

    def pkey(c: ConflictFinding) -> Tuple[str, str, str]:
        return tuple(sorted([c.record_a.source_id, c.record_b.source_id])) + (c.rule_id,)  # type: ignore[return-value]

    before_map = {pkey(c): c for c in before.conflicts}
    after_map = {pkey(c): c for c in after.conflicts}
    new_conflicts = [c for k, c in after_map.items() if k not in before_map]
    changed_conflicts = [
        (before_map[k], c) for k, c in after_map.items()
        if k in before_map and (before_map[k].classification != c.classification or before_map[k].confidence_status != c.confidence_status)
    ]
    unchanged_count = sum(1 for k in after_map if k in before_map and before_map[k].classification == after_map[k].classification and before_map[k].confidence_status == after_map[k].confidence_status)
    return {
        "added_provisions": added_provisions,
        "removed_provisions": [r for r in before.retrieved_records if r.source_id not in after_ids],
        "new_conflicts": new_conflicts,
        "changed_conflicts": changed_conflicts,
        "unchanged_count": unchanged_count,
    }


def build_markdown_report(result: AnalysisResult, diff: Optional[Dict[str, Any]] = None) -> str:
    lines = [
        "# LexForge: Cross-Jurisdictional Regulatory Conflict Analysis Report", "",
        f"> **DISCLAIMER:** {PROMINENT_DISCLAIMER}", "",
        f"- **Generated:** {result.timestamp_utc}",
        f"- **Active Corpus Mode:** {result.corpus_mode_label} ({result.total_corpus_records} records)",
        f"- **Selected Jurisdictions:** {', '.join(result.selected_jurisdictions)}",
        f"- **Selected Topics:** {', '.join(result.selected_topics)}", "",
        "## 1. Proposed Software Feature", "", result.feature_description, "",
        "## 2. Corpus Coverage & Evidence Status", "",
        f"**Status:** {result.insufficiency_reason}" if result.insufficient_evidence else
        f"**Status:** Retrieved {len(result.retrieved_records)} provision(s) across {len({r.jurisdiction for r in result.retrieved_records})} jurisdiction(s).", "",
        "## 3. Mandatory Rights Safeguards (Never Silently Omitted)", "",
    ]
    if result.mandatory_rights_summary:
        for mr in result.mandatory_rights_summary:
            lines.extend([
                f"- **{mr['source_id']} | {mr['jurisdiction']} — {mr['law_name']} ({mr['provision']})**",
                f"  - Detected Rights: `{mr['detected_rights']}`",
                f"  - Verbatim Text: \"{mr['exact_text']}\"",
            ])
    else:
        lines.append("- No explicit individual mandatory-right signals detected in retrieved provisions.")

    lines.extend(["", "## 4. Retrieved Evidence & Source References (Verbatim)", ""])
    if not result.retrieved_records:
        lines.append("Insufficient evidence in the supplied corpus.")
    else:
        for rec in result.retrieved_records:
            lines.extend([
                f"### {rec.source_id}: {rec.law_name}",
                f"- **Jurisdiction:** {rec.jurisdiction} | **Provision:** {rec.provision}",
                f"- **Topic:** `{rec.topic}` | **Effective Date:** {rec.effective_date} | **Source URL:** {rec.source_url or 'N/A'}",
                f"- **Origin:** {rec.origin}" + (" (Simulated Amendment)" if rec.is_amended else ""),
                f"- **Exact Text (Verbatim):**", f"  > {rec.exact_text}", "",
            ])

    lines.extend(["## 5. Cross-Jurisdictional Conflict Matrix", ""])
    if not result.conflicts:
        lines.append("No cross-jurisdictional conflicts or aligned pairs triggered by active rules.")
    else:
        for c in result.conflicts:
            lines.extend([
                f"### {c.finding_id} — {c.classification} ({c.rule_id}: {c.rule_name})",
                f"- **Provision A:** {c.record_a.source_id} ({c.record_a.jurisdiction}) — \"{c.excerpt_a}\"",
                f"- **Provision B:** {c.record_b.source_id} ({c.record_b.jurisdiction}) — \"{c.excerpt_b}\"",
                f"- **Why They May Interact:** {c.interaction_rationale}",
                f"- **Confidence / Evidence Status:** {c.confidence_status}",
                "- **Unresolved Questions:**",
                *[f"  - {q}" for q in c.unresolved_questions], "",
            ])

    lines.extend(["## 6. Engineering Control Options (Require Legal Validation)", ""])
    for ctrl in result.recommendations:
        lines.append(f"- **[{ctrl.control_id}] {ctrl.title}** (`{ctrl.category}`) — *{ctrl.validation_status}*: {ctrl.description}")

    if diff is not None:
        lines.extend([
            "", "## 7. Simulated Regulatory Amendment Impact", "",
            f"- **New Provisions Retrieved:** {len(diff['added_provisions'])}",
            f"- **New Conflicts:** {len(diff['new_conflicts'])} | **Changed Conflicts:** {len(diff['changed_conflicts'])}",
        ])

    lines.extend(["", "## 8. Limitations", "", *[f"- {l}" for l in result.limitations], "", f"---\n*{PROMINENT_DISCLAIMER}*"])
    return "\n".join(lines)


def build_json_report(result: AnalysisResult, diff: Optional[Dict[str, Any]] = None) -> str:
    payload: Dict[str, Any] = {
        "disclaimer": PROMINENT_DISCLAIMER,
        "timestamp_utc": result.timestamp_utc,
        "input": {
            "feature_description": result.feature_description,
            "selected_jurisdictions": result.selected_jurisdictions,
            "selected_topics": result.selected_topics,
            "corpus_mode": result.corpus_mode_label,
        },
        "evidence_status": {
            "insufficient_evidence": result.insufficient_evidence,
            "insufficiency_reason": result.insufficiency_reason,
            "missing_jurisdictions": result.missing_jurisdictions,
        },
        "mandatory_rights_safeguards": result.mandatory_rights_summary,
        "retrieved_evidence": [asdict(r) for r in result.retrieved_records],
        "conflict_matrix": [
            {
                "finding_id": c.finding_id, "classification": c.classification,
                "rule_id": c.rule_id, "rule_name": c.rule_name,
                "provision_a": asdict(c.record_a), "provision_b": asdict(c.record_b),
                "excerpt_a": c.excerpt_a, "excerpt_b": c.excerpt_b,
                "interaction_rationale": c.interaction_rationale,
                "confidence_status": c.confidence_status,
                "unresolved_questions": c.unresolved_questions,
            }
            for c in result.conflicts
        ],
        "engineering_recommendations": [asdict(ctrl) for ctrl in result.recommendations],
        "limitations": result.limitations,
    }
    if diff is not None:
        payload["simulated_amendment_diff"] = {
            "added_provision_ids": [r.source_id for r in diff["added_provisions"]],
            "new_conflict_ids": [c.finding_id for c in diff["new_conflicts"]],
            "changed_conflicts": [
                {"pair": [p.record_a.source_id, p.record_b.source_id], "before": p.classification, "after": a.classification}
                for p, a in diff["changed_conflicts"]
            ],
        }
    return json.dumps(payload, indent=2)


def init_session_state() -> None:
    defaults: Dict[str, Any] = {
        "feature_input": DEMO_SCENARIOS["scenario_1"]["feature"],
        "selected_jurisdictions": list(DEMO_SCENARIOS["scenario_1"]["jurisdictions"]),
        "selected_topics": list(DEMO_SCENARIOS["scenario_1"]["topics"]),
        "uploaded_records": [],
        "uploaded_file_sig": None,
        "include_demo_with_upload": False,
        "simulated_amendments": [],
        "current_analysis": None,
        "baseline_analysis": None,
        "amendment_diff": None,
        "pending_jurisdictions": None,
        "pending_topics": None,
        "amd_source_id": "", "amd_jurisdiction": "", "amd_law_name": "",
        "amd_provision": "", "amd_exact_text": "", "amd_topic": "deletion",
        "amd_effective_date": "2026-05-01", "amd_source_url": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def get_active_corpus() -> Tuple[List[CorpusRecord], str]:
    uploaded = st.session_state.uploaded_records
    amendments = st.session_state.simulated_amendments
    if uploaded:
        fname = (st.session_state.uploaded_file_sig or ("uploaded",))[0]
        if st.session_state.include_demo_with_upload:
            base = uploaded + build_synthetic_demo_records()
            label = f"Primary: Uploaded ({fname}) + Synthetic Demo Supplement"
        else:
            base = list(uploaded)
            label = f"Primary: Uploaded Corpus ({fname})"
    else:
        base = build_synthetic_demo_records()
        label = "Built-In SYNTHETIC DEMO CORPUS (Not Real Law)"
    if amendments:
        label += f" + {len(amendments)} Simulated Amendment(s)"
    return base + amendments, label


def load_demo_scenario(key: str) -> None:
    sc = DEMO_SCENARIOS[key]
    st.session_state.feature_input = sc["feature"]
    st.session_state.selected_jurisdictions = list(sc["jurisdictions"])
    st.session_state.selected_topics = list(sc["topics"])
    st.session_state.current_analysis = None
    st.session_state.baseline_analysis = None
    st.session_state.amendment_diff = None


def main() -> None:
    inject_custom_css()
    init_session_state()

    if st.session_state.pending_jurisdictions is not None:
        st.session_state.selected_jurisdictions = st.session_state.pending_jurisdictions
        st.session_state.pending_jurisdictions = None
    if st.session_state.pending_topics is not None:
        st.session_state.selected_topics = st.session_state.pending_topics
        st.session_state.pending_topics = None

    with st.sidebar:
        st.markdown("### ⚖️ LexForge Corpus Control")
        st.markdown(f'<div class="lf-disclaimer" style="font-size:0.82rem; padding:9px 12px;">{html.escape(PROMINENT_DISCLAIMER)}</div>', unsafe_allow_html=True)
        uploaded_file = st.file_uploader(
            "Upload Legal Corpus (JSON or CSV)", type=["json", "csv"],
            help="Upload a UTF-8 JSON or CSV file with columns/keys: source_id, jurisdiction, law_name, provision, exact_text, topic, effective_date (optional: source_url).",
        )
        if uploaded_file is not None:
            file_bytes = uploaded_file.getvalue()
            sig = (uploaded_file.name, len(file_bytes))
            if st.session_state.uploaded_file_sig != sig:
                recs, errs = parse_uploaded_corpus(uploaded_file.name, file_bytes)
                if errs:
                    st.error("Upload validation failed:\n- " + "\n- ".join(errs))
                if recs:
                    st.session_state.uploaded_records = recs
                    st.session_state.uploaded_file_sig = sig
                    st.session_state.selected_jurisdictions = sorted({r.jurisdiction for r in recs})[:3]
                    st.session_state.current_analysis = None
                    st.session_state.baseline_analysis = None
                    st.session_state.amendment_diff = None
                    st.success(f"Loaded {len(recs)} verbatim records from {uploaded_file.name}.")
        elif st.session_state.uploaded_file_sig is not None:
            st.session_state.uploaded_records = []
            st.session_state.uploaded_file_sig = None
            st.session_state.current_analysis = None

        if st.session_state.uploaded_records:
            st.checkbox(
                "Include built-in SYNTHETIC DEMO DATA",
                key="include_demo_with_upload",
                help="Check this box to keep the built-in fictional demo provisions alongside your uploaded corpus.",
            )

        active_corpus, corpus_mode_label = get_active_corpus()
        st.markdown("---")
        st.caption(corpus_mode_label)
        st.metric("Active Corpus Provisions", len(active_corpus))

        if st.session_state.simulated_amendments:
            st.info(f"{len(st.session_state.simulated_amendments)} simulated amendment(s) active.")
            if st.button(
                "Reset Simulated Amendments",
                use_container_width=True,
                help="Remove all temporary simulated amendments and return to the base corpus.",
            ):
                st.session_state.simulated_amendments = []
                st.session_state.baseline_analysis = None
                st.session_state.amendment_diff = None
                st.rerun()

        st.download_button(
            "Download Synthetic Demo JSON",
            data=json.dumps(SYNTHETIC_DEMO_CORPUS, indent=2),
            file_name="lexforge_synthetic_demo_corpus.json",
            mime="application/json",
            use_container_width=True,
            help="Download the built-in fictional demo dataset as a JSON template for your own corpus.",
        )

    st.markdown(
        """
        <div class="lf-hero">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
                <div>
                    <p class="lf-brand-title">⚖️ LexForge</p>
                    <p class="lf-brand-sub">Cross-Jurisdictional Regulatory Conflict Resolver &bull; Explainable Rule-Based Compliance Engineering</p>
                </div>
                <div>
                    <span class="lf-badge lf-badge-primary">LOCAL &bull; ZERO EXTERNAL AI</span>
                    <span class="lf-badge lf-badge-synth">VERBATIM EVIDENCE MODE</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(f'<div class="lf-disclaimer">⚠️ <strong>Legal Notice:</strong> {html.escape(PROMINENT_DISCLAIMER)}</div>', unsafe_allow_html=True)

    st.markdown("#### Quick-Load Demonstration Scenarios")
    st.caption("Select a pre-filled fictional scenario to populate the feature description, jurisdictions, and topics below.")
    sc1, sc2, sc3 = st.columns(3)
    for col, key in zip((sc1, sc2, sc3), ("scenario_1", "scenario_2", "scenario_3")):
        with col:
            if st.button(
                DEMO_SCENARIOS[key]["label"],
                use_container_width=True,
                help="Load this example feature, jurisdiction set, and topic list into the analysis form.",
            ):
                load_demo_scenario(key)
                st.rerun()

    available_jurisdictions = sorted({r.jurisdiction for r in active_corpus})
    available_topics = sorted(set(STANDARD_TOPICS) | {r.topic for r in active_corpus})
    prev_j = st.session_state.selected_jurisdictions
    valid_j = [j for j in prev_j if j in available_jurisdictions]
    if prev_j and not valid_j and available_jurisdictions:
        valid_j = available_jurisdictions[:2]
    st.session_state.selected_jurisdictions = valid_j
    st.session_state.selected_topics = [t for t in st.session_state.selected_topics if t in available_topics]

    st.markdown('<div class="lf-card">', unsafe_allow_html=True)
    st.markdown("#### 1. Proposed Software Feature & Regulatory Scope")
    st.caption("Describe your feature and select the jurisdictions and topics you want LexForge to compare.")
    feature_text = st.text_area(
        "Describe the software feature, data flow, or architectural change",
        key="feature_input",
        height=100,
        help="Enter at least 10 characters explaining where data is stored, shared, deleted, or audited.",
    )
    c1, c2 = st.columns(2)
    with c1:
        chosen_jurisdictions = st.multiselect(
            "Target Jurisdictions",
            options=available_jurisdictions,
            key="selected_jurisdictions",
            help="Choose two or more jurisdictions to check for cross-border regulatory conflicts.",
        )
    with c2:
        chosen_topics = st.multiselect(
            "Relevant Regulatory Topics", options=available_topics, key="selected_topics",
            format_func=lambda t: f"{TOPIC_LABELS.get(t, t.replace('_', ' ').title())} ({t})",
            help="Pick the legal topic areas (such as storage, deletion, or consent) relevant to your feature.",
        )
    r1, r2 = st.columns([1, 3])
    with r1:
        analyze_clicked = st.button(
            "🔍 Run Conflict Analysis",
            type="primary",
            use_container_width=True,
            help="Match your feature against the active corpus and evaluate rule-based conflicts.",
        )
    with r2:
        st.caption(f"Active source: **{corpus_mode_label}** | Verbatim source text is never rewritten.")
    st.markdown("</div>", unsafe_allow_html=True)

    if analyze_clicked or st.session_state.current_analysis is None:
        errs = []
        if not feature_text or len(feature_text.strip()) < 10:
            errs.append("Please enter a proposed software feature description (at least 10 characters).")
        if not chosen_jurisdictions:
            errs.append("Please select at least one jurisdiction.")
        if not chosen_topics:
            errs.append("Please select at least one regulatory topic.")
        if errs:
            for e in errs:
                st.error(e)
            if st.session_state.current_analysis is None:
                return
        else:
            if len(chosen_jurisdictions) == 1:
                st.warning("Only 1 jurisdiction selected. Cross-jurisdictional conflict pairs require 2+ jurisdictions.")
            st.session_state.current_analysis = run_conflict_analysis(
                active_corpus, feature_text.strip(), chosen_jurisdictions, chosen_topics, corpus_mode_label
            )

    result: Optional[AnalysisResult] = st.session_state.current_analysis
    if result is None:
        return

    st.caption(
        "Summary counts for this analysis run: matched provisions, direct contradictions, "
        "operational tensions, aligned provisions, and mandatory individual rights found."
    )
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Retrieved Provisions", len(result.retrieved_records))
    m2.metric("Direct Contradictions", sum(1 for c in result.conflicts if c.classification == "Direct Contradiction"))
    m3.metric("Operational Tensions", sum(1 for c in result.conflicts if c.classification == "Potential Operational Tension"))
    m4.metric("Aligned / No Conflict", sum(1 for c in result.conflicts if c.classification == "No Detected Conflict"))
    m5.metric("Mandatory Rights Found", len(result.mandatory_rights_summary))

    if result.insufficient_evidence:
        st.warning(f"⚠️ **{result.insufficiency_reason}**")

    t_mat, t_ev, t_eng, t_amd, t_exp = st.tabs([
        "⚔️ Conflict Matrix", "📚 Legal Corpus & Evidence",
        "🛠️ Engineering Controls", "🧪 Simulated Amendment", "📄 Export Report",
    ])

    with t_mat:
        st.markdown("### 🛡️ Mandatory Individual Rights Safeguards")
        st.caption("Lists provisions in the matched corpus that grant mandatory individual user rights, such as data erasure or withdrawing consent.")
        if result.mandatory_rights_summary:
            for mr in result.mandatory_rights_summary:
                st.markdown(
                    f"""<div class="lf-card" style="border-left:4px solid #8B5CF6;">
                        <span class="lf-badge lf-badge-right">MANDATORY RIGHT SAFEGUARD</span>
                        <strong>{html.escape(mr['source_id'])}</strong> &bull; {html.escape(mr['jurisdiction'])} &bull;
                        {html.escape(mr['law_name'])} ({html.escape(mr['provision'])})
                        <div class="lf-muted">Detected Signals: <code>{html.escape(mr['detected_rights'])}</code></div>
                        <div class="lf-quote">{html.escape(mr['exact_text'])}</div>
                    </div>""",
                    unsafe_allow_html=True,
                )
        else:
            st.info("No explicit individual mandatory-right phrases detected in retrieved provisions.")

        st.markdown("### ⚔️ Cross-Jurisdictional Conflict Matrix")
        st.caption("Compares pairs of provisions from different jurisdictions side by side, showing conflict status, matching rules, verbatim quotes, and open questions.")
        if not result.conflicts:
            st.warning("Insufficient evidence in the supplied corpus.") if result.insufficient_evidence else st.info("No cross-jurisdictional rule pairs triggered.")
        else:
            rows = [
                {
                    "ID": c.finding_id, "Status": c.classification, "Rule": f"{c.rule_id}: {c.rule_name}",
                    "Jurisdiction A": c.record_a.jurisdiction, "Provision A": f"{c.record_a.source_id} ({c.record_a.provision})",
                    "Jurisdiction B": c.record_b.jurisdiction, "Provision B": f"{c.record_b.source_id} ({c.record_b.provision})",
                    "Confidence / Evidence": c.confidence_status,
                }
                for c in result.conflicts
            ]
            st.dataframe(rows, use_container_width=True, hide_index=True)

            for c in result.conflicts:
                with st.expander(f"{c.finding_id} | {c.classification} — {c.record_a.source_id} vs. {c.record_b.source_id}", expanded=(c.classification != "No Detected Conflict")):
                    st.markdown(f"{classification_badge_html(c.classification)} <span class='lf-badge lf-badge-primary'>{html.escape(c.rule_id)}: {html.escape(c.rule_name)}</span>", unsafe_allow_html=True)
                    ca, cb = st.columns(2)
                    with ca:
                        st.markdown(f"**Provision A:** `{c.record_a.source_id}` — **{c.record_a.jurisdiction}**")
                        st.caption(f"{c.record_a.law_name} | {c.record_a.provision}")
                        st.markdown(f'<div class="lf-quote">{html.escape(c.excerpt_a)}</div>', unsafe_allow_html=True)
                    with cb:
                        st.markdown(f"**Provision B:** `{c.record_b.source_id}` — **{c.record_b.jurisdiction}**")
                        st.caption(f"{c.record_b.law_name} | {c.record_b.provision}")
                        st.markdown(f'<div class="lf-quote">{html.escape(c.excerpt_b)}</div>', unsafe_allow_html=True)
                    st.markdown(f"**Why They May Interact:** {c.interaction_rationale}")
                    st.markdown(f"**Confidence / Evidence Status:** {c.confidence_status}")
                    st.markdown("**Unresolved Questions:**")
                    for q in c.unresolved_questions:
                        st.markdown(f"- {q}")

    with t_ev:
        st.markdown("### 📚 Retrieved Evidence (Verbatim)")
        st.caption("Displays the exact unedited legal text for every matched provision, along with its relevance score and extracted rule signals.")
        if not result.retrieved_records:
            st.warning("Insufficient evidence in the supplied corpus.")
        else:
            for rec in result.retrieved_records:
                sig = result.signals_by_id[rec.source_id]
                st.markdown(
                    f"""<div class="lf-card">
                        {origin_badge_html(rec)} <span class="lf-badge lf-badge-primary">{html.escape(rec.topic)}</span>
                        <strong>{html.escape(rec.source_id)}</strong> &bull; {html.escape(rec.jurisdiction)} &bull; Effective: {html.escape(rec.effective_date)}
                        <div style="margin-top:6px; font-weight:600; color:#F8FAFC;">{html.escape(rec.law_name)} — {html.escape(rec.provision)}</div>
                        <div class="lf-quote">{html.escape(rec.exact_text)}</div>
                        <div class="lf-muted">Score: {rec.relevance_score} | Reasons: {html.escape('; '.join(rec.match_reasons))} | URL: {html.escape(rec.source_url or 'N/A')}</div>
                        <div class="lf-muted">Signals: Mandates={html.escape(str(sig.mandates or ['None']))} | Prohibitions={html.escape(str(sig.prohibitions or ['None']))} | Exceptions={html.escape(str(sig.exceptions or ['None']))}</div>
                    </div>""",
                    unsafe_allow_html=True,
                )

        st.markdown("---")
        st.markdown("### 🔎 Interactive Corpus Search Explorer")
        st.caption("Search and filter all provisions in the active corpus by keyword or topic.")
        ec1, ec2 = st.columns([2, 1])
        with ec1:
            manual_kw = st.text_input(
                "Keyword search across active corpus",
                placeholder="e.g., unredacted, 72 hours, erasure...",
                help="Enter words or phrases to filter provisions in the table below.",
            )
        with ec2:
            exp_topic = st.selectbox(
                "Filter by Topic",
                options=["ALL"] + available_topics,
                help="Narrow the corpus table to a single regulatory topic or view all topics.",
            )
        filtered = search_corpus(
            active_corpus, manual_kw if manual_kw.strip() else " ".join(available_topics),
            available_jurisdictions, available_topics if exp_topic == "ALL" else [exp_topic], manual_kw,
        )
        if not filtered:
            st.warning("Insufficient evidence in the supplied corpus matching your filter.")
        else:
            st.dataframe(
                [
                    {
                        "source_id": r.source_id, "jurisdiction": r.jurisdiction, "law_name": r.law_name,
                        "provision": r.provision, "topic": r.topic, "effective_date": r.effective_date,
                        "source_url": r.source_url or "N/A", "exact_text": r.exact_text,
                    }
                    for r in filtered
                ],
                use_container_width=True, hide_index=True,
            )

    with t_eng:
        st.markdown("### 🛠️ Engineering Architecture Options")
        st.caption("Suggests technical controls triggered by the matched rules; these are engineering options and still require legal review.")
        st.info("All suggestions below are **engineering options requiring legal validation** before production use.")
        if not result.recommendations:
            st.warning("Insufficient evidence in the supplied corpus to propose targeted engineering controls.")
        else:
            for ctrl in result.recommendations:
                st.markdown(
                    f"""<div class="lf-card">
                        <span class="lf-badge lf-badge-tension">{html.escape(ctrl.validation_status)}</span>
                        <span class="lf-badge lf-badge-primary">{html.escape(ctrl.category)}</span>
                        <div style="margin-top:6px; font-size:1.05rem; font-weight:600; color:#F8FAFC;">[{html.escape(ctrl.control_id)}] {html.escape(ctrl.title)}</div>
                        <p style="margin:6px 0;">{html.escape(ctrl.description)}</p>
                        <div class="lf-muted"><strong>Triggered By:</strong> {html.escape(', '.join(ctrl.triggered_by))}</div>
                    </div>""",
                    unsafe_allow_html=True,
                )

    with t_amd:
        st.markdown("### 🧪 Simulate a Regulatory Amendment & Compare Impact")
        st.caption("Add a hypothetical new or amended legal provision to see how it changes the conflict matrix.")
        if st.button(
            "Load Sample Synthetic Amendment (Caldera Carve-Out)",
            key="prefill_amd",
            help="Fill the form below with a sample fictional amendment so you can test the before-and-after diff.",
        ):
            for k, v in SAMPLE_AMENDMENT_PRESET.items():
                st.session_state[f"amd_{k}"] = v
            st.rerun()

        ac1, ac2, ac3 = st.columns(3)
        with ac1:
            amd_id = st.text_input(
                "Source ID (source_id) *",
                key="amd_source_id",
                placeholder="e.g., SYN-AMD-01",
                help="Unique identifier for the simulated provision (required).",
            )
            amd_jur = st.text_input(
                "Jurisdiction *",
                key="amd_jurisdiction",
                placeholder="e.g., Caldera Union (SYNTHETIC DEMO)",
                help="Country or legal region that this simulated provision applies to (required).",
            )
        with ac2:
            amd_law = st.text_input(
                "Law Name *",
                key="amd_law_name",
                help="Title of the statute or regulation being simulated (required).",
            )
            amd_prov = st.text_input(
                "Provision / Section *",
                key="amd_provision",
                help="Specific article, section, or rule number for this amendment (required).",
            )
        with ac3:
            amd_top = st.selectbox(
                "Regulatory Topic *",
                options=available_topics,
                key="amd_topic",
                help="Select the regulatory topic category that best fits this amendment (required).",
            )
            amd_date = st.text_input(
                "Effective Date (YYYY-MM-DD) *",
                key="amd_effective_date",
                help="Date the simulated provision takes effect, e.g. 2026-05-01 (required).",
            )
        amd_url = st.text_input(
            "Source URL (optional)",
            key="amd_source_url",
            help="Optional reference link for the provision source.",
        )
        amd_txt = st.text_area(
            "Exact Provision Text (exact_text, preserved verbatim) *",
            key="amd_exact_text",
            height=100,
            help="Paste or write the full legal wording; LexForge keeps this text verbatim without rewriting it (required).",
        )

        if st.button(
            "➕ Add Amendment & Rerun Analysis",
            type="primary",
            help="Append this simulated provision to the active corpus and compare before-and-after conflicts.",
        ):
            missing_amd = [n for n, v in [("source_id", amd_id), ("jurisdiction", amd_jur), ("law_name", amd_law), ("provision", amd_prov), ("exact_text", amd_txt), ("effective_date", amd_date)] if not v or not v.strip()]
            if missing_amd:
                st.error(f"Missing required field(s): {', '.join(missing_amd)}")
            elif any(r.source_id == amd_id.strip() for r in active_corpus):
                st.error(f"Duplicate source_id '{amd_id.strip()}'.")
            else:
                baseline = result
                new_rec = CorpusRecord(
                    source_id=amd_id.strip(), jurisdiction=amd_jur.strip(), law_name=amd_law.strip(),
                    provision=amd_prov.strip(), exact_text=amd_txt, topic=normalize_topic(amd_top),
                    effective_date=amd_date.strip(), source_url=amd_url.strip(),
                    origin="User-Simulated Amendment", is_amended=True,
                )
                st.session_state.simulated_amendments.append(new_rec)
                upd_j = list(st.session_state.selected_jurisdictions)
                if new_rec.jurisdiction not in upd_j:
                    upd_j.append(new_rec.jurisdiction)
                    st.session_state.pending_jurisdictions = upd_j
                upd_t = list(st.session_state.selected_topics)
                if new_rec.topic not in upd_t:
                    upd_t.append(new_rec.topic)
                    st.session_state.pending_topics = upd_t

                new_corpus, new_label = get_active_corpus()
                after_res = run_conflict_analysis(new_corpus, result.feature_description, upd_j, upd_t, new_label)
                st.session_state.baseline_analysis = baseline
                st.session_state.current_analysis = after_res
                st.session_state.amendment_diff = compute_amendment_diff(baseline, after_res)
                st.rerun()

        if st.session_state.amendment_diff is not None:
            diff = st.session_state.amendment_diff
            st.markdown("---")
            st.markdown("#### 📊 Amendment Impact Diff (Before vs. After)")
            st.caption("Summarizes newly retrieved provisions, new conflicts, and changed classifications caused by your simulated amendment.")
            d1, d2, d3, d4 = st.columns(4)
            d1.metric("New Provisions", len(diff["added_provisions"]))
            d2.metric("New Conflicts", len(diff["new_conflicts"]))
            d3.metric("Changed Findings", len(diff["changed_conflicts"]))
            d4.metric("Unchanged Findings", diff["unchanged_count"])
            for ap in diff["added_provisions"]:
                st.success(f"+ `{ap.source_id}` ({ap.jurisdiction}): {ap.law_name} — {ap.provision}")
            for nc in diff["new_conflicts"]:
                st.warning(f"+ `{nc.finding_id}` [{nc.classification}] ({nc.rule_id}): {nc.record_a.source_id} vs. {nc.record_b.source_id}")
            for prev_c, after_c in diff["changed_conflicts"]:
                st.info(f"~ {prev_c.record_a.source_id} vs. {prev_c.record_b.source_id}: **{prev_c.classification}** -> **{after_c.classification}**")

    with t_exp:
        st.markdown("### 📄 Downloadable Compliance Engineering Report")
        st.caption("Download or preview the complete analysis report, including disclaimers, verbatim quotes, conflict findings, and limitations.")
        md_rep = build_markdown_report(result, st.session_state.amendment_diff)
        json_rep = build_json_report(result, st.session_state.amendment_diff)
        dc1, dc2 = st.columns(2)
        with dc1:
            st.download_button(
                "⬇️ Download Report (.md)",
                data=md_rep,
                file_name="lexforge_compliance_report.md",
                mime="text/markdown",
                type="primary",
                use_container_width=True,
                help="Download a human-readable Markdown report of this analysis.",
            )
        with dc2:
            st.download_button(
                "⬇️ Download JSON Bundle (.json)",
                data=json_rep,
                file_name="lexforge_compliance_report.json",
                mime="application/json",
                use_container_width=True,
                help="Download the structured JSON output including verbatim evidence and conflict findings.",
            )
        with st.expander("Preview Markdown Report", expanded=True):
            st.markdown(md_rep)


if __name__ == "__main__":
    main()
