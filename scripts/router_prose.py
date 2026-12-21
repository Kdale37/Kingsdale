"""Resolve exact OpenRouter releases for missing large-model stories only."""
import benchmark as b

SLUGS = {
    'google/gemma-4-12B-it': 'google/gemma-4-12b-it',
    'mistralai/Ministral-3-14B-Instruct-2512': 'mistralai/ministral-14b-2512',
    'mistralai/Mistral-Small-3.2-24B-Instruct-2506': 'mistralai/mistral-small-3.2-24b-instruct',
    'openai/gpt-oss-20b': 'openai/gpt-oss-20b',
    'Qwen/Qwen3.5-27B': 'qwen/qwen3.5-27b',
    'Qwen/Qwen3.5-35B-A3B': 'qwen/qwen3.5-35b-a3b',
    'Qwen/Qwen3-30B-A3B-Instruct-2507': 'qwen/qwen3-30b-a3b-instruct-2507',
    'nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16': 'nvidia/nemotron-3-nano-30b-a3b',
    'meta-llama/Llama-3.1-70B-Instruct': 'meta-llama/llama-3.1-70b-instruct',
    'allenai/Olmo-3.1-32B-Instruct': 'allenai/olmo-3.1-32b-instruct',
    'CohereLabs/aya-expanse-32b': 'cohere/aya-expanse-32b',
    'deepseek-ai/DeepSeek-R1-Distill-Qwen-32B': 'deepseek/deepseek-r1-distill-qwen-32b',
    'nvidia/Llama-3_3-Nemotron-Super-49B-v1': 'nvidia/llama-3.3-nemotron-super-49b-v1',
    'mistralai/Mixtral-8x7B-Instruct-v0.1': 'mistralai/mixtral-8x7b-instruct',
}


def select(catalog, results, api):
    entries = api(b.API + '/models')['data']
    by_id = {e['id']: e for e in entries}
    by_hf = {e['hugging_face_id'].lower(): e for e in entries
             if e.get('hugging_face_id') and ':' not in e['id']}
    selected = []
    for m in catalog['models']:
        hf = m.get('hf_id')
        if m.get('cohort') != '10-70B' or hf not in SLUGS:
            continue
        rows = [r for r in results['runs'] if r['model_id'] == m['id']]
        pending = [r for r in rows if not r.get('story')]
        if len(rows) == 3 and not pending:
            continue
        if any(r['status'] != 'generation_failed' for r in pending):
            continue
        if any(r.get('story') and r['status'] != 'generated' for r in rows):
            continue
        if not 10 <= (m.get('parameters_b') or 0) <= 71:
            continue
        entry = by_hf.get(hf.lower()) or by_id.get(SLUGS[hf])
        status = m['router_check'] = {'checked_at': b.now(), 'status': 'unlisted'}
        if not entry:
            continue
        slug = entry['id']
        status['slug'] = slug
        try:
            route = b.routes(slug, api)
        except b.SetupError as exc:
            status.update(status='unavailable', reason=str(exc))
            continue
        status.update(status='available', route=route)
        selected.append(dict(m, router_id=slug, route=route,
                             supported_parameters=entry.get('supported_parameters', [])))
    return selected
