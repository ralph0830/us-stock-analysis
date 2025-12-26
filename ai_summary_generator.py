#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI Summary Generator
종목별 AI 투자 요약 생성

Usage:
    python ai_summary_generator.py --top 10
"""

import os
import sys
import json
import time
import argparse
from pathlib import Path
import pandas as pd
import yfinance as yf
from datetime import datetime
from common import setup_logger, to_path, print_banner
import google.generativeai as genai

logger = setup_logger(__name__)


class AISummaryGenerator:
    """종목별 AI 요약 생성 클래스"""

    def __init__(self, data_dir='.'):
        """초기화"""
        script_dir = Path(__file__).parent
        if isinstance(data_dir, str) and not Path(data_dir).is_absolute():
            self.data_dir = script_dir if data_dir == '.' else script_dir / data_dir
        else:
            self.data_dir = Path(data_dir)

        self.picks_file = self.data_dir / 'smart_money_picks_v2.csv'
        self.output_file = self.data_dir / 'ai_summaries.json'

        # Gemini API 초기화
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            raise ValueError("GOOGLE_API_KEY 환경변수가 설정되지 않았습니다")
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.5-flash')

    def load_top_picks(self, top_n=20):
        """상위 종목 로드"""
        if not self.picks_file.exists():
            raise FileNotFoundError(f"스크리닝 결과 없음: {self.picks_file}")

        df = pd.read_csv(self.picks_file)
        top_picks = df.head(top_n)

        logger.info(f"📊 상위 {len(top_picks)}개 종목 로드 완료")
        return top_picks

    def get_stock_info(self, ticker):
        """종목 기본 정보 수집"""
        try:
            stock = yf.Ticker(ticker)
            info = stock.info

            return {
                'name': info.get('longName', ticker),
                'sector': info.get('sector', 'N/A'),
                'industry': info.get('industry', 'N/A'),
                'market_cap': info.get('marketCap', 0),
                'pe_ratio': info.get('trailingPE', 0),
                'dividend_yield': info.get('dividendYield', 0),
                '52w_high': info.get('fiftyTwoWeekHigh', 0),
                '52w_low': info.get('fiftyTwoWeekLow', 0),
            }
        except Exception as e:
            logger.warning(f"   ⚠️ {ticker} 정보 수집 실패: {e}")
            return {'name': ticker, 'sector': 'N/A'}

    def generate_ai_summary(self, ticker, data, stock_info, lang='ko'):
        """
        개별 종목 AI 요약 생성

        Args:
            ticker (str): 티커
            data (dict): 스크리닝 데이터
            stock_info (dict): 종목 기본 정보
            lang (str): 언어 ('ko' 또는 'en')

        Returns:
            str: AI 요약
        """
        try:
            # 데이터 포맷팅
            score_info = f"""
- 복합 점수: {data['composite_score']} ({data['grade']})
- 거래량/수급: {data['volume_score']}
- 기관 보유: {data['institutional_score']}
- 기술적 지표: {data['technical_score']}
- 펀더멘털: {data['fundamental_score']}
- 애널리스트: {data['analyst_score']}
- 상대 강도: {data['relative_strength_score']}
- 현재가: ${data['current_price']}
"""

            company_info = f"""
- 회사명: {stock_info['name']}
- 섹터: {stock_info['sector']}
- 산업: {stock_info['industry']}
- P/E ratio: {stock_info['pe_ratio']:.2f}
- 52주 범위: ${stock_info['52w_low']:.2f} - ${stock_info['52w_high']:.2f}
"""

            if lang == 'ko':
                prompt = f"""당신은 전문 증권 애널리스트입니다. 다음 종목에 대한 투자 의견을 작성해주세요.

## 종목: {ticker} ({stock_info['name']})

### 스크리닝 점수
{score_info}

### 기본 정보
{company_info}

## 분석 요구사항
1. **종합 평가**: 복합 점수와 등급을 바탕으로 전반적인 투자 매력도 평가
2. **강점**: 높은 점수의 요인들을 구체적으로 설명
3. **위험 요인**: 낮은 점수나 주의할 점들을 지적
4. **투자 전략**: 현재 가격 수준에서의 진입/유지/청산 전략
5. **목표가**: 12개월 목표가 제시 (근거 포함)

