#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Common Utilities
공통 유틸리티 모듈
"""

import logging
from pathlib import Path
from dotenv import load_dotenv

# 환경변수 로드 (한번만 실행)
load_dotenv()
load_dotenv(Path(__file__).parent.parent / '.env')


def setup_logger(name=__name__, level=logging.INFO):
    """
    로거 설정

    Args:
        name (str): 로거 이름
        level: 로그 레벨

    Returns:
        logging.Logger: 설정된 로거
    """
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    return logging.getLogger(name)


def to_path(path_or_str, default='us_market'):
    """
    문자열을 Path 객체로 변환

    Args:
        path_or_str: Path 객체 또는 문자열
        default (str): 기본 경로

    Returns:
        Path: Path 객체
    """
    if path_or_str is None:
        return Path(default)
    return Path(path_or_str) if isinstance(path_or_str, str) else path_or_str


def print_banner(message, char='=', length=60):
    """
    배너 출력

    Args:
        message (str): 메시지
        char (str): 구분 문자
        length (int): 길이
    """
    logger = logging.getLogger(__name__)
    logger.info(char * length)
    logger.info(message)
    logger.info(char * length)


def safe_divide(numerator, denominator, default=0.0):
    """
    안전한 나눗셈 (0으로 나누기 방지)

    Args:
        numerator: 분자
        denominator: 분모
        default: 분모가 0일 때 반환값

    Returns:
        float: 나눗셈 결과
    """
    try:
        if denominator == 0:
            return default
        return numerator / denominator
    except (TypeError, ValueError):
        return default


class ScoreThresholds:
    """점수 임계값 상수"""

    # RSI 임계값
    RSI_OVERSOLD = 30
    RSI_OVERBOUGHT = 70
    RSI_NEUTRAL_MIN = 30
    RSI_NEUTRAL_MAX = 70

    # P/E Ratio 임계값
    PE_EXCELLENT = 15
    PE_GOOD = 25
    PE_FAIR = 35

    # Profit Margin 임계값
    MARGIN_EXCELLENT = 0.20
    MARGIN_GOOD = 0.10
    MARGIN_FAIR = 0.05

    # ROE 임계값
    ROE_EXCELLENT = 0.20
    ROE_GOOD = 0.15
    ROE_FAIR = 0.10

    # Growth 임계값
    GROWTH_EXCELLENT = 0.15
    GROWTH_GOOD = 0.10

    # 등급 임계값
    GRADE_S = 80
    GRADE_A = 70
    GRADE_B = 60
    GRADE_C = 50
    GRADE_D = 40


class ScoringWeights:
    """점수 가중치 상수"""

    # Smart Money Screener 가중치
    VOLUME_WEIGHT = 0.25
    INSTITUTIONAL_WEIGHT = 0.20
    TECHNICAL_WEIGHT = 0.20
    FUNDAMENTAL_WEIGHT = 0.15
    ANALYST_WEIGHT = 0.10
    RELATIVE_STRENGTH_WEIGHT = 0.10

    # Technical Score 가중치
    RSI_WEIGHT = 30
    MACD_WEIGHT = 30
    MA_WEIGHT = 40

    # Fundamental Score 가중치
    PE_WEIGHT = 25
    MARGIN_WEIGHT = 25
    ROE_WEIGHT = 25
    GROWTH_WEIGHT = 25


def assign_grade(score):
    """
    점수에 따른 등급 할당

    Args:
        score (float): 점수 (0-100)

    Returns:
        str: 등급 (S급/A급/B급/C급/D급/F급)
    """
    if score >= ScoreThresholds.GRADE_S:
        return 'S급'
    elif score >= ScoreThresholds.GRADE_A:
        return 'A급'
    elif score >= ScoreThresholds.GRADE_B:
        return 'B급'
    elif score >= ScoreThresholds.GRADE_C:
        return 'C급'
    elif score >= ScoreThresholds.GRADE_D:
        return 'D급'
    else:
        return 'F급'


def clamp(value, min_val=0, max_val=100):
    """
    값을 범위 내로 제한

    Args:
        value: 입력값
        min_val: 최소값
        max_val: 최대값

    Returns:
        제한된 값
    """
    return max(min_val, min(max_val, value))
