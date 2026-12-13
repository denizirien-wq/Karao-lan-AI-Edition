import unittest
from karaoglan.voice import stt, tts

def boom(*a, **k): raise RuntimeError("x")
class VoiceTests(unittest.TestCase):
    def test_stt_uses_groq_first(self):
        self.assertEqual(stt.transcribe(b"w", groq_fn=lambda a: "selam", local_fn=boom), "selam")
    def test_stt_falls_back_to_local(self):
        self.assertEqual(stt.transcribe(b"w", groq_fn=boom, local_fn=lambda a: "yerel"), "yerel")
    def test_stt_both_fail_raises_voice_error(self):
        with self.assertRaises(stt.VoiceError): stt.transcribe(b"w", groq_fn=boom, local_fn=boom)
    def test_tts_falls_back_to_system_voice(self):
        used = []; tts.speak("merhaba", piper_fn=boom, system_fn=used.append); self.assertEqual(used, ["merhaba"])
    def test_tts_never_raises_if_all_fail(self):
        self.assertFalse(tts.speak("x", piper_fn=boom, system_fn=boom))
    def test_no_microphone_is_handled(self):
        self.assertIsNone(stt.record_clip(3, backend=boom))

    def test_tts_prefers_injected_edge_tts(self):
        used = []
        self.assertTrue(tts.speak("merhaba", edge_fn=used.append))
        self.assertEqual(used, ["merhaba"])

    def test_wav_bytes_writes_valid_mono_wave(self):
        import wave, io
        payload = stt._wav_bytes([b"\\x00\\x00" * 160])
        with wave.open(io.BytesIO(payload), "rb") as wav:
            self.assertEqual(wav.getnchannels(), 1)
            self.assertEqual(wav.getframerate(), 16000)
            self.assertEqual(wav.getnframes(), 160)

    def test_local_model_cache_reuses_loaded_model(self):
        previous = stt._LOCAL_MODEL
        sentinel = object()
        try:
            stt._LOCAL_MODEL = sentinel
            self.assertIs(stt._get_local_model(), sentinel)
        finally:
            stt._LOCAL_MODEL = previous

    def test_idle_local_model_can_be_released(self):
        previous = stt._LOCAL_MODEL
        try:
            stt._LOCAL_MODEL = object()
            self.assertTrue(stt.release_local_model())
            self.assertIsNone(stt._LOCAL_MODEL)
        finally:
            stt._LOCAL_MODEL = previous
