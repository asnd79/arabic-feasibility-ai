"""Structured market, technical, operational, and legal study sections.

This module organizes project-specific claims and links them to evidence
records. It does not fetch sources, certify legal compliance, or generate
missing market/engineering facts.
"""
from datetime import date, datetime

from core.evidence import SOURCED_TYPES, freshness_status, validate_evidence_record


SECTION_DEFINITIONS = {
    "market": {
        "title_ar": "دراسة السوق",
        "title_en": "Market study",
        "fields": (
            ("target_customers", "العملاء المستهدفون", "Target customer segments"),
            ("demand_size", "حجم السوق TAM/SAM/SOM ومنهجية تقدير الطلب", "Market sizing (TAM/SAM/SOM) and demand-estimation method"),
            ("competitors", "المنافسون والحصة/التموضع", "Competitors and positioning"),
            ("pricing", "الأسعار واستعداد العملاء للدفع", "Pricing and willingness to pay"),
            ("channels", "قنوات البيع والتوزيع", "Sales and distribution channels"),
            ("market_trends", "الاتجاهات والموسمية والعوامل المؤثرة", "Trends, seasonality, and demand drivers"),
        ),
    },
    "technical": {
        "title_ar": "الدراسة الفنية",
        "title_en": "Technical study",
        "fields": (
            ("site_capacity", "الموقع والطاقة الإنتاجية", "Site and production capacity"),
            ("process_technology", "التقنية وخطوات الإنتاج/تقديم الخدمة", "Technology and process flow"),
            ("equipment", "الآلات والمعدات ومواصفاتها", "Machinery, equipment, and specifications"),
            ("utilities", "المرافق والطاقة والمياه والاتصالات", "Utilities, power, water, and connectivity"),
            ("inputs_supply", "الخامات والمدخلات ومصادر التوريد", "Raw materials, inputs, and suppliers"),
            ("quality_safety", "الجودة والسلامة والاشتراطات الفنية", "Quality, safety, and technical standards"),
        ),
    },
    "operational": {
        "title_ar": "الدراسة التشغيلية",
        "title_en": "Operational study",
        "fields": (
            ("organization", "الهيكل التنظيمي والمسؤوليات", "Organization and responsibilities"),
            ("staffing", "العمالة والمهارات والتكلفة", "Staffing, skills, and labor cost"),
            ("supply_chain", "المشتريات والمخزون وسلسلة الإمداد", "Procurement, inventory, and supply chain"),
            ("production_plan", "خطة التشغيل والطاقة والورديات", "Operating plan, capacity, and shifts"),
            ("maintenance", "الصيانة واستمرارية الأعمال", "Maintenance and business continuity"),
            ("logistics_service", "النقل والتوزيع وخدمة العملاء", "Logistics, distribution, and customer service"),
        ),
    },
    "legal": {
        "title_ar": "الدراسة القانونية والتنظيمية",
        "title_en": "Legal and regulatory study",
        "fields": (
            ("entity_ownership", "الشكل القانوني والملكية", "Legal form and ownership"),
            ("licenses_permits", "التراخيص والموافقات المطلوبة", "Required licenses and permits"),
            ("land_building", "الأرض والبناء وحق الانتفاع", "Land, construction, and occupancy rights"),
            ("environment_hse", "البيئة والسلامة والصحة المهنية", "Environment, health, and occupational safety"),
            ("labor_tax", "العمل والتأمينات والضرائب", "Labor, social insurance, and taxation"),
            ("contracts_ip", "العقود والملكية الفكرية وحماية البيانات", "Contracts, intellectual property, and data protection"),
        ),
    },
}

SECTION_IDS = tuple(SECTION_DEFINITIONS)

SECTION_SOURCE_TOPICS = {
    "market": ("demographics", "prices", "labor", "population", "business", "industry", "national_accounts"),
    "technical": ("industrial_licensing", "industrial_laws", "factory_requirements", "industry", "environmental_impact_assessment", "environmental_permits", "environmental_guidelines", "environmental_licensing"),
    "operational": ("labor", "employment", "workforce", "industry", "business"),
    "legal": ("investment_licensing", "investment_registration", "industrial_licensing", "labor_law", "taxation", "vat", "environmental_impact_assessment", "environmental_permits", "environmental_licensing"),
}


def _text(value, field):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be text.")
    value = value.strip()
    if any(ord(char) < 32 and char not in "\n\t" for char in value):
        raise ValueError(f"{field} contains control characters.")
    return value


