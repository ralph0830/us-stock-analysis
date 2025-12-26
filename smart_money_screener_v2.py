#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Smart Money Screener V2
6요소 복합 점수 기반 종목 스크리닝

Scoring Factors (Total 100%):
1. Volume/Supply-Demand (25%) - 거래량 및 수급 분석
2. Institutional Holdings (20%) - 기관 보유 현황
3. Technical Analysis (20%) - 기술적 지표
4. Fundamental Analysis (15%) - 재무 지표
5. Analyst Recommendations (10%) - 애널리스트 의견
6. Relative Strength (10%) - 상대 강도

Usage:
    python smart_money_screener_v2.py --top 20
"""

import argparse
import pandas as pd
import numpy as np
import yfinance as yf
from tqdm import tqdm
from common import (
    setup_logger, to_path, print_banner, safe_divide,
    ScoreThresholds, ScoringWeights, assign_grade, clamp
)

logger = setup_logger(__name__)


class TechnicalAnalyzer:
    """기술적 지표 분석 클래스"""

    @staticmethod
    def calculate_rsi(prices, period=14):
        """RSI 계산"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss.replace(0, 0.0001)
        rsi = 100 - (100 / (1 + rs))
        return rsi.iloc[-1] if len(rsi) > 0 else 50

    @staticmethod
    def calculate_macd(prices):
        """MACD 계산"""
        ema12 = prices.ewm(span=12, adjust=False).mean()
        ema26 = prices.ewm(span=26, adjust=False).mean()
        macd = ema12 - ema26
        signal = macd.ewm(span=9, adjust=False).mean()
        histogram = macd - signal
        return {
            'macd': macd.iloc[-1] if len(macd) > 0 else 0,
            'signal': signal.iloc[-1] if len(signal) > 0 else 0,
            'histogram': histogram.iloc[-1] if len(histogram) > 0 else 0
        }

    @staticmethod
    def calculate_moving_averages(prices):
        """이동평균 계산"""
        return {
            'ma20': prices.rolling(window=20).mean().iloc[-1] if len(prices) >= 20 else prices.mean(),
            'ma50': prices.rolling(window=50).mean().iloc[-1] if len(prices) >= 50 else prices.mean(),
            'ma200': prices.rolling(window=200).mean().iloc[-1] if len(prices) >= 200 else prices.mean()
        }

    def calculate_technical_score(self, ticker_data, current_price):
        """
        기술적 점수 계산 (0-100)

        Args:
            ticker_data (pd.DataFrame): 가격 데이터
            current_price (float): 현재 가격

        Returns:
            float: 기술적 점수
        """
        try:
            prices = ticker_data['current_price']
            score = 50  # 기본 점수

            # 1. RSI (30점)
            rsi = self.calculate_rsi(prices)
            if ScoreThresholds.RSI_NEUTRAL_MIN <= rsi <= ScoreThresholds.RSI_NEUTRAL_MAX:
                rsi_score = ScoringWeights.RSI_WEIGHT
            elif rsi < ScoreThresholds.RSI_OVERSOLD:  # 과매도 (반등 가능)
                rsi_score = 25
            elif rsi > ScoreThresholds.RSI_OVERBOUGHT:  # 과매수 (조정 가능)
                rsi_score = 15
            else:
                rsi_score = 20

            # 2. MACD (30점)
            macd_data = self.calculate_macd(prices)
            macd_score = 0
            if macd_data['histogram'] > 0:  # 상승 신호
                macd_score = 30
            elif macd_data['macd'] > macd_data['signal']:  # MACD > Signal
                macd_score = 20
            else:
                macd_score = 10

            # 3. Moving Averages (40점)
            ma = self.calculate_moving_averages(prices)
            ma_score = 0

            # Golden Cross 패턴
            if current_price > ma['ma20'] > ma['ma50'] > ma['ma200']:
                ma_score = 40  # 완벽한 상승 추세
            elif current_price > ma['ma20'] > ma['ma50']:
                ma_score = 35
            elif current_price > ma['ma50']:
                ma_score = 25
            elif current_price > ma['ma200']:
                ma_score = 15
            else:
                ma_score = 5

            total_score = rsi_score + macd_score + ma_score
            return round(total_score, 2)

        except Exception as e:
            logger.warning(f"기술적 분석 실패: {e}")
            return 50.0


