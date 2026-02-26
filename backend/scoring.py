import numpy as np
from typing import Optional


def _safe_float(val, default=None) -> Optional[float]:
    """Convert to float safely."""
    if val is None:
        return default
    try:
        v = float(val)
        if np.isnan(v) or np.isinf(v):
            return default
        return v
    except (ValueError, TypeError):
        return default


def _extract_series(records: list[dict], field: str) -> list[Optional[float]]:
    """Extract a time series from a list of annual records (newest first)."""
    return [_safe_float(r.get(field)) for r in records]


def _avg_non_none(values: list[Optional[float]]) -> Optional[float]:
    """Average of non-None values."""
    clean = [v for v in values if v is not None]
    if not clean:
        return None
    return sum(clean) / len(clean)


def _percentile_rank(values: list[Optional[float]], higher_is_better: bool = True) -> list[Optional[float]]:
    """Compute percentile rank (0-100) for a list of values. None stays None."""
    indexed = [(i, v) for i, v in enumerate(values) if v is not None]
    if len(indexed) < 2:
        return [50.0 if v is not None else None for v in values]

    sorted_vals = sorted(indexed, key=lambda x: x[1])
    n = len(sorted_vals)
    result = [None] * len(values)

    for rank, (orig_idx, _) in enumerate(sorted_vals):
        pct = (rank / (n - 1)) * 100 if n > 1 else 50.0
        if higher_is_better:
            result[orig_idx] = pct
        else:
            result[orig_idx] = 100.0 - pct

    return result


def _linear_slope(values: list[Optional[float]]) -> Optional[float]:
    """Compute slope of values over time (index = year). values are newest-first, we reverse."""
    clean = [(i, v) for i, v in enumerate(reversed(values)) if v is not None]
    if len(clean) < 3:
        return None
    xs = np.array([c[0] for c in clean], dtype=float)
    ys = np.array([c[1] for c in clean], dtype=float)
    if np.std(ys) == 0:
        return 0.0
    coeffs = np.polyfit(xs, ys, 1)
    return float(coeffs[0])


