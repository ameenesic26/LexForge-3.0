import app
import json


def test_disclaimer_preserved():
    assert "not legal advice" in app.PROMINENT_DISCLAIMER.lower()
    assert "qualified legal professionals" in app.PROMINENT_DISCLAIMER.lower()


def test_build_synthetic_demo_records_preserves_exact_text():
    records = app.build_synthetic_demo_records()
    assert len(records) == len(app.SYNTHETIC_DEMO_CORPUS)
    for raw, rec in zip(app.SYNTHETIC_DEMO_CORPUS, records):
        assert rec.exact_text == raw["exact_text"]
        assert rec.origin == "SYNTHETIC DEMO DATA"


def test_normalize_topic_aliases():
    assert app.normalize_topic("data-residency") == "data_storage"
    assert app.normalize_topic("Cross Border Transfer") == "cross_border_transfers"
    assert app.normalize_topic("erasure") == "deletion"
    assert app.normalize_topic("encryption") == "security"


def test_validate_and_build_records_missing_fields_rejected():
    bad_items = [{"source_id": "X-1", "jurisdiction": "TestLand"}]
    records, errors = app.validate_and_build_records(bad_items, "Test")
    assert records == []
    assert len(errors) == 1
    assert "Missing required field(s)" in errors[0]


def test_parse_uploaded_corpus_json_list_and_wrapper():
    payload = [
        {
            "source_id": "TST-01",
            "jurisdiction": "Testia",
            "law_name": "Test Privacy Act",
            "provision": "Art 1",
            "exact_text": "Controllers must encrypt personal data at rest.",
            "topic": "security",
            "effective_date": "2025-01-01",
        }
    ]
    recs, errs = app.parse_uploaded_corpus("sample.json", json.dumps(payload).encode("utf-8"))
    assert errs == []
    assert len(recs) == 1
    assert recs[0].exact_text == payload[0]["exact_text"]

    wrapped = {"records": payload}
    recs2, errs2 = app.parse_uploaded_corpus("wrapped.json", json.dumps(wrapped).encode("utf-8"))
    assert errs2 == []
    assert len(recs2) == 1


def test_parse_uploaded_corpus_json_syntax_error():
    recs, errs = app.parse_uploaded_corpus("broken.json", b"{not valid json")
    assert recs == []
    assert errs and "Invalid JSON syntax" in errs[0]


def test_parse_uploaded_corpus_csv_valid_and_missing_column():
    csv_ok = (
        "source_id,jurisdiction,law_name,provision,exact_text,topic,effective_date,source_url\n"
        'CSV-1,Testia,Test Law,Sec 1,"  Keep exact spacing  ",data_storage,2025-02-01,https://example.test\n'
    ).encode("utf-8")
    recs, errs = app.parse_uploaded_corpus("corpus.csv", csv_ok)
    assert errs == []
    assert len(recs) == 1
    assert recs[0].exact_text == "  Keep exact spacing  "
    assert recs[0].source_url == "https://example.test"

    csv_bad = b"source_id,jurisdiction\nCSV-2,Testia\n"
    recs2, errs2 = app.parse_uploaded_corpus("bad.csv", csv_bad)
    assert recs2 == []
    assert errs2 and "CSV header missing required column(s)" in errs2[0]


def test_parse_uploaded_corpus_unsupported_extension():
    recs, errs = app.parse_uploaded_corpus("notes.txt", b"hello")
    assert recs == []
    assert errs and "Unsupported file format" in errs[0]


def test_tokenize_text_filters_stopwords_and_short_tokens():
    tokens = app.tokenize_text("The servers must store data in Aurelia within 72 hours.")
    assert isinstance(tokens, list)
    assert "servers" in tokens
    assert "aurelia" in tokens
    assert "the" not in tokens
    assert "must" not in tokens
    assert "in" not in tokens


def test_scenario_1_detects_residency_vs_audit_contradiction():
    corpus = app.build_synthetic_demo_records()
    sc = app.DEMO_SCENARIOS["scenario_1"]
    res = app.run_conflict_analysis(
        corpus, sc["feature"], sc["jurisdictions"], sc["topics"], "SYNTHETIC"
    )
    assert not res.insufficient_evidence
    assert any(
        c.rule_id == "RULE-01" and c.classification == "Direct Contradiction"
        for c in res.conflicts
    )
    assert any(ctrl.control_id == "ENG-01" for ctrl in res.recommendations)


