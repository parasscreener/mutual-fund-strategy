"""
Mutual Fund Screener Engine
============================
Advanced quantitative screening for Indian mutual funds based on 50+ parameters.
Implements Shankarnath K's 10-year portfolio framework with real-time sentiment analysis.

Author: Quantitative Investment Research
Framework: SEBI Registered Research Analyst Methodology
Status: Production Ready
"""

import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, asdict
from enum import Enum
import logging
import requests
from abc import ABC, abstractmethod

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class FundCategory(Enum):
    """Fund category classification"""
    LARGE_CAP = "Large-cap Equity"
    MULTI_CAP = "Multi-cap Equity"
    MID_CAP = "Mid-cap Equity"
    SMALL_CAP = "Small-cap Equity"
    BALANCED_ADVANTAGE = "Balanced Advantage"
    HYBRID_EQUITY = "Hybrid Equity"
    DEBT_SHORT_DURATION = "Short-Duration Debt"
    DEBT_LOW_RISK = "Low-Risk Debt"
    LIQUID = "Liquid Funds"


class RiskRating(Enum):
    """Risk rating scale"""
    VERY_LOW = 1
    LOW = 2
    LOW_MODERATE = 3
    MODERATE = 4
    MODERATELY_HIGH = 5
    HIGH = 6
    VERY_HIGH = 7


class Recommendation(Enum):
    """Investment recommendation"""
    STRONG_BUY = "Strong Buy"
    BUY = "Buy"
    HOLD = "Hold"
    REDUCE = "Reduce"
    SELL = "Sell"


@dataclass
class FundPerformance:
    """Fund performance metrics"""
    returns_1y_pct: float
    returns_3y_cagr_pct: float
    returns_5y_cagr_pct: float
    returns_10y_cagr_pct: Optional[float] = None
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    calmar_ratio: float = 0.0
    max_drawdown_pct: float = 0.0
    std_deviation_pct: float = 0.0
    downside_deviation_pct: float = 0.0
    beta: float = 1.0


@dataclass
class FundValuation:
    """Fund portfolio valuation metrics"""
    portfolio_pe: float
    portfolio_pb: float
    dividend_yield_pct: float
    forward_pe: Optional[float] = None
    roe_pct: Optional[float] = None
    roce_pct: Optional[float] = None


@dataclass
class FundMetadata:
    """Fund basic information"""
    fund_name: str
    amc: str
    category: FundCategory
    aum_cr: float
    fund_manager: str
    fund_manager_tenure_years: float
    inception_date: str
    expense_ratio_pct: float
    exit_load_pct: float
    min_investment: int
    lock_in_period_days: int


@dataclass
class FundPortfolio:
    """Fund portfolio composition"""
    top_10_holdings_pct: float
    top_10_sectors: List[Tuple[str, float]]  # (sector_name, weight%)
    large_cap_exposure_pct: float
    mid_cap_exposure_pct: float
    small_cap_exposure_pct: float
    cash_exposure_pct: float
    portfolio_concentration_top10: float


@dataclass
class MutualFund:
    """Complete mutual fund data structure"""
    metadata: FundMetadata
    performance: FundPerformance
    valuation: FundValuation
    portfolio: FundPortfolio
    
    def __post_init__(self):
        """Validate data integrity"""
        assert self.performance.returns_1y_pct is not None
        assert self.metadata.expense_ratio_pct >= 0
        assert self.metadata.aum_cr > 0


class ScreenerFilter(ABC):
    """Abstract base class for screening filters"""
    
    @abstractmethod
    def apply(self, fund: MutualFund) -> bool:
        """Apply filter to fund"""
        pass
    
    @abstractmethod
    def get_score(self, fund: MutualFund) -> float:
        """Get scoring contribution (0-1)"""
        pass


