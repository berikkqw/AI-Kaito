if __name__ == "__main__":
    import sys
    # Native iPhone jobs run in their own short-lived process. Do not load the
    # assistant window or its AI/voice services in that helper.
    if '--iphone-helper' in sys.argv:
        from doai.services.iphone_native import helper_main
        raise SystemExit(helper_main())
    try:
        from doai.island import main
        raise SystemExit(main())
    except Exception:
        # Preserve startup diagnostics even in the windowless executable.
        import os,traceback
        from pathlib import Path
        directory=Path(os.environ.get('DOAI_DATA_DIR') or Path(os.environ.get('APPDATA',str(Path.home())))/'DoAI')
        try:
            directory.mkdir(parents=True,exist_ok=True)
            (directory/'startup-error.log').write_text(traceback.format_exc()[-20000:],encoding='utf-8')
        except OSError:pass
        raise SystemExit(1)
