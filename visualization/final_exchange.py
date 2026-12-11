"""Portable final results for separate Docker installations. No adjudication."""
import copy
import json
import math
from datetime import datetime, timezone
from second_pass_core import encode, digest
from review_scope import scoped_rows
from second_pass_workflow import field_id, RESOLVED, effective_status, REVIEW_POLICY
from evaluation_config import EVALUATION_VERSION
from evaluation import evaluate_paper, calculate_metrics, calculate_category_metrics, calculate_numeric_field_metrics


def data_hash(value):
    return digest(encode(value))


def make_final_package(document, evaluation=None):
    fields = {k:v for k,v in document.items() if k not in {'_id','reviewed_at','imported_at','imported_by'}}
    body = {'version': 1, 'type': 'final_ground_truth', 'document': fields}
    if evaluation is not None:
        body['evaluation'] = {k:evaluation[k] for k in ('alignment_log','settings','evaluation_key')}
    return encode({'body': body, 'sha256': data_hash(body)})


def replay_alignment(data, entries):
    """Rebuild exactly the one-to-one material/record map selected by Expert B."""
    if not isinstance(entries,list) or len(entries)!=len(data):
        raise ValueError('Alignment does not cover every material.')
    result={}
    seen=set()
    for entry in entries:
        source=entry['original_material']; target=entry['aligned_material']
        if source in seen or source not in data or target in result or not isinstance(target,str) or not target:
            raise ValueError('Invalid or duplicate material alignment.')
        seen.add(source)
        material=copy.deepcopy(data[source]); records=material['properties']['Records']; mapped={}; indexes=set()
        for row in entry['records']:
            i=row['original_index']; k=row['aligned_record']
            if type(i) is not int or not 0<=i<len(records) or i in indexes or not isinstance(k,str) or not k or k in mapped:
                raise ValueError('Invalid or duplicate record alignment.')
            indexes.add(i); mapped[k]=records[i]
        if indexes!=set(range(len(records))):
            raise ValueError('Alignment does not cover every testing record.')
        material['properties']['Records']=mapped
        result[target]=material
    return result


def evaluation_from_package(doc, specification):
    settings=specification['settings']; log=specification['alignment_log']
    if settings.get('evaluation_version')!=EVALUATION_VERSION:
        raise ValueError('Evaluation protocol differs. Use the same code version.')
    rel=settings['relative_tolerance']; absolute=settings['absolute_tolerance']
    if type(rel) not in (int,float) or not math.isfinite(rel) or not 0<=rel<=1 or absolute!=0:
        raise ValueError('Invalid evaluation tolerance.')
    gt=doc['ground_truth']; original=doc['original_data']
    oh=data_hash(original); gh=data_hash(gt); ah=data_hash(log)
    snapshot=data_hash([doc['paper_id'],oh,gh,EVALUATION_VERSION]); ek=data_hash([snapshot,ah,settings])
    if ek!=specification['evaluation_key']:
        raise ValueError('Evaluation key does not match the supplied alignment.')
    aligned_gt=replay_alignment(gt,log['Ground Truth']); aligned_original=replay_alignment(original,log['LLM'])
    rows=evaluate_paper(aligned_original,aligned_gt,rel,absolute)
    metrics=calculate_metrics(rows); metrics.pop('MAE',None); metrics.pop('RMSE',None)
    return {'paper_id':doc['paper_id'],'evaluation_key':ek,'evaluation_version':EVALUATION_VERSION,'original_hash':oh,'ground_truth_hash':gh,'alignment_hash':ah,'alignment_log':log,'settings':settings,'overall_metrics':metrics,'category_metrics':calculate_category_metrics(rows),'numeric_metrics':calculate_numeric_field_metrics(rows),'field_results':rows,'evaluated_by':doc['second_reviewer'],'evaluated_at':datetime.now(timezone.utc)}


