"""
Chart Generation Module using Matplotlib.
All charts are saved as PNG images and served via the media directory.
"""

import os
import logging
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend (no display needed)
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from django.conf import settings

logger = logging.getLogger(__name__)

# ─── Color palette ────────────────────────────────────────────────────────────
COLORS = {
    'primary': '#2563eb',
    'success': '#16a34a',
    'warning': '#ca8a04',
    'danger': '#dc2626',
    'info': '#0891b2',
    'purple': '#7c3aed',
    'gray': '#6b7280',
}

CATEGORY_COLORS = {
    'Efficient': '#16a34a',
    'Underperforming': '#ca8a04',
    'Critical': '#dc2626',
    'Unknown': '#6b7280',
}

# ─── Shared style setup ───────────────────────────────────────────────────────
plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'font.size': 10,
    'axes.titlesize': 13,
    'axes.labelsize': 11,
    'axes.titleweight': 'bold',
    'axes.spines.top': False,
    'axes.spines.right': False,
    'figure.facecolor': '#f8fafc',
    'axes.facecolor': '#ffffff',
    'axes.grid': True,
    'grid.color': '#e2e8f0',
    'grid.linewidth': 0.6,
    'xtick.labelsize': 9,
    'ytick.labelsize': 9,
})


def _save_chart(fig, filename):
    """
    Saves a matplotlib figure to the CHARTS_DIR and returns the relative URL.

    Args:
        fig: Matplotlib figure.
        filename (str): Output filename (without path).

    Returns:
        str: Relative URL path to the saved chart.
    """
    os.makedirs(settings.CHARTS_DIR, exist_ok=True)
    filepath = os.path.join(settings.CHARTS_DIR, filename)
    fig.savefig(filepath, dpi=120, bbox_inches='tight', facecolor=fig.get_facecolor())
    plt.close(fig)
    return f"/media/charts/{filename}"


def generate_state_bar_chart(df, metric='distribution_efficiency',
                              state_filter=None, year_filter=None):
    """
    Generates a bar chart comparing states by a given metric.

    Args:
        df (pd.DataFrame): Processed data.
        metric (str): Column to plot.
        state_filter (str, optional): Filter by specific state.
        year_filter (int, optional): Filter by specific year.

    Returns:
        str: URL of the saved chart image.
    """
    if df.empty or metric not in df.columns or 'state' not in df.columns:
        return None

    # Apply filters
    filtered = df.copy()
    if year_filter and 'year' in filtered.columns:
        filtered = filtered[filtered['year'] == int(year_filter)]
    if state_filter:
        filtered = filtered[filtered['state'] == state_filter]

    # Aggregate by state
    state_data = filtered.groupby('state')[metric].mean().dropna()
    state_data = state_data.sort_values(ascending=False).head(20)

    if state_data.empty:
        return None

    fig, ax = plt.subplots(figsize=(12, 5))
    colors = [
        COLORS['success'] if v >= 0.85 else
        COLORS['warning'] if v >= 0.65 else
        COLORS['danger']
        for v in state_data.values
    ] if metric == 'distribution_efficiency' else [COLORS['primary']] * len(state_data)

    bars = ax.bar(state_data.index, state_data.values, color=colors,
                  edgecolor='white', linewidth=0.8, width=0.7)

    # Value labels on bars
    for bar, val in zip(bars, state_data.values):
        label = f"{val:.2f}" if metric == 'distribution_efficiency' else f"{val:,.0f}"
        ax.text(bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.01 * max(state_data.values),
                label, ha='center', va='bottom', fontsize=8, color='#374151')

    metric_label = metric.replace('_', ' ').title()
    ax.set_title(f"State-wise {metric_label}", pad=12)
    ax.set_xlabel("State")
    ax.set_ylabel(metric_label)
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()

    return _save_chart(fig, f"state_bar_{metric}.png")


