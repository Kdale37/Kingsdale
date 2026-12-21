"""One-pass Danish prose, nominal sizes above 70B, no added reasoning."""
import benchmark as b

# slug, display name, size in billions, mandatory reasoning
MODELS = [
    ('mistralai/mistral-large-4-0', 'Mistral Large 4', 1000, True),
    ('amazon/ergo-1.0', 'Amazon Ergo', 1100, True),
    ('deepseek/deepseek-v4-pro', 'DeepSeek V4 Pro', 1600, False),
    ('mistralai/mistral-medium-3-5', 'Mistral Medium 3.5', 128, False),
    ('openai/gpt-oss-120b', 'GPT-OSS 120B', 117, True),
    ('nvidia/nemotron-3-super-120b-a12b', 'Nemotron 3 Super', 120, False),
    ('qwen/qwen3.5-397b-a17b', 'Qwen3.5 397B', 397, False),
    ('deepseek/deepseek-v4-flash', 'DeepSeek V4 Flash', 284, False),
    ('qwen/qwen3.5-122b-a10b', 'Qwen3.5 122B', 122, False),
]


def cap(results, budget):
    checkpoint = results.setdefault('large_prose_budget', {
        'start_usd': str(budget.total()), 'max_dkk': 5, 'rate': 8})
    budget.limit = min(budget.limit, b.dec(checkpoint['start_usd']) + b.dec(5)/8)


def select(catalog, results, api):
    listings = {x['id']: x for x in api(b.API + '/models')['data']}
    known = {m['id']: m for m in catalog['models']}
    selected = []
    for slug, name, size, mandatory in MODELS:
        mid = 'or:' + slug
        if mid not in known:
            known[mid] = dict(id=mid, name=name, family=slug.split('/')[0], cohort='over70',
                              nominal_parameters_b=size, parameters_b=size,
                              source_url='https://openrouter.ai/' + slug, eligibility='candidate',
                              availability='unverified', license_status='unverified',
                              thinking_mode='default' if mandatory else 'off')
            catalog['models'].append(known[mid])
        m = known[mid]
        status = m['router_check'] = dict(slug=slug, checked_at=b.now(), status='unlisted')
        if slug not in listings:
            continue
        try:
            route = b.routes(slug, api)
        except b.SetupError as exc:
            status.update(status='unavailable', reason=str(exc))
            continue
        status.update(status='available', route=route)
        selected.append(dict(m, router_id=slug, route=route,
                             supported_parameters=listings[slug].get('supported_parameters', [])))
    return selected


def configure(payload, model):
    if model['thinking_mode'] == 'default':
        payload.pop('reasoning', None)
    else:
        payload['reasoning'] = {'enabled': False}
        payload['max_tokens'] = 1536