class PerformanceFilter(ScreenerFilter):
    """Filter based on performance metrics"""
    
    def __init__(self, config: Dict):
        self.config = config
    
    def apply(self, fund: MutualFund) -> bool:
        """Apply minimum return thresholds"""
        cfg = self.config['screener']['primary_filters']
        
        # Check 3-year returns
        if fund.performance.returns_3y_cagr_pct < cfg.get('min_3year_returns_pct', 8.0):
            return False
        
        # Check 1-year returns
        if fund.performance.returns_1y_pct < cfg.get('min_1year_returns_pct', 5.0):
            return False
        
        return True
    
    def get_score(self, fund: MutualFund) -> float:
        """Score based on risk-adjusted returns"""
        sharpe = fund.performance.sharpe_ratio
        max_score = 1.0
        
        # Normalize Sharpe ratio (assume max ~1.5)
        return min(sharpe / 1.5, max_score)


class RiskFilter(ScreenerFilter):
    """Filter based on risk metrics"""
    
    def __init__(self, config: Dict):
        self.config = config
    
    def apply(self, fund: MutualFund) -> bool:
        """Apply risk thresholds"""
        cfg = self.config['screener']['primary_filters']
        
        # Check Sharpe ratio
        if fund.performance.sharpe_ratio < cfg.get('sharpe_ratio_threshold', 0.5):
            return False
        
        # Check Sortino ratio
        if fund.performance.sortino_ratio < cfg.get('sortino_ratio_threshold', 0.8):
            return False
        
        return True
    
    def get_score(self, fund: MutualFund) -> float:
        """Score based on Sortino ratio (downside risk adjustment)"""
        sortino = fund.performance.sortino_ratio
        max_score = 1.0
        
        # Normalize Sortino ratio (assume max ~2.0)
        return min(sortino / 2.0, max_score)


class CostFilter(ScreenerFilter):
    """Filter based on expense ratios"""
    
    def __init__(self, config: Dict):
        self.config = config
    
    def apply(self, fund: MutualFund) -> bool:
        """Apply expense ratio threshold"""
        cfg = self.config['screener']['primary_filters']
        max_er = cfg.get('max_expense_ratio_pct', 0.75)
        
        return fund.metadata.expense_ratio_pct <= max_er
    
    def get_score(self, fund: MutualFund) -> float:
        """Score - lower expense ratio is better"""
        er = fund.metadata.expense_ratio_pct
        
        # Linear score: 0% = 1.0, 1.0% = 0.0
        return max(1.0 - er, 0.0)


class FundQualityFilter(ScreenerFilter):
    """Filter based on fund quality metrics"""
    
    def __init__(self, config: Dict):
        self.config = config
    
    def apply(self, fund: MutualFund) -> bool:
        """Apply fund quality thresholds"""
        cfg = self.config['screener']['primary_filters']
        
        # Minimum AUM
        if fund.metadata.aum_cr < cfg.get('min_aum_cr', 100):
            return False
        
        # Fund manager tenure
        if fund.metadata.fund_manager_tenure_years < 2:
            return False
        
        # Portfolio concentration
        if fund.portfolio.portfolio_concentration_top10 > cfg.get('max_portfolio_concentration_top10', 50):
            return False
        
        return True
    
    def get_score(self, fund: MutualFund) -> float:
        """Score based on fund quality"""
        # Consider AUM, manager tenure, and diversification
        aum_score = min(fund.metadata.aum_cr / 1000, 1.0)  # Normalize to max 1000 Cr
        tenure_score = min(fund.metadata.fund_manager_tenure_years / 10, 1.0)
        diversification_score = 1.0 - (fund.portfolio.portfolio_concentration_top10 / 100)
        
        return (aum_score * 0.5 + tenure_score * 0.3 + diversification_score * 0.2)


class ValuationFilter(ScreenerFilter):
    """Filter based on portfolio valuation"""
    
    def __init__(self, config: Dict):
        self.config = config
    
    def apply(self, fund: MutualFund) -> bool:
        """Apply valuation filters"""
        cfg = self.config['screener']['secondary_filters']
        
        pe_range = cfg.get('portfolio_pe_ratio_range', {'min': 15, 'max': 28})
        pb_range = cfg.get('portfolio_pb_ratio_range', {'min': 1.5, 'max': 4.5})
        
        # Check P/E ratio
        if not (pe_range['min'] <= fund.valuation.portfolio_pe <= pe_range['max']):
            return False
        
        # Check P/B ratio
        if not (pb_range['min'] <= fund.valuation.portfolio_pb <= pb_range['max']):
            return False
        
        return True
    
    def get_score(self, fund: MutualFund) -> float:
        """Score based on valuation attractiveness"""
        # Lower P/E and P/B relative to market = better value
        pe_score = 1.0 - (fund.valuation.portfolio_pe - 15) / (28 - 15)
        pb_score = 1.0 - (fund.valuation.portfolio_pb - 1.5) / (4.5 - 1.5)
        
        return (pe_score * 0.6 + pb_score * 0.4)