def generate_time_series_chart(df, metric='distribution_efficiency',
                                state_filter=None):
    """
    Generates a line chart showing trends over years.

    Args:
        df (pd.DataFrame): Processed data.
        metric (str): Column to plot over time.
        state_filter (str, optional): Filter by specific state.

    Returns:
        str: URL of the saved chart image.
    """
    if df.empty or 'year' not in df.columns or metric not in df.columns:
        return None

    filtered = df.copy()
    if state_filter:
        filtered = filtered[filtered['state'] == state_filter]

    ts = filtered.groupby('year')[metric].mean().dropna().sort_index()

    if ts.empty or len(ts) < 2:
        return None

    fig, ax = plt.subplots(figsize=(10, 4.5))

    # Draw shaded area + line
    ax.fill_between(ts.index, ts.values, alpha=0.15, color=COLORS['primary'])
    ax.plot(ts.index, ts.values, marker='o', color=COLORS['primary'],
            linewidth=2.5, markersize=7, zorder=5)

    # Data point annotations
    for x, y in zip(ts.index, ts.values):
        ax.annotate(f"{y:.3f}", (x, y), textcoords="offset points",
                    xytext=(0, 10), ha='center', fontsize=8, color='#374151')

    metric_label = metric.replace('_', ' ').title()
    title = f"Time-Series Trend: {metric_label}"
    if state_filter:
        title += f" — {state_filter}"
    ax.set_title(title, pad=12)
    ax.set_xlabel("Year")
    ax.set_ylabel(metric_label)
    ax.xaxis.set_major_locator(plt.MaxNLocator(integer=True))
    plt.tight_layout()

    suffix = f"_{state_filter.replace(' ', '_')}" if state_filter else ""
    return _save_chart(fig, f"time_series_{metric}{suffix}.png")


def generate_heatmap(df, state_filter=None, year_filter=None):
    """
    Generates a heatmap showing distribution efficiency by state vs year.

    Args:
        df (pd.DataFrame): Processed data.
        state_filter (str, optional): Unused but kept for API consistency.
        year_filter (int, optional): Unused here.

    Returns:
        str: URL of the saved chart image.
    """
    if df.empty or 'state' not in df.columns or 'year' not in df.columns \
            or 'distribution_efficiency' not in df.columns:
        return None

    pivot = df.pivot_table(
        values='distribution_efficiency',
        index='state',
        columns='year',
        aggfunc='mean'
    ).round(3)

    if pivot.empty:
        return None

    fig_h = max(5, len(pivot.index) * 0.4)
    fig_w = max(8, len(pivot.columns) * 0.8)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))

    cmap = matplotlib.colormaps.get_cmap('RdYlGn')
    im = ax.imshow(pivot.values, cmap=cmap, aspect='auto', vmin=0, vmax=1)

    ax.set_xticks(range(len(pivot.columns)))
    ax.set_xticklabels(pivot.columns, rotation=45, ha='right', fontsize=8)
    ax.set_yticks(range(len(pivot.index)))
    ax.set_yticklabels(pivot.index, fontsize=8)

    # Cell annotations
    for i in range(len(pivot.index)):
        for j in range(len(pivot.columns)):
            val = pivot.values[i, j]
            if not np.isnan(val):
                color = 'black' if 0.3 < val < 0.8 else 'white'
                ax.text(j, i, f"{val:.2f}", ha='center', va='center',
                        fontsize=7, color=color)

    plt.colorbar(im, ax=ax, label='Distribution Efficiency')
    ax.set_title("Regional Distribution Efficiency Heatmap (State × Year)", pad=12)
    ax.set_xlabel("Year")
    ax.set_ylabel("State")
    ax.grid(False)
    plt.tight_layout()

    return _save_chart(fig, "heatmap_efficiency.png")


def generate_correlation_heatmap(corr_matrix):
    """
    Generates a correlation matrix heatmap.

    Args:
        corr_matrix (pd.DataFrame): Correlation matrix.

    Returns:
        str: URL of the saved chart image.
    """
    if corr_matrix.empty:
        return None

    n = len(corr_matrix.columns)
    fig, ax = plt.subplots(figsize=(max(6, n * 1.1), max(5, n * 1.0)))

    cmap = matplotlib.colormaps.get_cmap('coolwarm')
    im = ax.imshow(corr_matrix.values, cmap=cmap, aspect='auto', vmin=-1, vmax=1)

    ax.set_xticks(range(n))
    ax.set_xticklabels(
        [c.replace('_', '\n') for c in corr_matrix.columns],
        rotation=45, ha='right', fontsize=8
    )
    ax.set_yticks(range(n))
    ax.set_yticklabels(corr_matrix.index, fontsize=8)

    for i in range(n):
        for j in range(n):
            val = corr_matrix.values[i, j]
            color = 'black' if abs(val) < 0.6 else 'white'
            ax.text(j, i, f"{val:.2f}", ha='center', va='center',
                    fontsize=8, color=color, fontweight='bold')

    plt.colorbar(im, ax=ax, label='Pearson Correlation')
    ax.set_title("Correlation Matrix — Key PDS Metrics", pad=12)
    ax.grid(False)
    plt.tight_layout()

    return _save_chart(fig, "correlation_heatmap.png")