def _validate_evidence_records(evidence_records):
    if not isinstance(evidence_records, (list, tuple)):
        raise ValueError("evidence_records must be a list or tuple.")
    by_id = {}
    for index, raw in enumerate(evidence_records):
        try:
            record = validate_evidence_record(raw)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"evidence_records[{index}] is invalid: {exc}") from exc
        record_id = record["record_id"]
        if record_id in by_id:
            raise ValueError(f"Duplicate evidence record_id: {record_id}.")
        by_id[record_id] = record
    return by_id


def evaluate_study_sections(sections, evidence_records, as_of=None, max_age_days=365):
    """Validate four study sections and their claim-level source links.

    A section is never marked approved or complete. The strongest status means
    all required narrative fields have at least one structurally valid sourced
    record linked, and the section is still awaiting substantive human review.
    """
    if not isinstance(sections, dict):
        raise ValueError("sections must be a mapping.")
    unknown_sections = set(sections) - set(SECTION_IDS)
    if unknown_sections:
        raise ValueError(f"Unknown study sections: {sorted(unknown_sections)}.")
    if isinstance(max_age_days, bool) or not isinstance(max_age_days, int) or max_age_days < 0:
        raise ValueError("max_age_days must be a non-negative integer.")
    if as_of is not None and not isinstance(as_of, (date, datetime)):
        raise ValueError("as_of must be a date or datetime.")
    evidence_by_id = _validate_evidence_records(evidence_records)

    results = {}
    for section_id, definition in SECTION_DEFINITIONS.items():
        raw_section = sections.get(section_id, {})
        if not isinstance(raw_section, dict) or set(raw_section) - {"responses", "evidence_by_field"}:
            raise ValueError(f"sections[{section_id}] has an invalid structure.")
        responses = raw_section.get("responses", {})
        evidence_by_field = raw_section.get("evidence_by_field", {})
        if not isinstance(responses, dict) or not isinstance(evidence_by_field, dict):
            raise ValueError(f"sections[{section_id}] responses and evidence_by_field must be mappings.")
        allowed_fields = {field_id for field_id, _, _ in definition["fields"]}
        if set(responses) - allowed_fields or set(evidence_by_field) - allowed_fields:
            raise ValueError(f"sections[{section_id}] contains unknown field identifiers.")

        missing_fields = []
        unsupported_links = []
        stale_links = []
        field_results = []
        sourced_fields = 0
        for field_id, label_ar, label_en in definition["fields"]:
            response = _text(responses.get(field_id, ""), f"{section_id}.{field_id}")
            raw_ids = evidence_by_field.get(field_id, [])
            if not isinstance(raw_ids, list) or any(not isinstance(item, str) or not item.strip() for item in raw_ids):
                raise ValueError(f"{section_id}.{field_id} evidence links must be a list of record IDs.")
            if len(raw_ids) != len(set(raw_ids)):
                raise ValueError(f"{section_id}.{field_id} contains duplicate evidence IDs.")
            linked_records = []
            for record_id in raw_ids:
                record = evidence_by_id.get(record_id)
                if record is None or record["evidence_type"] not in SOURCED_TYPES:
                    unsupported_links.append(record_id)
                    continue
                freshness = freshness_status(record, as_of=as_of, max_age_days=max_age_days)
                linked_records.append({
                    "record_id": record_id,
                    "source_id": record.get("source_id", ""),
                    "publisher": record["publisher"],
                    "source_url": record["source_url"],
                    "publication_date": record["publication_date"],
                    "license_status": record["license_status"],
                    "freshness": freshness,
                })
                if freshness != "current":
                    stale_links.append(record_id)
            current_links = [
                record for record in linked_records if record["freshness"] == "current"
            ]
            if response:
                if current_links:
                    sourced_fields += 1
                else:
                    missing_fields.append(field_id + ":source")
            else:
                missing_fields.append(field_id + ":content")
            field_results.append({
                "field_id": field_id,
                "label_ar": label_ar,
                "label_en": label_en,
                "response": response,
                "evidence": linked_records,
            })

        content_missing = [item for item in missing_fields if item.endswith(":content")]
        evidence_missing = [item for item in missing_fields if item.endswith(":source")]
        required_count = len(definition["fields"])
        if len(content_missing) == required_count:
            status = "not_started"
        elif content_missing:
            status = "incomplete"
        elif sourced_fields == required_count:
            status = "evidence_linked_review_required"
        elif sourced_fields:
            status = "partially_sourced_review_required"
        else:
            status = "draft_unsubstantiated"

        results[section_id] = {
            "section_id": section_id,
            "title_ar": definition["title_ar"],
            "title_en": definition["title_en"],
            "status": status,
            "required_fields": required_count,
            "completed_fields": required_count - len(content_missing),
            "sourced_fields": sourced_fields,
            "missing_content_fields": [item.split(":")[0] for item in content_missing],
            "missing_evidence_fields": [item.split(":")[0] for item in evidence_missing],
            "unsupported_evidence_ids": sorted(set(unsupported_links)),
            "stale_evidence_ids": sorted(set(stale_links)),
            "fields": field_results,
            "human_review_required": True,
        }
    return {
        "sections": results,
        "overall_status": (
            "evidence_linked_review_required"
            if all(item["status"] == "evidence_linked_review_required" for item in results.values())
            else "review_incomplete"
        ),
        "human_review_required": True,
        "note": (
            "Evidence links establish traceability only. They do not prove that "
            "the source supports the claim, that the source is authoritative, "
            "that reuse is licensed, or that legal/technical requirements are met."
        ),
    }


