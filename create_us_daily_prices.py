#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
US Daily Price Data Collector
S&P 500 주식의 일별 가격 데이터를 yfinance를 통해 수집합니다.

Features:
- S&P 500 전체 티커 다운로드
- 증분 업데이트 지원 (마지막 업데이트 이후 데이터만 가져오기)
- OHLC + 거래량 데이터
- 변화율 계산

Usage:
    python create_us_daily_prices.py           # 증분 업데이트
    python create_us_daily_prices.py --full    # 전체 재수집
"""

import os
import sys
import argparse
import logging
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
import yfinance as yf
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


class SP500TickerLoader:
    """S&P 500 티커 목록을 로드하는 클래스"""

    @staticmethod
    def get_sp500_tickers():
        """
        S&P 500 티커 목록을 Wikipedia에서 가져옵니다.

        Returns:
            list: S&P 500 티커 목록
        """
        try:
            # Wikipedia에서 S&P 500 목록 가져오기
            url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
            tables = pd.read_html(url)
            df = tables[0]
            tickers = df['Symbol'].tolist()

            # 티커 정제 (특수문자 처리)
            tickers = [ticker.replace('.', '-') for ticker in tickers]

            logger.info(f"✅ S&P 500 티커 {len(tickers)}개 로드 완료")
            return tickers

        except Exception as e:
            logger.error(f"❌ S&P 500 티커 로드 실패: {e}")
            logger.info("📝 대체 방법: 샘플 티커 사용")

            # 폴백: 주요 티커 수동 지정
            return [
                'AAPL', 'MSFT', 'NVDA', 'GOOGL', 'AMZN', 'META', 'TSLA', 'BRK-B',
                'JPM', 'V', 'UNH', 'XOM', 'JNJ', 'WMT', 'MA', 'LLY', 'PG', 'HD',
                'CVX', 'MRK', 'ABBV', 'KO', 'PEP', 'COST', 'AVGO', 'ORCL', 'MCD',
                'CSCO', 'ACN', 'TMO', 'ADBE', 'ABT', 'CRM', 'NFLX', 'INTC', 'DIS',
                'NKE', 'TXN', 'AMD', 'PM', 'QCOM', 'NEE', 'UPS', 'HON', 'CMCSA',
                'RTX', 'INTU', 'SPGI', 'CAT', 'GE', 'IBM', 'BA', 'AMGN', 'ISRG',
                'LOW', 'AXP', 'BLK', 'DE', 'SBUX', 'GS', 'BKNG', 'ELV', 'SYK',
                'TJX', 'MMC', 'PLD', 'ADI', 'AMAT', 'CI', 'GILD', 'MDLZ', 'C',
                'VRTX', 'REGN', 'LRCX', 'MO', 'CB', 'SO', 'SCHW', 'ZTS', 'PGR',
                'BMY', 'DUK', 'EOG', 'BDX', 'ETN', 'BSX', 'HUM', 'WM', 'ITW',
                'APO', 'PNC', 'AON', 'SLB', 'CSX', 'EQIX', 'CME', 'KLAC', 'MCK'
            ]


class USPriceDataCollector:
    """미국 주식 가격 데이터 수집 클래스"""

    def __init__(self, data_dir='us_market', full_refresh=False):
        """
        초기화

        Args:
            data_dir (str): 데이터 저장 디렉토리
            full_refresh (bool): True이면 전체 재수집, False이면 증분 업데이트
        """
        self.data_dir = Path(data_dir) if isinstance(data_dir, str) else data_dir
        self.full_refresh = full_refresh
        self.output_file = self.data_dir / 'us_daily_prices.csv'

        # 디렉토리 생성
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def get_last_update_date(self):
        """
        마지막 업데이트 날짜를 CSV에서 가져옵니다.

        Returns:
            str: YYYY-MM-DD 형식의 날짜, 파일이 없으면 None
        """
        if not self.output_file.exists() or self.full_refresh:
            return None

        try:
            df = pd.read_csv(self.output_file)
            if 'date' in df.columns and len(df) > 0:
                last_date = pd.to_datetime(df['date']).max().strftime('%Y-%m-%d')
                logger.info(f"📅 마지막 업데이트: {last_date}")
                return last_date
        except Exception as e:
            logger.warning(f"⚠️ 마지막 업데이트 날짜 확인 실패: {e}")

        return None

    def download_ticker_data(self, ticker, period='2y', start_date=None):
        """
        개별 티커의 가격 데이터를 다운로드합니다.

        Args:
            ticker (str): 티커 심볼
            period (str): 다운로드 기간 (예: '2y', '5y', 'max')
            start_date (str): 시작 날짜 (YYYY-MM-DD), period보다 우선

        Returns:
            pd.DataFrame: 가격 데이터 (ticker, date, open, high, low, current_price, volume, change, change_rate)
        """
        try:
            # yfinance 티커 객체 생성
            stock = yf.Ticker(ticker)

            # 데이터 다운로드
            if start_date:
                # 증분 업데이트: start_date 이후 데이터
                end_date = datetime.now().strftime('%Y-%m-%d')
                hist = stock.history(start=start_date, end=end_date)
            else:
                # 전체 다운로드
                hist = stock.history(period=period)

            if hist.empty:
                logger.warning(f"⚠️ {ticker}: 데이터 없음")
                return None

            # 데이터 정제
            hist = hist.reset_index()

            # 날짜 컬럼 처리
            if 'Date' in hist.columns:
                hist['date'] = pd.to_datetime(hist['Date']).dt.strftime('%Y-%m-%d')
            elif hist.index.name == 'Date':
                hist['date'] = pd.to_datetime(hist.index).strftime('%Y-%m-%d')

            # 필요한 컬럼만 추출
            result = pd.DataFrame({
                'ticker': ticker,
                'date': hist['date'],
                'open': hist['Open'].round(2),
                'high': hist['High'].round(2),
                'low': hist['Low'].round(2),
                'current_price': hist['Close'].round(2),
                'volume': hist['Volume'].astype(int),
            })

            # 변화율 계산
            result['change'] = result['current_price'].diff().round(2)
            result['change_rate'] = (result['change'] / result['current_price'].shift(1) * 100).round(2)

            # 첫 행의 NaN 처리
            result.loc[0, 'change'] = 0.0
            result.loc[0, 'change_rate'] = 0.0

            return result

        except Exception as e:
            logger.error(f"❌ {ticker} 다운로드 실패: {e}")
            return None

    def collect_all_tickers(self, tickers=None, max_tickers=None):
        """
        모든 티커의 데이터를 수집합니다.

        Args:
            tickers (list): 수집할 티커 목록 (None이면 S&P 500 전체)
            max_tickers (int): 최대 수집 티커 수 (테스트용)

        Returns:
            pd.DataFrame: 전체 가격 데이터
        """
        # 티커 목록 준비
        if tickers is None:
            tickers = SP500TickerLoader.get_sp500_tickers()

        if max_tickers:
            tickers = tickers[:max_tickers]
            logger.info(f"🧪 테스트 모드: 상위 {max_tickers}개 티커만 수집")

        # 증분 업데이트 설정
        last_date = self.get_last_update_date()
        if last_date:
            start_date = (pd.to_datetime(last_date) + timedelta(days=1)).strftime('%Y-%m-%d')
            logger.info(f"📈 증분 업데이트: {start_date} 이후 데이터")
        else:
            start_date = None
            logger.info(f"📥 전체 다운로드: 최근 2년 데이터")

        # 데이터 수집
        all_data = []
        failed_tickers = []

        for ticker in tqdm(tickers, desc="📊 가격 데이터 수집"):
            data = self.download_ticker_data(ticker, start_date=start_date)

            if data is not None:
                all_data.append(data)
            else:
                failed_tickers.append(ticker)

        # 결과 병합
        if not all_data:
            logger.error("❌ 수집된 데이터가 없습니다")
            return None

        result_df = pd.concat(all_data, ignore_index=True)

        # 통계 출력
        logger.info(f"✅ 수집 완료: {len(tickers) - len(failed_tickers)}/{len(tickers)} 티커")
        logger.info(f"📊 총 레코드: {len(result_df):,}개")

        if failed_tickers:
            logger.warning(f"⚠️ 실패한 티커 ({len(failed_tickers)}개): {', '.join(failed_tickers[:10])}")

        return result_df

    def save_data(self, df):
        """
        데이터를 CSV 파일로 저장합니다.

        Args:
            df (pd.DataFrame): 저장할 데이터
        """
        if df is None or df.empty:
            logger.error("❌ 저장할 데이터가 없습니다")
            return

        # 기존 데이터와 병합 (증분 업데이트인 경우)
        if self.output_file.exists() and not self.full_refresh:
            try:
                existing_df = pd.read_csv(self.output_file)
                logger.info(f"📂 기존 데이터: {len(existing_df):,}개")

                # 새 데이터와 병합 (중복 제거)
                combined_df = pd.concat([existing_df, df], ignore_index=True)
                combined_df = combined_df.drop_duplicates(subset=['ticker', 'date'], keep='last')
                combined_df = combined_df.sort_values(['ticker', 'date'])

                logger.info(f"🔄 병합 후: {len(combined_df):,}개 (+{len(combined_df) - len(existing_df):,})")
                df = combined_df

            except Exception as e:
                logger.warning(f"⚠️ 기존 데이터 병합 실패: {e}, 새 데이터만 저장")

        # CSV 저장
        df.to_csv(self.output_file, index=False, encoding='utf-8')
        logger.info(f"💾 저장 완료: {self.output_file}")

        # 파일 크기 확인
        file_size = self.output_file.stat().st_size / (1024 * 1024)  # MB
        logger.info(f"📦 파일 크기: {file_size:.2f} MB")

    def run(self, tickers=None, max_tickers=None):
        """
        전체 파이프라인 실행

        Args:
            tickers (list): 수집할 티커 목록
            max_tickers (int): 최대 수집 티커 수
        """
        logger.info("=" * 60)
        logger.info("🚀 US Stock Price Data Collection 시작")
        logger.info("=" * 60)

        # 데이터 수집
        df = self.collect_all_tickers(tickers=tickers, max_tickers=max_tickers)

        # 저장
        if df is not None:
            self.save_data(df)

        logger.info("=" * 60)
        logger.info("✅ 작업 완료")
        logger.info("=" * 60)


def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(description='US Stock Price Data Collector')
    parser.add_argument('--full', action='store_true', help='전체 재수집 (기본값: 증분 업데이트)')
    parser.add_argument('--max', type=int, help='최대 수집 티커 수 (테스트용)')
    parser.add_argument('--data-dir', default='us_market', help='데이터 저장 디렉토리')

    args = parser.parse_args()

    # 데이터 수집기 생성
    collector = USPriceDataCollector(
        data_dir=args.data_dir,
        full_refresh=args.full
    )

    # 실행
    collector.run(max_tickers=args.max)


if __name__ == '__main__':
    main()
