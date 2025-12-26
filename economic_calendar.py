#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Economic Calendar Collector
주요 경제 이벤트 및 발표 일정 수집

Usage:
    python economic_calendar.py
"""

import json
from pathlib import Path
from datetime import datetime, timedelta
from common import setup_logger, to_path, print_banner
import google.generativeai as genai
import os

logger = setup_logger(__name__)


class EconomicCalendarCollector:
    """경제 캘린더 수집 클래스"""

    def __init__(self, data_dir='.'):
        """초기화"""
        script_dir = Path(__file__).parent
        if isinstance(data_dir, str) and not Path(data_dir).is_absolute():
            self.data_dir = script_dir if data_dir == '.' else script_dir / data_dir
        else:
            self.data_dir = Path(data_dir)

        self.output_file = self.data_dir / 'weekly_calendar.json'

        # Gemini API 초기화
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            raise ValueError("GOOGLE_API_KEY 환경변수가 설정되지 않았습니다")
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.5-flash')

    def get_upcoming_events(self):
        """다가오는 주요 경제 이벤트 조회 (AI 활용)"""
        logger.info("📅 주요 경제 일정 조회 중...")

        try:
            # 현재 날짜와 다음주 날짜 계산
            today = datetime.now()
            next_week = today + timedelta(days=7)
            date_range = f"{today.strftime('%Y-%m-%d')} ~ {next_week.strftime('%Y-%m-%d')}"

            # AI를 통한 경제 일정 생성
            prompt = f"""현재 날짜: {today.strftime('%Y년 %m월 %d일')}

다음 일주일 ({date_range}) 동안 예정된 미국 경제 지표 발표 일정을 알려주세요.

특히 다음 항목들에 대한 일정을 포함해주세요:
1. 연준 FOMC 회의
2. 고용 관련 지표 (Non-farm Payrolls, 실업률 등)
3. CPI/PPI (물가 지표)
4. GDP 성장률
5. 소매판매/내구재
6. 주택 관련 지표
7. 제조업 PMI
8. 소비자 물가 기대심리

## 출력 형식
JSON 형식으로 출력해주세요:
```json
{{
  "events": [
    {{
      "date": "YYYY-MM-DD",
      "time": "HH:MM AM/PM (EST)",
      "event": "이벤트명",
      "importance": "high/medium/low",
      "expected": "예상치 (있으면)",
      "previous": "이전값 (있으면)"
    }}
  ]
}}
```

실제 데이터를 알 수 없는 경우, 일반적인 스케줄(예: 고용 지표는 매월 첫 금요일)을 기준으로 작성해주세요.
"""

            logger.info("   🤖 AI로 경제 일정 생성 중...")
            response = self.model.generate_content(prompt)
            response_text = response.text

            # JSON 파싱
            try:
                # 코드 블록 제거
                if "```json" in response_text:
                    start = response_text.find("```json") + 7
                    end = response_text.find("```", start)
                    json_text = response_text[start:end].strip()
                elif "```" in response_text:
                    start = response_text.find("```") + 3
                    end = response_text.find("```", start)
                    json_text = response_text[start:end].strip()
                else:
                    json_text = response_text.strip()

                data = json.loads(json_text)
                events = data.get('events', [])
                logger.info(f"   ✅ {len(events)}개 일정 조회 완료")
                return events

            except json.JSONDecodeError as e:
                logger.warning(f"   ⚠️ JSON 파싱 실패: {e}")
                # 기본 이벤트 반환
                return self.get_default_events()

        except Exception as e:
            logger.error(f"   ❌ 일정 조회 실패: {e}")
            return self.get_default_events()

    def get_default_events(self):
        """기본 경제 이벤트 (fallback)"""
        today = datetime.now()
        events = []

        # 일반적인 경제 지표 스케줄 (예시)
        default_events = [
            {
                'date': (today + timedelta(days=1)).strftime('%Y-%m-%d'),
                'time': '8:30 AM EST',
                'event': '제조업 PMI (초)',
                'importance': 'medium',
                'expected': 'N/A',
                'previous': 'N/A'
            },
            {
                'date': (today + timedelta(days=2)).strftime('%Y-%m-%d'),
                'time': '10:00 AM EST',
                'event': 'ISM 서비스업 PMI',
                'importance': 'high',
                'expected': 'N/A',
                'previous': 'N/A'
            },
            {
                'date': (today + timedelta(days=5)).strftime('%Y-%m-%d'),
                'time': '8:30 AM EST',
                'event': 'Non-farm Payrolls',
                'importance': 'high',
                'expected': 'N/A',
                'previous': 'N/A'
            }
        ]

        return default_events

    def generate_impact_analysis(self, events, lang='ko'):
        """
        경제 이벤트 시장 영향 분석

        Args:
            events (list): 경제 이벤트 목록
            lang (str): 언어 ('ko' 또는 'en')

        Returns:
            str: 영향 분석
        """
        try:
            events_text = "\n".join([
                f"- {e['date']} {e['time']}: {e['event']} ({e['importance']})"
                for e in events[:5]  # 상위 5개만
            ])

            if lang == 'ko':
                prompt = f"""다음은 다가오는 주요 경제 지표 발표 일정입니다:

## 주요 경제 일정
{events_text}

이 일정들이 미국 주식 시장에 미칠 잠재적 영향을 분석해주세요.

## 분석 요구사항
1. **시장 영향**: 각 지표가 시장에 미칠 수 있는 영향 (2-3문단)
2. **투자 전략**: 이러한 일정을 고려할 때 투자자가 취해야 할 전략 (1-2문단)
3. **주요 관심사**: 가장 중요하게 지켜봐야 할 지표 (1-2문단)

## 출력 형식
간결하고 명확하게 작성해주세요 (전체 500-800자).
"""
            else:
                prompt = f"""Here is the upcoming economic indicator release schedule:

## Economic Calendar
{events_text}

Please analyze the potential impact of these events on the US stock market.

## Analysis Requirements
1. **Market Impact**: How each indicator might affect the market (2-3 paragraphs)
2. **Investment Strategy**: Strategies investors should consider (1-2 paragraphs)
3. **Key Focus**: Most important indicators to watch (1-2 paragraphs)

## Output Format
Be concise and clear (total 500-800 words).
"""

            logger.info(f"🤖 영향 분석 생성 중 ({lang.upper()})...")

            response = self.model.generate_content(prompt)
            analysis = response.text

            if analysis and len(analysis) > 100:
                logger.info(f"   ✅ 분석 완료 ({len(analysis)} 자)")
                return analysis
            else:
                return "분석 생성 실패" if lang == 'ko' else "Analysis generation failed"

        except Exception as e:
            logger.error(f"   ❌ 분석 생성 오류: {e}")
            return "분석 중 오류 발생" if lang == 'ko' else "Error during analysis"

    def run(self):
        """경제 캘린더 수집 실행"""
        print_banner("📅 경제 캘린더 수집")

        try:
            # 1. 경제 이벤트 수집
            events = self.get_upcoming_events()

            if not events:
                logger.warning("⚠️ 경제 이벤트 없음")
                events = []

            # 2. 영향 분석 (한국어)
            logger.info("\n📝 영향 분석 생성 중...")
            impact_ko = self.generate_impact_analysis(events, lang='ko')

            # 3. 영향 분석 (영어)
            import time
            time.sleep(1)
            impact_en = self.generate_impact_analysis(events, lang='en')

            # 4. 결과 저장
            output = {
                'timestamp': datetime.now().isoformat(),
                'total_events': len(events),
                'events': events,
                'impact_analysis_ko': impact_ko,
                'impact_analysis_en': impact_en
            }

            with open(self.output_file, 'w', encoding='utf-8') as f:
                json.dump(output, f, indent=2, ensure_ascii=False)

            logger.info(f"\n💾 저장 완료: {self.output_file}")
            logger.info(f"✅ {len(events)}개 경제 이벤트 수집 완료")
            print_banner("✅ 경제 캘린더 수집 완료")

        except Exception as e:
            logger.error(f"❌ 경제 캘린더 수집 실패: {e}")


def main():
    """메인 함수"""
    collector = EconomicCalendarCollector()
    collector.run()


if __name__ == '__main__':
    main()
