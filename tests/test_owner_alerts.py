from flight_deals import owner_alerts, telegram


def test_chat_ids_go_only_to_private_chats(monkeypatch):
    updates = {"result": [
        {"message": {"chat": {"id": 7, "type": "private"}}},
        {"message": {"chat": {"id": 7, "type": "private"}}},
        {"message": {"chat": {"id": -9, "type": "group"}}},
        {"channel_post": {"chat": {"id": -5, "type": "channel"}}},
    ]}
    sent = []
    monkeypatch.setattr(telegram, "request_json", lambda url: updates)
    monkeypatch.setattr(owner_alerts, "send_message", lambda *message: sent.append(message))
    owner_alerts.send_chat_ids("token")
    assert sent == [("Your chat ID is <code>7</code>", 7, "token")]


def test_no_alert_without_an_owner(monkeypatch):
    sent = []
    monkeypatch.setattr(owner_alerts, "send_message", lambda *message: sent.append(message))
    owner_alerts.alert_owner(None, "token")
    assert sent == []
    owner_alerts.alert_owner("7", "token")
    assert len(sent) == 1