## 출력 형식
각 섹션을 2-3문단으로 작성하고, 마지막에 **[투자 의견: 매수/홀드/매도]** 형식으로 의견을 표시해주세요.
"""
            else:
                prompt = f"""You are a professional securities analyst. Please provide an investment opinion for the following stock.

## Ticker: {ticker} ({stock_info['name']})

### Screening Scores
{score_info}

### Basic Information
{company_info}

## Analysis Requirements
1. **Overall Assessment**: Evaluate overall investment attractiveness based on composite score and grade
2. **Strengths**: Explain high-scoring factors in detail
3. **Risk Factors**: Point out low scores or cautionary points
4. **Investment Strategy**: Entry/hold/sell strategy at current price level
5. **Price Target**: Provide 12-month price target with rationale

## Output Format
Write each section in 2-3 paragraphs, and conclude with **[Investment Opinion: Buy/Hold/Sell]** format.
"""

            # API 호출
            max_retries = 2
            for attempt in range(max_retries):
                try:
                    response = self.model.generate_content(prompt)
                    summary = response.text

                    if summary and len(summary) > 100:
                        return summary

                except Exception as e:
                    logger.warning(f"   ⚠️ API 실패 (시도 {attempt + 1}/{max_retries}): {e}")
                    if attempt < max_retries - 1:
                        time.sleep(2)

            # 실패 시 기본 응답
            if lang == 'ko':
                return f"{ticker}({stock_info['name']}) AI 요약 생성 실패. 데이터를 확인하세요."
            else:
                return f"{ticker}({stock_info['name']}) AI summary generation failed."

        except Exception as e:
            logger.error(f"   ❌ {ticker} 요약 생성 오류: {e}")
            if lang == 'ko':
                return f"{ticker} 요약 생성 중 오류 발생"
            else:
                return f"Error generating summary for {ticker}"

    def run(self, top_n=20):
        """AI 요약 생성 실행"""
        print_banner("🤖 AI 종목 요약 생성")

        try:
            # 1. 상위 종목 로드
            top_picks = self.load_top_picks(top_n)

            # 2. 종목별 요약 생성
            summaries = {}
            total = len(top_picks)

            for idx, row in top_picks.iterrows():
                ticker = row['ticker']
                logger.info(f"\n[{idx + 1}/{total}] {ticker} 요약 생성 중...")

                try:
                    # 종목 정보 수집
                    stock_info = self.get_stock_info(ticker)
                    logger.info(f"   회사: {stock_info['name']} ({stock_info['sector']})")

                    # 데이터 준비
                    data = row.to_dict()

                    # 한국어 요약
                    logger.info(f"   📝 한국어 요약 생성 중...")
                    summary_ko = self.generate_ai_summary(ticker, data, stock_info, lang='ko')
                    time.sleep(1)  # Rate limiting

                    # 영어 요약
                    logger.info(f"   📝 영어 요약 생성 중...")
                    summary_en = self.generate_ai_summary(ticker, data, stock_info, lang='en')
                    time.sleep(1)  # Rate limiting

                    # 저장
                    summaries[ticker] = {
                        'ticker': ticker,
                        'name': stock_info['name'],
                        'sector': stock_info['sector'],
                        'composite_score': float(row['composite_score']),
                        'grade': row['grade'],
                        'current_price': float(row['current_price']),
                        'summary_ko': summary_ko,
                        'summary_en': summary_en
                    }

                    logger.info(f"   ✅ {ticker} 요약 완료")

                except Exception as e:
                    logger.error(f"   ❌ {ticker} 처리 실패: {e}")
                    continue

            # 3. 결과 저장
            output = {
                'timestamp': datetime.now().isoformat(),
                'total_count': len(summaries),
                'summaries': summaries
            }

            with open(self.output_file, 'w', encoding='utf-8') as f:
                json.dump(output, f, indent=2, ensure_ascii=False)

            logger.info(f"\n💾 저장 완료: {self.output_file}")
            logger.info(f"✅ {len(summaries)}개 종목 AI 요약 완료")
            print_banner("✅ AI 요약 생성 완료")

        except Exception as e:
            logger.error(f"❌ AI 요약 생성 실패: {e}")


def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(description='AI Summary Generator')
    parser.add_argument('--top', type=int, default=10, help='상위 N개 종목 (기본값: 10)')

    args = parser.parse_args()

    generator = AISummaryGenerator()
    generator.run(top_n=args.top)


if __name__ == '__main__':
    main()
