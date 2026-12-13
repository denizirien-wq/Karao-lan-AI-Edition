from __future__ import annotations
import io, json, uuid, urllib.request, wave, threading, time

class VoiceError(Exception): ...

_LOCAL_MODEL = None
_LOCAL_MODEL_LOCK = threading.Lock()
_LOCAL_MODEL_TIMER = None
_LOCAL_MODEL_IDLE_SECONDS = 240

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

def release_local_model() -> bool:
    """Boşta kalan yerel Whisper modelini bellekten bırakır."""
    global _LOCAL_MODEL, _LOCAL_MODEL_TIMER
    with _LOCAL_MODEL_LOCK:
        if _LOCAL_MODEL is None:
            return False
        if _LOCAL_MODEL_TIMER is not None:
            _LOCAL_MODEL_TIMER.cancel()
        _LOCAL_MODEL = None
        _LOCAL_MODEL_TIMER = None
    import gc
    gc.collect()
    return True

def _schedule_model_release():
    global _LOCAL_MODEL_TIMER
    if _LOCAL_MODEL_TIMER is not None:
        _LOCAL_MODEL_TIMER.cancel()
    _LOCAL_MODEL_TIMER = threading.Timer(_LOCAL_MODEL_IDLE_SECONDS, release_local_model)
    _LOCAL_MODEL_TIMER.daemon = True
    _LOCAL_MODEL_TIMER.start()

def _get_local_model():
    global _LOCAL_MODEL
    with _LOCAL_MODEL_LOCK:
        if _LOCAL_MODEL is None:
            from faster_whisper import WhisperModel
            _LOCAL_MODEL = WhisperModel("small", device="cpu", compute_type="int8")
        _schedule_model_release()
        return _LOCAL_MODEL

def _local(audio_wav: bytes) -> str:
    model = _get_local_model()
    segs, _ = model.transcribe(io.BytesIO(audio_wav), language="tr", vad_filter=True)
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

def _wav_bytes(chunks: list[bytes], rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(b"".join(chunks))
    return buf.getvalue()

def listen_for_utterance(stop_event, *, rate: int = 16000, frame_ms: int = 250,
                         silence_seconds: float = 1.0, max_seconds: float = 12.0,
                         min_seconds: float = 0.35, threshold: int = 420) -> bytes | None:
    """Stream mikrofonu tek oturumda açık tutar; RMS tabanlı sessizlik algılamasıyla cümleyi keser."""
    try:
        import sounddevice as sd
        import numpy as np
        frame_samples = int(rate * frame_ms / 1000)
        chunks: list[bytes] = []
        started = False
        silence = 0.0
        elapsed = 0.0
        with sd.InputStream(samplerate=rate, channels=1, dtype="int16", blocksize=frame_samples) as stream:
            while not stop_event.is_set():
                data, overflowed = stream.read(frame_samples)
                if overflowed:
                    continue
                raw = data.tobytes()
                rms = float(np.sqrt(np.mean(np.square(data.astype("float32")))))
                if rms >= threshold:
                    started = True
                    elapsed += frame_ms / 1000
                    silence = 0.0
                    chunks.append(raw)
                elif started:
                    elapsed += frame_ms / 1000
                    chunks.append(raw)
                    silence += frame_ms / 1000
                    if silence >= silence_seconds:
                        break
                if started and elapsed >= max_seconds:
                    break
        duration = len(chunks) * frame_ms / 1000
        if stop_event.is_set() or not started or duration < min_seconds:
            return None
        return _wav_bytes(chunks, rate)
    except Exception as exc:
        raise VoiceError(f"Mikrofon açılamadı veya ses akışı kesildi: {exc}") from exc

def _sd_record(seconds: float) -> bytes:
    import sounddevice as sd
    rate = 16000
    data = sd.rec(int(seconds * rate), samplerate=rate, channels=1, dtype="int16"); sd.wait()
    return _wav_bytes([data.tobytes()], rate)

def record_clip(seconds: float, backend=None) -> bytes | None:
    """Mikrofon yoksa/açılamazsa None döner; arayüz yazıyla devam eder."""
    try:
        return (backend or _sd_record)(seconds)
    except Exception:
        return None

def transcribe_local(audio_wav: bytes) -> str:
    """Uyandırma sözcüğü ve hassas sesler için yalnızca yerel model."""
    try:
        return _local(audio_wav)
    except Exception as e:
        raise VoiceError(f"Yerel ses tanıma çalışmadı: {e}") from e
