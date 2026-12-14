# Compares Arabic voices: speaks letter names, words and numbers with each voice, then checks with speech recognition
import json, os, asyncio, subprocess
import numpy as np, edge_tts
from faster_whisper import WhisperModel
ph = [p for p in json.load(open('phrases.json', encoding='utf-8')) if p['l'] == 'ar' and len(p['t'].split()) <= 2]
VOICES = ['ar-EG-SalmaNeural', 'ar-EG-ShakirNeural', 'ar-SA-ZariyahNeural', 'ar-SA-HamedNeural']
os.makedirs('vt', exist_ok=True)
async def gen():
    sem = asyncio.Semaphore(6)
    async def one(v, p):
        async with sem:
            for k in range(4):
                try:
                    await edge_tts.Communicate(p['t'], v, rate='-12%').save(f"vt/{v}_{p['id']}.mp3"); return
                except Exception as e:
                    await asyncio.sleep(2 + k * 2)
    await asyncio.gather(*[one(v, p) for v in VOICES for p in ph])
asyncio.run(gen())
def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'quiet', '-i', path, '-f', 's16le', '-ac', '1', '-ar', '16000', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
m = WhisperModel('medium', device='cpu', compute_type='int8')
out = []
for p in ph:
    row = {'id': p['id'], 't': p['t']}
    for v in VOICES:
        f = f"vt/{v}_{p['id']}.mp3"
        if not os.path.exists(f): row[v] = None; continue
        segs, _ = m.transcribe(load(f), language='ar', beam_size=1)
        row[v] = ' '.join(s.text.strip() for s in segs)
    out.append(row)
os.makedirs('audio', exist_ok=True)
json.dump(out, open('audio/voicetest.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('done', len(ph))