def generate_scatter_plot(scatter_data):
    """
    Generates a scatter plot for two variables.

    Args:
        scatter_data (dict): Output from correlation.get_scatter_data().

    Returns:
        str: URL of the saved chart image.
    """
    x = scatter_data.get('x', [])
    y = scatter_data.get('y', [])
    labels = scatter_data.get('labels', [])
    x_col = scatter_data.get('x_col', 'x')
    y_col = scatter_data.get('y_col', 'y')

    if not x or not y:
        return None

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.scatter(x, y, color=COLORS['primary'], alpha=0.75, s=80, edgecolors='white', linewidth=0.5)

    # Annotate points with state labels if available
    if labels:
        for xi, yi, lbl in zip(x, y, labels):
            ax.annotate(lbl, (xi, yi), textcoords="offset points",
                        xytext=(4, 4), fontsize=7, color='#374151')

    # Trend line
    if len(x) >= 3:
        z = np.polyfit(x, y, 1)
        p = np.poly1d(z)
        x_sorted = sorted(x)
        ax.plot(x_sorted, p(x_sorted), color=COLORS['danger'],
                linewidth=1.5, linestyle='--', label='Trend')
        ax.legend()

    ax.set_xlabel(x_col.replace('_', ' ').title())
    ax.set_ylabel(y_col.replace('_', ' ').title())
    ax.set_title(f"{x_col.replace('_', ' ').title()} vs {y_col.replace('_', ' ').title()}")
    plt.tight_layout()

    filename = f"scatter_{x_col}_vs_{y_col}.png"
    return _save_chart(fig, filename)


def generate_efficiency_pie_chart(df):
    """
    Generates a pie chart showing the distribution of efficiency categories.

    Args:
        df (pd.DataFrame): Processed data with 'efficiency_category' column.

    Returns:
        str: URL of the saved chart image.
    """
    if df.empty or 'efficiency_category' not in df.columns:
        return None

    counts = df['efficiency_category'].value_counts()
    if counts.empty:
        return None

    colors = [CATEGORY_COLORS.get(cat, COLORS['gray']) for cat in counts.index]

    fig, ax = plt.subplots(figsize=(7, 5))
    wedges, texts, autotexts = ax.pie(
        counts.values,
        labels=counts.index,
        colors=colors,
        autopct='%1.1f%%',
        startangle=140,
        wedgeprops={'edgecolor': 'white', 'linewidth': 1.5}
    )

    for text in autotexts:
        text.set_fontsize(10)
        text.set_fontweight('bold')
        text.set_color('white')

    ax.set_title("Regional Efficiency Category Distribution", pad=12)
    plt.tight_layout()

    return _save_chart(fig, "efficiency_pie.png")


def generate_all_charts(df, corr_matrix=None, scatter_data=None,
                        state_filter=None, year_filter=None):
    """
    Orchestrates the generation of all charts.

    Args:
        df (pd.DataFrame): Processed data.
        corr_matrix (pd.DataFrame, optional): Correlation matrix.
        scatter_data (dict, optional): Scatter plot data.
        state_filter (str, optional): State filter.
        year_filter (int, optional): Year filter.

    Returns:
        dict: Chart URLs keyed by chart type.
    """
    charts = {}

    charts['bar_efficiency'] = generate_state_bar_chart(
        df, 'distribution_efficiency', state_filter, year_filter
    )
    charts['bar_allocation'] = generate_state_bar_chart(
        df, 'allocated', state_filter, year_filter
    )
    charts['time_series'] = generate_time_series_chart(
        df, 'distribution_efficiency', state_filter
    )
    charts['heatmap'] = generate_heatmap(df, state_filter, year_filter)
    charts['pie'] = generate_efficiency_pie_chart(df)

    if corr_matrix is not None and not corr_matrix.empty:
        charts['correlation'] = generate_correlation_heatmap(corr_matrix)

    if scatter_data:
        charts['scatter'] = generate_scatter_plot(scatter_data)

    # Remove None values
    charts = {k: v for k, v in charts.items() if v is not None}
    return charts
