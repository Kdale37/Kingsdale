"""One standalone NN Writer sample. No fine-tuning, no editing step."""
import json
import os
from pathlib import Path
import urllib.request
import urllib.error

ROOT = Path(__file__).parent
MODEL = "amazon/ergo-1.0"
TASK = """Skriv et nyt dansk filosofisk blogindlæg i min stil. Herunder følger en række uddrag af mine egne tekster. Læs dem som eksempler på hvordan jeg tænker, argumenterer og formulerer mig. Brug dit eget ræsonnement om det nye emne, og undgå at genbruge sætninger, opfinde personlige oplevelser eller omtale eksemplerne.

<eksempler>
%s
</eksempler>

Forestil dig at der bliver udviklet en medicin som gør det muligt for et menneske at leve i 1.000 år. Behandlingen koster 100.000 amerikanske dollars om året i nutidspriser, hvert eneste år resten af livet. Kun de færreste har råd. Hvordan tror jeg mennesker ville reagere hvis medicinen blev tilgængelig? Udforsk det som et tankeeksperiment. Vælg selv hvor diskussionen fører hen. Skriv ca. 350-500 ord. Returnér kun blogindlægget med en overskrift."""

def payload():
    examples = (ROOT / 'filosofi.txt').read_text(encoding='utf-8')
    assert 5000 <= len(examples.split()) <= 10000
    return dict(model=MODEL, messages=[dict(role='user', content=TASK % examples)],
                provider=dict(only=['Chutes'],max_price=dict(prompt=1.2,completion=3.5)),
                max_tokens=1950,reasoning=dict(effort='low'),temperature=0.8,stream=False)

def main():
    request = urllib.request.Request('https://openrouter.ai/api/v1/chat/completions',
        data=json.dumps(payload(),ensure_ascii=False).encode(),headers={
        'Content-Type':'application/json','Authorization':'Bearer '+os.environ['OPENROUTER_API_KEY']})
    try:
        with urllib.request.urlopen(request,timeout=240) as f:
            data=json.load(f)
    except urllib.error.HTTPError as e:
        raise SystemExit('OpenRouter HTTP '+str(e.code)) from None
    item=data['choices'][0]
    body=item['message']['content']
    print(json.dumps([data.get('model'), data.get('provider'), item.get('finish_reason'), len(body or ''), data.get('usage',{}).get('cost')]))
    if 'ergo' not in data['model'].lower() or not body or item['finish_reason']!='stop':
        raise SystemExit('Incomplete answer or unexpected model')
    meta={'model':data['model'],'provider':data.get('provider'),'words':len(body.split())}
    meta.update({k:data.get('usage',{}).get(k) for k in ('prompt_tokens','completion_tokens','cost')})
    print(json.dumps(meta))
    (ROOT/'1000-aar-ergo.txt').write_text(body,encoding='utf-8')
    (ROOT/'1000-aar-meta.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')

if __name__ == '__main__':
    main()
