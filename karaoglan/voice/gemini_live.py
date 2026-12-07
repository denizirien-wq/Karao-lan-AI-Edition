from __future__ import annotations

"""Gemini Live API bidirectional audio session for Karaoğlan."""
import asyncio
import queue
import threading

MODEL = "gemini-3.1-flash-live-preview"


class GeminiLiveError(RuntimeError):
    pass


class GeminiLiveSession:
    def __init__(self, api_key: str | None, model: str = MODEL):
        self.api_key = api_key
        self.model = model or MODEL
        self._audio_queue: queue.Queue[bytes] = queue.Queue(maxsize=40)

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

        # Gemini Live preview is served through the Gemini Developer API beta surface.
        client = genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(api_version="v1beta"),
        )
        audio_out = None
        input_stream = None
        try:
            audio_out = sd.OutputStream(
                samplerate=24000, channels=1, dtype="int16", blocksize=0
            )
            audio_out.start()

            def mic_callback(indata, frames, time_info, status):
                if status:
                    on_status(f"Mikrofon: {status}")
                if stop_event.is_set():
                    return
                chunk = bytes(indata)
                try:
                    self._audio_queue.put_nowait(chunk)
                except queue.Full:
                    try:
                        self._audio_queue.get_nowait()
                        self._audio_queue.put_nowait(chunk)
                    except queue.Empty:
                        pass

            input_stream = sd.RawInputStream(
                samplerate=16000, blocksize=1600, channels=1,
                dtype="int16", callback=mic_callback
            )
            input_stream.start()
            config = {
                "response_modalities": ["AUDIO"],
                "input_audio_transcription": {},
                "output_audio_transcription": {},
                "system_instruction": (
                    "Sen Karaoğlan'sın. Türkçe konuşan, nazik, doğal ve profesyonel "
                    "dijital sekretersin. Kullanıcıyla Türkçe konuş. Yanıtlarını kısa "
                    "ve anlaşılır tut."
                ),
            }
            on_status(f"Gemini Live bağlanıyor: {self.model}")
            async with client.aio.live.connect(model=self.model, config=config) as session:
                on_status(
                    "Gemini Live bağlı. Konuşabilirsiniz; durdurmak için Canlı Mod düğmesine basın."
                )

                async def send_audio():
                    while not stop_event.is_set():
                        try:
                            chunk = await asyncio.to_thread(
                                self._audio_queue.get, True, 0.25
                            )
                        except queue.Empty:
                            continue
                        await session.send_realtime_input(
                            audio=types.Blob(
                                data=chunk, mime_type="audio/pcm;rate=16000"
                            )
                        )

                async def receive_audio():
                    async for response in session.receive():
                        if stop_event.is_set():
                            break

                        # Do not use response.text: the SDK convenience property
                        # warns when a Live response also contains inline audio data.
                        # Read only explicit text parts and handle audio separately.
                        server_content = getattr(response, "server_content", None)
                        model_turn = getattr(server_content, "model_turn", None)
                        for part in (getattr(model_turn, "parts", None) or []):
                            text = getattr(part, "text", None)
                            if text:
                                on_text(text)

                        data = getattr(response, "data", None)
                        if data:
                            samples = np.frombuffer(data, dtype=np.int16)
                            if samples.size:
                                audio_out.write(samples.reshape(-1, 1))

                        if server_content:
                            input_tx = getattr(server_content, "input_transcription", None)
                            if input_tx and getattr(input_tx, "text", None):
                                on_text("Sen: " + input_tx.text)
                            output_tx = getattr(server_content, "output_transcription", None)
                            if output_tx and getattr(output_tx, "text", None):
                                on_text("Karaoğlan: " + output_tx.text)

                sender = asyncio.create_task(send_audio())
                receiver = asyncio.create_task(receive_audio())
                stop_waiter = asyncio.create_task(asyncio.to_thread(stop_event.wait))
                done, pending = await asyncio.wait(
                    [sender, receiver, stop_waiter],
                    return_when=asyncio.FIRST_COMPLETED,
                )
                for task in pending:
                    task.cancel()
                await asyncio.gather(*pending, return_exceptions=True)
                for task in done:
                    if task is not stop_waiter:
                        exc = task.exception()
                        if exc:
                            raise exc
        except GeminiLiveError:
            raise
        except Exception as exc:
            message = str(exc)
            if "404" in message or "NOT_FOUND" in message:
                message += (
                    " | Gemini Live model yolu bulunamadı. API sürümü v1beta olarak "
                    "sabitlendi; google-genai paketini güncelleyin ve model erişimini "
                    "AI Studio'da doğrulayın."
                )
            elif "401" in message or "403" in message:
                message += " | API anahtarı/proje erişimini Google AI Studio'da kontrol edin."
            raise GeminiLiveError(
                f"Gemini Live bağlantısı/ses hatası: {message}"
            ) from exc
        finally:
            if input_stream is not None:
                try:
                    input_stream.stop()
                    input_stream.close()
                except Exception:
                    pass
            if audio_out is not None:
                try:
                    audio_out.stop()
                    audio_out.close()
                except Exception:
                    pass
            close = getattr(client, "close", None)
            if close:
                close()
