"""Category taxonomy, static copy of the authoritative Phase 2 document (docs/02-content-infrastructure/04-categories-and-taxonomy.md).
The Worker bundles only its own directory, so the list is embedded instead of parsed at import. tests/test_content_port.py checks it against the doc."""
_CATS = [("writing", "Writing"), ("image-generation", "Image Generation"), ("video-generation", "Video Generation"), ("audio-voice", "Audio and Voice"),
         ("coding-development", "Coding and Development"), ("research-knowledge", "Research and Knowledge"), ("automation-agents", "Automation and Agents"),
         ("productivity", "Productivity"), ("business-marketing", "Business and Marketing"), ("design", "Design"), ("education", "Education")]
_SUBS = {"writing": ["marketing-copy", "long-form", "email-and-messaging", "editing-and-grammar", "translation"],
         "design": ["presentations", "ui-ux", "brand-and-logo", "graphic-layout"],
         "image-generation": ["text-to-image", "image-editing", "upscaling-and-restoration", "product-photos"],
         "education": ["tutoring", "study-tools", "course-creation", "language-learning"],
         "automation-agents": ["workflow-automation", "ai-agents", "browser-automation", "chatbots-for-business"],
         "research-knowledge": ["answer-engines", "document-qa", "literature-search", "data-analysis"],
         "productivity": ["meeting-notes", "note-taking", "task-and-calendar", "personal-assistants"],
         "audio-voice": ["transcription", "text-to-speech", "music-generation", "audio-cleanup", "voice-cloning"],
         "video-generation": ["text-to-video", "avatar-video", "video-editing-assist", "short-form-clips"],
         "coding-development": ["code-assistants", "code-review-and-testing", "app-builders", "data-and-sql"],
         "business-marketing": ["seo-and-content", "social-media", "customer-support", "sales-outreach", "finance-and-ops"]}
PRIMARY_CATEGORIES = frozenset(s for s, _ in _CATS)
_LABELS = dict(_CATS)


def categories():
    return list(_CATS)


def label(slug):
    return _LABELS.get(slug) or slug.replace("-", " ").title()


def is_category(slug):
    return slug in PRIMARY_CATEGORIES


def subcategories(slug):
    return list(_SUBS.get(slug, []))


def sub_label(sub):
    return sub.replace("-", " ").title()
