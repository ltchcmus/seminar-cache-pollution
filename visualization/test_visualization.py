
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree

from PIL import Image

from visualization.charts import build
from visualization.evidence import compare_legacy, read_bytes
from visualization.render import canvas, image


IDENTITY = {'purpose': 'development', 'verified_runs': 8, 'bundle': 'test fixture'}


def condition(policy='lru_all', cap='0.05', scan='0.25', metric='hit_rate', **fields):
    return dict(layer='db', trace_id='cluster052', capacity_fraction=cap, scan_fraction=scan,
                scenario_id=f'fixture-{cap}-{scan}', policy=policy, metric=metric,
                unit='fraction', **fields)


def summary(value, n=1, total=1, spread=0, **condition_keys):
    return condition(**condition_keys, n=str(n), n_total=str(total), median=value,
                     minimum=value - spread if value != '' else '', maximum=value + spread if value != '' else '',
                     q1=value - spread / 2 if value != '' else '', q3=value + spread / 2 if value != '' else '',
                     iqr=spread if value != '' else '', raw_paths='["raw/source.json"]')


def fixture():
    return {
        'summary': [summary(.25, scan='0'), summary(.2, n=5, total=5, spread=.08),
                    summary(.12, policy='lru_twohit'), summary(.22, cap='0.10', scan='0'),
                    summary(.34, cap='0.20', scan='0.25')],
        'paired_summary': [
            summary(-.08, policy='lru_twohit', statistic='delta'),
            summary('', n=0, policy='lru_twohit', statistic='relative_change_pct'),
        ],
        'per_run_metrics': [condition(repeat=str(i), value=v, unavailable_reason='', raw_path=f'raw/run_{i}.json')
                            for i, v in enumerate((.12, .16, .20, .24, .28), 1)],
        'recovery': [condition(repeat='1', status='censored', recovery_requests='', censor_limit='6000',
                               recovery_threshold='.95', recovery_consecutive_windows='3',
                               raw_path='raw/treatment.json', control_path='raw/control.json')],
        'phase_windows': [condition(repeat='1', hit_rate='.2', control_hit_rate='.3', end_offset_exclusive='200',
                                    raw_path='raw/treatment.json', control_path='raw/control.json')],
    }


class VisualizationTests(unittest.TestCase):
    def test_actual_capacity_spacing_and_missing_gap(self):
        chart = build(fixture(), IDENTITY, view='capacity', scan='0.25')
        line = next(line for line in canvas(chart).axes[0].lines if line.get_label() == 'LRU')
        self.assertEqual(list(line.get_xdata()), [.05, .10, .20])
        self.assertEqual(list(line.get_ydata()), [.2, None, .34])

    def test_one_capacity_comparison_and_exact_medians(self):
        data = fixture()
        data['summary'] = [r for r in data['summary'] if r['capacity_fraction'] == '0.05']
        chart = build(data, IDENTITY, view='capacity')
        self.assertEqual(chart['kind'], 'comparison')
        self.assertEqual([bar.get_height() for bar in canvas(chart).axes[0].patches], [.25, .2, .12])
        self.assertEqual(chart['points'][1]['sources'][0]['data_row'], 2)

    def test_negative_and_undefined_paired_effects(self):
        delta = build(fixture(), IDENTITY, view='effects')
        point = delta['points'][0]
        self.assertEqual(point['median'], -.08)
        self.assertEqual((point['baseline']['median'], point['proposal']['median']), (.2, .12))
        self.assertEqual(canvas(delta).axes[0].patches[0].get_height(), -.08)
        undefined = build(fixture(), IDENTITY, view='effects', statistic='relative_change_pct')
        self.assertIsNone(undefined['points'][0]['median'])
        self.assertEqual(len(canvas(undefined).axes[0].patches), 0)

    def test_heatmap_masks_absent_coordinate(self):
        chart = build(fixture(), IDENTITY, view='heatmap')
        grid = canvas(chart).axes[0].images[0].get_array()
        self.assertTrue(grid.mask[1, 1])
        self.assertEqual(grid[0, 1], .2)
        self.assertEqual(grid[2, 1], .34)

    def test_box_and_repeat_values_use_verified_summaries(self):
        chart = build(fixture(), IDENTITY, view='distribution')
        point = chart['points'][0]
        self.assertEqual(point['n'], 5)
        for key, value in (('q1', .16), ('median', .20), ('q3', .24)):
            self.assertAlmostEqual(point[key], value)
        ax = canvas(chart).axes[0]
        self.assertEqual([y for _, y in ax.collections[0].get_offsets()], [.12, .16, .20, .24, .28])
        solo = fixture()
        solo['summary'] = [summary(.2)]
        solo['per_run_metrics'] = solo['per_run_metrics'][:1]
        self.assertEqual(len(canvas(build(solo, IDENTITY, view='distribution')).axes[0].lines), 0)

    def test_censored_recovery_uses_control_and_has_no_event(self):
        chart = build(fixture(), IDENTITY, view='recovery')
        observation = chart['observation']
        self.assertIsNone(observation['end'])
        self.assertEqual(observation['limit'], 6000)
        self.assertEqual(observation['sources'][0]['raw_paths'], ['raw/treatment.json', 'raw/control.json'])
        self.assertAlmostEqual(chart['points'][0]['threshold'], .285)
        labels = [line.get_label() for line in canvas(chart).axes[0].lines]
        self.assertIn('Censoring limit', labels)
        self.assertNotIn('Recovery observed', labels)

    def test_formats_and_path_checks(self):
        chart = build(fixture(), IDENTITY)
        with Image.open(BytesIO(image(chart, 'png'))) as rendered:
            self.assertEqual(rendered.size, (2940, 1620))
        self.assertTrue(ElementTree.fromstring(image(chart, 'svg')).tag.endswith('}svg'))
        with tempfile.TemporaryDirectory() as location:
            with self.assertRaisesRegex(ValueError, 'escapes bundle'):
                read_bytes(Path(location), '../private')

    def test_legacy_exception_does_not_allow_altered_value(self):
        original = {'median': '0.2', 'raw_paths': '[]'}
        current = {'median': '0.2', 'raw_paths': json.dumps(['raw/run.json'])}
        self.assertEqual(compare_legacy('summary', [original], [current]), [current])
        with self.assertRaisesRegex(ValueError, 'differs'):
            compare_legacy('summary', [dict(original, median='0.3')], [current])

    def test_all_censored_recovery_distribution_remains_selectable(self):
        data = fixture()
        data['summary'].append(summary('', n=0, total=5, metric='recovery_requests'))
        chart = build(data, IDENTITY, view='distribution', metric='recovery_requests')
        self.assertEqual(chart['points'][0]['n'], 0)
        self.assertIsNone(chart['points'][0]['median'])
        self.assertEqual(len(canvas(chart).axes[0].collections), 0)


if __name__ == '__main__':
    unittest.main()
