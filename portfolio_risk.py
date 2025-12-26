#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Portfolio Risk Analyzer
포트폴리오 리스크 분석 (상관관계, 변동성)

Usage:
    python portfolio_risk.py
"""

import json
import pandas as pd
import numpy as np
from datetime import datetime
from common import setup_logger, to_path, print_banner

logger = setup_logger(__name__)


class PortfolioRiskAnalyzer:
    """포트폴리오 리스크 분석 클래스"""

    def __init__(self, data_dir='us_market'):
        """초기화"""
        self.data_dir = to_path(data_dir)
        self.output_file = self.data_dir / 'portfolio_risk.json'
        self.price_file = self.data_dir / 'us_daily_prices.csv'
        self.picks_file = self.data_dir / 'smart_money_picks_v2.csv'

    def calculate_correlation_matrix(self, tickers, price_df):
        """
        상관관계 행렬 계산

        Args:
            tickers (list): 티커 목록
            price_df (pd.DataFrame): 가격 데이터

        Returns:
            pd.DataFrame: 상관관계 행렬
        """
        # 피벗 테이블 생성
        pivot = price_df.pivot(index='date', columns='ticker', values='current_price')

        # 수익률 계산
        returns = pivot.pct_change().dropna()

        # 상관관계 행렬
        correlation = returns[tickers].corr()

        return correlation

    def calculate_portfolio_volatility(self, tickers, price_df):
        """
        포트폴리오 변동성 계산

        Args:
            tickers (list): 티커 목록
            price_df (pd.DataFrame): 가격 데이터

        Returns:
            float: 포트폴리오 변동성 (연율화)
        """
        # 피벗 테이블
        pivot = price_df.pivot(index='date', columns='ticker', values='current_price')

        # 수익률
        returns = pivot.pct_change().dropna()

        # 개별 변동성
        volatilities = returns[tickers].std()

        # 평균 변동성 (간단한 방법)
        avg_volatility = volatilities.mean()

        # 연율화 (일별 → 연간)
        annual_volatility = avg_volatility * np.sqrt(252)

        return annual_volatility

    def run(self):
        """리스크 분석 실행"""
        print_banner("⚠️ 포트폴리오 리스크 분석")

        # 가격 데이터 로드
        if not self.price_file.exists():
            logger.error("가격 데이터 없음")
            return

        price_df = pd.read_csv(self.price_file)

        # Top Picks 로드
        if not self.picks_file.exists():
            logger.warning("스크리닝 결과 없음, 전체 티커 사용")
            tickers = price_df['ticker'].unique()[:10].tolist()
        else:
            picks_df = pd.read_csv(self.picks_file)
            tickers = picks_df['ticker'].head(10).tolist()

        logger.info(f"📊 분석 대상: {len(tickers)}개 티커")

        try:
            # 상관관계 행렬
            correlation = self.calculate_correlation_matrix(tickers, price_df)

            # 변동성
            volatility = self.calculate_portfolio_volatility(tickers, price_df)

            # 결과
            output = {
                'timestamp': datetime.now().isoformat(),
                'tickers': tickers,
                'portfolio_volatility': round(volatility * 100, 2),  # 퍼센트
                'avg_correlation': round(correlation.values[np.triu_indices_from(correlation.values, k=1)].mean(), 3),
                'correlation_matrix': correlation.to_dict()
            }

        except Exception as e:
            logger.error(f"리스크 분석 실패: {e}")
            output = {
                'timestamp': datetime.now().isoformat(),
                'error': str(e)
            }

        # 저장
        with open(self.output_file, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2)

        logger.info(f"💾 저장 완료: {self.output_file}")
        logger.info("✅ 리스크 분석 완료")
        print_banner("✅ 포트폴리오 리스크 분석 완료")


def main():
    """메인 함수"""
    analyzer = PortfolioRiskAnalyzer()
    analyzer.run()


if __name__ == '__main__':
    main()
