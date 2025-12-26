#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Flask API Tests
Flask REST API 테스트 (Phase 4)

Usage:
    pytest test_flask_api.py -v
"""

import unittest
import json
import sys
from pathlib import Path

# Flask 앱이 현재 디렉토리에 없으므로 테스트는 모듈 존재 여부만 확인


class TestFlaskAppModule(unittest.TestCase):
    """Flask 앱 모듈 테스트"""

    def test_01_flask_module_exists(self):
        """테스트: flask_app.py 모듈이 존재해야 함"""
        flask_app_path = Path(__file__).parent / 'flask_app.py'
        self.assertTrue(
            flask_app_path.exists(),
            "flask_app.py 모듈을 찾을 수 없습니다"
        )

    def test_02_flask_importable(self):
        """테스트: flask_app 모듈을 import할 수 있어야 함"""
        try:
            # 현재 디렉토리를 sys.path에 추가
            parent_dir = str(Path(__file__).parent)
            if parent_dir not in sys.path:
                sys.path.insert(0, parent_dir)

            import flask_app
            self.assertTrue(hasattr(flask_app, 'app'))
        except ImportError as e:
            self.fail(f"flask_app 모듈 import 실패: {e}")


class TestFlaskAPIEndpoints(unittest.TestCase):
    """Flask API 엔드포인트 테스트"""

    @classmethod
    def setUpClass(cls):
        """테스트 설정 - Flask 앱 로드"""
        parent_dir = str(Path(__file__).parent)
        if parent_dir not in sys.path:
            sys.path.insert(0, parent_dir)

        try:
            from flask_app import app
            cls.app = app
            cls.client = app.test_client()
        except ImportError:
            cls.app = None
            cls.client = None

    def setUp(self):
        """각 테스트 전 설정"""
        if self.client is None:
            self.skipTest("Flask app not available")

    def test_01_smart_money_endpoint(self):
        """테스트: /api/us/smart-money 엔드포인트"""
        response = self.client.get('/api/us/smart-money')

        self.assertEqual(response.status_code, 200)
        data = response.get_json()

        self.assertIn('picks', data)
        self.assertIsInstance(data['picks'], list)
        self.assertGreater(len(data['picks']), 0)

    def test_02_macro_analysis_endpoint(self):
        """테스트: /api/us/macro-analysis 엔드포인트"""
        response = self.client.get('/api/us/macro-analysis?lang=ko')

        self.assertEqual(response.status_code, 200)
        data = response.get_json()

        self.assertIn('analysis', data)
        self.assertIn('indicators', data)

    def test_03_macro_analysis_language_support(self):
        """테스트: /api/us/macro-analysis 언어 지원"""
        # 한국어
        response_ko = self.client.get('/api/us/macro-analysis?lang=ko')
        self.assertEqual(response_ko.status_code, 200)

        # 영어
        response_en = self.client.get('/api/us/macro-analysis?lang=en')
        self.assertEqual(response_en.status_code, 200)

        data_ko = response_ko.get_json()
        data_en = response_en.get_json()

        # 두 응답이 모두 존재
        self.assertIn('analysis', data_ko)
        self.assertIn('analysis', data_en)

    def test_04_stock_chart_endpoint(self):
        """테스트: /api/us/stock-chart/<ticker> 엔드포인트"""
        # 테스트용 티커
        response = self.client.get('/api/us/stock-chart/AAPL')

        self.assertEqual(response.status_code, 200)
        data = response.get_json()

        self.assertIn('ticker', data)
        self.assertIn('data', data)
        self.assertIsInstance(data['data'], list)

    def test_05_technical_indicators_endpoint(self):
        """테스트: /api/us/technical-indicators/<ticker> 엔드포인트"""
        response = self.client.get('/api/us/technical-indicators/AAPL')

        self.assertEqual(response.status_code, 200)
        data = response.get_json()

        self.assertIn('ticker', data)
        self.assertIn('indicators', data)

        # 기술적 지표 확인
        indicators = data['indicators']
        expected_keys = ['rsi', 'macd', 'bollinger_bands']
        for key in expected_keys:
            self.assertIn(key, indicators)

    def test_06_sector_heatmap_endpoint(self):
        """테스트: /api/us/sector-heatmap 엔드포인트"""
        response = self.client.get('/api/us/sector-heatmap')

        self.assertEqual(response.status_code, 200)
        data = response.get_json()

        self.assertIn('sectors', data)
        self.assertIsInstance(data['sectors'], list)
        self.assertGreater(len(data['sectors']), 0)

    def test_07_final_report_endpoint(self):
        """테스트: /api/us/final-report 엔드포인트"""
        response = self.client.get('/api/us/final-report?lang=ko')

        self.assertEqual(response.status_code, 200)
        data = response.get_json()

        self.assertIn('report', data)
        self.assertIn('top_picks', data)

    def test_08_cors_headers(self):
        """테스트: CORS 헤더 설정"""
        response = self.client.get('/api/us/smart-money')

        # CORS 헤더 확인
        self.assertIn('Access-Control-Allow-Origin', response.headers)


class TestFlapidataIntegrity(unittest.TestCase):
    """Flask API 데이터 무결성 테스트"""

    @classmethod
    def setUpClass(cls):
        """테스트 설정"""
        parent_dir = str(Path(__file__).parent)
        if parent_dir not in sys.path:
            sys.path.insert(0, parent_dir)

        try:
            from flask_app import app
            cls.client = app.test_client()
        except ImportError:
            cls.client = None

    def setUp(self):
        """각 테스트 전 설정"""
        if self.client is None:
            self.skipTest("Flask app not available")

    def test_01_smart_money_data_structure(self):
        """테스트: Smart Money 데이터 구조 확인"""
        response = self.client.get('/api/us/smart-money')
        data = response.get_json()

        picks = data['picks']
        if len(picks) > 0:
            first_pick = picks[0]

            # 필수 필드 확인
            required_fields = [
                'ticker', 'name', 'composite_score',
                'grade', 'current_price'
            ]
            for field in required_fields:
                self.assertIn(field, first_pick,
                            f"필수 필드 '{field}'가 없습니다")

            # 점수 범위 확인
            score = first_pick['composite_score']
            self.assertGreaterEqual(score, 0)
            self.assertLessEqual(score, 100)

    def test_02_macro_data_completeness(self):
        """테스트: 매크로 데이터 완전성 확인"""
        response = self.client.get('/api/us/macro-analysis?lang=ko')
        data = response.get_json()

        indicators = data['indicators']
        self.assertIsInstance(indicators, dict)
        self.assertGreater(len(indicators), 0)

        # 최소 5개 이상의 지표 확인
        self.assertGreaterEqual(len(indicators), 5)


if __name__ == '__main__':
    unittest.main()
