"""Regression tests: no MongoDB or Streamlit required."""
import copy
import unittest
from jsonschema import Draft202012Validator
from review_scope import scoped_rows, scoped_material_schema, in_scope
from second_pass_core import build_handoff, read_handoff, status_counts, encode, target_rows, candidate_data, unresolved_keys
from second_pass_workflow import field_id, initialize, review_rows, pending_rows, transform, apply_decision, migrate_draft, review_progress, REVIEW_POLICY
from evaluation import evaluate_paper, calculate_metrics
from evaluation_config import EVALUATION_VERSION
from final_exchange import make_final_package, parse_final_package, data_hash, replay_alignment


def make_record(value):
    return {"Testing_Conditions":{"Temperature_Category":3,"Testing_Temperature_C":25,"Loading_Mode":"Tension","Testing_Conditions_Source_Text":"p. 2"},"Mechanical_Properties":{"Strength":{"Tensile_Yield_Strength_MPa":value,"Strength_Source_Text":"p. 4"}},"Figure_Derived_Fields":[{"Field":"Tensile_Yield_Strength_MPa"}]}


def make_data():
    return {"M":{"composition_processing":{"Material":"M","Composition_at%":{"V":20,"Cr":20},"Processing":{"Synthesis":{"Synthesis_Method":"Casting","Other_Synthesis_Details":"excluded","Synthesis_Source_Text":"p. 4"},"Post_Processing":{"Heat_Treatment":[],"HIP":{"HIP":0,"Global_Step":"Not Reported"}}}},"microstructure":{"Matrix":{"Matrix_1_Name":"BCC","Matrix_1_Code":7,"Matrix_Source_Text":"p. 2"},"Microstructural_Features":{"Grain_Size_nm":120,"Source_Text":"p. 4"}},"properties":{"Records":[make_record(600),make_record(700)]},"figure_check":[{"Issue":"test"}],"processing_route":{"Route_String":"abc"}}}


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.data=make_data()
        self.statuses={field_id(r['path']):'Verified' for r in scoped_rows(self.data)}
        self.strength0=field_id(('M','properties','Records',0,'Mechanical_Properties','Strength','Tensile_Yield_Strength_MPa'))
        self.strength1=field_id(('M','properties','Records',1,'Mechanical_Properties','Strength','Tensile_Yield_Strength_MPa'))
        self.matrix=field_id(('M','microstructure','Matrix','Matrix_1_Name'))
        self.statuses[self.strength0]='Uncertain';self.statuses[self.strength1]='Corrected'
        self.manifest=read_handoff(build_handoff('P','expert_a','local:expert_a',3,self.data,self.data,self.statuses,b'%PDF-1.7\nTEST'))[0]
        self.draft=initialize(self.manifest)

    def test_scope_excludes_auxiliary_and_unlisted(self):
        for r in scoped_rows(self.data):
            self.assertNotIn('Source_Text',r['field']);self.assertNotIn('Figure',r['field']);self.assertNotIn('figure_check',r['field']);self.assertNotIn('processing_route',r['field']);self.assertNotIn('Other_Synthesis_Details',r['field'])
        self.assertTrue(in_scope(('M','composition_processing','Processing','Post_Processing','HIP','Global_Step')))
        self.assertTrue(in_scope(('M','properties','Records','R1','Mechanical_Properties','Strength','Tensile_Yield_Strength_MPa')))
        self.assertFalse(in_scope(('M','properties','Records','R1','Specimen_Geometry','Other_Specimen_Dimensions')))

    def test_metadata_never_changes_metrics(self):
        altered=copy.deepcopy(self.data); altered['M']['figure_check']=[];altered['M']['processing_route']['Route_String']='new';altered['M']['properties']['Records'][0]['Testing_Conditions']['Testing_Conditions_Source_Text']='wrong';altered['M']['composition_processing']['Processing']['Synthesis']['Other_Synthesis_Details']='wrong'
        rows=evaluate_paper(self.data,altered)
        self.assertTrue(rows);self.assertEqual(calculate_metrics(rows)['Accuracy'],1)
        self.assertEqual(calculate_metrics(rows)['FP'],0)

    def test_alignment_ignores_source_text(self):
        from alignment import record_signature, suggest_record
        a=make_record(600); b=copy.deepcopy(a)
        b['Testing_Conditions']['Testing_Conditions_Source_Text']='different source text'
        self.assertEqual(record_signature(a),record_signature(b))
        self.assertEqual(suggest_record(a,{'R1':b}),'R1')

    def test_first_pass_uncertain_complete_and_pending_blocks(self):
        self.assertEqual(status_counts(self.data,self.statuses)['Pending'],0)
        self.assertEqual(status_counts(self.data,self.statuses)['Uncertain'],1)
        self.assertIn(self.strength0,{r['key'] for r in pending_rows(self.draft)})
        self.assertIn(self.strength1,{r['key'] for r in pending_rows(self.draft)})
        self.assertNotIn(self.matrix,{r['key'] for r in pending_rows(self.draft)})
        del self.statuses[self.strength0]
        with self.assertRaises(ValueError):build_handoff('P','expert_a','local:expert_a',3,self.data,self.data,self.statuses,b'%PDF-1.7\nTEST')

    def test_second_pass_field_change(self):
        with self.assertRaises(ValueError):apply_decision(self.draft,self.strength0,610,'Verified','')
        new=apply_decision(self.draft,self.strength0,610,'Pending','Figure 3')
        self.assertEqual(new['decisions'][self.strength0]['status'],'Corrected')
        self.assertNotIn(self.strength0,{r['key'] for r in pending_rows(new)})
        self.assertEqual(self.draft['data']['M']['properties']['Records'][0]['Mechanical_Properties']['Strength']['Tensile_Yield_Strength_MPa'],600)
        self.assertEqual(new['data']['M']['properties']['Records'][0]['Mechanical_Properties']['Strength']['Tensile_Yield_Strength_MPa'],610)

    def test_delete_record_remaps_statuses(self):
        new=transform(self.draft,'Delete Testing Record','M',index=0)
        self.assertEqual(new['first'][self.strength0],'Corrected')
        self.assertNotIn(self.strength1,new['first'])
        self.assertIn(self.strength0,{r['key'] for r in pending_rows(new)})
        self.assertEqual(new['data']['M']['properties']['Records'][0]['Mechanical_Properties']['Strength']['Tensile_Yield_Strength_MPa'],700)

    def test_add_record_accepted_directly(self):
        new=transform(self.draft,'Add Testing Record','M',template=make_record(900))
        added=[r for r in review_rows(new) if r['path'][:3]==('M','properties','Records') and r['path'][3]==2]
        self.assertTrue(added);self.assertTrue(all(r['status']=='Accepted' for r in added))
        self.assertEqual(len(pending_rows(new)),len(pending_rows(self.draft)))
        r=next(r for r in added if r['path'][-1]=='Tensile_Yield_Strength_MPa')
        edited=apply_decision(new,r['key'],950,'Corrected','')
        self.assertEqual(len(pending_rows(edited)),len(pending_rows(self.draft)))
        self.assertEqual(edited['data']['M']['properties']['Records'][2]['Mechanical_Properties']['Strength']['Tensile_Yield_Strength_MPa'],950)

    def test_rename_duplicate_delete_material(self):
        renamed=transform(self.draft,'Rename Material','M',name='M-renamed')
        self.assertNotIn('M',renamed['data']);self.assertEqual(renamed['data']['M-renamed']['composition_processing']['Material'],'M-renamed')
        self.assertEqual(renamed['first'][field_id(('M-renamed','microstructure','Matrix','Matrix_1_Name'))],'Verified')
        duplicated=transform(renamed,'Duplicate Material','M-renamed',name='M-copy')
        self.assertTrue(all(r['first_status']=='New' for r in review_rows(duplicated) if r['path'][0]=='M-copy'))
        deleted=transform(duplicated,'Delete Material','M-copy')
        self.assertEqual(set(deleted['data']),{'M-renamed'})
        with self.assertRaises(ValueError):transform(deleted,'Delete Material','M-renamed')

    def test_add_material(self):
        template=copy.deepcopy(self.data['M']);template['composition_processing']['Material']='N'
        new=transform(self.draft,'Add Material Sample','M',name='N',template=template)
        self.assertTrue(any(r['path'][0]=='N' for r in review_rows(new)))
        self.assertFalse(any(r['path'][0]=='N' for r in pending_rows(new)))

    def test_final_package_accepts_added_record(self):
        final=transform(self.draft,'Add Testing Record','M',template=make_record(900))
        for row in pending_rows(final):
            if row['first_status'] != 'New':
                final=apply_decision(final,row['key'],row['value'],'Verified','')
        self.assertFalse(pending_rows(final))
        doc={'paper_id':'P','review_mode':'sequential_two_pass','review_policy':REVIEW_POLICY,'first_pass':self.manifest,'source_id':data_hash(self.manifest),'original_data':self.data,'ground_truth':final['data'],'second_reviewer_id':'expert_b','second_reviewer':'local:expert_b','second_pass_revision':1,'first_status_after_structure':final['first'],'second_pass_decisions':final['decisions'],'structure_history':[]}
        restored,_=parse_final_package(make_final_package(doc))
        self.assertEqual(restored['ground_truth'],final['data'])
        self.assertGreater(calculate_metrics(evaluate_paper(self.data,final['data']))['FN'],0)

    def test_scoped_schema_ignores_auxiliary_fields(self):
        def obj(props):return {'type':'object','properties':props,'required':list(props),'additionalProperties':False}
        schema=obj({'composition_processing':obj({'Composition_at%':obj({'V':{'type':'number'},'Source_Text':{'type':'string'}}),'Material':{'type':'string'}}),'figure_check':{'type':'array'}})
        scoped=scoped_material_schema(schema)
        validator=Draft202012Validator(scoped)
        self.assertTrue(validator.is_valid({'composition_processing':{'Composition_at%':{'V':20,'Source_Text':None}}}))
        self.assertFalse(validator.is_valid({'composition_processing':{'Composition_at%':{}}}))

    def test_final_package_and_evaluation_replay(self):
        final=self.draft
        for row in pending_rows(final):final=apply_decision(final,row['key'],row['value'],'Verified','')
        self.assertFalse(pending_rows(final))
        doc={'paper_id':'P','review_mode':'sequential_two_pass','review_policy':REVIEW_POLICY,'first_pass':self.manifest,'source_id':data_hash(self.manifest),'original_data':self.data,'ground_truth':final['data'],'second_reviewer_id':'expert_b','second_reviewer':'local:expert_b','second_pass_revision':1,'first_status_after_structure':final['first'],'second_pass_decisions':final['decisions'],'structure_history':[]}
        log={name:[{'original_material':'M','aligned_material':'M','records':[{'original_index':0,'aligned_record':'R1'},{'original_index':1,'aligned_record':'R2'}]}] for name in ('Ground Truth','LLM')}
        settings={'relative_tolerance':0.0,'absolute_tolerance':0.0,'evaluation_version':EVALUATION_VERSION}
        snapshot=data_hash(['P',data_hash(self.data),data_hash(final['data']),EVALUATION_VERSION]);ek=data_hash([snapshot,data_hash(log),settings])
        restored,ev=parse_final_package(make_final_package(doc,{'alignment_log':log,'settings':settings,'evaluation_key':ek}))
        self.assertEqual(restored['ground_truth'],final['data']);self.assertEqual(ev['overall_metrics']['Accuracy'],1)
        invalid=copy.deepcopy(doc);invalid['second_pass_decisions'].pop(self.strength0)
        with self.assertRaises(ValueError):parse_final_package(make_final_package(invalid))
        invalid=copy.deepcopy(doc);invalid['second_pass_decisions'].pop(self.strength1)
        with self.assertRaises(ValueError):parse_final_package(make_final_package(invalid))
        self.assertNotIn(self.matrix,doc['second_pass_decisions'])
        with self.assertRaises(ValueError):replay_alignment(self.data,[{'original_material':'M','aligned_material':'M','records':[]}])

    def test_default_accepted_and_editable(self):
        row=next(r for r in review_rows(self.draft) if r['key']==self.matrix)
        self.assertEqual(row['status'],'Accepted')
        unchanged=apply_decision(self.draft,self.matrix,row['value'],'Accepted','')
        self.assertNotIn(self.matrix,unchanged['decisions'])
        edited=apply_decision(self.draft,self.matrix,'FCC','Accepted','Figure 2')
        self.assertEqual(edited['decisions'][self.matrix]['status'],'Corrected')
        self.assertNotIn(self.matrix,{r['key'] for r in pending_rows(edited)})
        with self.assertRaises(ValueError):apply_decision(self.draft,self.strength1,700,'Accepted','')

    def test_migrate_existing_draft(self):
        old=copy.deepcopy(self.draft);old.pop('review_policy')
        old['decisions'][self.matrix]={'status':'Pending','note':''}
        old['decisions'][self.strength0]={'status':'Verified','note':''}
        migrated=migrate_draft(old)
        self.assertEqual({r['key'] for r in pending_rows(migrated)},{self.strength1})
        self.assertEqual(migrated['decisions'][self.strength0]['status'],'Verified')
        self.assertEqual(migrate_draft(migrated),migrated)

    def test_mandatory_progress_excludes_default_verified(self):
        initial = review_progress(self.draft)
        self.assertEqual(initial['required_total'], 2)
        self.assertEqual(initial['required_resolved'], 0)
        self.assertGreater(initial['default_accepted'], 0)
        first = apply_decision(self.draft, self.strength1, 700, 'Verified', '')
        self.assertEqual(review_progress(first)['required_resolved'], 1)
        unsure = apply_decision(first, self.strength0, 600, 'Uncertain', 'Need evidence')
        self.assertEqual(review_progress(unsure)['required_resolved'], 1)
        self.assertEqual({r['key'] for r in pending_rows(unsure)}, {self.strength0})
        with self.assertRaises(ValueError):
            apply_decision(first, self.strength0, 600, 'Accepted', '')
        final = apply_decision(unsure, self.strength0, 600, 'Verified', '')
        self.assertEqual(review_progress(final)['required_resolved'], 2)
        self.assertFalse(pending_rows(final))

    def test_verified_reopened_optional_blocks_until_resolved(self):
        optional = apply_decision(self.draft, self.matrix, 'BCC', 'Uncertain', 'Check figure')
        self.assertEqual(review_progress(optional)['optional_unresolved'], 1)
        self.assertIn(self.matrix, {r['key'] for r in pending_rows(optional)})
        corrected = apply_decision(optional, self.matrix, 'FCC', 'Corrected', 'Figure 2')
        self.assertEqual(review_progress(corrected)['optional_unresolved'], 0)
        self.assertEqual(review_progress(corrected)['required_resolved'], 0)
        with self.assertRaises(ValueError):
            apply_decision(corrected, self.matrix, 'FCC', 'Accepted', '')

    def test_core_optional_edit_and_required_scope(self):
        self.assertEqual({r['key'] for r in target_rows(self.manifest)}, {self.strength0, self.strength1})
        self.assertEqual(set(unresolved_keys(self.manifest, {})), {self.strength0, self.strength1})
        decisions = {
            self.strength0: {'status':'Verified','value':600},
            self.strength1: {'status':'Verified','value':700},
            self.matrix: {'status':'Corrected','value':'FCC'},
        }
        self.assertFalse(unresolved_keys(self.manifest, decisions))
        self.assertEqual(candidate_data(self.manifest, decisions)['M']['microstructure']['Matrix']['Matrix_1_Name'], 'FCC')
        decisions[self.strength1] = {'status':'Accepted','value':700}
        self.assertEqual(unresolved_keys(self.manifest, decisions), [self.strength1])
        with self.assertRaises(ValueError):
            candidate_data(self.manifest, decisions)

    def test_importer_rejects_default_acceptance_on_mandatory_fields(self):
        final = self.draft
        for row in pending_rows(final):
            final = apply_decision(final, row['key'], row['value'], 'Verified', '')
        doc = {'paper_id':'P','review_mode':'sequential_two_pass','review_policy':REVIEW_POLICY,
               'first_pass':self.manifest,'source_id':data_hash(self.manifest),'original_data':self.data,
               'ground_truth':final['data'],'second_reviewer_id':'expert_b','second_reviewer':'local:expert_b',
               'second_pass_revision':1,'first_status_after_structure':final['first'],
               'second_pass_decisions':final['decisions'],'structure_history':[]}
        for key in (self.strength0, self.strength1):
            invalid = copy.deepcopy(doc)
            invalid['second_pass_decisions'][key] = {'status':'Accepted','note':''}
            with self.assertRaises(ValueError):
                parse_final_package(make_final_package(invalid))
        # An old unmarked package may not bypass mandatory review.
        invalid = copy.deepcopy(doc)
        invalid.pop('review_policy')
        invalid['second_pass_decisions'].pop(self.strength1)
        with self.assertRaises(ValueError):
            parse_final_package(make_final_package(invalid))
        restored,_ = parse_final_package(make_final_package(doc))
        self.assertNotIn(self.matrix, restored['second_pass_decisions'])

    def test_all_verified_needs_no_manual_review(self):
        manifest = copy.deepcopy(self.manifest)
        manifest['field_statuses'] = dict.fromkeys(manifest['field_statuses'], 'Verified')
        draft = initialize(manifest)
        self.assertEqual(review_progress(draft)['required_total'], 0)
        self.assertFalse(pending_rows(draft))
        self.assertEqual(review_progress(draft)['default_accepted'], len(review_rows(draft)))

if __name__=='__main__':unittest.main()
