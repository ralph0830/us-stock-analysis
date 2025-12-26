#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sector Heatmap Generator
섹터별 성과 히트맵 데이터 생성

Usage:
    python sector_heatmap.py
"""

import json
import yfinance as yf
from datetime import datetime
from common import setup_logger, to_path, print_banner

logger = setup_logger(__name__)


class SectorHeatmapCollector:
    """섹터 히트맵 데이터 수집 클래스"""

    # 11개 섹터 ETF
    SECTOR_ETFS = {
        'XLK': 'Technology',
        'XLF': 'Financials',
        'XLV': 'Healthcare',
        'XLY': 'Consumer Discretionary',
        'XLP': 'Consumer Staples',
        'XLE': 'Energy',
        'XLI': 'Industrials',
        'XLB': 'Materials',
        'XLRE': 'Real Estate',
        'XLU': 'Utilities',
        'XLC': 'Communication Services'
    }

    def __init__(self, data_dir='us_market'):
        """초기화"""
        self.data_dir = to_path(data_dir)
        self.output_file = self.data_dir / 'sector_heatmap.json'

    def get_sector_performance(self, period='5d'):
        """
        섹터별 성과 데이터 수집

        Args:
            period (str): 기간 (1d, 5d, 1mo, 3mo, 6mo, 1y)

        Returns:
            dict: 섹터 성과 데이터
        """
        logger.info(f"📊 섹터 성과 수집 ({period})...")

        sectors = []

        for ticker, name in self.SECTOR_ETFS.items():
            try:
                etf = yf.Ticker(ticker)
                hist = etf.history(period=period)

                if hist.empty or len(hist) < 2:
                    continue

                # 성과 계산
                start_price = hist['Close'].iloc[0]
                end_price = hist['Close'].iloc[-1]
                change = ((end_price / start_price) - 1) * 100

                sectors.append({
                    'ticker': ticker,
                    'name': name,
                    'change': round(change, 2),
                    'current_price': round(end_price, 2),
                    'volume': int(hist['Volume'].iloc[-1])
                })

            except Exception as e:
                logger.warning(f"⚠️ {ticker} 데이터 수집 실패: {e}")

        # 정렬 (변화율 기준)
        sectors.sort(key=lambda x: x['change'], reverse=True)

        return {
            'timestamp': datetime.now().isoformat(),
            'period': period,
            'sectors': sectors
        }

    def run(self):
        """히트맵 데이터 생성"""
        print_banner("🗺️ 섹터 히트맵 생성")

        # 데이터 수집
        data = self.get_sector_performance()

        # 저장
        with open(self.output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        logger.info(f"💾 저장 완료: {self.output_file}")
        logger.info(f"✅ {len(data['sectors'])}개 섹터 수집 완료")
        print_banner("✅ 섹터 히트맵 완료")


def main():
    """메인 함수"""
    collector = SectorHeatmapCollector()
    collector.run()


if __name__ == '__main__':
    main()
