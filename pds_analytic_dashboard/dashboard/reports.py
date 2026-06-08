"""
Report generation module.
Creates text-based summary reports for the PDS analysis.
"""

import logging
from datetime import datetime
from data_processing.inefficiency import generate_insights
from data_processing.eda import get_processed_data, get_state_summary, get_time_series
from data_processing.correlation import get_key_correlations

logger = logging.getLogger(__name__)


def generate_text_report(state_filter=None, year_filter=None):
    """
    Generates a comprehensive multi-section text report.

    Args:
        state_filter (str, optional): Focus report on a specific state.
        year_filter (int, optional): Focus report on a specific year.

    Returns:
        str: Formatted text report.
    """
    df = get_processed_data()
    if df.empty:
        return "ERROR: No data available. Please run ingestion and preprocessing first."

    # Apply filters
    filtered = df.copy()
    if state_filter and 'state' in filtered.columns:
        filtered = filtered[filtered['state'] == state_filter]
    if year_filter and 'year' in filtered.columns:
        filtered = filtered[filtered['year'] == int(year_filter)]

    insights = generate_insights(filtered if not filtered.empty else df)
    correlations = get_key_correlations(df)
    state_summary = get_state_summary(df)

    report_lines = []
    sep = "=" * 70
    thin = "-" * 70

    report_lines.append(sep)
    report_lines.append("  PDS ANALYSIS DASHBOARD — SUMMARY REPORT")
    report_lines.append(f"  Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p IST')}")
    if state_filter:
        report_lines.append(f"  Filter: State = {state_filter}")
    if year_filter:
        report_lines.append(f"  Filter: Year = {year_filter}")
    report_lines.append(sep)

    # Section 1: Overall Performance
    report_lines.append("\n1. OVERALL PERFORMANCE")
    report_lines.append(thin)
    if 'avg_efficiency' in insights:
        report_lines.append(
            f"   Average Distribution Efficiency : {insights['avg_efficiency']}% "
            f"({insights.get('avg_efficiency_label', '')})"
        )

    if 'category_counts' in insights and insights['category_counts']:
        report_lines.append("\n   Regional Classification Breakdown:")
        for cat, count in insights['category_counts'].items():
            report_lines.append(f"     • {cat:<18}: {count} regions")

    # Section 2: Best & Worst Performers
    report_lines.append("\n2. PERFORMANCE RANKINGS")
    report_lines.append(thin)

    if insights.get('best_performing'):
        report_lines.append("   Top Performing States (by Distribution Efficiency):")
        for i, (state, eff) in enumerate(
            zip(insights['best_performing'], insights.get('best_eff_values', [])), 1
        ):
            bar = "█" * int(eff * 20)
            report_lines.append(f"     {i}. {state:<25} {bar} {eff:.4f}")

    if insights.get('most_inefficient'):
        report_lines.append("\n   Most Inefficient States:")
        for i, state in enumerate(insights['most_inefficient'], 1):
            report_lines.append(f"     {i}. {state}")

    # Section 3: Inequality
    report_lines.append("\n3. INEQUALITY ANALYSIS")
    report_lines.append(thin)
    if insights.get('inequality_states'):
        report_lines.append(
            "   States with HIGH poverty + LOW food distribution (at risk):"
        )
        for state in insights['inequality_states']:
            report_lines.append(f"     ⚠ {state}")
    else:
        report_lines.append("   No severe inequality cases detected in the current dataset.")

    # Section 4: Time Trends
    report_lines.append("\n4. TREND ANALYSIS")
    report_lines.append(thin)
    if 'trend_direction' in insights:
        report_lines.append(
            f"   Efficiency trend over time is {insights['trend_direction'].upper()}."
        )
    if 'trend_years' in insights:
        report_lines.append("   Year-wise Average Efficiency:")
        for yr, val in zip(insights.get('trend_years', []), insights.get('trend_values', [])):
            bar = "█" * int(val * 20)
            report_lines.append(f"     {yr}: {bar} {val:.4f}")

    # Section 5: Key Correlations
    report_lines.append("\n5. CORRELATION INSIGHTS")
    report_lines.append(thin)
    if correlations:
        for corr in correlations[:5]:
            report_lines.append(
                f"   {corr['pair']:<40} r = {corr['correlation']:>7.4f}"
                f"  [{corr['strength']} {corr['direction']}]"
            )
    else:
        report_lines.append("   Insufficient data for correlation analysis.")

    # Section 6: Recommendations
    report_lines.append("\n6. RECOMMENDATIONS")
    report_lines.append(thin)
    recs = _generate_recommendations(insights)
    for i, rec in enumerate(recs, 1):
        report_lines.append(f"   {i}. {rec}")

    report_lines.append(f"\n{sep}")
    report_lines.append("  END OF REPORT")
    report_lines.append(sep)

    return "\n".join(report_lines)


def _generate_recommendations(insights):
    """
    Generates actionable recommendations based on analysis insights.

    Args:
        insights (dict): Output from generate_insights().

    Returns:
        list[str]: Recommendations.
    """
    recs = []

    avg_eff = insights.get('avg_efficiency', 100)
    if avg_eff < 70:
        recs.append(
            "URGENT: Overall distribution efficiency is critically low. Investigate "
            "supply chain bottlenecks and leakages in PDS allocation."
        )
    elif avg_eff < 85:
        recs.append(
            "Moderate efficiency detected. Target underperforming states with "
            "capacity building and monitoring initiatives."
        )

    if insights.get('inequality_states'):
        recs.append(
            f"Priority allocation needed for {', '.join(insights['inequality_states'][:3])} "
            "— high poverty with low food distribution signals acute food insecurity risk."
        )

    category_counts = insights.get('category_counts', {})
    critical = category_counts.get('Critical', 0)
    if critical > 0:
        recs.append(
            f"{critical} region(s) classified as Critical. "
            "Immediate policy intervention and field audits recommended."
        )

    trend = insights.get('trend_direction', 'stable')
    if trend == 'declining':
        recs.append(
            "Declining efficiency trend detected. Review recent policy changes, "
            "procurement issues, or population shifts."
        )
    elif trend == 'improving':
        recs.append(
            "Efficiency is improving over time. Document best practices from "
            "top-performing states for replication."
        )

    if insights.get('best_performing'):
        recs.append(
            f"Study and replicate success models from {insights['best_performing'][0]} "
            f"(highest performing state)."
        )

    if not recs:
        recs.append("Continue monitoring and maintain current distribution standards.")

    return recs
