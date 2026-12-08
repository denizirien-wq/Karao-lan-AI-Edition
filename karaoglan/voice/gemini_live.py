from __future__ import annotations

"""Resilient Gemini Live audio session: bounded queues, non-blocking playback and reconnect."""
import asyncio
import queue
import threading

MODEL = "gemini-3.1-flash-live-preview"
MAX_RECONNECTS = 4


class GeminiLiveError(RuntimeError):
    pass


class _ReconnectRequested(Exception):
    pass


class GeminiLiveSession:
    def __init__(self, api_key: str | None, model: str = MODEL):
        self.api_key = api_key
        self.model = model or MODEL

    async def run(self, stop_event: threading.Event, on_text, on_status) -> None:
        if not self.api_key:
            raise GeminiLiveError("Gemini API anahtarı kayıtlı değil.")
        try:
            import sounddevice as sd
            import numpy as np
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise GeminiLiveError(
                "Canlı ses için google-genai, sounddevice ve numpy gerekli. "
                "requirements.txt dosyasını kurun."
            ) from exc

        client = genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(api_version="v1beta"),
        )
        config = {
            "response_modalities": ["AUDIO"],
            "speech_config": {
                "voice_config": {
                    "prebuilt_voice_config": {"voice_name": "Aoede"}
                }
            },
            "input_audio_transcription": {},
            "output_audio_transcription": {},
            "system_instruction": (
                "Sen Karaoğlan'sın. HUNHAX tarafından geliştirilen Türkçe kişisel "
                "asistansın. Yalnızca Türkiye Türkçesiyle, doğal ve anlaşılır konuş. Hancock olarak sıcak, zarif ve kadınsı bir ses tonuyla konuş. "
                "Kısa yanıtlar ver. Bilgisayar işlemlerinde izinli araçları kullan; "
                "riskli işlemler için açık onay iste."
            ),
        }

        attempt = 0
        try:
            while not stop_event.is_set():
                try:
                    on_status(f"Gemini Live bağlanıyor: {self.model}")
                    async with client.aio.live.connect(
                        model=self.model, config=config
                    ) as session:
                        on_status("Gemini Live bağlı. Konuşabilirsiniz.")
                        on_text(f"[Gemini Live bağlandı: {self.model}]")
                        await self._run_session(session, stop_event, on_text, on_status, sd, np, types)
                        if stop_event.is_set():
                            break
                        # The SDK receive iterator may finish after one model turn.
                        # _run_session keeps re-entering it; returning means a task ended.
                        raise ConnectionError("Gemini Live ses görevlerinden biri beklenmedik şekilde sona erdi.")
                except Exception as exc:
                    if stop_event.is_set():
                        break
                    message = str(exc)
                    if "404" in message or "NOT_FOUND" in message or "not found" in message.lower():
                        raise GeminiLiveError(
                            f"Gemini Live modeli bulunamadı veya erişilemiyor ({self.model}, v1beta): {message}"
                        ) from exc
                    if "429" in message or "RESOURCE_EXHAUSTED" in message:
                        raise GeminiLiveError(
                            "Gemini Live kotası dolmuş veya istek sınırına ulaşılmış. "
                            "Kota yenilenene kadar bekleyin. Ayrıntı: " + message
                        ) from exc
                    if "401" in message or "403" in message:
                        raise GeminiLiveError(
                            "Gemini Live API anahtarı/proje erişimi reddedildi: " + message
                        ) from exc
                    attempt += 1
                    if attempt > MAX_RECONNECTS:
                        raise GeminiLiveError(
                            f"Gemini Live {MAX_RECONNECTS} yeniden bağlanma denemesinden sonra açılamadı: {message}"
                        ) from exc
                    delay = min(2 ** (attempt - 1), 8)
                    on_status(f"Bağlantı yenileniyor ({attempt}/{MAX_RECONNECTS})...")
                    on_text(f"[Ses bağlantısı koptu; {delay} saniye sonra yeniden denenecek: {message[:180]}]")
                    await asyncio.sleep(delay)
                else:
                    attempt = 0
        finally:
            close = getattr(client, "close", None)
            if close:
                try:
                    close()
                except Exception:
                    pass
            on_status("Gemini Live oturumu kapatıldı.")

    async def _run_session(self, session, stop_event, on_text, on_status, sd, np, types):
        loop = asyncio.get_running_loop()
        mic_queue: asyncio.Queue[bytes] = asyncio.Queue(maxsize=12)
        playback_queue: queue.Queue = queue.Queue(maxsize=30)
        playback_stop = threading.Event()
        output = sd.OutputStream(samplerate=24000, channels=1, dtype="int16", blocksize=2400)
        output.start()

        def queue_mic_chunk(chunk: bytes):
            if mic_queue.full():
                try:
                    mic_queue.get_nowait()
                except asyncio.QueueEmpty:
                    pass
            try:
                mic_queue.put_nowait(chunk)
            except asyncio.QueueFull:
                pass

        def mic_callback(indata, frames, time_info, status):
            if status:
                on_status(f"Mikrofon uyarısı: {status}")
            if not stop_event.is_set():
                chunk = bytes(indata)
                loop.call_soon_threadsafe(queue_mic_chunk, chunk)

        def playback_worker():
            while not playback_stop.is_set() or not playback_queue.empty():
                try:
                    samples = playback_queue.get(timeout=0.1)
                except queue.Empty:
                    continue
                try:
                    output.write(samples)
                except Exception as exc:
                    on_status(f"Hoparlör oynatma hatası: {exc}")
                    break

        worker = threading.Thread(target=playback_worker, name="KaraoglanAudioPlayback", daemon=True)
        worker.start()

        async def send_audio():
            with sd.RawInputStream(
                samplerate=16000, blocksize=1600, channels=1,
                dtype="int16", callback=mic_callback
            ):
                while not stop_event.is_set():
                    try:
                        chunk = await asyncio.wait_for(mic_queue.get(), timeout=0.25)
                    except asyncio.TimeoutError:
                        continue
                    await session.send_realtime_input(
                        audio=types.Blob(data=chunk, mime_type="audio/pcm;rate=16000")
                    )

        async def receive_audio():
            while not stop_event.is_set():
                # Live SDK receive() can end after a completed turn; enter it again
                # so the same connection remains ready for the next user utterance.
                async for response in session.receive():
                    if stop_event.is_set():
                        return
                    go_away = getattr(response, "go_away", None)
                    if go_away is not None:
                        remaining = getattr(go_away, "time_left", None)
                        on_text(f"[Gemini GoAway gönderdi; oturum yenilenecek. Kalan süre: {remaining}]")
                        raise _ReconnectRequested("Gemini Live sunucusu GoAway gönderdi.")
                    content = getattr(response, "server_content", None)
                    if not content:
                        continue
                    turn = getattr(content, "model_turn", None)
                    for part in (getattr(turn, "parts", None) or []):
                        inline = getattr(part, "inline_data", None)
                        data = getattr(inline, "data", None) if inline else None
                        if data:
                            samples = np.frombuffer(data, dtype=np.int16).copy()
                            if playback_queue.full():
                                try:
                                    playback_queue.get_nowait()
                                except queue.Empty:
                                    pass
                            try:
                                playback_queue.put_nowait(samples)
                            except queue.Full:
                                pass
                        text = getattr(part, "text", None)
                        if text:
                            on_text(text)
                    input_tx = getattr(content, "input_transcription", None)
                    if input_tx and getattr(input_tx, "text", None):
                        recognized = input_tx.text.strip()
                        if recognized:
                            on_text("Sen: " + recognized)
                    output_tx = getattr(content, "output_transcription", None)
                    if output_tx and getattr(output_tx, "text", None):
                        on_text("Karaoğlan: " + output_tx.text)
                if not stop_event.is_set():
                    await asyncio.sleep(0)

        sender = asyncio.create_task(send_audio(), name="KaraoglanMicSender")
        receiver = asyncio.create_task(receive_audio(), name="KaraoglanLiveReceiver")
        stop_waiter = asyncio.create_task(asyncio.to_thread(stop_event.wait))
        try:
            done, pending = await asyncio.wait(
                {sender, receiver, stop_waiter},
                return_when=asyncio.FIRST_COMPLETED,
            )
            for task in pending:
                task.cancel()
            await asyncio.gather(*pending, return_exceptions=True)
            for task in done:
                if task is stop_waiter:
                    continue
                exc = task.exception()
                if exc:
                    raise exc
        finally:
            for task in (sender, receiver, stop_waiter):
                if not task.done():
                    task.cancel()
            await asyncio.gather(sender, receiver, stop_waiter, return_exceptions=True)
            playback_stop.set()
            await asyncio.to_thread(worker.join, 2.0)
            try:
                output.stop()
                output.close()
            except Exception:
                pass
