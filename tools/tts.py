# Generates the game's voice clips (audio/<id>.mp3) from phrases.json
import json, os, asyncio
import edge_tts

VOICES = {
    'ar': ('ar-EG-SalmaNeural', '-10%', '+0Hz'),   # Egyptian Arabic, female
    'en': ('en-US-AnaNeural', '-5%', '+0Hz'),      # English, child voice
}

async def main():
    phrases = json.load(open('phrases.json', encoding='utf-8'))
    os.makedirs('audio', exist_ok=True)
    sem = asyncio.Semaphore(5)
    failed = []

    async def one(p):
        out = f"audio/{p['id']}.mp3"
        if os.path.exists(out) and os.path.getsize(out) > 800:
            return
        voice, rate, pitch = VOICES[p['l']]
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
    print('done', len(have), 'failed', len(failed))

asyncio.run(main())
