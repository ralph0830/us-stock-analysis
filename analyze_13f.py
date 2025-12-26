#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
US Stock Institutional Holdings Analysis (13F)
SEC 13F 기관 보유 데이터 분석

Features:
- yfinance를 통한 기관 보유 데이터 수집
- 내부자 거래 추적
- 기관 매집 점수 계산

Usage:
    python analyze_13f.py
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


class InstitutionalHoldingsAnalyzer:
    """기관 보유 분석 클래스"""

    def __init__(self, data_dir='us_market'):
        """
        초기화

        Args:
            data_dir (str): 데이터 디렉토리
        """
        self.data_dir = Path(data_dir) if isinstance(data_dir, str) else data_dir
        self.price_file = self.data_dir / 'us_daily_prices.csv'
        self.output_file = self.data_dir / 'us_13f_holdings.csv'

    def load_tickers(self):
        """
        가격 데이터에서 티커 목록 로드

        Returns:
            list: 티커 목록
        """
        if not self.price_file.exists():
            raise FileNotFoundError(f"가격 데이터가 없습니다: {self.price_file}")

        df = pd.read_csv(self.price_file)
        tickers = df['ticker'].unique().tolist()
        logger.info(f"📂 {len(tickers)}개 티커 로드 완료")

        return tickers

    def get_institutional_holders(self, ticker):
        """
        개별 티커의 기관 보유 정보 가져오기

        Args:
            ticker (str): 티커 심볼

        Returns:
            dict: 기관 보유 정보
        """
        try:
            stock = yf.Ticker(ticker)

            # 기관 보유 데이터
            inst_holders = stock.institutional_holders

            if inst_holders is None or inst_holders.empty:
                return {
                    'ticker': ticker,
                    'institutional_holders_count': 0,
                    'institutional_ownership_pct': 0.0,
                    'top_holder_pct': 0.0,
                    'institutional_score': 0.0,
                    'insider_transactions_6m': 0
                }

            # Top 10 기관 보유율 합계
            top_holders_pct = inst_holders['% Out'].head(10).sum() if '% Out' in inst_holders.columns else 0
            total_holders = len(inst_holders)

            # 내부자 거래 (최근 6개월)
            insider_txn = stock.insider_transactions
            recent_insider_buys = 0

            if insider_txn is not None and not insider_txn.empty:
                # 최근 6개월 매수 거래만 필터링
                try:
                    insider_txn['Date'] = pd.to_datetime(insider_txn['Start Date'])
                    six_months_ago = pd.Timestamp.now() - pd.Timedelta(days=180)
                    recent_buys = insider_txn[
                        (insider_txn['Date'] >= six_months_ago) &
                        (insider_txn['Transaction'].str.contains('Buy|Purchase', case=False, na=False))
                    ]
                    recent_insider_buys = len(recent_buys)
                except:
                    pass

            # 기관 점수 계산 (0-100)
            institutional_score = min(
                (total_holders / 100) * 30 +  # 기관 수 (최대 30점)
                (top_holders_pct / 100) * 50 +  # Top 10 보유율 (최대 50점)
                (recent_insider_buys / 5) * 20,  # 내부자 매수 (최대 20점)
                100
            )

            return {
                'ticker': ticker,
                'institutional_holders_count': total_holders,
                'institutional_ownership_pct': round(top_holders_pct, 2),
                'top_holder_pct': round(inst_holders['% Out'].iloc[0] if len(inst_holders) > 0 else 0, 2),
                'institutional_score': round(institutional_score, 2),
                'insider_transactions_6m': recent_insider_buys
            }

        except Exception as e:
            logger.warning(f"⚠️ {ticker} 기관 데이터 없음: {e}")
            return {
                'ticker': ticker,
                'institutional_holders_count': 0,
                'institutional_ownership_pct': 0.0,
                'top_holder_pct': 0.0,
                'institutional_score': 0.0,
                'insider_transactions_6m': 0
            }

    def analyze_all(self, tickers=None):
        """
        전체 티커 분석

        Args:
            tickers (list): 티커 목록 (None이면 전체)

        Returns:
            pd.DataFrame: 분석 결과
        """
        logger.info("=" * 60)
        logger.info("🏛️ 기관 보유 분석 시작")
        logger.info("=" * 60)

        if tickers is None:
            tickers = self.load_tickers()

        results = []

        for ticker in tqdm(tickers, desc="📊 기관 데이터 수집"):
            result = self.get_institutional_holders(ticker)
            results.append(result)

            # Rate limiting (yfinance API 보호)
            time.sleep(0.5)

        result_df = pd.DataFrame(results)

        logger.info(f"✅ {len(result_df)}개 티커 분석 완료")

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
        logger.info("\n📊 기관 보유 통계:")
        logger.info(f"   평균 기관 수: {df['institutional_holders_count'].mean():.0f}개")
        logger.info(f"   평균 보유율: {df['institutional_ownership_pct'].mean():.1f}%")
        logger.info(f"   평균 점수: {df['institutional_score'].mean():.1f}")

    def run(self):
        """전체 파이프라인 실행"""
        result_df = self.analyze_all()

        if not result_df.empty:
            self.save_results(result_df)

        logger.info("=" * 60)
        logger.info("✅ 기관 보유 분석 완료")
        logger.info("=" * 60)


def main():
    """메인 함수"""
    analyzer = InstitutionalHoldingsAnalyzer()
    analyzer.run()


if __name__ == '__main__':
    main()
