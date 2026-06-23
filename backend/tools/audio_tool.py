"""Audio transcription tool. Returns mock transcript for demo; extend with Whisper."""
from pathlib import Path


MOCK_TRANSCRIPTS = {
    "default": (
        "Pallet arrived wet. Three boxes of microchips are ruined. PO is 5543. "
        "Vendor is Acme Logistics. Water damage visible on outer packaging. "
        "Serial labels are illegible. Requesting immediate damage assessment."
    ),
    "crush": (
        "Box is completely crushed on the left side. Looks like a forklift impact. "
        "Several laptop units may be affected. Purchase order PO-2024-0891. "
        "Vendor Acme Logistics. Severity looks high."
    ),
    "general": (
        "Package received with torn label and broken seal. Cannot verify contents without opening. "
        "PO number appears to be 0892. Vendor Beta Freight Co. Minor damage to outer box."
    ),
}


def transcribe_audio(audio_path: str | None) -> str:
    """Transcribe audio file to text. Returns mock for demo."""
    if not audio_path or not Path(audio_path).exists():
        return MOCK_TRANSCRIPTS["default"]

    # Production: integrate openai-whisper or AssemblyAI here
    # import whisper
    # model = whisper.load_model("base")
    # return model.transcribe(audio_path)["text"]

    filename = Path(audio_path).stem.lower()
    for key in MOCK_TRANSCRIPTS:
        if key in filename:
            return MOCK_TRANSCRIPTS[key]
    return MOCK_TRANSCRIPTS["default"]
