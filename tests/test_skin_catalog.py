from pathlib import Path
from doai.services.skin_catalog import ANIME_SKINS,skin_rows,brand_skin

def test_only_user_characters_are_visible():
    assert len(ANIME_SKINS)==14
    for language in ('kk','ru','en'):
        rows=skin_rows(language)
        assert tuple(r['id'] for r in rows)==ANIME_SKINS
        assert all(r['label'] and not r['brand'] for r in rows)
        assert all((Path('doai/ui/characters/chibi')/(r['id']+'.png')).is_file() for r in rows)

def test_legacy_agent_identity_has_new_portrait():
    assert brand_skin('ollama')=='gojo'

def test_catalog_rows_are_fresh_copies():
    rows=skin_rows('en');rows[0]['label']='changed'
    assert skin_rows('en')[0]['label']=='Naruto'


def test_portraits_have_transparent_background_and_visible_subject():
    from PIL import Image
    for name in ANIME_SKINS:
        with Image.open(Path('doai/ui/characters/chibi')/(name+'.png')) as image:
            assert image.mode=='RGBA'
            alpha=image.getchannel('A')
            assert alpha.getextrema()==(0,255)
            assert alpha.getpixel((0,0))==0
            assert image.width>=1024 and image.height>=512
            assert abs(image.width/image.height-2)<.02
            cell_w,cell_h=image.width//4,image.height//2
            for cell in range(8):
                area=alpha.crop(((cell%4)*cell_w,(cell//4)*cell_h,(cell%4+1)*cell_w,(cell//4+1)*cell_h))
                assert area.getextrema()==(0,255), (name,cell)