class FundamentalAnalyzer:
    """펀더멘털 분석 클래스"""

    def get_fundamental_data(self, ticker):
        """
        yfinance에서 펀더멘털 데이터 가져오기

        Args:
            ticker (str): 티커 심볼

        Returns:
            dict: 펀더멘털 지표
        """
        try:
            stock = yf.Ticker(ticker)
            info = stock.info

            return {
                'pe_ratio': info.get('trailingPE', None),
                'forward_pe': info.get('forwardPE', None),
                'peg_ratio': info.get('pegRatio', None),
                'profit_margin': info.get('profitMargins', None),
                'roe': info.get('returnOnEquity', None),
                'revenue_growth': info.get('revenueGrowth', None),
                'earnings_growth': info.get('earningsGrowth', None),
                'debt_to_equity': info.get('debtToEquity', None)
            }

        except Exception as e:
            logger.warning(f"{ticker} 펀더멘털 데이터 없음: {e}")
            return {}

    def calculate_fundamental_score(self, ticker):
        """
        펀더멘털 점수 계산 (0-100)

        Args:
            ticker (str): 티커 심볼

        Returns:
            float: 펀더멘털 점수
        """
        try:
            data = self.get_fundamental_data(ticker)
            score = 50  # 기본 점수

            # 1. P/E Ratio (25점) - 낮을수록 좋음
            pe = data.get('pe_ratio')
            if pe and pe > 0:
                if pe < ScoreThresholds.PE_EXCELLENT:
                    score += ScoringWeights.PE_WEIGHT
                elif pe < ScoreThresholds.PE_GOOD:
                    score += 15
                elif pe < ScoreThresholds.PE_FAIR:
                    score += 5
                else:
                    score -= 10

            # 2. Profit Margin (25점) - 높을수록 좋음
            margin = data.get('profit_margin')
            if margin:
                if margin > ScoreThresholds.MARGIN_EXCELLENT:
                    score += ScoringWeights.MARGIN_WEIGHT
                elif margin > ScoreThresholds.MARGIN_GOOD:
                    score += 15
                elif margin > ScoreThresholds.MARGIN_FAIR:
                    score += 5
                else:
                    score -= 5

            # 3. ROE (25점) - 높을수록 좋음
            roe = data.get('roe')
            if roe:
                if roe > ScoreThresholds.ROE_EXCELLENT:
                    score += ScoringWeights.ROE_WEIGHT
                elif roe > ScoreThresholds.ROE_GOOD:
                    score += 15
                elif roe > ScoreThresholds.ROE_FAIR:
                    score += 5

            # 4. Growth (25점) - 높을수록 좋음
            revenue_growth = data.get('revenue_growth')
            earnings_growth = data.get('earnings_growth')

            if revenue_growth and revenue_growth > ScoreThresholds.GROWTH_EXCELLENT:
                score += 15
            elif revenue_growth and revenue_growth > ScoreThresholds.GROWTH_GOOD:
                score += 10

            if earnings_growth and earnings_growth > ScoreThresholds.GROWTH_EXCELLENT:
                score += 15
            elif earnings_growth and earnings_growth > ScoreThresholds.GROWTH_GOOD:
                score += 10

            return round(clamp(score), 2)

        except Exception as e:
            logger.warning(f"펀더멘털 점수 계산 실패: {e}")
            return 50.0


class AnalystScorer:
    """애널리스트 평가 분석 클래스"""

    def get_analyst_recommendations(self, ticker):
        """
        애널리스트 추천 가져오기

        Args:
            ticker (str): 티커 심볼

        Returns:
            dict: 애널리스트 데이터
        """
        try:
            stock = yf.Ticker(ticker)
            recommendations = stock.recommendations

            if recommendations is None or recommendations.empty:
                return None

            # 최근 3개월 데이터
            recent = recommendations.tail(10)

            return {
                'strong_buy': len(recent[recent['To Grade'].str.contains('Strong Buy|Buy', case=False, na=False)]),
                'buy': len(recent[recent['To Grade'].str.contains('Buy', case=False, na=False)]),
                'hold': len(recent[recent['To Grade'].str.contains('Hold', case=False, na=False)]),
                'sell': len(recent[recent['To Grade'].str.contains('Sell', case=False, na=False)]),
                'total': len(recent)
            }

        except Exception as e:
            logger.debug(f"{ticker} 애널리스트 데이터 없음: {e}")
            return None

    def calculate_analyst_score(self, ticker):
        """
        애널리스트 점수 계산 (0-100)

        Args:
            ticker (str): 티커 심볼

        Returns:
            float: 애널리스트 점수
        """
        try:
            data = self.get_analyst_recommendations(ticker)

            if not data or data['total'] == 0:
                return 50.0  # 데이터 없으면 중립

            # Buy 비율 계산
            buy_ratio = (data['strong_buy'] + data['buy']) / data['total']
            sell_ratio = data['sell'] / data['total']

            # 점수 계산
            score = buy_ratio * 100 - sell_ratio * 50

            return round(clamp(score), 2)

        except Exception as e:
            logger.warning(f"애널리스트 점수 계산 실패: {e}")
            return 50.0


