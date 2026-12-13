# Listens to every clip with speech recognition and writes what it heard, to catch wrong pronunciation
import json
from faster_whisper import WhisperModel
m = WhisperModel('small', device='cpu', compute_type='int8')
ph = json.load(open('phrases.json', encoding='utf-8'))
out = []
for p in ph:
    segs, _ = m.transcribe(f"audio/{p['id']}.mp3", language=p['l'], beam_size=1, vad_filter=False)
    out.append({'id': p['id'], 'l': p['l'], 't': p['t'], 'heard': ' '.join(s.text.strip() for s in segs)})
json.dump(out, open('audio/check.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('checked', len(out))
