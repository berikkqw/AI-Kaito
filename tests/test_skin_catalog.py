from doai.services.skin_catalog import GENERIC_SKINS,BRANDED_SKINS,SKINS,VALID_SKINS,brand_skin,skin_rows


def test_all_choices_are_unique_and_localized():
    assert len(GENERIC_SKINS)==17
    assert len(BRANDED_SKINS)==8
    assert len(SKINS)==len(VALID_SKINS)==26
    for language in ('kk','ru','en'):
        rows=skin_rows(language)
        assert tuple(row['id'] for row in rows)==SKINS
        assert all(row['label'] and row['primary'].startswith('#') and row['secondary'].startswith('#') for row in rows)
        assert sum(row['brand'] for row in rows)==8


def test_provider_identities_do_not_depend_on_account_access():
    assert brand_skin('claude_cli')=='claude'
    assert brand_skin('anthropic')=='claude'
    assert brand_skin('grok_web')=='grok'
    assert brand_skin('codex')=='openai'
    assert brand_skin('copilot')=='github'
    assert brand_skin('ollama')=='ollama'
    assert brand_skin('unknown-custom-provider')=='orbit'


def test_catalog_rows_are_fresh_copies():
    rows=skin_rows('en');rows[0]['label']='changed'
    assert skin_rows('en')[0]['label']=='Agent identity'
