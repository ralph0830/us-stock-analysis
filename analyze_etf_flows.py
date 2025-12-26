#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
US ETF Fund Flow Analysis
주요 ETF의 자금 흐름 분석

Features:
- 24개 주요 ETF 모니터링 (SPY, QQQ, IWM, 섹터 ETF 등)
- 거래량 트렌드 기반 자금 흐름 점수 계산
- 섹터별 자금 흐름 분석

Usage:
    python analyze_etf_flows.py
"""

import os
import sys
import logging
from pathlib import Path
import pandas as pd
import numpy as np
import yfinance as yf
from tqdm import tqdm
from dotenv import load_dotenv
import time

# 환경변수 로드
load_dotenv()
load_dotenv(Path(__file__).parent.parent / '.env')

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ETFFlowAnalyzer:
    """ETF 자금 흐름 분석 클래스"""

    # 주요 ETF 목록
    MAJOR_ETFS = {
        # Broad Market
        'SPY': {'name': 'SPDR S&P 500', 'category': 'Broad Market'},
        'QQQ': {'name': 'Invesco QQQ (Nasdaq)', 'category': 'Broad Market'},
        'IWM': {'name': 'iShares Russell 2000', 'category': 'Broad Market'},
        'DIA': {'name': 'SPDR Dow Jones', 'category': 'Broad Market'},

        # Tech
        'XLK': {'name': 'Technology Select Sector', 'category': 'Sector'},
        'VGT': {'name': 'Vanguard Information Technology', 'category': 'Sector'},
        'SOXX': {'name': 'iShares Semiconductor', 'category': 'Sector'},

        # Financials
        'XLF': {'name': 'Financial Select Sector', 'category': 'Sector'},
        'VFH': {'name': 'Vanguard Financials', 'category': 'Sector'},

        # Healthcare
        'XLV': {'name': 'Health Care Select Sector', 'category': 'Sector'},
        'VHT': {'name': 'Vanguard Health Care', 'category': 'Sector'},

        # Consumer
        'XLY': {'name': 'Consumer Discretionary', 'category': 'Sector'},
        'XLP': {'name': 'Consumer Staples', 'category': 'Sector'},

        # Energy
        'XLE': {'name': 'Energy Select Sector', 'category': 'Sector'},
        'VDE': {'name': 'Vanguard Energy', 'category': 'Sector'},

        # Industrials
        'XLI': {'name': 'Industrial Select Sector', 'category': 'Sector'},

        # Materials
        'XLB': {'name': 'Materials Select Sector', 'category': 'Sector'},

        # Real Estate
        'XLRE': {'name': 'Real Estate Select Sector', 'category': 'Sector'},

        # Utilities
        'XLU': {'name': 'Utilities Select Sector', 'category': 'Sector'},

        # Communications
        'XLC': {'name': 'Communication Services', 'category': 'Sector'},

        # Growth/Value
        'IWF': {'name': 'iShares Russell 1000 Growth', 'category': 'Style'},
        'IWD': {'name': 'iShares Russell 1000 Value', 'category': 'Style'},

        # International
        'EFA': {'name': 'iShares MSCI EAFE', 'category': 'International'},
        'EEM': {'name': 'iShares MSCI Emerging Markets', 'category': 'International'},
    }

    def __init__(self, data_dir='us_market'):
        """
        초기화

        Args:
            data_dir (str): 데이터 디렉토리
        """
        self.data_dir = Path(data_dir) if isinstance(data_dir, str) else data_dir
        self.output_file = self.data_dir / 'us_etf_flows.csv'

    def calculate_flow_score(self, ticker_data):
        """
        자금 흐름 점수 계산 (0-100)

        거래량 트렌드를 기반으로 자금 유입/유출 점수 산출

        Args:
            ticker_data (pd.DataFrame): ETF 가격 및 거래량 데이터

        Returns:
            float: 자금 흐름 점수
        """
        try:
            if len(ticker_data) < 60:
                return 50.0  # 데이터 부족 시 중립

            # 최근 20일 평균 거래량 vs 과거 40일 평균 거래량
            recent_vol = ticker_data['Volume'].tail(20).mean()
            past_vol = ticker_data['Volume'].iloc[-60:-20].mean()

            vol_ratio = recent_vol / past_vol if past_vol > 0 else 1

            # 최근 20일 가격 변화율
            recent_price_change = (
                (ticker_data['Close'].iloc[-1] / ticker_data['Close'].iloc[-20] - 1) * 100
                if len(ticker_data) >= 20 else 0
            )

            # 자금 흐름 점수
            # - 거래량 증가 + 가격 상승 = 매수세 (높은 점수)
            # - 거래량 증가 + 가격 하락 = 매도세 (낮은 점수)
            volume_score = min(max((vol_ratio - 0.8) * 100, 0), 50)
            price_score = min(max((recent_price_change + 5) * 5, 0), 50)

            flow_score = volume_score + price_score

            return round(flow_score, 2)

        except Exception as e:
            logger.warning(f"자금 흐름 점수 계산 실패: {e}")
            return 50.0

    def analyze_etf(self, ticker):
        """
        개별 ETF 분석

        Args:
            ticker (str): ETF 티커

        Returns:
            dict: 분석 결과
        """
        try:
            etf_info = self.MAJOR_ETFS[ticker]

            # 데이터 다운로드
            stock = yf.Ticker(ticker)
            hist = stock.history(period='3mo')

            if hist.empty:
                return None

            # 자금 흐름 점수 계산
            flow_score = self.calculate_flow_score(hist)

            # 최근 가격 변화
            price_change_1d = ((hist['Close'].iloc[-1] / hist['Close'].iloc[-2] - 1) * 100
                               if len(hist) >= 2 else 0)

            price_change_5d = ((hist['Close'].iloc[-1] / hist['Close'].iloc[-5] - 1) * 100
                               if len(hist) >= 5 else 0)

            price_change_20d = ((hist['Close'].iloc[-1] / hist['Close'].iloc[-20] - 1) * 100
                                if len(hist) >= 20 else 0)

            return {
                'ticker': ticker,
                'name': etf_info['name'],
                'category': etf_info['category'],
                'flow_score': flow_score,
                'current_price': round(hist['Close'].iloc[-1], 2),
                'change_1d': round(price_change_1d, 2),
                'change_5d': round(price_change_5d, 2),
                'change_20d': round(price_change_20d, 2),
                'avg_volume_20d': int(hist['Volume'].tail(20).mean())
            }

        except Exception as e:
            logger.error(f"❌ {ticker} 분석 실패: {e}")
            return None

    def analyze_all(self):
        """
        모든 ETF 분석

        Returns:
            pd.DataFrame: 분석 결과
        """
        logger.info("=" * 60)
        logger.info("💵 ETF 자금 흐름 분석 시작")
        logger.info("=" * 60)

        results = []

        for ticker in tqdm(self.MAJOR_ETFS.keys(), desc="📊 ETF 분석"):
            result = self.analyze_etf(ticker)

            if result:
                results.append(result)

            time.sleep(0.3)  # Rate limiting

        result_df = pd.DataFrame(results)

        logger.info(f"✅ {len(result_df)}개 ETF 분석 완료")

        return result_df

    def save_results(self, df):
        """
        분석 결과 저장

        Args:
            df (pd.DataFrame): 분석 결과
        """
        df.to_csv(self.output_file, index=False, encoding='utf-8')
        logger.info(f"💾 저장 완료: {self.output_file}")

        # 통계
        logger.info("\n📊 카테고리별 평균 자금 흐름:")
        category_avg = df.groupby('category')['flow_score'].mean().sort_values(ascending=False)
        for cat, score in category_avg.items():
            logger.info(f"   {cat}: {score:.1f}")

    def run(self):
        """전체 파이프라인 실행"""
        result_df = self.analyze_all()

        if not result_df.empty:
            self.save_results(result_df)

        logger.info("=" * 60)
        logger.info("✅ ETF 자금 흐름 분석 완료")
        logger.info("=" * 60)


def main():
    """메인 함수"""
    analyzer = ETFFlowAnalyzer()
    analyzer.run()


if __name__ == '__main__':
    main()
