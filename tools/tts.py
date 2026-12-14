# Generates the game's voice clips (audio/<id>.mp3) from phrases.json
# Arabic text in phrases.json is fully voweled so the voice pronounces every word correctly.
import json, os, asyncio, shutil
import edge_tts

VOICES = {
    'ar': ('ar-EG-SalmaNeural', '-12%', '+0Hz'),     # Egyptian Arabic sentences (instructions, praise)
    'msa': ('ar-SA-ZariyahNeural', '-15%', '+0Hz'),  # letter names, words and numbers in clear Fusha
    'en': ('en-US-JennyNeural', '-8%', '+0Hz'),      # clear US English, female
}

async def main():
    phrases = json.load(open('phrases.json', encoding='utf-8'))
    shutil.rmtree('audio', ignore_errors=True)
    os.makedirs('audio', exist_ok=True)
    sem = asyncio.Semaphore(5)
    failed = []

    async def one(p):
        out = f"audio/{p['id']}.mp3"
        voice, rate, pitch = VOICES[p.get('v') or p['l']]
        async with sem:
            for k in range(5):
                try:
                    await edge_tts.Communicate(p['t'], voice, rate=rate, pitch=pitch).save(out)
                    if os.path.getsize(out) > 800:
                        return
                except Exception as e:
                    print('retry', p['id'], e)
                await asyncio.sleep(2 + k * 3)
            failed.append(p['id'])

    await asyncio.gather(*[one(p) for p in phrases])
    have = sorted(f[:-4] for f in os.listdir('audio') if f.endswith('.mp3'))
    json.dump(have, open('audio/list.json', 'w'))
    print('done', len(have), 'failed', failed)

asyncio.run(main())
