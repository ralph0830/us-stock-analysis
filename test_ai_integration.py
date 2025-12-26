#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI Integration Tests
AI 통합 테스트 (Phase 3)

Usage:
    pytest test_ai_integration.py -v
"""

import unittest
import os
import json
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

# .env 파일 로드
load_dotenv()
load_dotenv(Path(__file__).parent.parent / '.env')


class TestAIIntegration(unittest.TestCase):
    """AI API 통합 테스트"""

    def setUp(self):
        """테스트 설정"""
        self.data_dir = Path(__file__).parent
        self.api_key = os.getenv('GOOGLE_API_KEY')

    def test_01_gemini_api_key_exists(self):
        """테스트: Gemini API 키가 설정되어야 함"""
        self.assertIsNotNone(
            self.api_key,
            "GOOGLE_API_KEY 환경변수가 설정되지 않았습니다"
        )
        self.assertGreater(
            len(self.api_key),
            0,
            "GOOGLE_API_KEY가 비어있습니다"
        )

    def test_02_gemini_api_connection(self):
        """테스트: Gemini API에 연결할 수 있어야 함"""
        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel('gemini-2.5-flash')
            response = model.generate_content('Test')
            self.assertIsNotNone(response.text)
            self.assertGreater(len(response.text), 0)
        except Exception as e:
            self.fail(f"Gemini API 연결 실패: {e}")


class TestMacroAnalyzer(unittest.TestCase):
    """매크로 분석기 테스트"""

    def setUp(self):
        """테스트 설정"""
        self.data_dir = Path(__file__).parent
        self.output_file_ko = self.data_dir / 'macro_analysis.json'
        self.output_file_en = self.data_dir / 'macro_analysis_en.json'

    def test_01_macro_analyzer_module_exists(self):
        """테스트: macro_analyzer 모듈이 존재해야 함"""
        try:
            import macro_analyzer
            self.assertTrue(hasattr(macro_analyzer, 'MacroAnalyzer'))
        except ImportError:
            self.fail("macro_analyzer.py 모듈을 찾을 수 없습니다")

    def test_02_macro_analysis_json_created(self):
        """테스트: 매크로 분석 JSON 파일이 생성되어야 함"""
        self.assertTrue(
            self.output_file_ko.exists(),
            f"매크로 분석 JSON(KO)이 생성되지 않았습니다: {self.output_file_ko}"
        )
        self.assertTrue(
            self.output_file_en.exists(),
            f"매크로 분석 JSON(EN)이 생성되지 않았습니다: {self.output_file_en}"
        )

    def test_03_macro_analysis_structure(self):
        """테스트: 매크로 분석 JSON 구조가 올바라야 함"""
        with open(self.output_file_ko, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 필수 필드 확인
        self.assertIn('timestamp', data)
        self.assertIn('ai_analysis', data)

        # AI 분석 내용 확인
        ai_analysis = data['ai_analysis']
        self.assertIsInstance(ai_analysis, str)
        self.assertGreater(len(ai_analysis), 100, "AI 분석 내용이 너무 짧습니다")


class TestAISummaryGenerator(unittest.TestCase):
    """AI 요약 생성기 테스트"""

    def setUp(self):
        """테스트 설정"""
        self.data_dir = Path(__file__).parent
        self.output_file = self.data_dir / 'ai_summaries.json'

    def test_01_summary_generator_module_exists(self):
        """테스트: ai_summary_generator 모듈이 존재해야 함"""
        try:
            import ai_summary_generator
            self.assertTrue(hasattr(ai_summary_generator, 'AISummaryGenerator'))
        except ImportError:
            self.fail("ai_summary_generator.py 모듈을 찾을 수 없습니다")

    def test_02_summaries_json_created(self):
        """테스트: AI 요약 JSON 파일이 생성되어야 함"""
        self.assertTrue(
            self.output_file.exists(),
            f"AI 요약 JSON이 생성되지 않았습니다: {self.output_file}"
        )

    def test_03_summaries_structure(self):
        """테스트: AI 요약 JSON 구조가 올바라야 함"""
        with open(self.output_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 필수 필드 확인
        self.assertIn('timestamp', data)
        self.assertIn('summaries', data)

        # 요약 데이터 확인
        summaries = data['summaries']
        self.assertIsInstance(summaries, dict)
        self.assertGreater(len(summaries), 0, "생성된 요약이 없습니다")

        # 개별 요약 구조 확인
        for ticker, summary in summaries.items():
            self.assertIn('ticker', summary)
            self.assertIn('summary_ko', summary)
            self.assertIn('summary_en', summary)
            self.assertGreater(len(summary['summary_ko']), 50)
            self.assertGreater(len(summary['summary_en']), 50)


class TestFinalReportGenerator(unittest.TestCase):
    """최종 리포트 생성기 테스트"""

    def setUp(self):
        """테스트 설정"""
        self.data_dir = Path(__file__).parent
        self.output_file_ko = self.data_dir / 'final_report.json'
        self.output_file_en = self.data_dir / 'final_report_en.json'

    def test_01_report_generator_module_exists(self):
        """테스트: final_report_generator 모듈이 존재해야 함"""
        try:
            import final_report_generator
            self.assertTrue(hasattr(final_report_generator, 'FinalReportGenerator'))
        except ImportError:
            self.fail("final_report_generator.py 모듈을 찾을 수 없습니다")

    def test_02_final_report_json_created(self):
        """테스트: 최종 리포트 JSON 파일이 생성되어야 함"""
        self.assertTrue(
            self.output_file_ko.exists(),
            f"최종 리포트 JSON(KO)이 생성되지 않았습니다: {self.output_file_ko}"
        )
        self.assertTrue(
            self.output_file_en.exists(),
            f"최종 리포트 JSON(EN)이 생성되지 않았습니다: {self.output_file_en}"
        )

    def test_03_final_report_structure(self):
        """테스트: 최종 리포트 JSON 구조가 올바라야 함"""
        with open(self.output_file_ko, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 필수 필드 확인
        self.assertIn('timestamp', data)
        self.assertIn('top_picks', data)
        self.assertIn('final_report', data)

        # Top picks 확인
        top_picks = data['top_picks']
        self.assertIsInstance(top_picks, list)
        self.assertGreater(len(top_picks), 0, "Top picks가 비어있습니다")
        self.assertLessEqual(len(top_picks), 10, "Top picks가 10개를 초과합니다")

        # 최종 리포트 확인
        report = data['final_report']
        self.assertIsInstance(report, str)
        self.assertGreater(len(report), 100, "최종 리포트가 너무 짧습니다")


class TestEconomicCalendar(unittest.TestCase):
    """경제 캘린더 테스트"""

    def setUp(self):
        """테스트 설정"""
        self.data_dir = Path(__file__).parent
        self.output_file = self.data_dir / 'weekly_calendar.json'

    def test_01_calendar_module_exists(self):
        """테스트: economic_calendar 모듈이 존재해야 함"""
        try:
            import economic_calendar
            self.assertTrue(hasattr(economic_calendar, 'EconomicCalendarCollector'))
        except ImportError:
            self.fail("economic_calendar.py 모듈을 찾을 수 없습니다")

    def test_02_calendar_json_created(self):
        """테스트: 경제 캘린더 JSON 파일이 생성되어야 함"""
        self.assertTrue(
            self.output_file.exists(),
            f"경제 캘린더 JSON이 생성되지 않았습니다: {self.output_file}"
        )

    def test_03_calendar_structure(self):
        """테스트: 경제 캘린더 JSON 구조가 올바라야 함"""
        with open(self.output_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 필수 필드 확인
        self.assertIn('timestamp', data)
        self.assertIn('events', data)

        # 이벤트 데이터 확인
        events = data['events']
        self.assertIsInstance(events, list)

        # 개별 이벤트 구조 확인
        if len(events) > 0:
            event = events[0]
            self.assertIn('date', event)
            self.assertIn('event', event)
            self.assertIn('importance', event)


if __name__ == '__main__':
    unittest.main()
