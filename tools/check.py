# Listens to every clip with speech recognition and writes what it heard, to catch wrong pronunciation
import json, subprocess
import numpy as np
from faster_whisper import WhisperModel

def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'quiet', '-i', path, '-f', 's16le', '-ac', '1', '-ar', '16000', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0

m = WhisperModel('small', device='cpu', compute_type='int8')
ph = json.load(open('phrases.json', encoding='utf-8'))
out = []
for p in ph:
    segs, _ = m.transcribe(load(f"audio/{p['id']}.mp3"), language=p['l'], beam_size=1, vad_filter=False)
    out.append({'id': p['id'], 'l': p['l'], 't': p['t'], 'heard': ' '.join(s.text.strip() for s in segs)})
json.dump(out, open('audio/check.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('checked', len(out))
