"""Enumerations copied from the Phase 2 specification (docs/02-content-infrastructure).
Do not add values here without checking Phase 2 and writing an ADR."""

SOURCE_TYPES = {
    "OFFICIAL_WEBSITE": "R2", "OFFICIAL_DOCS": "R1", "OFFICIAL_PRICING": "R1",
    "OFFICIAL_CHANGELOG": "R1", "OFFICIAL_ANNOUNCEMENT": "R2", "OFFICIAL_LEGAL": "R1",
    "INDEPENDENT_REVIEW": "R3", "DIRECT_TEST": "R1", "COMMUNITY_FEEDBACK": "R4",
    "AI_GENERATED_NOTE": "R5",
}
OFFICIAL_TYPES = {t for t in SOURCE_TYPES if t.startswith("OFFICIAL_")}
SOURCE_STATUS = {"UNCHECKED", "CHECKED", "BROKEN", "INACCESSIBLE", "OUTDATED"}
CLAIM_STATES = {"PROPOSED", "VERIFIED", "UNKNOWN", "DISPUTED", "EXPIRED", "SUPERSEDED"}
TOOL_VERIFICATION = {"UNVERIFIED", "PARTIALLY_VERIFIED", "VERIFIED", "EXPIRED", "DISPUTED"}
EDITORIAL_STATES = {"DISCOVERED", "RESEARCHING", "DRAFT", "VERIFICATION", "EDITORIAL_REVIEW",
                    "APPROVED", "SCHEDULED", "PUBLISHED", "REJECTED", "NEEDS_REVISION",
                    "ARCHIVED", "OUTDATED", "SUSPENDED"}
EVIDENCE_LEVELS = {"E0", "E1", "E2", "E3"}
PRIMARY_CATEGORIES = {  # Phase 1 nine plus the two proposed in ADR 0002 (unapproved)
    "writing", "image-generation", "video-generation", "audio-voice", "coding-development",
    "research-knowledge", "automation-agents", "productivity", "business-marketing",
    "design", "education"}
PRODUCT_TYPES = {"WEB_APP", "DESKTOP_APP", "MOBILE_APP", "BROWSER_EXTENSION", "API_SERVICE",
                 "CLI_TOOL", "MODEL_OR_LIBRARY", "PLUGIN_OR_INTEGRATION", "AGENT_PLATFORM"}
PRICING_MODELS = {"FREE", "FREEMIUM", "FREE_TRIAL_THEN_PAID", "PAID_SUBSCRIPTION", "PAID_ONE_TIME",
                  "USAGE_BASED", "OPEN_SOURCE_FREE", "OPEN_SOURCE_WITH_PAID_HOSTING", "CONTACT_SALES"}
TRI = {"true", "false", "UNKNOWN"}
OPEN_SOURCE = {"PROPRIETARY", "OPEN_SOURCE", "OPEN_WEIGHTS", "SOURCE_AVAILABLE", "UNKNOWN"}
API_AVAIL = {"PUBLIC_API", "PAID_API_ONLY", "WAITLIST", "NONE", "UNKNOWN"}
AVAILABILITY = {"GENERALLY_AVAILABLE", "BETA", "WAITLIST", "REGION_LIMITED", "DEPRECATED",
                "SHUT_DOWN", "UNKNOWN"}

# Volatility classes (Phase 2 doc 06 section 5): days until a verified claim expires.
VOLATILITY_DAYS = {"V1": 30, "V2": 90, "V3": 180, "V4": 365}
FIELD_VOLATILITY = {
    "pricing_details": "V1", "free_plan_available": "V1", "free_plan_limitations": "V1",
    "trial_available": "V1", "key_features": "V2", "api_availability": "V2",
    "integrations": "V2", "availability_status": "V2", "privacy_notes": "V3",
    "commercial_use_notes": "V3", "open_source_status": "V3", "licence_spdx": "V3",
    "developer_name": "V3", "description": "V4", "launch_date": "V4",
}
# Which source types may support which kind of field (Phase 2 doc 06 section 4).
FIELD_ALLOWED_SOURCES = {
    "pricing_details": {"OFFICIAL_PRICING"},
    "free_plan_available": {"OFFICIAL_PRICING"},
    "free_plan_limitations": {"OFFICIAL_PRICING", "OFFICIAL_DOCS"},
    "trial_available": {"OFFICIAL_PRICING"},
    "key_features": {"OFFICIAL_DOCS", "DIRECT_TEST"},
    "api_availability": {"OFFICIAL_DOCS"},
    "integrations": {"OFFICIAL_DOCS"},
    "privacy_notes": {"OFFICIAL_LEGAL"},
    "commercial_use_notes": {"OFFICIAL_LEGAL"},
    "open_source_status": {"OFFICIAL_LEGAL"},
    "licence_spdx": {"OFFICIAL_LEGAL"},
    "availability_status": {"OFFICIAL_WEBSITE", "OFFICIAL_DOCS", "OFFICIAL_CHANGELOG", "OFFICIAL_PRICING"},
    "description": {"OFFICIAL_WEBSITE", "OFFICIAL_DOCS", "OFFICIAL_PRICING"},
    "developer_name": {"OFFICIAL_WEBSITE", "OFFICIAL_LEGAL", "OFFICIAL_DOCS", "OFFICIAL_PRICING"},
}
