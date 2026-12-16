
import os
import io
import edge_tts

from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

app = FastAPI(title="WOJO TTS Server")

API_KEY = os.getenv("TTS_API_KEY", "")

VOICES = {
    "ardi": "id-ID-ArdiNeural",
    "gadis": "id-ID-GadisNeural"
}

class TTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    voice: str = "ardi"

@app.get("/")
async def home():
    return {
        "status": "online",
        "server": "WOJO TTS",
        "voices": list(VOICES.keys())
    }

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/tts")
async def generate_tts(
    request: TTSRequest,
    x_api_key: str = Header(default="")
):
    if API_KEY and x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")

    voice = VOICES.get(request.voice.lower())

    if not voice:
        raise HTTPException(
            status_code=400,
            detail="Voice must be ardi or gadis"
        )

    try:
        communicate = edge_tts.Communicate(
            request.text,
            voice
        )

        audio = bytearray()

        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio.extend(chunk["data"])

        if not audio:
            raise RuntimeError("No audio generated")

        return StreamingResponse(
            io.BytesIO(bytes(audio)),
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": "inline; filename=wojo.mp3"
            }
        )

    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"TTS error: {str(error)}"
        )
