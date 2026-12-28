# Generates the game's voice clips (audio/<id>.mp3) from phrases.json
# v8:
#  - Fusha items (letter names, words, numbers) are spoken by several Arabic voices; speech
#    recognition listens to each one and the clearest is kept.
#  - Egyptian sentences get a slower second try when the first one isn't clear.
#  - Every clip is loudness-normalised so all of them play at the same, louder level.
#  - audio/check.json records the chosen voice, what the recogniser heard and a score.
import json, os, re, asyncio, shutil, subprocess, difflib
import numpy as np
import edge_tts
from faster_whisper import WhisperModel

EN = [('en-US-JennyNeural', '-8%')]
EG = [('ar-EG-SalmaNeural', '-12%'), ('ar-EG-SalmaNeural', '-24%')]
MSA = [('ar-SA-ZariyahNeural', '-15%'), ('ar-EG-SalmaNeural', '-15%'), ('ar-AE-FatimaNeural', '-15%'),
       ('ar-JO-SanaNeural', '-15%'), ('ar-SA-ZariyahNeural', '-28%')]
GOOD = 0.9  # stop trying more voices once a candidate scores this high

TMP = 'tmp_tts'
NORM = 'adelay=120|120,apad=pad_dur=0.2,loudnorm=I=-15:TP=-1.5:LRA=7'


def norm_ar(s):
    s = re.sub(r'[\u064B-\u0652\u0670\u0640]', '', s)
    s = re.sub(r'[^\w\s]', ' ', s)
    for a, b in (('أ', 'ا'), ('إ', 'ا'), ('آ', 'ا'), ('ة', 'ه'), ('ى', 'ي'), ('ؤ', 'و'), ('ئ', 'ي')):
        s = s.replace(a, b)
    s = re.sub(r'(?<=\w)[ءا](?=\s|$)', '', s)  # letter names: «خاء» ≈ «خا» ≈ «خ»
    return ' '.join(s.split())


def score(expected, heard):
    a, b = norm_ar(expected), norm_ar(heard)
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()


def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'quiet', '-i', path, '-f', 's16le', '-ac', '1', '-ar', '16000', '-'],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


async def synth(text, voice, rate, out):
    for k in range(5):
        try:
            await edge_tts.Communicate(text, voice, rate=rate).save(out)
            if os.path.getsize(out) > 800:
                return True
        except Exception as e:
            print('retry', voice, e)
        await asyncio.sleep(2 + k * 3)
    return False


def finish(src, out):
    subprocess.run(['ffmpeg', '-v', 'quiet', '-y', '-i', src, '-af', NORM, '-ar', '24000', '-ac', '1',
                    '-b:a', '64k', out], check=True)


async def main():
    phrases = json.load(open('phrases.json', encoding='utf-8'))
    shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(TMP)
    os.makedirs('audio', exist_ok=True)
    small = WhisperModel('small', device='cpu', compute_type='int8')
    medium = WhisperModel('medium', device='cpu', compute_type='int8')
    sem = asyncio.Semaphore(6)

    async def cand(p, i, voice, rate):
        f = f"{TMP}/{p['id']}_{i}.mp3"
        async with sem:
            ok = await synth(p['t'], voice, rate, f)
        return f if ok else None

    report, failed = [], []
    # English: one voice, no recognition needed
    en = [p for p in phrases if p['l'] == 'en']
    files = await asyncio.gather(*[cand(p, 0, *EN[0]) for p in en])
    for p, f in zip(en, files):
        if f:
            finish(f, f"audio/{p['id']}.mp3")
        else:
            failed.append(p['id'])

    for p in [p for p in phrases if p['l'] == 'ar']:
        msa = p.get('v') == 'msa'
        opts, model = (MSA, medium) if msa else (EG, small)
        best = None
        for i, (voice, rate) in enumerate(opts):
            f = await cand(p, i, voice, rate)
            if not f:
                continue
            segs, _ = model.transcribe(load(f), language='ar', beam_size=1, vad_filter=False)
            heard = ' '.join(s.text.strip() for s in segs)
            sc = score(p['t'], heard)
            if not best or sc > best['score']:
                best = {'f': f, 'voice': voice, 'rate': rate, 'heard': heard, 'score': round(sc, 2)}
            if sc >= GOOD:
                break
        if not best:
            failed.append(p['id'])
            continue
        finish(best['f'], f"audio/{p['id']}.mp3")
        report.append({'id': p['id'], 't': p['t'], 'v': best['voice'], 'rate': best['rate'],
                       'heard': best['heard'], 'score': best['score']})
        print(f"{best['score']:.2f} {best['voice']} {p['t']} -> {best['heard']}", flush=True)

    keep = {p['id'] for p in phrases}
    for f in os.listdir('audio'):
        if f.endswith('.mp3') and f[:-4] not in keep:
            os.remove(f'audio/{f}')
    have = sorted(f[:-4] for f in os.listdir('audio') if f.endswith('.mp3'))
    json.dump(have, open('audio/list.json', 'w'))
    report.sort(key=lambda r: r['score'])
    json.dump(report, open('audio/check.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    shutil.rmtree(TMP, ignore_errors=True)
    low = [r for r in report if r['score'] < 0.6]
    print('done', len(have), 'failed', failed, 'low-score', len(low))

asyncio.run(main())
