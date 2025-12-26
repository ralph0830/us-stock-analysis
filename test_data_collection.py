#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
US Stock Data Collection Tests
TDD RED Phase - 이 테스트들은 아직 구현되지 않았으므로 실패할 것입니다
"""

import os
import sys
import unittest
import pandas as pd
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))


class TestPriceDataCollection(unittest.TestCase):
    """가격 데이터 수집 테스트"""

    @classmethod
    def setUpClass(cls):
        """테스트 시작 전 설정"""
        cls.data_dir = Path(__file__).parent
        cls.test_tickers_file = cls.data_dir / 'tests' / 'sample_tickers.txt'
        cls.output_csv = cls.data_dir / 'us_daily_prices.csv'

        # Read test tickers
        with open(cls.test_tickers_file) as f:
            cls.test_tickers = [line.strip() for line in f if line.strip() and not line.startswith('#')]

    def test_01_ticker_list_loaded(self):
        """테스트: 티커 리스트 파일이 존재하고 최소 10개 티커가 있어야 함"""
        self.assertTrue(
            self.test_tickers_file.exists(),
            f"티커 리스트 파일이 없습니다: {self.test_tickers_file}"
        )
        self.assertGreaterEqual(
            len(self.test_tickers),
            10,
            f"최소 10개의 티커가 필요합니다. 현재: {len(self.test_tickers)}개"
        )

    def test_02_create_daily_prices_module_exists(self):
        """테스트: create_us_daily_prices.py 모듈이 존재해야 함"""
        script_path = self.data_dir / 'create_us_daily_prices.py'
        self.assertTrue(
            script_path.exists(),
            f"create_us_daily_prices.py 파일이 없습니다: {script_path}"
        )

    def test_03_price_data_csv_created(self):
        """테스트: 가격 데이터 CSV 파일이 생성되어야 함"""
        # 이 테스트는 스크립트 실행 후에 통과할 것
        # 현재는 파일이 없으므로 실패
        self.assertTrue(
            self.output_csv.exists(),
            f"가격 데이터 CSV가 생성되지 않았습니다: {self.output_csv}"
        )

    def test_04_csv_has_correct_schema(self):
        """테스트: CSV가 필수 컬럼을 포함해야 함"""
        required_columns = {
            'ticker', 'date', 'open', 'high', 'low',
            'current_price', 'volume', 'change', 'change_rate'
        }

        if self.output_csv.exists():
            df = pd.read_csv(self.output_csv)
            actual_columns = set(df.columns)
            self.assertTrue(
                required_columns.issubset(actual_columns),
                f"필수 컬럼 누락. 필요: {required_columns}, 실제: {actual_columns}"
            )

    def test_05_price_data_has_sufficient_history(self):
        """테스트: 각 티커가 최소 100일의 히스토리를 가져야 함"""
        if self.output_csv.exists():
            df = pd.read_csv(self.output_csv)
            for ticker in self.test_tickers[:3]:  # 샘플 3개만 체크
                ticker_data = df[df['ticker'] == ticker]
                self.assertGreaterEqual(
                    len(ticker_data),
                    100,
                    f"{ticker}의 데이터가 부족합니다. 최소 100일 필요, 현재: {len(ticker_data)}일"
                )

    def test_06_no_missing_critical_values(self):
        """테스트: 중요 컬럼에 결측치가 없어야 함"""
        critical_columns = ['ticker', 'date', 'current_price', 'volume']

        if self.output_csv.exists():
            df = pd.read_csv(self.output_csv)
            for col in critical_columns:
                missing_count = df[col].isna().sum()
                self.assertEqual(
                    missing_count,
                    0,
                    f"{col} 컬럼에 {missing_count}개의 결측치가 있습니다"
                )

    def test_07_price_values_are_positive(self):
        """테스트: 가격 데이터가 양수여야 함"""
        if self.output_csv.exists():
            df = pd.read_csv(self.output_csv)
            price_cols = ['open', 'high', 'low', 'current_price']
            for col in price_cols:
                self.assertTrue(
                    (df[col] > 0).all(),
                    f"{col} 컬럼에 0 이하의 값이 있습니다"
                )


class TestVolumeAnalysis(unittest.TestCase):
    """거래량 분석 테스트"""

    @classmethod
    def setUpClass(cls):
        """테스트 시작 전 설정"""
        cls.data_dir = Path(__file__).parent
        cls.output_csv = cls.data_dir / 'us_volume_analysis.csv'

    def test_01_analyze_volume_module_exists(self):
        """테스트: analyze_volume.py 모듈이 존재해야 함"""
        script_path = self.data_dir / 'analyze_volume.py'
        self.assertTrue(
            script_path.exists(),
            f"analyze_volume.py 파일이 없습니다: {script_path}"
        )

    def test_02_volume_analysis_csv_created(self):
        """테스트: 거래량 분석 CSV가 생성되어야 함"""
        self.assertTrue(
            self.output_csv.exists(),
            f"거래량 분석 CSV가 생성되지 않았습니다: {self.output_csv}"
        )

    def test_03_volume_csv_has_correct_schema(self):
        """테스트: 거래량 분석 CSV가 필수 컬럼을 포함해야 함"""
        required_columns = {
            'ticker', 'obv', 'ad_line', 'mfi',
            'supply_demand_score', 'volume_stage'
        }

        if self.output_csv.exists():
            df = pd.read_csv(self.output_csv)
            actual_columns = set(df.columns)
            self.assertTrue(
                required_columns.issubset(actual_columns),
                f"필수 컬럼 누락. 필요: {required_columns}, 실제: {actual_columns}"
            )

    def test_04_supply_demand_score_range(self):
        """테스트: supply_demand_score가 0-100 범위여야 함"""
        if self.output_csv.exists():
            df = pd.read_csv(self.output_csv)
            scores = df['supply_demand_score'].dropna()
            self.assertTrue(
                (scores >= 0).all() and (scores <= 100).all(),
                f"supply_demand_score가 0-100 범위를 벗어남. Min: {scores.min()}, Max: {scores.max()}"
            )

    def test_05_obv_calculation(self):
        """테스트: OBV 값이 계산되어야 함 (NaN이 아님)"""
        if self.output_csv.exists():
            df = pd.read_csv(self.output_csv)
            obv_missing = df['obv'].isna().sum()
            total_rows = len(df)
            missing_ratio = obv_missing / total_rows if total_rows > 0 else 1
            self.assertLess(
                missing_ratio,
                0.1,  # 10% 미만의 결측치 허용
                f"OBV 계산 실패율이 높습니다: {missing_ratio*100:.1f}%"
            )


class Test13FAnalysis(unittest.TestCase):
    """기관 보유 분석 테스트"""

    @classmethod
    def setUpClass(cls):
        """테스트 시작 전 설정"""
        cls.data_dir = Path(__file__).parent
        cls.output_csv = cls.data_dir / 'us_13f_holdings.csv'

    def test_01_analyze_13f_module_exists(self):
        """테스트: analyze_13f.py 모듈이 존재해야 함"""
        script_path = self.data_dir / 'analyze_13f.py'
        self.assertTrue(
            script_path.exists(),
            f"analyze_13f.py 파일이 없습니다: {script_path}"
        )

    def test_02_13f_csv_created(self):
        """테스트: 13F 분석 CSV가 생성되어야 함"""
        self.assertTrue(
            self.output_csv.exists(),
            f"13F 분석 CSV가 생성되지 않았습니다: {self.output_csv}"
        )

    def test_03_institutional_score_range(self):
        """테스트: institutional_score가 0-100 범위여야 함"""
        if self.output_csv.exists():
            df = pd.read_csv(self.output_csv)
            if 'institutional_score' in df.columns:
                scores = df['institutional_score'].dropna()
                if len(scores) > 0:
                    self.assertTrue(
                        (scores >= 0).all() and (scores <= 100).all(),
                        f"institutional_score가 0-100 범위를 벗어남"
                    )


class TestETFFlows(unittest.TestCase):
    """ETF 플로우 분석 테스트"""

    @classmethod
    def setUpClass(cls):
        """테스트 시작 전 설정"""
        cls.data_dir = Path(__file__).parent
        cls.output_csv = cls.data_dir / 'us_etf_flows.csv'

    def test_01_analyze_etf_flows_module_exists(self):
        """테스트: analyze_etf_flows.py 모듈이 존재해야 함"""
        script_path = self.data_dir / 'analyze_etf_flows.py'
        self.assertTrue(
            script_path.exists(),
            f"analyze_etf_flows.py 파일이 없습니다: {script_path}"
        )

    def test_02_etf_flows_csv_created(self):
        """테스트: ETF 플로우 CSV가 생성되어야 함"""
        self.assertTrue(
            self.output_csv.exists(),
            f"ETF 플로우 CSV가 생성되지 않았습니다: {self.output_csv}"
        )

    def test_03_flow_score_range(self):
        """테스트: flow_score가 0-100 범위여야 함"""
        if self.output_csv.exists():
            df = pd.read_csv(self.output_csv)
            if 'flow_score' in df.columns:
                scores = df['flow_score'].dropna()
                if len(scores) > 0:
                    self.assertTrue(
                        (scores >= 0).all() and (scores <= 100).all(),
                        f"flow_score가 0-100 범위를 벗어남"
                    )


class TestDataIntegration(unittest.TestCase):
    """통합 데이터 파이프라인 테스트"""

    def test_01_all_output_files_exist(self):
        """테스트: 모든 출력 파일이 생성되어야 함"""
        data_dir = Path(__file__).parent
        required_files = [
            'us_daily_prices.csv',
            'us_volume_analysis.csv',
            'us_13f_holdings.csv',
            'us_etf_flows.csv'
        ]

        for filename in required_files:
            filepath = data_dir / filename
            self.assertTrue(
                filepath.exists(),
                f"필수 파일이 생성되지 않았습니다: {filename}"
            )

    def test_02_consistent_ticker_coverage(self):
        """테스트: 모든 분석 파일이 동일한 티커를 포함해야 함"""
        data_dir = Path(__file__).parent

        # Load all CSVs
        price_df = pd.read_csv(data_dir / 'us_daily_prices.csv')
        volume_df = pd.read_csv(data_dir / 'us_volume_analysis.csv')

        # Get unique tickers
        price_tickers = set(price_df['ticker'].unique())
        volume_tickers = set(volume_df['ticker'].unique())

        # Volume tickers should be subset of price tickers
        self.assertTrue(
            volume_tickers.issubset(price_tickers),
            f"거래량 분석에 가격 데이터가 없는 티커가 있습니다: {volume_tickers - price_tickers}"
        )


if __name__ == '__main__':
    # Run tests with verbose output
    unittest.main(verbosity=2)
