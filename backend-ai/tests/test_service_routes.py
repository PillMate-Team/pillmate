"""Offline route smoke tests; external network access is forbidden."""
import os
import io
from pathlib import Path
import unittest
from types import SimpleNamespace
from unittest.mock import patch

os.environ['OPENAI_API_KEY'] = 'offline-test-key'
from fastapi.testclient import TestClient
from main import app
from services import chat_service, core_client, interaction_service, ocr_service, ocr_registration_service, drug_info_service

class ServiceRouteTests(unittest.TestCase):
    def setUp(self):
        output = patch("sys.stdout", new_callable=io.StringIO)
        output.start()
        self.addCleanup(output.stop)
        for target in ('requests.sessions.Session.send', 'httpx.HTTPTransport.handle_request', 'pymysql.connect'):
            guard = patch(target, side_effect=AssertionError('Unexpected external connection'))
            guard.start()
            self.addCleanup(guard.stop)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_ocr_text(self):
        detail = dict(item_seq='123', entp_name='Maker', efficacy='Info', warning='Warning')
        with patch.object(ocr_service, 'extract_drug_names', return_value=['A']), patch.object(ocr_service, '_build_medication_summary', return_value=(detail, 'Summary')):
            response = self.client.post('/analyze/text', json={'extracted_text': 'A'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['medications'][0]['item_seq'], '123')
        self.assertFalse(response.json()['medications'][0]['saved_to_db'])

    def test_interactions_success_and_failure(self):
        result = dict(drug_names=['A','B'], item_codes={'A':'1','B':'2'}, dur_warnings=[], ai_report='Report', risk_level='safe')
        with patch.object(interaction_service, 'run_interaction_pipeline', return_value=result):
            response = self.client.post('/interactions', json={'drug_names':['A','B']})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), result)
        with patch.object(interaction_service, 'run_interaction_pipeline', side_effect=RuntimeError('Unavailable')):
            response = self.client.post('/interactions', json={'drug_names':['A','B']})
        self.assertEqual(response.status_code, 502)

    def test_chat_context_and_history(self):
        parsed = chat_service.MedicationAdviceLLMOutput(cautions='Test answer')
        completion = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(parsed=parsed, refusal=None))])
        def request(method, url, **kwargs):
            self.assertEqual(kwargs['timeout'], 10)
            if url.endswith('/chat/sessions'):
                self.assertEqual(kwargs['json']['user_id'], 7)
                return SimpleNamespace(status_code=200, json=lambda: {'id':11})
            self.assertTrue(url.endswith('/chat/sessions/11/messages'))
            return SimpleNamespace(status_code=200)
        with patch.object(core_client.requests, 'get', return_value=SimpleNamespace(status_code=200, json=lambda: {'current_medications':[]})) as context, patch.object(core_client.requests, 'request', side_effect=request) as transport, patch.object(chat_service, 'extract_drug_names', return_value=[]), patch.object(chat_service.openai_client.chat.completions, 'parse', return_value=completion):
            response = self.client.post('/chat/medication-advice', json={'user_id':7,'message':'Hello'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['session_id'], 11)
        self.assertEqual(response.json()['answer'], chat_service._format_advice_answer(parsed))
        self.assertIn('- 주의해야 할 점: Test answer', response.json()['answer'])
        self.assertTrue(context.call_args.args[0].endswith('/api/reports/ai-context/7'))
        self.assertEqual(transport.call_count, 3)
        self.assertEqual(transport.call_args_list[1].kwargs['json']['role'], 'user')
        self.assertEqual(transport.call_args_list[2].kwargs['json']['role'], 'assistant')

    def test_chat_uses_core_profile_and_prompts_allergy_warnings(self):
        # The app sends a partial context without user_profile: allergies must still
        # be loaded from core, and the allergy conflict must reach the LLM prompt.
        parsed = chat_service.MedicationAdviceLLMOutput(cautions='ok')
        completion = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(parsed=parsed, refusal=None))])
        core_context = {'user_profile': {'allergies': '아스피린', 'chronic_diseases': '미입력'}, 'current_medications': []}
        detail = {'ITEM_NAME': '아스피린정', 'EE_DOC_DATA': '해열', 'NB_DOC_DATA': '아스피린 과민증 환자 금기'}
        with patch.object(core_client.requests, 'get', return_value=SimpleNamespace(status_code=200, json=lambda: core_context)) as context, \
                patch.object(chat_service, 'extract_drug_names', side_effect=[['아스피린정'], []]), \
                patch.object(chat_service, 'fetch_medication_detail', return_value=detail), \
                patch.object(chat_service, '_build_chat_drug_check', return_value=chat_service.MedicationAdviceDrugCheck(status='not_enough_drugs_to_check')), \
                patch.object(chat_service.openai_client.chat.completions, 'parse', return_value=completion) as llm:
            response = self.client.post('/chat/medication-advice', json={'user_id': 7, 'message': '아스피린정 먹어도 돼?', 'patient_context': {'user_name': 'A'}, 'save_history': False})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(context.call_args.args[0].endswith('/api/reports/ai-context/7'))
        user_prompt = llm.call_args.kwargs['messages'][1]['content']
        self.assertIn('아스피린', user_prompt)
        self.assertIn('알레르기 주의', user_prompt)
        self.assertTrue(response.json()['drug_check']['allergy_warnings'])

    def test_registration_error(self):
        with patch.object(core_client.requests, 'request', side_effect=TimeoutError('offline')):
            response = self.client.post('/ocr/interaction-check', json={'user_id':7,'medications':[{'item_seq':'123','drug_name':'A'}]})
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()['detail'], 'backend-core request failed: offline')


    def test_image_endpoints_cleanup_and_error_messages(self):
        for endpoint, prefix in [('/analyze/image', 'OCR 처리에 실패했습니다'), ('/ocr/candidates/image', 'OCR failed')]:
            paths = []
            def fail(path, *args):
                paths.append(Path(path))
                self.assertEqual(Path(path).read_bytes(), b'image-data')
                raise RuntimeError('offline')
            with self.subTest(endpoint=endpoint), patch.object(ocr_service, 'extract_text_from_image', side_effect=fail):
                response = self.client.post(endpoint, files={'file': ('sample.jpg', b'image-data', 'image/jpeg')})
                self.assertEqual(response.status_code, 502)
                self.assertEqual(response.json()['detail'], prefix + ': offline')
                self.assertTrue(paths)
                self.assertFalse(paths[0].exists())

    def test_image_analysis_and_candidates(self):
        detail = dict(item_seq='123', entp_name='Maker', efficacy='Info', warning='Warning')
        with patch.object(ocr_service, 'extract_text_from_image', return_value='A'), patch.object(ocr_service, 'extract_drug_names', return_value=['A']), patch.object(ocr_service, '_build_medication_summary', return_value=(detail, 'Summary')):
            response = self.client.post('/analyze/image', files={'file': ('a.jpg', b'image')})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['drug_names'], ['A'])
        with patch.object(ocr_service, 'extract_text_from_image', return_value='A'), patch.object(ocr_registration_service, 'DRUG_API_KEY', 'test'), patch.object(ocr_registration_service, 'extract_drug_names', return_value=['A']), patch.object(ocr_registration_service, 'search_medications_from_api', return_value=[{'ITEM_SEQ':'123', 'ITEM_NAME':'A'}]):
            response = self.client.post('/ocr/candidates/image', files={'file': ('a.jpg', b'image')})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['candidates'][0]['item_seq'], '123')

    def test_registration_preserves_core_requests(self):
        def request(method, url, **kwargs):
            return SimpleNamespace(status_code=200, json=lambda: {'id':42})
        with patch.object(core_client.requests, 'request', side_effect=request) as transport:
            response = self.client.post('/ocr/register-selection', json={'user_id':7, 'interaction_confirmed':True, 'medications':[{'item_seq':'123','drug_name':'A','frequency_per_day':2}]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['saved_count'], 1)
        calls = transport.call_args_list
        self.assertEqual(len(calls), 3)
        self.assertTrue(calls[0].args[1].endswith('/users/7/medications/from-external'))
        self.assertEqual(calls[0].kwargs['json']['item_seq'], '123')
        self.assertEqual([c.kwargs['json']['scheduled_time'] for c in calls[1:]], ['08:00:00','20:00:00'])
        for call in calls[1:]:
            self.assertTrue(call.args[1].endswith('/users/7/medication-schedules'))
            self.assertEqual(call.kwargs['json']['user_medication_id'], 42)
            self.assertEqual(call.kwargs['json']['meal_timing'], '식후')

    def test_pipeline_uses_moved_lookup_and_dur_functions(self):
        response = SimpleNamespace(raise_for_status=lambda: None, json=lambda: {'header':{'resultCode':'00'},'body':{'totalCount':1,'items':[{'MIXTURE_ITEM_SEQ':'2','PROHBT_CONTENT':'Reason'}]}})
        with patch.object(interaction_service, 'DRUG_API_KEY', 'test'), patch.object(interaction_service, 'get_item_codes_from_api', return_value={'A':'1','B':'2'}), patch.object(interaction_service.requests, 'get', return_value=response):
            result = interaction_service.run_interaction_pipeline(['A','B'], include_ai=False)
        self.assertEqual(result['item_codes'], {'A':'1','B':'2'})
        self.assertEqual(len(result['dur_warnings']), 1)
        self.assertIn('Reason', result['dur_warnings'][0])
        self.assertIsNone(result['ai_report'])

    def test_parse_risk_level_reads_tag_not_echoed_criteria(self):
        parse = interaction_service.parse_risk_level
        # AI가 기준 문장을 따라 써도 태그가 '안전'이면 safe
        level, report = parse([], 'RISK: 안전\n위험: 생명 지장 / 주의: 부작용 우려\n함께 복용해도 됩니다.')
        self.assertEqual(level, 'safe')
        self.assertNotIn('RISK', report)
        self.assertEqual(parse([], '**RISK: 주의**\n이유')[0], 'caution')
        self.assertEqual(parse([], 'RISK: 위험\n이유')[0], 'risk')
        # 태그가 없으면 caution으로 보수적 판정
        self.assertEqual(parse([], '설명만 있음')[0], 'caution')
        # 식약처 DUR 병용금기는 AI가 안전이라 해도 risk
        self.assertEqual(parse(['🚨 [식약처 DUR 경고] A + B: x'], 'RISK: 안전\n이유')[0], 'risk')
        # DUR 조회 불완전은 최소 caution
        self.assertEqual(parse(['⚠️ [DUR 조회 불완전] A + B'], 'RISK: 안전\n이유')[0], 'caution')
        self.assertEqual(parse([], None), ('safe', None))

    def test_moved_item_lookup_keeps_first_result(self):
        response = SimpleNamespace(raise_for_status=lambda: None, json=lambda: {'header':{'resultCode':'00'},'body':{'totalCount':2,'items':[{'ITEM_SEQ':'1'},{'ITEM_SEQ':'2'}]}})
        with patch.object(drug_info_service.requests, 'get', return_value=response) as lookup:
            result = drug_info_service.get_item_codes_from_api(['A'], 'test')
        self.assertEqual(result, {'A':'1'})
        self.assertEqual(lookup.call_args.kwargs['timeout'], 10)
        self.assertEqual(lookup.call_args.kwargs['params']['numOfRows'], '3')

if __name__ == '__main__':
    unittest.main()
