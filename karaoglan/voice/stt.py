from __future__ import annotations
import io, json, uuid, urllib.request, wave

class VoiceError(Exception): ...

def _groq(audio_wav: bytes) -> str:
    from karaoglan.config import get_secret
    key = get_secret("groq")
    if not key:
        raise VoiceError("Groq anahtarı yok")
    b = uuid.uuid4().hex
    def field(n, v): return f'--{b}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'.encode()
    body = field("model", "whisper-large-v3-turbo") + field("language", "tr") + (
        f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode()
        + audio_wav + f"\r\n--{b}--\r\n".encode())
    req = urllib.request.Request("https://api.groq.com/openai/v1/audio/transcriptions", data=body,
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": f"multipart/form-data; boundary={b}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())["text"].strip()

def _local(audio_wav: bytes) -> str:
    from faster_whisper import WhisperModel
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = model.transcribe(io.BytesIO(audio_wav), language="tr")
    return " ".join(s.text.strip() for s in segs).strip()

def transcribe(audio_wav: bytes, groq_fn=None, local_fn=None) -> str:
    try:
        return (groq_fn or _groq)(audio_wav)
    except Exception:
        pass
    try:
        return (local_fn or _local)(audio_wav)
    except Exception as e:
        raise VoiceError(f"Ses tanınamadı: {e}") from e

def _sd_record(seconds: float) -> bytes:
    import sounddevice as sd
    rate = 16000
    data = sd.rec(int(seconds * rate), samplerate=rate, channels=1, dtype="int16"); sd.wait()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(data.tobytes())
    return buf.getvalue()

def record_clip(seconds: float, backend=None) -> bytes | None:
    """Mikrofon yoksa/açılamazsa None döner; arayüz yazıyla devam eder."""
    try:
        return (backend or _sd_record)(seconds)
    except Exception:
        return None

def transcribe_local(audio_wav: bytes) -> str:
    """Şifre gibi hassas sesler için: yalnızca yerel model, buluta gönderilmez."""
    try:
        return _local(audio_wav)
    except Exception as e:
        raise VoiceError(f"Yerel ses tanıma çalışmadı: {e}") from e
