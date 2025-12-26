#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Macro Analyzer
매크로 경제 지표 분석 및 AI 해석 생성

Usage:
    python macro_analyzer.py
"""

import os
import json
import time
from pathlib import Path
import pandas as pd
import yfinance as yf
from datetime import datetime
from common import setup_logger, to_path, print_banner
import google.generativeai as genai

logger = setup_logger(__name__)


class MacroAnalyzer:
    """매크로 경제 분석 클래스"""

    # 주요 경제 지표 티커
    INDICATORS = {
        # 주식 시장
        '^GSPC': 'S&P 500',
        '^DJI': '다우존스',
        '^IXIC': '나스닥',
        '^VIX': 'VIX (변동성 지수)',

        # 채권
        '^TNX': '10년 만기 국채 수익률',
        '^FVX': '5년 만기 국채 수익률',

        # 원자재
        'GC=F': '금 (Gold)',
        'CL=F': '원유 (WTI)',
        'SI=F': '은 (Silver)',

        # 환율
        'DX-Y.NYB': '달러 인덱스 (DXY)',

        # 경제 성장
        '^GDP': 'GDP',
    }

    def __init__(self, data_dir='.'):
        """초기화"""
        # 파일 위치 기준으로 data_dir 경로 설정
        script_dir = Path(__file__).parent
        if isinstance(data_dir, str) and not Path(data_dir).is_absolute():
            self.data_dir = script_dir if data_dir == '.' else script_dir / data_dir
        else:
            self.data_dir = Path(data_dir)

        self.output_file_ko = self.data_dir / 'macro_analysis.json'
        self.output_file_en = self.data_dir / 'macro_analysis_en.json'

        # Gemini API 초기화
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            raise ValueError("GOOGLE_API_KEY 환경변수가 설정되지 않았습니다")
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.5-flash')

    def collect_macro_data(self):
        """매크로 경제 지표 수집"""
        logger.info("📊 매크로 지표 수집 중...")

        data = {}

        for ticker, name in self.INDICATORS.items():
            try:
                ticker_obj = yf.Ticker(ticker)
                hist = ticker_obj.history(period='5d')

                if hist.empty:
                    continue

                current_price = hist['Close'].iloc[-1]
                prev_price = hist['Close'].iloc[0] if len(hist) > 1 else current_price
                change = ((current_price - prev_price) / prev_price) * 100

                data[ticker] = {
                    'name': name,
                    'current': round(current_price, 2),
                    'change': round(change, 2),
                    'date': hist.index[-1].strftime('%Y-%m-%d')
                }

                logger.info(f"   {name}: {current_price:.2f} ({change:+.2f}%)")

                # Rate limiting
                time.sleep(0.1)

            except Exception as e:
                logger.warning(f"   ⚠️ {ticker} ({name}) 수집 실패: {e}")

        return data

    def generate_ai_analysis(self, macro_data, lang='ko'):
        """
        AI 매크로 분석 생성

        Args:
            macro_data (dict): 매크로 지표 데이터
            lang (str): 언어 ('ko' 또는 'en')

        Returns:
            str: AI 분석 결과
        """
        try:
            # 데이터 포맷팅
            data_text = "\n".join([
                f"- {v['name']}: {v['current']} ({v['change']:+.2f}%)"
                for v in macro_data.values()
            ])

            if lang == 'ko':
                prompt = f"""당신은 전문 경제 분석가입니다. 다음 매크로 경제 지표들을 분석하고 미국 주식 시장에 미칠 영향을 해석해주세요.

## 최근 매크로 지표 변화
{data_text}

## 분석 요구사항
1. **시장 상황**: 전반적인 미국 주식 시장 흐름 (불리/불리 조건)
2. **변동성**: VIX 지수 해석
3. **채권**: 국채 수익률이 주식 시장에 미치는 영향
4. **원자재**: 금·원유 가격 움직임의 의미
5. **달러**: 달러 인덱스 변화가 의미하는 것
6. **종합 투자 의견**: 현재 시장에서의 투자 전략 (공격적/방어적/중립)

## 출력 형식
각 섹션을 2-3문단으로 분석하고, 마지막에 **[투자 의견: ★★★☆☆]** 형식으로 등급을 표시해주세요.
"""
            else:
                prompt = f"""You are a professional economist. Analyze the following macroeconomic indicators and explain their impact on the US stock market.

