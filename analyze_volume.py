#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
US Stock Volume Analysis
거래량 지표 분석 - OBV, A/D Line, MFI 계산 및 수급 점수 산출

Features:
- On-Balance Volume (OBV)
- Accumulation/Distribution Line (A/D Line)
- Money Flow Index (MFI)
- Supply/Demand Score (0-100)

Usage:
    python analyze_volume.py
"""

import os
import sys
import logging
from pathlib import Path
import pandas as pd
import numpy as np
from tqdm import tqdm
from dotenv import load_dotenv

# 환경변수 로드
load_dotenv()
load_dotenv(Path(__file__).parent.parent / '.env')

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class VolumeAnalyzer:
    """거래량 분석 클래스"""

    def __init__(self, data_dir='us_market'):
        """
        초기화

        Args:
            data_dir (str): 데이터 디렉토리
        """
        self.data_dir = Path(data_dir) if isinstance(data_dir, str) else data_dir
        self.price_file = self.data_dir / 'us_daily_prices.csv'
        self.output_file = self.data_dir / 'us_volume_analysis.csv'

    def load_price_data(self):
        """
        가격 데이터 로드

        Returns:
            pd.DataFrame: 가격 데이터
        """
        if not self.price_file.exists():
            raise FileNotFoundError(f"가격 데이터가 없습니다: {self.price_file}")

        logger.info(f"📂 가격 데이터 로드 중...")
        df = pd.read_csv(self.price_file)
        logger.info(f"✅ {len(df):,}개 레코드 로드 완료")

        return df

    def calculate_obv(self, df):
        """
        On-Balance Volume (OBV) 계산

        Args:
            df (pd.DataFrame): 티커별 가격 데이터 (정렬된 상태)

        Returns:
            pd.Series: OBV 값
        """
        # 가격 변화 방향
        price_change = df['current_price'].diff()

        # OBV 계산
        obv = pd.Series(index=df.index, dtype=float)
        obv.iloc[0] = df['volume'].iloc[0]

        for i in range(1, len(df)):
            if price_change.iloc[i] > 0:
                obv.iloc[i] = obv.iloc[i-1] + df['volume'].iloc[i]
            elif price_change.iloc[i] < 0:
                obv.iloc[i] = obv.iloc[i-1] - df['volume'].iloc[i]
            else:
                obv.iloc[i] = obv.iloc[i-1]

        return obv

    def calculate_ad_line(self, df):
        """
        Accumulation/Distribution Line (A/D Line) 계산

        Args:
            df (pd.DataFrame): 티커별 가격 데이터

        Returns:
            pd.Series: A/D Line 값
        """
        # Money Flow Multiplier
        high_low_diff = df['high'] - df['low']
        # 0으로 나누기 방지
        high_low_diff = high_low_diff.replace(0, 0.0001)

        mf_multiplier = ((df['current_price'] - df['low']) - (df['high'] - df['current_price'])) / high_low_diff

        # Money Flow Volume
        mf_volume = mf_multiplier * df['volume']

        # A/D Line (누적합)
        ad_line = mf_volume.cumsum()

        return ad_line

    def calculate_mfi(self, df, period=14):
        """
        Money Flow Index (MFI) 계산

        Args:
            df (pd.DataFrame): 티커별 가격 데이터
            period (int): MFI 계산 기간

        Returns:
            pd.Series: MFI 값 (0-100)
        """
        # Typical Price
        typical_price = (df['high'] + df['low'] + df['current_price']) / 3

        # Raw Money Flow
        money_flow = typical_price * df['volume']

        # Positive and Negative Money Flow
        price_change = typical_price.diff()

        positive_flow = pd.Series(0.0, index=df.index)
        negative_flow = pd.Series(0.0, index=df.index)

        positive_flow[price_change > 0] = money_flow[price_change > 0]
        negative_flow[price_change < 0] = money_flow[price_change < 0]

        # Money Flow Ratio
        positive_mf = positive_flow.rolling(window=period, min_periods=1).sum()
        negative_mf = negative_flow.rolling(window=period, min_periods=1).sum()

        # 0으로 나누기 방지
        money_ratio = positive_mf / negative_mf.replace(0, 0.0001)

        # MFI
        mfi = 100 - (100 / (1 + money_ratio))

        return mfi

    def calculate_supply_demand_score(self, df):
        """
        수급 점수 계산 (0-100)

        여러 지표를 조합하여 종합 수급 점수를 산출합니다.

        Args:
            df (pd.DataFrame): 티커별 지표 데이터

        Returns:
            float: 수급 점수 (0-100)
        """
        if len(df) < 30:
            return 50.0  # 데이터 부족 시 중립

        # 1. OBV 트렌드 (최근 20일 vs 이전 20일)
        obv = df['obv'].values
        if len(obv) >= 40:
            recent_obv = np.mean(obv[-20:])
            prev_obv = np.mean(obv[-40:-20])
            obv_trend = (recent_obv / prev_obv - 1) if prev_obv != 0 else 0
            obv_score = min(max((obv_trend * 500 + 50), 0), 100)
        else:
            obv_score = 50

        # 2. A/D Line 트렌드
        ad_line = df['ad_line'].values
        if len(ad_line) >= 40:
            recent_ad = np.mean(ad_line[-20:])
            prev_ad = np.mean(ad_line[-40:-20])
            ad_trend = (recent_ad / prev_ad - 1) if prev_ad != 0 else 0
            ad_score = min(max((ad_trend * 500 + 50), 0), 100)
        else:
            ad_score = 50

        # 3. MFI (현재 값)
        mfi = df['mfi'].iloc[-1]
        mfi_score = mfi  # MFI는 이미 0-100 범위

        # 4. 거래량 트렌드 (최근 평균 vs 과거 평균)
        volume = df['volume'].values
        if len(volume) >= 40:
            recent_vol = np.mean(volume[-20:])
            past_vol = np.mean(volume[-60:-20])
            vol_ratio = recent_vol / past_vol if past_vol > 0 else 1
            # 거래량 증가 = 긍정
            vol_score = min(max((vol_ratio - 0.5) * 100, 0), 100)
        else:
            vol_score = 50

        # 종합 점수 (가중 평균)
        composite_score = (
            obv_score * 0.35 +  # OBV 트렌드 가중치 35%
            ad_score * 0.30 +   # A/D Line 트렌드 가중치 30%
            mfi_score * 0.25 +  # MFI 가중치 25%
            vol_score * 0.10    # 거래량 가중치 10%
        )

        return round(composite_score, 2)

    def determine_volume_stage(self, score):
        """
        수급 점수에 따른 단계 판정

        Args:
            score (float): 수급 점수 (0-100)

        Returns:
            str: 수급 단계
        """
        if score >= 80:
            return "Strong Buy Pressure"
        elif score >= 65:
            return "Buy Pressure"
        elif score >= 50:
            return "Accumulation"
        elif score >= 35:
            return "Distribution"
        elif score >= 20:
            return "Sell Pressure"
        else:
            return "Strong Sell Pressure"

    def analyze_ticker(self, ticker_df):
        """
        개별 티커 분석

        Args:
            ticker_df (pd.DataFrame): 티커별 가격 데이터

        Returns:
            dict: 분석 결과
        """
        try:
            # 날짜 정렬
            ticker_df = ticker_df.sort_values('date').reset_index(drop=True)

            # 지표 계산
            ticker_df['obv'] = self.calculate_obv(ticker_df)
            ticker_df['ad_line'] = self.calculate_ad_line(ticker_df)
            ticker_df['mfi'] = self.calculate_mfi(ticker_df)

            # 수급 점수 계산 (최근 데이터 기준)
            supply_demand_score = self.calculate_supply_demand_score(ticker_df)
            volume_stage = self.determine_volume_stage(supply_demand_score)

            # 최신 지표 값
            latest = ticker_df.iloc[-1]

            return {
                'ticker': latest['ticker'],
                'obv': round(latest['obv'], 2),
                'ad_line': round(latest['ad_line'], 2),
                'mfi': round(latest['mfi'], 2),
                'supply_demand_score': supply_demand_score,
                'volume_stage': volume_stage,
                'avg_volume_20d': int(ticker_df['volume'].tail(20).mean()),
                'latest_date': latest['date']
            }

        except Exception as e:
            logger.error(f"❌ {ticker_df['ticker'].iloc[0]} 분석 실패: {e}")
            return None

    def analyze_all(self):
        """
        전체 티커 분석

        Returns:
            pd.DataFrame: 분석 결과
        """
        logger.info("=" * 60)
        logger.info("🔍 거래량 분석 시작")
        logger.info("=" * 60)

        # 가격 데이터 로드
        price_df = self.load_price_data()

        # 티커별 분석
        results = []
        tickers = price_df['ticker'].unique()

        for ticker in tqdm(tickers, desc="📊 거래량 지표 계산"):
            ticker_df = price_df[price_df['ticker'] == ticker].copy()
            result = self.analyze_ticker(ticker_df)

            if result:
                results.append(result)

        # 결과 DataFrame 생성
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

        # 통계 출력
        logger.info("\n📊 수급 단계 분포:")
        stage_counts = df['volume_stage'].value_counts()
        for stage, count in stage_counts.items():
            logger.info(f"   {stage}: {count}개")

    def run(self):
        """전체 파이프라인 실행"""
        # 분석
        result_df = self.analyze_all()

        # 저장
        if not result_df.empty:
            self.save_results(result_df)

        logger.info("=" * 60)
        logger.info("✅ 거래량 분석 완료")
        logger.info("=" * 60)


def main():
    """메인 함수"""
    analyzer = VolumeAnalyzer()
    analyzer.run()


if __name__ == '__main__':
    main()