def parse_final_package(raw):
    if len(raw) > 50*1024*1024:
        raise ValueError('Final package exceeds 50 MiB.')
    envelope = json.loads(raw)
    body = envelope['body']
    if envelope['sha256'] != data_hash(body) or body['type'] != 'final_ground_truth' or body['version'] != 1:
        raise ValueError('Invalid package type, version or hash.')
    doc = body['document']; manifest = doc['first_pass']
    if doc['review_mode'] != 'sequential_two_pass' or doc['paper_id'] != manifest['paper_id'] or doc['second_reviewer_id'] == manifest['reviewer_id']:
        raise ValueError('Invalid sequential review identity.')
    if doc['source_id'] != data_hash(manifest) or encode(doc['original_data']) != encode(manifest['original_data']):
        raise ValueError('First-pass snapshot mismatch.')
    data=doc['ground_truth']
    if not isinstance(data,dict) or not data:
        raise ValueError('Invalid final data.')
    first=doc['first_status_after_structure']; decisions=doc['second_pass_decisions']
    keys={field_id(r['path']) for r in scoped_rows(data)}
    if not keys or set(first)-keys or set(decisions)-keys:
        raise ValueError('Invalid final status paths.')
    for k in keys:
        # Fields added by B have no first-pass status and are accepted directly.
        if k not in first:
            continue
        if first[k] not in {'Verified', 'Corrected', 'Uncertain'}:
            raise ValueError('Invalid first-pass status.')
        if doc.get('review_policy') == REVIEW_POLICY:
            if effective_status(first[k], decisions.get(k)) not in RESOLVED:
                raise ValueError('Unresolved second-pass field.')
        elif doc.get('review_policy') is None:
            # Historical packages retain the rules under which they were finalized.
            if first[k] != 'Corrected' or k in decisions:
                if decisions.get(k,{}).get('status') not in {'Verified', 'Corrected'}:
                    raise ValueError('Unresolved legacy second-pass field.')
        else:
            raise ValueError('Unsupported review policy.')
    clean={k:v for k,v in doc.items() if k not in {'_id','reviewed_at','imported_at','imported_by'}}
    ev=evaluation_from_package(clean,body['evaluation']) if 'evaluation' in body else None
    return clean,ev


def import_final_package(raw, user):
    from database import collection, final_ground_truth, evaluation_results
    from review_validation import validate_paper
    if user['role'] != 'admin':
        raise PermissionError('Administrator import only.')
    doc,ev=parse_final_package(raw)
    original=collection.find_one({'paper_id':doc['paper_id']})
    if original is None or encode(original['original_data']) != encode(doc['original_data']):
        raise ValueError('Original paper is missing or does not match the central database.')
    if original.get('assigned_reviewers') and doc['first_pass']['reviewer_id'] not in original['assigned_reviewers']:
        raise ValueError('First reviewer is not assigned to this paper.')
    if any(x['Level']=='Error' for x in validate_paper(doc['ground_truth'])):
        raise ValueError('Final data fails schema validation.')
    doc.update(imported_by=user['email'],imported_at=datetime.now(timezone.utc),reviewed_at=datetime.now(timezone.utc))
    result=final_ground_truth.update_one({'paper_id':doc['paper_id']},{'$setOnInsert':doc},upsert=True)
    if result.upserted_id is None:
        existing=final_ground_truth.find_one({'paper_id':doc['paper_id']})
        if not existing or any(existing.get(k)!=doc[k] for k in ('ground_truth','source_id','second_reviewer_id','second_pass_revision')):
            raise ValueError('A different final Ground Truth already exists; no overwrite allowed.')
    if ev is not None:
        evaluation_results.update_one({'paper_id':doc['paper_id'],'evaluation_key':ev['evaluation_key']},{'$setOnInsert':ev},upsert=True)
        return 'Final Ground Truth and recomputed Evaluation saved. No adjudication required.'
    return 'Final Ground Truth saved. Evaluation can be run in Paper Evaluation.'
