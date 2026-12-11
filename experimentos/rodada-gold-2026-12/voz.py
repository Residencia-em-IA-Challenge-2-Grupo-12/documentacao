"""Texto -> WAV 16 kHz mono com o Piper (voz neural pt_BR-faber-medium), e versão com ruído rosa em SNR fixo. Tudo local.

O Piper fica num ambiente Python só dele (PIPER_PYTHON) e a voz em PIPER_VOZ. Cada texto é sintetizado uma vez e guardado
em VOZ_CACHE: todas as fases ouvem exatamente o mesmo áudio.
"""
import atexit
import hashlib
import io
import os
import subprocess
import wave
from functools import cache
from pathlib import Path

import numpy as np

CACHE = Path(os.environ["VOZ_CACHE"])
_LACO = """
import sys, wave
from piper_tts import PiperVoice
voz = PiperVoice.load(sys.argv[1])
for linha in sys.stdin:
    destino, texto = linha.rstrip("\\n").split("\\t", 1)
    with wave.open(destino, "wb") as w:
        voz.synthesize_wav(texto, w)
    print("ok", flush=True)
"""


@cache
def _piper() -> subprocess.Popen:
    p = subprocess.Popen([os.environ["PIPER_PYTHON"], "-c", _LACO, os.environ["PIPER_VOZ"]],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env={"PATH": os.environ["PATH"]})
    atexit.register(p.terminate)
    return p


def _wav(amostras: np.ndarray, taxa: int) -> bytes:
    saida = io.BytesIO()
    with wave.open(saida, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(taxa)
        w.writeframes(amostras.astype("<i2").tobytes())
    return saida.getvalue()


def falar(texto: str) -> bytes:
    """PCM de 16 bits, 16 kHz, mono."""
    texto = " ".join(texto.split())
    destino = CACHE / f"{hashlib.sha256(texto.encode()).hexdigest()[:24]}.wav"
    if not destino.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        p = _piper()
        p.stdin.write(f"{destino}\t{texto}\n")
        p.stdin.flush()
        if p.stdout.readline().strip() != "ok":
            raise RuntimeError("o Piper parou")
    return subprocess.run(["ffmpeg", "-v", "error", "-i", destino, "-ar", "16000", "-ac", "1", "-f", "s16le", "-"],
                          capture_output=True, check=True).stdout


def wav16k(pcm: bytes) -> bytes:
    return _wav(np.frombuffer(pcm, "<i2"), 16000)


def com_ruido(pcm: bytes, snr_db: float, semente: int) -> bytes:
    x = np.frombuffer(pcm, "<i2").astype(float)
    espectro = np.fft.rfft(np.random.default_rng(semente).standard_normal(len(x)))
    f = np.arange(len(espectro)) + 1.0
    ruido = np.fft.irfft(espectro / np.sqrt(f), len(x))
    ruido *= np.sqrt((x ** 2).mean() / 10 ** (snr_db / 10) / (ruido ** 2).mean())
    y = x + ruido
    return _wav(np.clip(y * min(1.0, 32000 / np.abs(y).max()), -32768, 32767), 16000)


def duracao(wav: bytes) -> float:
    with wave.open(io.BytesIO(wav)) as w:
        return w.getnframes() / w.getframerate()