def test_scenario_2_detects_erasure_vs_retention_and_mandatory_rights():
    corpus = app.build_synthetic_demo_records()
    sc = app.DEMO_SCENARIOS["scenario_2"]
    res = app.run_conflict_analysis(
        corpus, sc["feature"], sc["jurisdictions"], sc["topics"], "SYNTHETIC"
    )
    assert not res.insufficient_evidence
    assert len(res.mandatory_rights_summary) >= 1
    assert any(c.rule_id == "RULE-02" for c in res.conflicts)


def test_scenario_3_flags_insufficient_evidence():
    corpus = app.build_synthetic_demo_records()
    sc = app.DEMO_SCENARIOS["scenario_3"]
    res = app.run_conflict_analysis(
        corpus, sc["feature"], sc["jurisdictions"], sc["topics"], "SYNTHETIC"
    )
    assert res.insufficient_evidence is True
    assert "Insufficient evidence" in res.insufficiency_reason


def test_rule_03_consent_vs_unconsented_processing():
    rec_a = app.CorpusRecord(
        source_id="C-1",
        jurisdiction="Jurisdiction A",
        law_name="Consent Act",
        provision="Art 1",
        exact_text="Analytics processing requires prior, explicit, opt-in consent and users may withdraw consent.",
        topic="consent",
        effective_date="2025-01-01",
    )
    rec_b = app.CorpusRecord(
        source_id="M-1",
        jurisdiction="Jurisdiction B",
        law_name="Mandate Act",
        provision="Sec 2",
        exact_text="Platforms must perform mandatory collection of analytics logs without user consent.",
        topic="consent",
        effective_date="2025-01-01",
    )
    res = app.run_conflict_analysis(
        [rec_a, rec_b],
        "Collect user analytics telemetry with consent checks",
        ["Jurisdiction A", "Jurisdiction B"],
        ["consent"],
        "Custom",
    )
    assert any(
        c.rule_id == "RULE-03" and c.classification == "Direct Contradiction"
        for c in res.conflicts
    )


def test_rule_04_aligned_security_controls():
    corpus = app.build_synthetic_demo_records()
    res = app.run_conflict_analysis(
        corpus,
        "Encrypt stored customer records at rest with role-based access and tamper-evident access logs",
        ["Aurelia (SYNTHETIC DEMO)", "Boreal Federation (SYNTHETIC DEMO)"],
        ["security"],
        "SYNTHETIC",
    )
    assert any(
        c.rule_id == "RULE-04" and c.classification == "No Detected Conflict"
        for c in res.conflicts
    )


def test_compute_amendment_diff_tracks_new_provision_and_conflict():
    corpus = app.build_synthetic_demo_records()
    sc = app.DEMO_SCENARIOS["scenario_2"]
    before = app.run_conflict_analysis(
        corpus, sc["feature"], sc["jurisdictions"], sc["topics"], "SYNTHETIC"
    )
    amd_rec = app.CorpusRecord(
        source_id="SYN-AMD-TEST-01",
        jurisdiction="Caldera Union (SYNTHETIC DEMO)",
        law_name="Test Erasure Amendment",
        provision="Sec 99",
        exact_text="Service providers must permanently delete all billing ledgers and account logs within 24 hours.",
        topic="deletion",
        effective_date="2026-05-01",
        origin="User-Simulated Amendment",
        is_amended=True,
    )
    after = app.run_conflict_analysis(
        corpus + [amd_rec], sc["feature"], sc["jurisdictions"], sc["topics"], "SYNTHETIC"
    )
    diff = app.compute_amendment_diff(before, after)
    assert any(r.source_id == "SYN-AMD-TEST-01" for r in diff["added_provisions"])
    assert len(diff["new_conflicts"]) >= 1


def test_markdown_and_json_reports_include_disclaimer_and_verbatim_text():
    corpus = app.build_synthetic_demo_records()
    sc = app.DEMO_SCENARIOS["scenario_1"]
    res = app.run_conflict_analysis(
        corpus, sc["feature"], sc["jurisdictions"], sc["topics"], "SYNTHETIC"
    )
    md = app.build_markdown_report(res)
    assert app.PROMINENT_DISCLAIMER in md
    assert res.retrieved_records[0].exact_text in md

    parsed = json.loads(app.build_json_report(res))
    assert parsed["disclaimer"] == app.PROMINENT_DISCLAIMER
    assert len(parsed["conflict_matrix"]) == len(res.conflicts)


def test_classification_badge_html_contains_classification_text():
    for label in (
        "Direct Contradiction",
        "Potential Operational Tension",
        "No Detected Conflict",
    ):
        badge = app.classification_badge_html(label)
        assert label in badge
        assert "<span" in badge
