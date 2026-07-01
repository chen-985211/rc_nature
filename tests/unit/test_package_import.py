def test_should_import_notification_service_package() -> None:
    import notification_service

    assert notification_service.__name__ == "notification_service"