def extract_metrics(stock_data: dict) -> dict:
    """Extract all raw metrics needed for scoring from a stock's data."""
    metrics = {}
    yf = stock_data.get("yfinance", {})
    fmp = stock_data.get("fmp", {})

    metrics["price"] = _safe_float(yf.get("price"))
    metrics["market_cap"] = _safe_float(yf.get("market_cap"))
    metrics["trailing_pe"] = _safe_float(yf.get("trailing_pe"))
    metrics["forward_pe"] = _safe_float(yf.get("forward_pe"))
    metrics["price_to_book"] = _safe_float(yf.get("price_to_book"))
    metrics["price_to_sales"] = _safe_float(yf.get("price_to_sales"))

    # --- FMP Key Metrics ---
    km = fmp.get("key_metrics", [])
    roic_series = _extract_series(km, "roic")
    metrics["roic_avg"] = _avg_non_none(roic_series)
    metrics["roic_series"] = roic_series

    fcf_yield_series = _extract_series(km, "freeCashFlowYield")
    metrics["fcf_yield"] = _safe_float(fcf_yield_series[0]) if fcf_yield_series else None

    ev_ebitda_series = _extract_series(km, "enterpriseValueOverEBITDA")
    metrics["ev_ebitda"] = _safe_float(ev_ebitda_series[0]) if ev_ebitda_series else None

    de_series = _extract_series(km, "debtToEquity")
    metrics["debt_to_equity"] = _safe_float(de_series[0]) if de_series else None

    earnings_yield_series = _extract_series(km, "earningsYield")
    metrics["earnings_yield"] = _safe_float(earnings_yield_series[0]) if earnings_yield_series else None

    # --- FMP Ratios ---
    ratios = fmp.get("ratios", [])
    roe_series = _extract_series(ratios, "returnOnEquity")
    metrics["roe_avg"] = _avg_non_none(roe_series)
    metrics["roe_series"] = roe_series

    net_margin_series = _extract_series(ratios, "netProfitMargin")
    metrics["net_margin_series"] = net_margin_series
    metrics["net_margin_slope"] = _linear_slope(net_margin_series)
    metrics["net_margin"] = _safe_float(net_margin_series[0]) if net_margin_series else None

    gross_margin_series = _extract_series(ratios, "grossProfitMargin")
    metrics["gross_margin"] = _safe_float(gross_margin_series[0]) if gross_margin_series else None

    current_ratio_series = _extract_series(ratios, "currentRatio")
    metrics["current_ratio"] = _safe_float(current_ratio_series[0]) if current_ratio_series else None

    interest_cov_series = _extract_series(ratios, "interestCoverage")
    metrics["interest_coverage"] = _safe_float(interest_cov_series[0]) if interest_cov_series else None
    # Cap extreme values
    if metrics["interest_coverage"] is not None:
        metrics["interest_coverage"] = min(metrics["interest_coverage"], 200.0)

    pe_series = _extract_series(ratios, "priceEarningsRatio")
    metrics["pe_5yr_avg"] = _avg_non_none(pe_series[:5]) if len(pe_series) >= 3 else None
    metrics["pe_current"] = _safe_float(pe_series[0]) if pe_series else metrics["trailing_pe"]

    # --- FMP Income Statement ---
    inc = fmp.get("income_statement", [])
    revenue_series = _extract_series(inc, "revenue")
    metrics["revenue_series"] = revenue_series

    eps_series = _extract_series(inc, "epsdiluted")
    metrics["eps_series"] = eps_series

    net_income_series = _extract_series(inc, "netIncome")
    metrics["net_income_series"] = net_income_series

    # Revenue growth rates
    rev_growth = []
    for i in range(len(revenue_series) - 1):
        if revenue_series[i] is not None and revenue_series[i + 1] is not None and revenue_series[i + 1] != 0:
            rev_growth.append((revenue_series[i] - revenue_series[i + 1]) / abs(revenue_series[i + 1]))
        else:
            rev_growth.append(None)
    metrics["revenue_growth_series"] = rev_growth
    clean_rev_growth = [g for g in rev_growth if g is not None]
    metrics["revenue_growth_std"] = float(np.std(clean_rev_growth)) if len(clean_rev_growth) >= 3 else None

    # EPS positive growth count
    eps_growth_count = 0
    eps_total = 0
    for i in range(len(eps_series) - 1):
        if eps_series[i] is not None and eps_series[i + 1] is not None:
            eps_total += 1
            if eps_series[i] > eps_series[i + 1]:
                eps_growth_count += 1
    metrics["eps_positive_growth_count"] = eps_growth_count
    metrics["eps_growth_years_total"] = eps_total

    # --- FMP Cash Flow ---
    cf = fmp.get("cash_flow", [])
    ocf_series = _extract_series(cf, "operatingCashFlow")
    capex_series = _extract_series(cf, "capitalExpenditure")
    fcf_series = _extract_series(cf, "freeCashFlow")
    metrics["ocf_series"] = ocf_series
    metrics["fcf_series"] = fcf_series

    # FCF Margin series (FCF / Revenue)
    fcf_margin_series = []
    for i in range(min(len(fcf_series), len(revenue_series))):
        if fcf_series[i] is not None and revenue_series[i] is not None and revenue_series[i] != 0:
            fcf_margin_series.append(fcf_series[i] / revenue_series[i])
        else:
            fcf_margin_series.append(None)
    metrics["fcf_margin_series"] = fcf_margin_series

    # FCF / Net Income ratio
    if fcf_series and net_income_series:
        fcf_val = _safe_float(fcf_series[0])
        ni_val = _safe_float(net_income_series[0])
        if fcf_val is not None and ni_val is not None and ni_val != 0:
            metrics["fcf_to_net_income"] = fcf_val / abs(ni_val)
        else:
            metrics["fcf_to_net_income"] = None
    else:
        metrics["fcf_to_net_income"] = None

    # Capex as % of OCF (lower = better)
    if capex_series and ocf_series:
        capex_val = _safe_float(capex_series[0])
        ocf_val = _safe_float(ocf_series[0])
        if capex_val is not None and ocf_val is not None and ocf_val != 0:
            metrics["capex_to_ocf"] = abs(capex_val) / abs(ocf_val)
        else:
            metrics["capex_to_ocf"] = None
    else:
        metrics["capex_to_ocf"] = None

    # ROIC vs WACC spread (WACC baseline = 8%)
    if metrics["roic_avg"] is not None:
        metrics["roic_wacc_spread"] = metrics["roic_avg"] - 0.08
    else:
        metrics["roic_wacc_spread"] = None

    # P/E relative to 5yr average
    if metrics["pe_current"] is not None and metrics["pe_5yr_avg"] is not None and metrics["pe_5yr_avg"] != 0:
        metrics["pe_relative"] = metrics["pe_current"] / metrics["pe_5yr_avg"]
    else:
        metrics["pe_relative"] = None

    return metrics


