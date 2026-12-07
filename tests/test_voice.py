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
