if __name__ == "__main__":
    import sys
    # Native iPhone jobs run in their own short-lived process. Do not load the
    # assistant window or its AI/voice services in that helper.
    if '--iphone-helper' in sys.argv:
        from doai.services.iphone_native import helper_main
        raise SystemExit(helper_main())
    from doai.island import main
    raise SystemExit(main())
