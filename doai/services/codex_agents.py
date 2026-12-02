"""Task-focused Codex profiles sharing the existing CLI account."""

PROFILES = (
    ('codex_astra', 'Astra · сложные задачи', 'gpt-6-astra', 'Handle complex planning, architecture, and difficult multi-step problems.'),
    ('codex_sol', 'Sol · разработка', 'gpt-6.1-sol', 'Handle coding, debugging, and implementation tasks.'),
    ('codex_terra', 'Terra · интерфейс', 'gpt-6.1-terra', 'Handle interface design, visual reasoning, and clear writing.'),
    ('codex_luna', 'Luna · быстрые задачи', 'gpt-6-luna', 'Handle short, focused questions and routine tasks.'),
    ('codex_review', 'Sol · проверка', 'gpt-6-sol', 'Review plans and code for concrete errors, risks, and missing requirements.'),
)

BY_ID = {identifier: (name, model, role) for identifier, name, model, role in PROFILES}


def is_codex_agent(identifier):
    return identifier in ('catalog_codex', 'codex_team') or identifier in BY_ID
