#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
US Stock Analysis & Screening Tests
Phase 2 TDD RED Phase - 분석 및 스크리닝 테스트
"""

import os
import sys
import unittest
import pandas as pd
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))


class TestSmartMoneyScreener(unittest.TestCase):
    """Smart Money 스크리너 테스트"""

    @classmethod
    def setUpClass(cls):
        """테스트 시작 전 설정"""
        cls.data_dir = Path(__file__).parent
        cls.output_csv = cls.data_dir / 'smart_money_picks_v2.csv'

    def test_01_screener_module_exists(self):
        """테스트: smart_money_screener_v2.py 모듈이 존재해야 함"""
        script_path = self.data_dir / 'smart_money_screener_v2.py'
        self.assertTrue(
            script_path.exists(),
            f"smart_money_screener_v2.py 파일이 없습니다: {script_path}"
        )

    def test_02_screener_output_created(self):
        """테스트: 스크리너 결과 CSV가 생성되어야 함"""
        self.assertTrue(
            self.output_csv.exists(),
            f"스크리너 결과 CSV가 생성되지 않았습니다: {self.output_csv}"
        )

    def test_03_composite_score_calculated(self):
        """테스트: composite_score가 0-100 범위여야 함"""
        if self.output_csv.exists():
            df = pd.read_csv(self.output_csv)
            self.assertIn('composite_score', df.columns, "composite_score 컬럼이 없습니다")

            scores = df['composite_score'].dropna()
            self.assertTrue(
                (scores >= 0).all() and (scores <= 100).all(),
                f"composite_score가 0-100 범위를 벗어남. Min: {scores.min()}, Max: {scores.max()}"
            )

    def test_04_grade_assignment(self):
        """테스트: 등급이 올바르게 할당되어야 함"""
        if self.output_csv.exists():
            df = pd.read_csv(self.output_csv)
            self.assertIn('grade', df.columns, "grade 컬럼이 없습니다")

            valid_grades = ['S급', 'A급', 'B급', 'C급', 'D급', 'F급']
            grades = df['grade'].dropna()

            for grade in grades:
                self.assertTrue(
                    any(vg in str(grade) for vg in valid_grades),
                    f"유효하지 않은 등급: {grade}"
                )

    def test_05_top_picks_sorted(self):
        """테스트: 상위 종목이 점수 순으로 정렬되어야 함"""
        if self.output_csv.exists():
            df = pd.read_csv(self.output_csv)

            # 첫 10개가 내림차순인지 확인
            top10_scores = df['composite_score'].head(10).tolist()
            sorted_scores = sorted(top10_scores, reverse=True)

            self.assertEqual(
                top10_scores,
                sorted_scores,
                "상위 종목이 점수 순으로 정렬되지 않았습니다"
            )

    def test_06_has_six_factor_scores(self):
        """테스트: 6개 요소 점수가 모두 있어야 함"""
        if self.output_csv.exists():
            df = pd.read_csv(self.output_csv)

            required_factors = [
                'volume_score',
                'institutional_score',
                'technical_score',
                'fundamental_score',
                'analyst_score',
                'relative_strength_score'
            ]

            for factor in required_factors:
                self.assertIn(
                    factor,
                    df.columns,
                    f"필수 요소 점수가 없습니다: {factor}"
                )


class TestSectorHeatmap(unittest.TestCase):
    """섹터 히트맵 테스트"""

    @classmethod
    def setUpClass(cls):
        """테스트 시작 전 설정"""
        cls.data_dir = Path(__file__).parent
        cls.output_json = cls.data_dir / 'sector_heatmap.json'

    def test_01_heatmap_module_exists(self):
        """테스트: sector_heatmap.py 모듈이 존재해야 함"""
        script_path = self.data_dir / 'sector_heatmap.py'
        self.assertTrue(
            script_path.exists(),
            f"sector_heatmap.py 파일이 없습니다: {script_path}"
        )

    def test_02_heatmap_json_created(self):
        """테스트: 섹터 히트맵 JSON이 생성되어야 함"""
        self.assertTrue(
            self.output_json.exists(),
            f"섹터 히트맵 JSON이 생성되지 않았습니다: {self.output_json}"
        )

    def test_03_sector_data_valid(self):
        """테스트: 섹터 데이터가 유효해야 함"""
        if self.output_json.exists():
            import json
            with open(self.output_json) as f:
                data = json.load(f)

            self.assertIn('sectors', data, "sectors 키가 없습니다")
            self.assertIsInstance(data['sectors'], list, "sectors는 리스트여야 합니다")

            if len(data['sectors']) > 0:
                sector = data['sectors'][0]
                self.assertIn('name', sector, "섹터 이름이 없습니다")
                self.assertIn('change', sector, "섹터 변화율이 없습니다")


class TestOptionsFlow(unittest.TestCase):
    """옵션 플로우 테스트"""

    @classmethod
    def setUpClass(cls):
        """테스트 시작 전 설정"""
        cls.data_dir = Path(__file__).parent
        cls.output_json = cls.data_dir / 'options_flow.json'

    def test_01_options_flow_module_exists(self):
        """테스트: options_flow.py 모듈이 존재해야 함"""
        script_path = self.data_dir / 'options_flow.py'
        self.assertTrue(
            script_path.exists(),
            f"options_flow.py 파일이 없습니다: {script_path}"
        )

    def test_02_options_json_created(self):
        """테스트: 옵션 플로우 JSON이 생성되어야 함"""
        self.assertTrue(
            self.output_json.exists(),
            f"옵션 플로우 JSON이 생성되지 않았습니다: {self.output_json}"
        )


class TestInsiderTracker(unittest.TestCase):
    """내부자 거래 추적 테스트"""

    @classmethod
    def setUpClass(cls):
        """테스트 시작 전 설정"""
        cls.data_dir = Path(__file__).parent
        cls.output_json = cls.data_dir / 'insider_moves.json'

    def test_01_insider_tracker_module_exists(self):
        """테스트: insider_tracker.py 모듈이 존재해야 함"""
        script_path = self.data_dir / 'insider_tracker.py'
        self.assertTrue(
            script_path.exists(),
            f"insider_tracker.py 파일이 없습니다: {script_path}"
        )

    def test_02_insider_json_created(self):
        """테스트: 내부자 거래 JSON이 생성되어야 함"""
        self.assertTrue(
            self.output_json.exists(),
            f"내부자 거래 JSON이 생성되지 않았습니다: {self.output_json}"
        )


class TestPortfolioRisk(unittest.TestCase):
    """포트폴리오 리스크 테스트"""

    @classmethod
    def setUpClass(cls):
        """테스트 시작 전 설정"""
        cls.data_dir = Path(__file__).parent
        cls.output_json = cls.data_dir / 'portfolio_risk.json'

    def test_01_portfolio_risk_module_exists(self):
        """테스트: portfolio_risk.py 모듈이 존재해야 함"""
        script_path = self.data_dir / 'portfolio_risk.py'
        self.assertTrue(
            script_path.exists(),
            f"portfolio_risk.py 파일이 없습니다: {script_path}"
        )

    def test_02_risk_json_created(self):
        """테스트: 리스크 분석 JSON이 생성되어야 함"""
        self.assertTrue(
            self.output_json.exists(),
            f"리스크 분석 JSON이 생성되지 않았습니다: {self.output_json}"
        )


if __name__ == '__main__':
    unittest.main(verbosity=2)
