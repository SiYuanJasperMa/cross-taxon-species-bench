"""Check final task coverage and archived input identities without changing answers."""
from .common import *
from .run import image_data
import argparse
import collections
import concurrent.futures


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--cohort', default='benchmark-v1.0')
    parser.add_argument('--config', type=Path, default=ROOT/'configs/models-v1.0.json')
    args = parser.parse_args()
    public = read(ROOT/'data/questions.public.json')
    questions = {q['task_id']: q for q in public['tasks']}
    config = read(args.config)
    images = {q['case_id']: ROOT/q['image_file'] for q in questions.values()}
    if len(images) != 300 or any(not p.exists() for p in images.values()):
        raise RuntimeError('All 300 frozen source images are required for the final audit')
    image_hashes = {cid: image_data(path, config['image_max_dimension'])[1]
                    for cid, path in images.items()}
    baseline_sha = 'e380384f0c30d425d8c6c40f24471f9dd497fbdfa734a89c461a94aee95f0ef4'
    for cid, path in images.items():
        cached = read(ROOT/'data/raw/bioclip-image-features'/(cid+'.json'))
        if cached['source_sha256'] != digest(path) or cached['model_sha256'] != baseline_sha:
            raise RuntimeError('BioCLIP feature provenance mismatch: '+cid)
    models = list(config['models']) + ['bioclip']
    files = []
    coverage = {}
    for model in models:
        current = list((ROOT/'runs'/args.cohort/model).glob('*.json'))
        found = {p.stem for p in current}
        coverage[model] = {'recorded': len(found), 'expected': len(questions),
                           'missing': sorted(set(questions)-found),
                           'unexpected': sorted(found-set(questions))}
        if coverage[model]['unexpected']:
            raise RuntimeError('Unexpected tasks in final cohort: '+model)
        files.extend((model, path) for path in current)

    def check(item):
        model, path = item
        record = read(path)
        q = questions[path.stem]
        for key in ['task_id', 'case_id', 'block', 'kind', 'rank']:
            if record[key] != q[key]:
                raise RuntimeError('Task identity mismatch: '+str(path))
        if record['model_key'] != model:
            raise RuntimeError('Model identity mismatch: '+str(path))
        if model == 'bioclip':
            if record['model_sha256'] != baseline_sha or record.get('no_new_training') is not True:
                raise RuntimeError('Baseline checkpoint mismatch: '+str(path))
        else:
            expected_prompt = hashlib.sha256(q['prompt'].encode()).hexdigest()
            if (record['model'] != config['models'][model]
                    or record['input_prompt_sha256'] != expected_prompt
                    or record['input_image_sha256'] != image_hashes[q['case_id']]
                    or record['private_labels_in_payload'] is not False):
                raise RuntimeError('Frozen VLM input mismatch: '+str(path))
        return model, record['status']

    statuses = {m: collections.Counter() for m in models}
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        for model, status in pool.map(check, files):
            statuses[model][status] += 1
    complete = all(not v['missing'] for v in coverage.values())
    result = {'cohort': args.cohort, 'complete_matrix': complete,
              'source_images': len(images), 'questions_per_model': len(questions),
              'coverage': coverage, 'statuses': {m: dict(v) for m, v in statuses.items()},
              'vlm_image_prompt_and_route_hashes_verified': True,
              'bioclip_cached_source_and_checkpoint_hashes_verified': True,
              'scientific_correctness_not_used_for_record_selection': True}
    dump(ROOT/'results/cohort_audit.json', result)
    print('Cohort input audit:', sum(v['recorded'] for v in coverage.values()),
          '/', len(models)*len(questions), 'archived outcomes; complete:', complete)
    if not complete:
        raise RuntimeError('Final matrix still has missing tasks; answers were left unchanged')


if __name__ == '__main__':
    main()
