#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Options Flow Analyzer
옵션 거래량 분석 (Proxy 버전)

Note: 실제 옵션 플로우 데이터는 유료 API 필요.
이 버전은 옵션 거래량을 프록시로 사용합니다.

Usage:
    python options_flow.py
"""

import json
import pandas as pd
import yfinance as yf
from datetime import datetime
from common import setup_logger, to_path, print_banner, safe_divide

logger = setup_logger(__name__)


class OptionsFlowAnalyzer:
    """옵션 플로우 분석 클래스"""

    def __init__(self, data_dir='us_market'):
        """초기화"""
        self.data_dir = to_path(data_dir)
        self.output_file = self.data_dir / 'options_flow.json'
        self.price_file = self.data_dir / 'us_daily_prices.csv'

    def analyze_options(self, ticker):
        """
        개별 티커 옵션 분석

        Args:
            ticker (str): 티커 심볼

        Returns:
            dict: 옵션 분석 결과
        """
        try:
            stock = yf.Ticker(ticker)

            # 옵션 만기일 목록
            expirations = stock.options

            if not expirations or len(expirations) == 0:
                return None

            # 가장 가까운 만기일
            nearest_exp = expirations[0]

            # 옵션 체인
            opt_chain = stock.option_chain(nearest_exp)
            calls = opt_chain.calls
            puts = opt_chain.puts

            if calls.empty or puts.empty:
                return None

            # Put/Call Ratio
            total_call_volume = calls['volume'].sum()
            total_put_volume = puts['volume'].sum()
            pc_ratio = safe_divide(total_put_volume, total_call_volume, default=0)

            return {
                'ticker': ticker,
                'put_call_ratio': round(pc_ratio, 2),
                'call_volume': int(total_call_volume),
                'put_volume': int(total_put_volume),
                'expiration': nearest_exp
            }

        except Exception as e:
            logger.debug(f"{ticker} 옵션 데이터 없음: {e}")
            return None

    def run(self):
        """옵션 플로우 분석 실행"""
        print_banner("📈 옵션 플로우 분석")

        # 티커 목록 로드
        if not self.price_file.exists():
            logger.error("가격 데이터 없음")
            return

        price_df = pd.read_csv(self.price_file)
        tickers = price_df['ticker'].unique()[:20]  # 상위 20개만

        logger.info(f"📊 분석 대상: {len(tickers)}개 티커")

        results = []
        for ticker in tickers:
            result = self.analyze_options(ticker)
            if result:
                results.append(result)

        # 저장
        output = {
            'timestamp': datetime.now().isoformat(),
            'options_flow': results
        }

        with open(self.output_file, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2)

        logger.info(f"💾 저장 완료: {self.output_file}")
        logger.info(f"✅ {len(results)}개 티커 옵션 분석 완료")
        print_banner("✅ 옵션 플로우 분석 완료")


def main():
    """메인 함수"""
    analyzer = OptionsFlowAnalyzer()
    analyzer.run()


if __name__ == '__main__':
    main()
