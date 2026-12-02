"""OpenJarvis local model lifecycle with Kaito's RAM/confidence interface."""
from ..vendor.openjarvis.faster_whisper import FasterWhisperBackend


class LocalWhisper(FasterWhisperBackend):
    def release(self):
        # The owner serializes this with transcription. Drop the Python
        # wrapper too, so CTranslate2's native weights/allocator are destroyed.
        self._model = None

    def transcribe(self, audio, **options):
        return self.transcribe_segments(audio, **options)


def load_model(path, device):
    backend = LocalWhisper(path, device=device,
        compute_type='int8_float16' if device == 'cuda' else 'int8',
        # Leave CPU capacity for desktop rendering and the user's other apps.
        cpu_threads=2, local_files_only=True)
    backend._ensure_model()
    return backend
