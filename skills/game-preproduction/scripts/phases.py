"""Ordered intake. Catalog questions are internal coverage notes, never a form."""
# Phase order controls interview priority. Only real dependencies invalidate answers.
PHASES = (
    ('concept', 'idea genre core_loop'),
    ('dimensionality', 'visual_dimension'),
    ('art', 'art_direction'),
    ('camera', 'camera'),
    ('platform', 'platforms'),
    ('distribution', 'distribution'),
    ('network', 'network player_scale topology net_rules net_budget'),
    ('hardware', 'hardware budgets'),
    ('input', 'controls'),
    ('gameplay', 'combat_mode world_structure game_rules challenge failure_and_end simulation_time'),
    ('scope', 'scope pacing audience pillars success commercial decision_policy content_scale map_generation'),
    ('progression', 'progression economy difficulty_balance'),
    ('narrative', 'reference_policy narrative factions_npcs world_state content_taxonomy'),
    ('presentation', 'ui_direction animation audio_direction onboarding accessibility localization settings save_experience privacy'),
    ('architecture', 'engine_runtime language_runtime runtime_arch system_ownership data_model extension_cases concurrency security_integrity visual_pipeline content_tools tools_env platform_delivery net_ops'),
    ('verification', 'net_harness verification planning'),
    ('approval', ''),
)

ORDER = {key: name for name, ids in PHASES for key in ids.split()}
VISUAL = {'visual_dimension', 'art_direction', 'camera', 'combat_mode', 'animation', 'ui_direction'}
# Each prompt has one subject. The agent can narrow it to the unanswered part.
PROMPTS = {
    'idea': 'What is your game about?',
    'genre': 'What kind of game do you want to play?',
    'core_loop': 'What activity should players keep coming back to?',
    'visual_dimension': 'Which rendering approach do you prefer?',
    'art_direction': 'Which art style fits the game?',
    'camera': 'Which camera view should we use?',
    'platforms': 'Which platform should the game run on first?',
    'distribution': 'How should players get the game?',
    'network': 'How should players connect, if at all?',
    'player_scale': 'How many simultaneous players should share a session?',
    'topology': 'Which machine should own the shared game state?',
    'net_rules': 'How should players interact in a shared session?',
    'net_budget': 'What connection quality should the game tolerate?',
    'hardware': 'What is the lowest-spec device the game should support?',
    'budgets': 'What performance target matters most on that device?',
    'controls': 'Which input method should the game prioritize?',
    'combat_mode': 'Which combat system fits your game?',
    'world_structure': 'How should players travel through the world?',
    'game_rules': 'What is the central rule governing player actions?',
    'challenge': 'How demanding should the game be?',
    'failure_and_end': 'What happens when the player fails?',
    'simulation_time': 'When should the world keep advancing?',
    'scope': 'How much of the game should the first release include?',
    'pacing': 'How long should a typical playthrough take?',
    'audience': 'Who is the game for?',
    'pillars': 'Which part of the experience must survive scope cuts?',
    'success': 'What would convince you the first version works?',
    'commercial': 'How should the game be priced?',
    'decision_policy': 'Which remaining decisions would you like to delegate?',
    'content_scale': 'What content volume should the first release support?',
    'map_generation': 'How should the world be created?',
    'progression': 'How should players grow stronger?',
    'economy': 'What resources should players manage?',
    'difficulty_balance': 'How should difficulty change over time?',
    'reference_policy': 'Which source material must the game follow?',
    'narrative': 'What role should the story play?',
    'factions_npcs': 'How should non-player characters affect play?',
    'world_state': 'Which changes should persist in the world?',
    'content_taxonomy': 'Which kinds of content need separate rules?',
    'ui_direction': 'Which interface layout do you prefer?',
    'animation': 'Which animation style should we use?',
    'audio_direction': 'What should the game sound like?',
    'onboarding': 'How should the game teach new players?',
    'accessibility': 'Which accessibility needs should we design for?',
    'localization': 'Which languages should the first release support?',
    'settings': 'Which settings should players control?',
    'save_experience': 'How should saving work?',
    'privacy': 'What player data may the game retain?',
}
REQUIRES = {
    'core_loop': 'idea genre',
    'art_direction': 'visual_dimension',
    'camera': 'visual_dimension art_direction',
    'distribution': 'platforms',
    'topology': 'player_scale',
    'net_rules': 'topology',
    'net_budget': 'topology net_rules',
    'hardware': 'platforms',
    'budgets': 'hardware network',
    'controls': 'platforms camera',
    'combat_mode': 'core_loop controls',
    'world_structure': 'core_loop camera',
    'game_rules': 'combat_mode core_loop network',
    'challenge': 'game_rules',
    'failure_and_end': 'game_rules',
    'simulation_time': 'game_rules',
    'scope': 'core_loop',
    'pacing': 'scope',
    'content_scale': 'scope world_structure',
    'map_generation': 'world_structure content_scale',
    'progression': 'game_rules pacing',
    'economy': 'progression',
    'difficulty_balance': 'challenge progression',
    'narrative': 'idea reference_policy',
    'factions_npcs': 'world_structure',
    'world_state': 'world_structure simulation_time',
    'content_taxonomy': 'content_scale',
    'ui_direction': 'art_direction controls',
    'animation': 'art_direction camera game_rules',
    'onboarding': 'controls game_rules',
    'settings': 'accessibility platforms',
    'save_experience': 'world_state failure_and_end',
    'privacy': 'network save_experience',
    'engine_runtime': 'platforms distribution hardware budgets camera art_direction network controls scope content_scale game_rules',
    'language_runtime': 'engine_runtime',
    'runtime_arch': 'language_runtime',
    'system_ownership': 'runtime_arch',
    'data_model': 'system_ownership content_taxonomy save_experience',
    'extension_cases': 'data_model',
    'concurrency': 'runtime_arch budgets',
    'security_integrity': 'privacy data_model',
    'visual_pipeline': 'engine_runtime animation ui_direction',
    'content_tools': 'data_model visual_pipeline',
    'tools_env': 'language_runtime content_tools',
    'platform_delivery': 'tools_env distribution',
    'net_ops': 'net_budget security_integrity',
    'net_harness': 'net_ops',
    'verification': 'extension_cases concurrency security_integrity platform_delivery',
    'planning': 'verification',
}


def prerequisites(key, rows):
    deps = REQUIRES.get(key, '').split()
    if 'applies_if' in rows[key]:
        deps.append(rows[key]['applies_if']['id'])
    return deps


def validate_order(rows):
    if set(ORDER) != set(rows) or sum(len(ids.split()) for _, ids in PHASES) != len(rows):
        raise ValueError('each decision must appear in exactly one phase')
    if set(PROMPTS) != {k for k, v in rows.items() if v['kind'] == 'product'}:
        raise ValueError('product prompts and catalog disagree')
    seen = set()
    for key in ORDER:
        if not seen.issuperset(prerequisites(key, rows)):
            raise ValueError(f'{key}: invalid phase prerequisite')
        seen.add(key)
