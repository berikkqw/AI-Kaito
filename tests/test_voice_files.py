from doai.services import voice_files

def test_local_files_are_exact_and_unambiguous(tmp_path, monkeypatch):
    roots=[tmp_path/name for name in ('Downloads','Documents','Desktop')]
    for root in roots:root.mkdir()
    monkeypatch.setattr(voice_files.platform_win,'default_folders',lambda:roots)
    assert voice_files.parse('жүктеулер аш') == ('local_folder',str(roots[0]))
    file=roots[1]/'есеп.txt';file.write_text('test')
    assert voice_files.parse('есеп.txt файлын аш') == ('document',str(file.resolve()))
    (roots[0]/'есеп.txt').write_text('other')
    assert voice_files.parse('есеп.txt файлын аш') is None
    assert voice_files.parse('open missing.txt') is None
    exe=roots[1]/'run.exe';exe.write_text('test')
    assert voice_files.parse('open '+str(exe)) is None
    assert voice_files.parse('open '+str(roots[1])) == ('local_folder',str(roots[1].resolve()))
