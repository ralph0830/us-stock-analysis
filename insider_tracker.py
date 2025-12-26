#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Insider Transaction Tracker
내부자 거래 추적

Usage:
    python insider_tracker.py
"""

import json
import pandas as pd
from datetime import datetime
from common import setup_logger, to_path, print_banner

logger = setup_logger(__name__)


class InsiderTracker:
    """내부자 거래 추적 클래스"""

    def __init__(self, data_dir='us_market'):
        """초기화"""
        self.data_dir = to_path(data_dir)
        self.output_file = self.data_dir / 'insider_moves.json'
        self.inst_file = self.data_dir / 'us_13f_holdings.csv'

    def run(self):
        """내부자 거래 추적 실행"""
        print_banner("👔 내부자 거래 추적")

        # 13F 데이터에서 내부자 거래 정보 활용
        if not self.inst_file.exists():
            logger.warning("기관 보유 데이터 없음")
            insider_moves = []
        else:
            inst_df = pd.read_csv(self.inst_file)

            # 내부자 거래가 있는 종목 필터링
            with_insider = inst_df[inst_df['insider_transactions_6m'] > 0].copy()
            with_insider = with_insider.sort_values('insider_transactions_6m', ascending=False)

            insider_moves = []
            for _, row in with_insider.head(20).iterrows():
                insider_moves.append({
                    'ticker': row['ticker'],
                    'insider_buys_6m': int(row['insider_transactions_6m']),
                    'institutional_score': round(row['institutional_score'], 2)
                })

        # 저장
        output = {
            'timestamp': datetime.now().isoformat(),
            'insider_moves': insider_moves
        }

        with open(self.output_file, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2)

        logger.info(f"💾 저장 완료: {self.output_file}")
        logger.info(f"✅ {len(insider_moves)}개 내부자 거래 추적 완료")
        print_banner("✅ 내부자 거래 추적 완료")


def main():
    """메인 함수"""
    tracker = InsiderTracker()
    tracker.run()


if __name__ == '__main__':
    main()