## Recent Macro Indicator Changes
{data_text}

## Analysis Requirements
1. **Market Condition**: Overall US stock market trend (bullish/bearish signals)
2. **Volatility**: VIX index interpretation
3. **Bonds**: Impact of treasury yields on stock market
4. **Commodities**: Implications of gold and crude oil movements
5. **Dollar**: What the dollar index changes signify
6. **Overall Investment Advice**: Investment strategy for current market (aggressive/defensive/neutral)

## Output Format
Analyze each section in 2-3 paragraphs, and conclude with **[Investment Rating: ★★★☆☆]** format.
"""

            logger.info(f"🤖 AI 분석 생성 중 ({lang.upper()})...")

            # API 호출 (재시도 포함)
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    response = self.model.generate_content(prompt)
                    analysis = response.text

                    if analysis and len(analysis) > 100:
                        logger.info(f"   ✅ AI 분석 완료 ({len(analysis)} 자)")
                        return analysis
                    else:
                        logger.warning(f"   ⚠️ 응답이 너무 짧음 (시도 {attempt + 1}/{max_retries})")
                        if attempt < max_retries - 1:
                            time.sleep(2)

                except Exception as e:
                    logger.warning(f"   ⚠️ API 호출 실패 (시도 {attempt + 1}/{max_retries}): {e}")
                    if attempt < max_retries - 1:
                        time.sleep(2)

            # 실패 시 기본 응답
            logger.warning("   ⚠️ AI 분석 실패, 기본 템플릿 사용")
            if lang == 'ko':
                return "AI 분석 생성 실패. 데이터를 확인하세요."
            else:
                return "AI analysis generation failed. Please check the data."

        except Exception as e:
            logger.error(f"   ❌ AI 분석 생성 오류: {e}")
            if lang == 'ko':
                return "AI 분석 생성 중 오류 발생"
            else:
                return "Error generating AI analysis"

    def run(self):
        """매크로 분석 실행"""
        print_banner("🌍 매크로 경제 분석")

        try:
            # 1. 매크로 지표 수집
            macro_data = self.collect_macro_data()

            if not macro_data:
                logger.error("❌ 매크로 지표 데이터 없음")
                return

            logger.info(f"\n✅ {len(macro_data)}개 지표 수집 완료")

            # 2. AI 분석 생성 (한국어)
            logger.info("\n📝 한국어 분석 생성 중...")
            analysis_ko = self.generate_ai_analysis(macro_data, lang='ko')

            # 3. AI 분석 생성 (영어)
            logger.info("\n📝 영어 분석 생성 중...")
            time.sleep(1)  # Rate limiting
            analysis_en = self.generate_ai_analysis(macro_data, lang='en')

            # 4. 결과 저장 (한국어)
            output_ko = {
                'timestamp': datetime.now().isoformat(),
                'indicators': macro_data,
                'ai_analysis': analysis_ko
            }

            with open(self.output_file_ko, 'w', encoding='utf-8') as f:
                json.dump(output_ko, f, indent=2, ensure_ascii=False)

            logger.info(f"\n💾 한국어 분석 저장: {self.output_file_ko}")

            # 5. 결과 저장 (영어)
            output_en = {
                'timestamp': datetime.now().isoformat(),
                'indicators': macro_data,
                'ai_analysis': analysis_en
            }

            with open(self.output_file_en, 'w', encoding='utf-8') as f:
                json.dump(output_en, f, indent=2, ensure_ascii=False)

            logger.info(f"💾 영어 분석 저장: {self.output_file_en}")

            # 6. 요약 출력
            logger.info("\n" + "=" * 60)
            logger.info("📊 매크로 분석 요약")
            logger.info("=" * 60)
            logger.info(f"\n{analysis_ko[:500]}...")
            logger.info("\n" + "=" * 60)
            logger.info("✅ 매크로 분석 완료")
            logger.info("=" * 60)

        except Exception as e:
            logger.error(f"❌ 매크로 분석 실패: {e}")


def main():
    """메인 함수"""
    analyzer = MacroAnalyzer()
    analyzer.run()


if __name__ == '__main__':
    main()