class RelativeStrengthCalculator:
    """상대 강도 계산 클래스"""

    def __init__(self, benchmark_ticker='SPY'):
        """
        초기화

        Args:
            benchmark_ticker (str): 벤치마크 티커 (기본값: SPY)
        """
        self.benchmark_ticker = benchmark_ticker
        self.benchmark_data = None

    def load_benchmark(self):
        """벤치마크 데이터 로드"""
        try:
            spy = yf.Ticker(self.benchmark_ticker)
            hist = spy.history(period='6mo')
            self.benchmark_data = hist['Close']
            logger.info(f"✅ 벤치마크 데이터 로드: {self.benchmark_ticker}")
        except Exception as e:
            logger.warning(f"⚠️ 벤치마크 로드 실패: {e}")

    def calculate_relative_strength(self, ticker_data):
        """
        상대 강도 점수 계산 (0-100)

        Args:
            ticker_data (pd.DataFrame): 티커 가격 데이터

        Returns:
            float: 상대 강도 점수
        """
        try:
            if self.benchmark_data is None:
                self.load_benchmark()

            if self.benchmark_data is None:
                return 50.0

            # 최근 3개월 수익률
            stock_return = (ticker_data['current_price'].iloc[-1] / ticker_data['current_price'].iloc[-60] - 1) * 100 if len(ticker_data) >= 60 else 0
            bench_return = (self.benchmark_data.iloc[-1] / self.benchmark_data.iloc[-60] - 1) * 100 if len(self.benchmark_data) >= 60 else 0

            # 상대 강도
            relative_strength = stock_return - bench_return

            # 점수 변환 (-50 ~ +50 → 0 ~ 100)
            score = 50 + (relative_strength * 1.5)

            return round(clamp(score), 2)

        except Exception as e:
            logger.warning(f"상대 강도 계산 실패: {e}")
            return 50.0


