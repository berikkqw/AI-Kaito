from doai.services.social_browser import allowed,story_url
from doai.services.social_browser import SocialBrowser,SocialSession,side_positions,instagram_target
from unittest.mock import Mock,patch

def test_official_login_navigation_boundaries():
    assert allowed('instagram','https://www.instagram.com/accounts/login/')
    assert allowed('telegram','https://web.telegram.org/k/')
    assert allowed('whatsapp','https://web.whatsapp.com/')
    for url in ('https://instagram.com.evil.test/','file:///secret','https://x:y@instagram.com/','http://instagram.com/'):
        assert not allowed('instagram',url)
    assert not allowed('telegram','https://instagram.com/')

def test_story_cards_only_open_instagram_story_paths():
    assert story_url('https://www.instagram.com/stories/example/123/')
    assert not story_url('https://www.instagram.com/accounts/login/')
    assert not story_url('https://evil.test/stories/example/')


def test_each_service_keeps_its_own_page_and_story_tray(qt_app):
    bridge=Mock();bridge.window=None
    with patch('doai.services.social_browser.SocialSession') as factory:
        sessions=[Mock(),Mock(),Mock()];factory.side_effect=sessions
        for session in sessions:session.snapshot.return_value={'visible':True}
        sessions[0].stories=[{'name':'sample'}]
        hub=SocialBrowser(bridge)
        try:
            for name in ('instagram','telegram','whatsapp','instagram'):hub.open(name)
            assert factory.call_count==3
            assert sessions[0].open.call_count==2
            assert hub.snapshot()['stories']==[{'name':'sample'}]
            for session in sessions:session.close.assert_not_called()
        finally:hub.close()
        for session in sessions:session.close.assert_called_once()


def test_services_restore_only_if_kaito_hid_them(qt_app):
    bridge=Mock();bridge.level=3;bridge.window.isVisible.return_value=True;bridge.window.visibility.return_value=2
    session=SocialSession(bridge);session.window=Mock();session.window.isVisible.return_value=True
    def hide():session.restore=False;session.window.isVisible.return_value=False
    def show():session.restore=False;session.window.isVisible.return_value=True
    session.hide=Mock(side_effect=hide);session.show=Mock(side_effect=show)
    bridge.level=1;session.sync();assert session.restore
    bridge.level=3;session.sync();session.show.assert_called_once()
    session.hide();session.sync();assert session.show.call_count==1
    session.window=None


def test_side_windows_use_both_sides_without_overlapping_on_large_monitor():
    anchor=(660,40,420,225);area=(0,0,1920,1080);sizes=[(300,400)]*3+[(300,300)]
    positions=side_positions(anchor,area,sizes)
    assert positions[0]==(1092,40) and positions[1]==(348,40)
    # There is enough room: no two windows should overlap.
    rects=[anchor]+[(*pos,*size) for pos,size in zip(positions,sizes)]
    for i,(x,y,w,h) in enumerate(rects):
        assert 0<=x<=1920-w and 0<=y<=1080-h
        for a,b,c,d in rects[:i]:assert x+w<=a or a+c<=x or y+h<=b or b+d<=y


def test_side_windows_stay_on_negative_coordinate_monitor():
    for (x,y),(w,h) in zip(side_positions((-1700,50,420,225),(-1920,0,1920,1080),[(300,400)]*4),[(300,400)]*4):
        assert -1920<=x<=-w and 0<=y<=1080-h


def test_instagram_toolbar_targets_are_narrowly_scoped():
    for path in ('/','/direct/inbox/','/accounts/activity/','/stories/example/123/'):
        assert instagram_target('https://www.instagram.com'+path)
    for url in ('https://evil.test/direct/inbox/','https://www.instagram.com/reels/','https://www.instagram.com/explore/'):
        assert not instagram_target(url)


def test_pinned_social_window_remains_open_when_kaito_collapses(qt_app):
    bridge=Mock();bridge.level=1;bridge.window.isVisible.return_value=False
    session=SocialSession(bridge);session.window=Mock();session.window.isVisible.return_value=True
    session.pinned=True;session.hide=Mock();session.sync();session.hide.assert_not_called()
    session.pinned=False;session.sync();session.hide.assert_called_once()
    session.window=None


def test_manual_windows_are_reserved_in_automatic_layout():
    positions=side_positions((660,40,420,225),(0,0,1920,1080),[(300,400)],reserved=[(1092,40,300,400)])
    assert positions==[(348,40)]
