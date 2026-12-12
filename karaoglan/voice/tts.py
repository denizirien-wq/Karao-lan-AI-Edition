from __future__ import annotations
import asyncio, os, subprocess, tempfile, time


def _edge_tts(text: str, voice: str | None = None) -> None:
    """Ücretsiz Edge çevrimiçi TTS; varsayılan Türkçe kadın sesi."""
    import edge_tts
    import pygame
    voice = voice or os.environ.get("KARAOGLAN_TTS_VOICE", "tr-TR-EmelNeural")
    fd, out = tempfile.mkstemp(prefix="karaoglan_", suffix=".mp3")
    os.close(fd)
    async def create():
        communicate = edge_tts.Communicate(text, voice, rate="+0%")
        await asyncio.wait_for(communicate.save(out), timeout=12)
    try:
        asyncio.run(create())
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        pygame.mixer.music.load(out)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            time.sleep(0.08)
        pygame.mixer.music.unload()
    finally:
        try:
            os.remove(out)
        except OSError:
            pass


def _piper(text: str) -> None:
    model = os.environ.get("KARAOGLAN_PIPER_MODEL")
    if not model:
        raise RuntimeError("Piper Türkçe ses modeli ayarlı değil")
    out = os.path.join(tempfile.gettempdir(), "karaoglan_tts.wav")
    subprocess.run(["piper", "--model", model, "--output_file", out], input=text.encode("utf-8"), check=True, timeout=60)
    subprocess.run(["powershell", "-NoProfile", "-Command", f"(New-Object Media.SoundPlayer '{out}').PlaySync()"], check=True, timeout=60)


def _system_voice(text: str, gender: str | None = None) -> None:
    ps = r"""
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$voices = $synth.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -eq 'tr-TR' }
$voice = $voices | Where-Object { $_.VoiceInfo.Gender.ToString() -eq $env:KARAOGLAN_VOICE_GENDER } | Select-Object -First 1
if (-not $voice -and $env:KARAOGLAN_VOICE_GENDER -eq 'Female') { throw "Türkçe kadın Windows sesi yüklü değil; Edge EmelNeural sesi de kullanılamadı." }
if (-not $voice) { $voice = $voices | Select-Object -First 1 }
if (-not $voice) { throw "Windows SAPI tr-TR sesi bulunamadı" }
$synth.SelectVoice($voice.VoiceInfo.Name)
$synth.Speak($env:KARAOGLAN_TEXT)
$synth.Dispose()
"""
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], env={**os.environ, "KARAOGLAN_TEXT": text, "KARAOGLAN_VOICE_GENDER": gender or "Female"}, check=True, timeout=60)


def speak(text: str, piper_fn=None, system_fn=None, edge_fn=None, voice: str | None = None) -> bool:
    global LAST_TTS_ERROR
    errors = []
    # Entegre edilmiş test fonksiyonları verilmişse dış ağa çıkma.
    gender = "Male" if voice == "tr-TR-AhmetNeural" else "Female"
    if edge_fn is not None or (piper_fn is None and system_fn is None):
        edge_speaker = edge_fn or (lambda value: _edge_tts(value, voice))
        if voice:
            # Yerel Windows sesi ilk kelimeyi daha çabuk başlatır; Edge çevrimiçi yedektir.
            system_speaker = system_fn or (lambda value: _system_voice(value, gender))
            order = (system_speaker, edge_speaker)
        else:
            order = (edge_speaker, piper_fn or _piper, system_fn or _system_voice)
    else:
        order = (piper_fn or _piper, system_fn or _system_voice)
    for fn in order:
        try:
            fn(text)
            LAST_TTS_ERROR = ""
            return True
        except Exception as exc:
            errors.append(str(exc))
    LAST_TTS_ERROR = " | ".join(errors)
    return False


LAST_TTS_ERROR = ""