class SmartMoneyScreener:
    """Smart Money 종합 스크리너"""

    def __init__(self, data_dir='us_market'):
        """
        초기화

        Args:
            data_dir (str): 데이터 디렉토리
        """
        self.data_dir = to_path(data_dir)
        self.price_file = self.data_dir / 'us_daily_prices.csv'
        self.volume_file = self.data_dir / 'us_volume_analysis.csv'
        self.inst_file = self.data_dir / 'us_13f_holdings.csv'
        self.output_file = self.data_dir / 'smart_money_picks_v2.csv'

        # 분석기 초기화
        self.tech_analyzer = TechnicalAnalyzer()
        self.fund_analyzer = FundamentalAnalyzer()
        self.analyst_scorer = AnalystScorer()
        self.rs_calculator = RelativeStrengthCalculator()

    def load_data(self):
        """모든 데이터 로드"""
        logger.info("📂 데이터 로드 중...")

        data = {}

        # 가격 데이터
        if self.price_file.exists():
            data['prices'] = pd.read_csv(self.price_file)
            logger.info(f"   가격 데이터: {len(data['prices']):,}개")
        else:
            raise FileNotFoundError(f"가격 데이터 없음: {self.price_file}")

        # 거래량 분석
        if self.volume_file.exists():
            data['volume'] = pd.read_csv(self.volume_file)
            logger.info(f"   거래량 분석: {len(data['volume'])}개 티커")
        else:
            logger.warning("⚠️ 거래량 분석 데이터 없음")
            data['volume'] = pd.DataFrame()

        # 기관 보유
        if self.inst_file.exists():
            data['institutional'] = pd.read_csv(self.inst_file)
            logger.info(f"   기관 보유: {len(data['institutional'])}개 티커")
        else:
            logger.warning("⚠️ 기관 보유 데이터 없음")
            data['institutional'] = pd.DataFrame()

        return data

    def screen_ticker(self, ticker, data):
        """
        개별 티커 스크리닝

        Args:
            ticker (str): 티커 심볼
            data (dict): 전체 데이터

        Returns:
            dict: 스크리닝 결과
        """
        try:
            # 가격 데이터
            ticker_prices = data['prices'][data['prices']['ticker'] == ticker].copy()
            if ticker_prices.empty:
                return None

            ticker_prices = ticker_prices.sort_values('date')
            current_price = ticker_prices['current_price'].iloc[-1]

            # 1. Volume Score (25%)
            volume_score = 50.0
            if not data['volume'].empty:
                vol_data = data['volume'][data['volume']['ticker'] == ticker]
                if not vol_data.empty:
                    volume_score = vol_data['supply_demand_score'].iloc[0]

            # 2. Institutional Score (20%)
            institutional_score = 50.0
            if not data['institutional'].empty:
                inst_data = data['institutional'][data['institutional']['ticker'] == ticker]
                if not inst_data.empty:
                    institutional_score = inst_data['institutional_score'].iloc[0]

            # 3. Technical Score (20%)
            technical_score = self.tech_analyzer.calculate_technical_score(ticker_prices, current_price)

            # 4. Fundamental Score (15%)
            fundamental_score = self.fund_analyzer.calculate_fundamental_score(ticker)

            # 5. Analyst Score (10%)
            analyst_score = self.analyst_scorer.calculate_analyst_score(ticker)

            # 6. Relative Strength Score (10%)
            rs_score = self.rs_calculator.calculate_relative_strength(ticker_prices)

            # 복합 점수 (가중 평균)
            composite_score = (
                volume_score * ScoringWeights.VOLUME_WEIGHT +
                institutional_score * ScoringWeights.INSTITUTIONAL_WEIGHT +
                technical_score * ScoringWeights.TECHNICAL_WEIGHT +
                fundamental_score * ScoringWeights.FUNDAMENTAL_WEIGHT +
                analyst_score * ScoringWeights.ANALYST_WEIGHT +
                rs_score * ScoringWeights.RELATIVE_STRENGTH_WEIGHT
            )

            # 등급 할당
            grade = assign_grade(composite_score)

            return {
                'ticker': ticker,
                'current_price': round(current_price, 2),
                'volume_score': round(volume_score, 2),
                'institutional_score': round(institutional_score, 2),
                'technical_score': round(technical_score, 2),
                'fundamental_score': round(fundamental_score, 2),
                'analyst_score': round(analyst_score, 2),
                'relative_strength_score': round(rs_score, 2),
                'composite_score': round(composite_score, 2),
                'grade': grade
            }

        except Exception as e:
            logger.error(f"❌ {ticker} 스크리닝 실패: {e}")
            return None

    def run(self, top_n=50):
        """
        스크리너 실행

        Args:
            top_n (int): 결과 상위 N개
        """
        print_banner("🎯 Smart Money Screener V2 시작")

        # 데이터 로드
        data = self.load_data()

        # 티커 목록
        tickers = data['prices']['ticker'].unique()
        logger.info(f"📊 스크리닝 대상: {len(tickers)}개 티커")

        # 스크리닝
        results = []
        for ticker in tqdm(tickers, desc="🔍 스크리닝"):
            result = self.screen_ticker(ticker, data)
            if result:
                results.append(result)

        # 결과 정렬
        result_df = pd.DataFrame(results)
        result_df = result_df.sort_values('composite_score', ascending=False)

        # Top N
        top_df = result_df.head(top_n)

        logger.info(f"\n✅ 스크리닝 완료: {len(result_df)}개 티커")
        logger.info(f"📈 Top {top_n} 선정")

        # 등급 분포
        logger.info("\n📊 등급 분포:")
        grade_counts = result_df['grade'].value_counts()
        for grade, count in grade_counts.items():
            logger.info(f"   {grade}: {count}개")

        # 저장
        result_df.to_csv(self.output_file, index=False, encoding='utf-8')
        logger.info(f"\n💾 저장 완료: {self.output_file}")

        print_banner("✅ Smart Money Screener 완료")


def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(description='Smart Money Screener V2')
    parser.add_argument('--top', type=int, default=50, help='상위 N개 종목 (기본값: 50)')
    parser.add_argument('--data-dir', default='us_market', help='데이터 디렉토리')

    args = parser.parse_args()

    screener = SmartMoneyScreener(data_dir=args.data_dir)
    screener.run(top_n=args.top)


if __name__ == '__main__':
    main()