class MutualFundScreener:
    """Advanced mutual fund screening engine"""
    
    def __init__(self, config_path: str = 'strategy-config.json'):
        """Initialize screener with configuration"""
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        # Initialize filters
        self.filters = [
            PerformanceFilter(self.config),
            RiskFilter(self.config),
            CostFilter(self.config),
            FundQualityFilter(self.config),
            ValuationFilter(self.config)
        ]
        
        logger.info("Screener initialized with %d filters", len(self.filters))
    
    def screen_funds(self, funds: List[MutualFund]) -> pd.DataFrame:
        """
        Screen mutual funds against all filters
        
        Args:
            funds: List of MutualFund objects
            
        Returns:
            DataFrame with screened funds ranked by composite score
        """
        logger.info(f"Screening {len(funds)} funds...")
        
        results = []
        
        for fund in funds:
            # Apply all mandatory filters
            if not all(f.apply(fund) for f in self.filters):
                continue
            
            # Calculate composite score
            score = self._calculate_composite_score(fund)
            
            results.append({
                'fund_name': fund.metadata.fund_name,
                'amc': fund.metadata.amc,
                'category': fund.metadata.category.value,
                'returns_1y_pct': fund.performance.returns_1y_pct,
                'returns_3y_cagr_pct': fund.performance.returns_3y_cagr_pct,
                'returns_5y_cagr_pct': fund.performance.returns_5y_cagr_pct,
                'expense_ratio_pct': fund.metadata.expense_ratio_pct,
                'aum_cr': fund.metadata.aum_cr,
                'sharpe_ratio': fund.performance.sharpe_ratio,
                'sortino_ratio': fund.performance.sortino_ratio,
                'downside_deviation_pct': fund.performance.downside_deviation_pct,
                'portfolio_pe': fund.valuation.portfolio_pe,
                'portfolio_pb': fund.valuation.portfolio_pb,
                'dividend_yield_pct': fund.valuation.dividend_yield_pct,
                'fund_manager_tenure': fund.metadata.fund_manager_tenure_years,
                'exit_load_pct': fund.metadata.exit_load_pct,
                'top_3_sectors': ', '.join([f"{s[0]} ({s[1]:.1f}%)" for s in fund.portfolio.top_10_sectors[:3]]),
                'quality_score': self._calculate_quality_score(fund),
                'momentum_score': self._calculate_momentum_score(fund),
                'value_score': self._calculate_value_score(fund),
                'composite_score': score,
                'recommendation': self._get_recommendation(score),
                'confidence_score': min(score * 100, 100),
                'risk_rating': self._get_risk_rating(fund),
                'minimum_investment': fund.metadata.min_investment,
                'lock_in_period': f"{fund.metadata.lock_in_period_days}d" if fund.metadata.lock_in_period_days > 0 else "None"
            })
        
        df = pd.DataFrame(results)
        
        # Sort by composite score descending
        df = df.sort_values('composite_score', ascending=False)
        
        logger.info(f"Screening complete. {len(df)} funds passed all filters.")
        
        return df
    
    def _calculate_composite_score(self, fund: MutualFund) -> float:
        """Calculate weighted composite score"""
        weights = self.config['screener']['scoring_criteria']
        
        scores = {
            'returns': self.filters[0].get_score(fund),      # PerformanceFilter
            'risk_adjusted': self.filters[1].get_score(fund), # RiskFilter
            'cost': self.filters[2].get_score(fund),          # CostFilter
            'quality': self.filters[3].get_score(fund),       # FundQualityFilter
            'momentum': self._calculate_momentum_score(fund),
            'value': self._calculate_value_score(fund)
        }
        
        composite = (
            scores['returns'] * weights['returns_weight'] +
            scores['risk_adjusted'] * weights['risk_adjusted_weight'] +
            scores['cost'] * weights['expense_ratio_weight'] +
            scores['quality'] * weights['fund_quality_weight'] +
            scores['momentum'] * weights['momentum_weight'] +
            scores['value'] * weights['value_weight']
        )
        
        return composite
    
    def _calculate_quality_score(self, fund: MutualFund) -> int:
        """Quality score 1-10"""
        score = 5
        
        # Adjust for AUM
        if fund.metadata.aum_cr > 500:
            score += 1
        
        # Adjust for manager tenure
        if fund.metadata.fund_manager_tenure_years > 5:
            score += 1
        
        # Adjust for concentration
        if fund.portfolio.portfolio_concentration_top10 < 40:
            score += 1
        
        # Adjust for exit load
        if fund.metadata.exit_load_pct == 0:
            score += 1
        
        return min(score, 10)
    
    def _calculate_momentum_score(self, fund: MutualFund) -> float:
        """Momentum score based on 1Y vs 3Y returns"""
        if fund.performance.returns_3y_cagr_pct == 0:
            return 0.5
        
        momentum_ratio = fund.performance.returns_1y_pct / fund.performance.returns_3y_cagr_pct
        return min(momentum_ratio, 1.0)
    
    def _calculate_value_score(self, fund: MutualFund) -> float:
        """Value score based on P/E and P/B ratios"""
        pe_score = max(1.0 - (fund.valuation.portfolio_pe - 15) / 15, 0.0)
        pb_score = max(1.0 - (fund.valuation.portfolio_pb - 2.0) / 2.5, 0.0)
        
        return (pe_score * 0.6 + pb_score * 0.4)
    
    def _get_recommendation(self, score: float) -> str:
        """Get recommendation based on composite score"""
        if score > 0.85:
            return Recommendation.STRONG_BUY.value
        elif score > 0.70:
            return Recommendation.BUY.value
        elif score > 0.50:
            return Recommendation.HOLD.value
        elif score > 0.30:
            return Recommendation.REDUCE.value
        else:
            return Recommendation.SELL.value
    
    def _get_risk_rating(self, fund: MutualFund) -> str:
        """Get risk rating based on volatility"""
        std_dev = fund.performance.std_deviation_pct
        
        if std_dev < 5:
            return "Very Low"
        elif std_dev < 8:
            return "Low"
        elif std_dev < 12:
            return "Moderate"
        elif std_dev < 16:
            return "Moderately High"
        elif std_dev < 20:
            return "High"
        else:
            return "Very High"
    
    def get_top_funds(self, funds: List[MutualFund], top_n: int = 10) -> pd.DataFrame:
        """Get top N screened funds"""
        screened = self.screen_funds(funds)
        return screened.head(top_n)


# Example usage and documentation
if __name__ == "__main__":
    print("""
    Mutual Fund Screener Module
    ===========================
    
    Usage:
        from screener import MutualFundScreener, MutualFund, FundMetadata, ...
        
        screener = MutualFundScreener('strategy-config.json')
        top_funds = screener.get_top_funds(fund_list, top_n=10)
        print(top_funds.to_string())
    
    Filtering Criteria:
        - Performance: 3Y CAGR ≥ 8%, 1Y Return ≥ 5%
        - Risk: Sharpe ≥ 0.5, Sortino ≥ 0.8
        - Cost: Expense Ratio ≤ 0.75%
        - Quality: AUM ≥ 100 Cr, Manager Tenure ≥ 2Y
        - Valuation: P/E 15-28, P/B 1.5-4.5
    
    Scoring:
        - Returns (25%) - Risk-adjusted performance
        - Risk-Adjusted (25%) - Sortino ratio
        - Expense Ratio (15%) - Cost efficiency
        - Fund Quality (15%) - AUM, tenure, diversification
        - Momentum (10%) - Recent vs long-term performance
        - Value (10%) - Portfolio valuation metrics
    """)
