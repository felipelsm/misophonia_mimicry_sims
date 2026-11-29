"""Load the default scenario, apply a preset and command-line overrides, and warn about
values outside typical physiological ranges."""
import copy
import os

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCEN = os.path.join(ROOT, 'scenarios')

# (low, high) typical ranges used only for warnings
RANGES = {
    'emg.rest_uVrms': (1, 10), 'emg.involuntary_uVrms': (0, 30), 'emg.chew_burst_uVrms': (100, 1000),
    'emg.reflex_uV': (0, 50), 'emg.reflex_latency_ms': (6, 12), 'emg.motion_artifact_uV': (0, 300),
    'emg.electrode_offset_mV': (0, 300),
    'electrodes.jaw_R_kohm': (10, 500),
    'eda.scl_uS': (1, 50), 'eda.scr_latency_s': (1, 3), 'eda.scr_rise_s': (0.5, 3),
    'eda.scr_half_recovery_s': (2, 10), 'eda.ns_scr_per_min': (0, 6),
    'ppg.hr_bpm': (40, 150), 'ppg.perfusion_index_pct': (0.2, 5), 'ppg.ambient_uA': (0, 50),
    'audio.bite_rate_hz': (0.8, 2.5), 'audio.speaker_distance_m': (0, 3), 'trigger.audio_latency_sd_ms': (0, 15),
    'body.mains_coupling_pF': (0.5, 15),
}


def deep_merge(base, over):
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def set_path(cfg, dotted, value):
    keys = dotted.split('.')
    d = cfg
    for k in keys[:-1]:
        if k not in d or not isinstance(d[k], dict):
            raise KeyError(f'unknown setting: {dotted}')
        d = d[k]
    if keys[-1] not in d:
        raise KeyError(f'unknown setting: {dotted}')
    d[keys[-1]] = value


def get_path(cfg, dotted):
    d = cfg
    for k in dotted.split('.'):
        d = d[k]
    return d


def list_presets():
    return sorted(f[:-5] for f in os.listdir(os.path.join(SCEN, 'presets')) if f.endswith('.yaml'))


def load(preset=None, overrides=(), base_file=None):
    with open(base_file or os.path.join(SCEN, 'default.yaml')) as fh:
        cfg = yaml.safe_load(fh)
    if preset:
        path = preset if os.path.exists(preset) else os.path.join(SCEN, 'presets', preset + '.yaml')
        with open(path) as fh:
            cfg = deep_merge(cfg, yaml.safe_load(fh) or {})
    for item in overrides:
        key, _, val = item.partition('=')
        set_path(cfg, key.strip(), yaml.safe_load(val))
    return cfg


def range_warnings(cfg):
    msgs = []
    for key, (lo, hi) in RANGES.items():
        try:
            v = float(get_path(cfg, key))
        except (KeyError, TypeError, ValueError):
            continue
        if not lo <= v <= hi:
            msgs.append(f'{key} = {v} is outside the typical range {lo}-{hi}')
    # simulation-accuracy checks (not physiology)
    fs, ad = cfg['run']['sim_rate_hz'], cfg['hardware']['adc']
    if fs % ad['rate_hz']:
        msgs.append('run.sim_rate_hz must be a multiple of hardware.adc.rate_hz')
    if ad['rate_hz'] % ad['store_hz']:
        msgs.append('hardware.adc.rate_hz must be a multiple of hardware.adc.store_hz')
    if cfg['hardware']['myoware']['ref_connected'] and not cfg['hardware']['tinygsr']['isolated']:
        msgs.append('MyoWare REF electrode connected and tinyGSR not isolated: both hold the body at different voltages, '
                    'so expect EDA errors and DC current through the REF electrode')
    return msgs