def compute_scores(all_data: dict, weights: dict = None) -> list[dict]:
    """Compute and rank all stocks based on dimension scores and weights."""
    if weights is None:
        weights = {"w1": 25, "w2": 25, "w3": 20, "w4": 20, "w5": 10}

    # Normalize weights to sum to 100
    total_w = sum(weights.values())
    if total_w == 0:
        total_w = 100
    norm_weights = {k: v / total_w * 100 for k, v in weights.items()}

    stocks = all_data.get("stocks", {})
    all_metrics = {}

    for ticker, stock_data in stocks.items():
        all_metrics[ticker] = extract_metrics(stock_data)

    tickers = list(all_metrics.keys())

    # --- Dimension 1: Capital Efficiency ---
    roic_avgs = [all_metrics[t].get("roic_avg") for t in tickers]
    roe_avgs = [all_metrics[t].get("roe_avg") for t in tickers]
    roic_spreads = [all_metrics[t].get("roic_wacc_spread") for t in tickers]

    roic_pct = _percentile_rank(roic_avgs, higher_is_better=True)
    roe_pct = _percentile_rank(roe_avgs, higher_is_better=True)
    spread_pct = _percentile_rank(roic_spreads, higher_is_better=True)

    # --- Dimension 2: Cash Flow Quality ---
    fcf_yields = [all_metrics[t].get("fcf_yield") for t in tickers]
    fcf_ni = [all_metrics[t].get("fcf_to_net_income") for t in tickers]
    capex_ocf = [all_metrics[t].get("capex_to_ocf") for t in tickers]

    fcf_yield_pct = _percentile_rank(fcf_yields, higher_is_better=True)
    fcf_ni_pct = _percentile_rank(fcf_ni, higher_is_better=True)
    capex_pct = _percentile_rank(capex_ocf, higher_is_better=False)

    # --- Dimension 3: Balance Sheet Strength ---
    de_ratios = [all_metrics[t].get("debt_to_equity") for t in tickers]
    int_cov = [all_metrics[t].get("interest_coverage") for t in tickers]
    curr_ratio = [all_metrics[t].get("current_ratio") for t in tickers]

    de_pct = _percentile_rank(de_ratios, higher_is_better=False)
    int_cov_pct = _percentile_rank(int_cov, higher_is_better=True)
    curr_pct = _percentile_rank(curr_ratio, higher_is_better=True)

    # --- Dimension 4: Earnings Predictability ---
    eps_growth_counts = [all_metrics[t].get("eps_positive_growth_count") for t in tickers]
    rev_stds = [all_metrics[t].get("revenue_growth_std") for t in tickers]
    margin_slopes = [all_metrics[t].get("net_margin_slope") for t in tickers]

    eps_count_pct = _percentile_rank(eps_growth_counts, higher_is_better=True)
    rev_std_pct = _percentile_rank(rev_stds, higher_is_better=False)
    margin_slope_pct = _percentile_rank(margin_slopes, higher_is_better=True)

    # --- Dimension 5: Valuation Discipline ---
    fcf_yields_v = [all_metrics[t].get("fcf_yield") for t in tickers]
    ev_ebitda = [all_metrics[t].get("ev_ebitda") for t in tickers]
    pe_relative = [all_metrics[t].get("pe_relative") for t in tickers]

    fcf_yield_v_pct = _percentile_rank(fcf_yields_v, higher_is_better=True)
    ev_ebitda_pct = _percentile_rank(ev_ebitda, higher_is_better=False)
    pe_rel_pct = _percentile_rank(pe_relative, higher_is_better=False)

    # Build results
    results = []
    for i, ticker in enumerate(tickers):
        m = all_metrics[ticker]

        # Dimension scores (average of available sub-metrics)
        def dim_avg(scores_list):
            valid = [s for s in scores_list if s is not None]
            return round(sum(valid) / len(valid), 1) if valid else 50.0

        d1 = dim_avg([roic_pct[i], roe_pct[i], spread_pct[i]])
        d2 = dim_avg([fcf_yield_pct[i], fcf_ni_pct[i], capex_pct[i]])
        d3 = dim_avg([de_pct[i], int_cov_pct[i], curr_pct[i]])
        d4 = dim_avg([eps_count_pct[i], rev_std_pct[i], margin_slope_pct[i]])
        d5 = dim_avg([fcf_yield_v_pct[i], ev_ebitda_pct[i], pe_rel_pct[i]])

        composite = (
            d1 * norm_weights["w1"]
            + d2 * norm_weights["w2"]
            + d3 * norm_weights["w3"]
            + d4 * norm_weights["w4"]
            + d5 * norm_weights["w5"]
        ) / 100.0

        stock_info = stocks[ticker]
        results.append({
            "ticker": ticker,
            "name": stock_info.get("name", ticker),
            "sector": stock_info.get("sector", "Unknown"),
            "price": m.get("price"),
            "market_cap": m.get("market_cap"),
            "composite": round(composite, 1),
            "dimensions": {
                "capital_efficiency": d1,
                "cash_flow_quality": d2,
                "balance_sheet": d3,
                "earnings_predictability": d4,
                "valuation": d5,
            },
            "sub_scores": {
                "roic_avg_pct": _rd(roic_pct[i]),
                "roe_avg_pct": _rd(roe_pct[i]),
                "roic_spread_pct": _rd(spread_pct[i]),
                "fcf_yield_pct": _rd(fcf_yield_pct[i]),
                "fcf_ni_pct": _rd(fcf_ni_pct[i]),
                "capex_ocf_pct": _rd(capex_pct[i]),
                "debt_equity_pct": _rd(de_pct[i]),
                "interest_cov_pct": _rd(int_cov_pct[i]),
                "current_ratio_pct": _rd(curr_pct[i]),
                "eps_growth_pct": _rd(eps_count_pct[i]),
                "rev_std_pct": _rd(rev_std_pct[i]),
                "margin_slope_pct": _rd(margin_slope_pct[i]),
                "fcf_yield_v_pct": _rd(fcf_yield_v_pct[i]),
                "ev_ebitda_pct": _rd(ev_ebitda_pct[i]),
                "pe_relative_pct": _rd(pe_rel_pct[i]),
            },
        })

    # Sort by composite descending
    results.sort(key=lambda x: x["composite"], reverse=True)

    # Add rank
    for idx, r in enumerate(results):
        r["rank"] = idx + 1

    return results


