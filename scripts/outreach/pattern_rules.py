"""Carousel pattern prerequisites. Copy is written by the agent, not guessed here."""
PATTERNS = {
    'clear_offer': ('first', (), 1),
    'straight_middle': ('first', ('proof',), 1),
    'result_first': ('first', ('proof',), 1),
    'pointed_question': ('first', ('proof',), 2),
    'benchmark': ('first', ('benchmark',), 2),
    'two_things': ('first', ('proof',), 2),
    'permission': ('first', ('proof',), 1),
    'conditional_fit': ('first', ('proof', 'conditions'), 1),
    'subject_message': ('first', ('proof',), 1),
    'numbered_reply': ('followup_2', ('proof', 'previous_touch'), 0),
    'case_followup': ('followup_2', ('proof', 'previous_touch'), 1),
    'video_permission': ('followup_2_or_3', ('proof', 'previous_touch', 'asset'), 1),
    'brief_call': ('followup_3', ('previous_touch', 'call_cta'), 1),
    'right_person': ('followup_3', ('proof', 'previous_touch', 'ownership_uncertain'), 1),
    'tag_permission': ('first', ('asset',), 1),
}


def evidence_ok(value):
    return isinstance(value, dict) and value.get('approved') is True and all(
        isinstance(value.get(k), str) and value[k].strip() for k in ('statement', 'source_ref'))


def requirements_met(brief, key):
    if key in ('proof', 'benchmark', 'asset'):
        value = brief.get(key)
        if not evidence_ok(value):
            return False
        if key == 'proof':
            return bool(value.get('relevance'))
        if key == 'benchmark':
            return all(value.get(k) for k in ('peer_group', 'metric', 'unit', 'period'))
        return bool(value.get('exists') is True or value.get('fulfillment_confirmed') is True)
    if key == 'conditions':
        conditions = brief.get(key)
        return isinstance(conditions, list) and len(conditions) == 2 and all(isinstance(x, str) and x.strip() for x in conditions)
    return brief.get(key) is True


def eligible_patterns(brief, stage='first'):
    """Evidence-supported candidates, not a performance ranking or final recommendation."""
    if brief.get('approved') is not True or not isinstance(brief.get('offer'), str) or not brief['offer'].strip():
        return []
    return [key for key, (position, needs, _) in PATTERNS.items()
            if (position == stage or position == 'followup_2_or_3' and stage in ('followup_2', 'followup_3'))
            and all(requirements_met(brief, need) for need in needs)]


def pattern_problems(offer):
    key = offer.get('pattern_id')
    if key not in PATTERNS:
        return ['unknown email pattern_id']
    stage, needs, _ = PATTERNS[key]
    errors = []
    if stage != 'first':
        errors.append('follow-up patterns do not belong in first-touch 06_drafts.csv')
    for need in needs:
        if not requirements_met(offer, need):
            errors.append(f'{key} requires approved {need} evidence')
    if key == 'tag_permission' and (not isinstance(offer.get('asset'), dict) or offer['asset'].get('exists') is not True):
        errors.append('tag_permission requires an existing post')
    for field in ('authored_subject', 'authored_body', 'selection_reason'):
        if not isinstance(offer.get(field), str) or not offer[field].strip():
            errors.append(f'pattern draft missing {field}')
    return errors
