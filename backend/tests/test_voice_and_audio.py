import io
import pytest


def test_transcribe_empty_audio_rejected(client):
    res = client.post(
        "/api/v1/voice/transcribe",
        files={"file": ("empty.webm", io.BytesIO(b""), "audio/webm")},
    )
    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "AUDIO_VALIDATION_FAILED"


def test_transcribe_unsupported_format_rejected(client):
    res = client.post(
        "/api/v1/voice/transcribe",
        files={"file": ("script.exe", io.BytesIO(b"MZ1234"), "application/octet-stream")},
    )
    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "AUDIO_VALIDATION_FAILED"


def test_transcribe_oversized_audio_rejected(client, test_settings):
    test_settings.MAX_UPLOAD_MB = 1
    big_bytes = b"0" * (1024 * 1024 + 100)
    res = client.post(
        "/api/v1/voice/transcribe",
        files={"file": ("big.webm", io.BytesIO(big_bytes), "audio/webm")},
    )
    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "AUDIO_VALIDATION_FAILED"


def test_transcribe_valid_audio_mock_provider(client):
    res = client.post(
        "/api/v1/voice/transcribe",
        files={"file": ("command.webm", io.BytesIO(b"RIFFfakewebmdata"), "audio/webm")},
        data={"language_hint": "en"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "completed"
    assert len(body["transcript"]) > 10
    assert body["requires_user_correction"] is False


def test_faster_whisper_decode_audio_compatible_with_pyav():
    import wave
    import av
    from faster_whisper.audio import decode_audio

    major_version = int(av.__version__.split(".")[0])
    assert 11 <= major_version < 19, f"Incompatible PyAV version {av.__version__}; expected >=11,<19"

    wav_buf = io.BytesIO()
    with wave.open(wav_buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b"\x00\x00" * 16000)
    wav_buf.seek(0)

    audio = decode_audio(wav_buf, sampling_rate=16000)
    assert len(audio) == 16000