def build_study_section_summary_rows(evaluation, is_ar=True):
    """Create bilingual report rows for section completeness and evidence gaps."""
    if not isinstance(evaluation, dict) or not isinstance(evaluation.get("sections"), dict):
        raise ValueError("evaluation must be a study-section evaluation result.")
    status_labels = {
        "not_started": ("لم يبدأ", "Not started"),
        "incomplete": ("محتوى غير مكتمل", "Content incomplete"),
        "draft_unsubstantiated": ("مسودة بلا أدلة مصدرية كافية", "Draft without linked sources"),
        "partially_sourced_review_required": ("موثق جزئياً — يتطلب مراجعة", "Partially sourced — review required"),
        "evidence_linked_review_required": ("مرتبط بالأدلة — يتطلب مراجعة بشرية", "Evidence-linked — human review required"),
    }
    rows = []
    for section_id, item in evaluation["sections"].items():
        ar_status, en_status = status_labels[item["status"]]
        rows.append({
            ("القسم" if is_ar else "Section"): item["title_ar"] if is_ar else item["title_en"],
            ("الحالة" if is_ar else "Status"): ar_status if is_ar else en_status,
            ("الحقول المكتملة" if is_ar else "Content fields complete"): f'{item["completed_fields"]}/{item["required_fields"]}',
            ("الحقول المرتبطة بمصدر" if is_ar else "Fields linked to sources"): f'{item["sourced_fields"]}/{item["required_fields"]}',
            ("حقول بلا محتوى" if is_ar else "Fields missing content"): len(item["missing_content_fields"]),
            ("حقول بلا مصدر" if is_ar else "Fields missing sources"): len(item["missing_evidence_fields"]),
            ("روابط أدلة قديمة" if is_ar else "Stale evidence links"): len(item["stale_evidence_ids"]),
        })
    return rows


def build_study_section_detail_rows(evaluation, is_ar=True):
    """Create traceable narrative rows with source metadata for PDF/Excel."""
    if not isinstance(evaluation, dict) or not isinstance(evaluation.get("sections"), dict):
        raise ValueError("evaluation must be a study-section evaluation result.")
    rows = []
    for item in evaluation["sections"].values():
        for field in item["fields"]:
            evidence_text = []
            for record in field["evidence"]:
                evidence_text.append(
                    f'{record.get("source_id", "")} | {record["record_id"]} | {record["publisher"]} | '
                    f'{record["publication_date"]} | {record["freshness"]} | '
                    f'{record["license_status"]} | {record["source_url"]}'
                )
            rows.append({
                ("القسم" if is_ar else "Section"): item["title_ar"] if is_ar else item["title_en"],
                ("المحور" if is_ar else "Topic"): field["label_ar"] if is_ar else field["label_en"],
                ("محتوى الدراسة" if is_ar else "Study narrative"): field["response"] or ("لم يُدخل" if is_ar else "Not provided"),
                ("الأدلة المرتبطة" if is_ar else "Linked evidence"): "\n".join(evidence_text) if evidence_text else ("لا يوجد مصدر مرتبط" if is_ar else "No source linked"),
            })
    return rows