def get_stock_detail(ticker: str, all_data: dict, all_scores: list[dict]) -> dict | None:
    """Get detailed data for a single stock."""
    stock_data = all_data.get("stocks", {}).get(ticker)
    if not stock_data:
        return None

    metrics = extract_metrics(stock_data)

    # Find this stock's score entry
    score_entry = None
    for s in all_scores:
        if s["ticker"] == ticker:
            score_entry = s
            break

    # Compute universe medians for radar chart
    dimension_keys = ["capital_efficiency", "cash_flow_quality", "balance_sheet", "earnings_predictability", "valuation"]
    medians = {}
    for dk in dimension_keys:
        vals = [s["dimensions"][dk] for s in all_scores if s["dimensions"][dk] is not None]
        if vals:
            medians[dk] = round(sorted(vals)[len(vals) // 2], 1)
        else:
            medians[dk] = 50.0

    # Build time series (reverse to chronological order)
    def _to_ts(series, label="value"):
        if not series:
            return []
        reversed_s = list(reversed(series))
        return [
            {"year": f"Y-{len(reversed_s) - 1 - i}", label: round(v * 100, 2) if v is not None else None}
            for i, v in enumerate(reversed_s)
        ]

    roe_ts = _to_ts(metrics.get("roe_series", []), "value")
    fcf_margin_ts = _to_ts(metrics.get("fcf_margin_series", []), "value")
    rev_growth_ts = _to_ts(metrics.get("revenue_growth_series", []), "value")

    # Compute 3yr ago comparison for metrics
    def _compare_3yr(series):
        if not series or len(series) < 4:
            return None
        current = series[0]
        past = series[3]
        if current is not None and past is not None:
            if past == 0:
                return "improved" if current > 0 else "unchanged"
            return "improved" if current > past else "worsened"
        return None

    raw_metrics = {
        "capital_efficiency": {
            "ROIC (10yr avg)": {
                "value": _fmt_pct(metrics.get("roic_avg")),
                "percentile": score_entry["sub_scores"]["roic_avg_pct"] if score_entry else None,
                "trend": _compare_3yr(metrics.get("roic_series", [])),
            },
            "ROE (10yr avg)": {
                "value": _fmt_pct(metrics.get("roe_avg")),
                "percentile": score_entry["sub_scores"]["roe_avg_pct"] if score_entry else None,
                "trend": _compare_3yr(metrics.get("roe_series", [])),
            },
            "ROIC-WACC Spread": {
                "value": _fmt_pct(metrics.get("roic_wacc_spread")),
                "percentile": score_entry["sub_scores"]["roic_spread_pct"] if score_entry else None,
                "trend": None,
            },
        },
        "cash_flow_quality": {
            "FCF Yield": {
                "value": _fmt_pct(metrics.get("fcf_yield")),
                "percentile": score_entry["sub_scores"]["fcf_yield_pct"] if score_entry else None,
                "trend": None,
            },
            "FCF / Net Income": {
                "value": _fmt_ratio(metrics.get("fcf_to_net_income")),
                "percentile": score_entry["sub_scores"]["fcf_ni_pct"] if score_entry else None,
                "trend": None,
            },
            "Capex / OCF": {
                "value": _fmt_pct(metrics.get("capex_to_ocf")),
                "percentile": score_entry["sub_scores"]["capex_ocf_pct"] if score_entry else None,
                "trend": None,
            },
        },
        "balance_sheet": {
            "Debt/Equity": {
                "value": _fmt_ratio(metrics.get("debt_to_equity")),
                "percentile": score_entry["sub_scores"]["debt_equity_pct"] if score_entry else None,
                "trend": None,
            },
            "Interest Coverage": {
                "value": _fmt_ratio(metrics.get("interest_coverage")),
                "percentile": score_entry["sub_scores"]["interest_cov_pct"] if score_entry else None,
                "trend": None,
            },
            "Current Ratio": {
                "value": _fmt_ratio(metrics.get("current_ratio")),
                "percentile": score_entry["sub_scores"]["current_ratio_pct"] if score_entry else None,
                "trend": None,
            },
        },
        "earnings_predictability": {
            "EPS Growth Years": {
                "value": f"{metrics.get('eps_positive_growth_count', 0)}/{metrics.get('eps_growth_years_total', 0)}",
                "percentile": score_entry["sub_scores"]["eps_growth_pct"] if score_entry else None,
                "trend": None,
            },
            "Revenue Growth StdDev": {
                "value": _fmt_pct(metrics.get("revenue_growth_std")),
                "percentile": score_entry["sub_scores"]["rev_std_pct"] if score_entry else None,
                "trend": None,
            },
            "Net Margin Trend": {
                "value": _fmt_slope(metrics.get("net_margin_slope")),
                "percentile": score_entry["sub_scores"]["margin_slope_pct"] if score_entry else None,
                "trend": _compare_3yr(metrics.get("net_margin_series", [])),
            },
        },
        "valuation": {
            "FCF Yield": {
                "value": _fmt_pct(metrics.get("fcf_yield")),
                "percentile": score_entry["sub_scores"]["fcf_yield_v_pct"] if score_entry else None,
                "trend": None,
            },
            "EV/EBITDA": {
                "value": _fmt_ratio(metrics.get("ev_ebitda")),
                "percentile": score_entry["sub_scores"]["ev_ebitda_pct"] if score_entry else None,
                "trend": None,
            },
            "P/E vs 5yr Avg": {
                "value": _fmt_ratio(metrics.get("pe_relative")),
                "percentile": score_entry["sub_scores"]["pe_relative_pct"] if score_entry else None,
                "trend": None,
            },
        },
    }

    return {
        "ticker": ticker,
        "name": stock_data.get("name", ticker),
        "sector": stock_data.get("sector", "Unknown"),
        "price": metrics.get("price"),
        "market_cap": metrics.get("market_cap"),
        "scores": score_entry,
        "medians": medians,
        "raw_metrics": raw_metrics,
        "time_series": {
            "roe": roe_ts,
            "fcf_margin": fcf_margin_ts,
            "revenue_growth": rev_growth_ts,
        },
    }


def _rd(val):
    """Round a value or return None."""
    return round(val, 1) if val is not None else None


def _fmt_pct(val):
    """Format as percentage string."""
    if val is None:
        return "N/A"
    return f"{val * 100:.1f}%"


def _fmt_ratio(val):
    """Format as ratio."""
    if val is None:
        return "N/A"
    return f"{val:.2f}"


def _fmt_slope(val):
    """Format slope value."""
    if val is None:
        return "N/A"
    sign = "+" if val >= 0 else ""
    return f"{sign}{val * 100:.2f}pp/yr"
