import pandas as pd
import plotly.graph_objects as go

from .app_data import COVID_PHASES, FESTIVALS, MONTHS, METHODS, add_rolling

PALETTE = ['#7138C8', '#D946A6', '#00C781', '#087A50', '#D7193F', '#790D27']
TEXT, PANEL, BORDER, BG = '#F2F0F5', '#151515', '#292929', '#090909'
FONT = 'Montserrat, sans-serif'


def style_figure(fig):
    fig.update_layout(
        template='plotly_dark', paper_bgcolor=PANEL, plot_bgcolor=PANEL,
        font=dict(family=FONT, color=TEXT, size=13),
        title=dict(font=dict(family=FONT, size=16, color=TEXT)),
        hoverlabel=dict(bgcolor=BG, bordercolor=BORDER, font=dict(family=FONT, color=TEXT)),
        legend=dict(font=dict(color=TEXT)),
    )
    fig.update_xaxes(gridcolor=BORDER, linecolor=BORDER, zerolinecolor=BORDER)
    fig.update_yaxes(gridcolor=BORDER, linecolor=BORDER, zerolinecolor=BORDER)
    return fig


def _base_layout(fig, title, ylabel):
    fig.update_layout(
        title=title, yaxis_title=ylabel, hovermode='x unified',
        margin=dict(l=10, r=10, t=50, b=10), legend=dict(orientation='h', y=-0.15),
    )
    return style_figure(fig)


def add_festive_bands(fig, start, end):
    month_num = {m: i + 1 for i, m in enumerate(MONTHS)}
    for year in range(pd.Timestamp(start).year, pd.Timestamp(end).year + 1):
        for m in FESTIVALS:
            x0 = pd.Timestamp(year, month_num[m], 1)
            x1 = x0 + pd.offsets.MonthEnd(0)
            if x1 >= pd.Timestamp(start) and x0 <= pd.Timestamp(end):
                fig.add_vrect(x0=x0, x1=x1, fillcolor='#35165C', opacity=0.6, line_width=0)
    return fig


def trend_with_rolling(full, column, label, windows, start, end, festive=False):
    rolled = add_rolling(full, column, windows)
    view = rolled[(rolled['date'] >= pd.Timestamp(start)) & (rolled['date'] <= pd.Timestamp(end))]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=view['date'], y=view[column], name='Monthly', mode='lines+markers',
                             line=dict(color='rgba(242,240,245,0.55)', width=1.5), marker=dict(size=4)))
    for i, w in enumerate(windows):
        fig.add_trace(go.Scatter(x=view['date'], y=view[f'{w}-month average'], name=f'{w}-month average',
                                 mode='lines', line=dict(color=PALETTE[(i + 1) % len(PALETTE)], width=3)))
    if festive:
        add_festive_bands(fig, start, end)
    return _base_layout(fig, f'{label} with rolling averages', label)


def payment_mix_area(view):
    totals = view[list(METHODS.values())].sum(axis=1)
    fig = go.Figure()
    for i, (name, col) in enumerate(METHODS.items()):
        fig.add_trace(go.Scatter(x=view['date'], y=view[col] / totals * 100, name=name, stackgroup='one',
                                 mode='lines', line=dict(width=0.5, color=PALETTE[i % len(PALETTE)])))
    fig.update_yaxes(range=[0, 100])
    return _base_layout(fig, 'Share of transactions among the six methods shown', '% of transactions')


def method_lines(view, log_scale):
    fig = go.Figure()
    for i, (name, col) in enumerate(METHODS.items()):
        fig.add_trace(go.Scatter(x=view['date'], y=view[col], name=name, mode='lines',
                                 line=dict(color=PALETTE[i % len(PALETTE)], width=2.5)))
    if log_scale:
        fig.update_yaxes(type='log')
    return _base_layout(fig, 'Transaction volume by payment method', 'Lakh transactions')


def upi_share_line(view):
    fig = go.Figure(go.Scatter(x=view['date'], y=view['upi_share_of_retail_pct'], mode='lines',
                               line=dict(color='#00C781', width=3), fill='tozeroy', fillcolor='rgba(8,122,80,0.25)'))
    fig.update_yaxes(range=[0, 100])
    return _base_layout(fig, "UPI share of RBI 'Total - Retail' volume", '%')


def seasonal_bar(factors):
    vals = (factors.values - 1) * 100
    fest = [', '.join(FESTIVALS.get(m, [])) or 'No listed festival' for m in factors.index]
    fig = go.Figure(go.Bar(x=factors.index, y=vals, marker_color=['#00C781' if v >= 0 else '#D7193F' for v in vals],
                           marker_line_color=['#D946A6' if m in FESTIVALS else 'rgba(0,0,0,0)' for m in factors.index],
                           marker_line_width=2.5, customdata=fest,
                           hovertemplate='%{x}: %{y:+.1f}% vs trend<br>%{customdata}<extra></extra>'))
    fig.update_layout(title='Seasonal effect on UPI daily volume (relative to trend)', yaxis_title='% above / below trend',
                      margin=dict(l=10, r=10, t=50, b=10))
    return style_figure(fig)


def year_overlay_chart(overlay, indexed):
    fig = go.Figure()
    for i, (year, g) in enumerate(overlay.groupby('year')):
        g = g.sort_values('month')
        fig.add_trace(go.Scatter(x=g['month_name'], y=g['value'], name=str(year), mode='lines+markers',
                                 line=dict(color=PALETTE[i % len(PALETTE)], width=2.5)))
    fig.update_xaxes(categoryorder='array', categoryarray=MONTHS)
    ylabel = 'Index (January = 100)' if indexed else 'Lakh transactions per day'
    return _base_layout(fig, 'Same months across years', ylabel)


def yoy_heatmap(pivot):
    fig = go.Figure(go.Heatmap(z=pivot.values, x=MONTHS, y=[str(y) for y in pivot.index], colorscale=[[0, '#35165C'], [0.5, '#7138C8'], [1, '#D946A6']],
                               colorbar=dict(title='% YoY'), hovertemplate='%{y} %{x}: %{z:.1f}%<extra></extra>'))
    fig.update_layout(title='Year-over-year growth by month', margin=dict(l=10, r=10, t=50, b=10))
    fig.update_yaxes(autorange='reversed')
    return style_figure(fig)


def forecast_chart(full, forecast, title, split_date=None):
    hist = full[full['date'] >= pd.Timestamp('2024-06-01')]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hist['date'], y=hist['upi_volume_lakh'], name='Actual (RBI)', mode='lines+markers',
                             line=dict(color='#F2F0F5', width=3), marker=dict(size=4)))
    fig.add_trace(go.Scatter(x=forecast['date'], y=forecast['upper_95'], mode='lines', line=dict(width=0), showlegend=False, hoverinfo='skip'))
    fig.add_trace(go.Scatter(x=forecast['date'], y=forecast['lower_95'], mode='lines', line=dict(width=0), fill='tonexty',
                             fillcolor='rgba(217,70,166,0.2)', name='95% interval', hoverinfo='skip'))
    fig.add_trace(go.Scatter(x=forecast['date'], y=forecast['forecast'], name='Forecast', mode='lines+markers',
                             line=dict(color='#D946A6', width=3, dash='dash'), marker=dict(size=4)))
    if split_date is not None:
        fig.add_vline(x=pd.Timestamp(split_date).timestamp() * 1000, line_dash='dot', line_color='rgba(242,240,245,0.5)')
    return _base_layout(fig, title, 'Lakh transactions')


PHASE_FILL = {'Pre-COVID': 'rgba(242,240,245,0.06)', 'Lockdown': 'rgba(215,25,63,0.22)',
              'Recovery': 'rgba(113,56,200,0.18)', 'Post-COVID': 'rgba(0,199,129,0.08)'}


def covid_chart(full, facts):
    fig = go.Figure(go.Scatter(x=full['date'], y=full['upi_volume_lakh'], name='UPI volume', mode='lines',
                               line=dict(color='#F2F0F5', width=2.5)))
    last = full['date'].max()
    for name, a, b in COVID_PHASES:
        x1 = min(pd.Timestamp(b) + pd.offsets.MonthEnd(0), last)
        fig.add_vrect(x0=pd.Timestamp(a), x1=x1, fillcolor=PHASE_FILL[name], line_width=0)
        fig.add_trace(go.Scatter(x=[None], y=[None], mode='markers', name=name,
                                 marker=dict(symbol='square', size=12, color=PHASE_FILL[name].replace('0.06', '0.3').replace('0.08', '0.3'))))
    fig.add_trace(go.Scatter(x=[facts['trough_date']], y=[facts['trough']], mode='markers', name='Lockdown low',
                             marker=dict(color='#D7193F', size=11)))
    fig.add_trace(go.Scatter(x=[facts['recovered_date']], y=[full.set_index('date').loc[facts['recovered_date'], 'upi_volume_lakh']],
                             mode='markers', name='Back above pre-COVID peak', marker=dict(color='#00C781', size=11)))
    fig.update_yaxes(type='log', dtick=1)
    return _base_layout(fig, 'UPI volume through the COVID phases (log scale)', 'Lakh transactions')


def covid_zoom_chart(full):
    z = full[(full['date'] >= '2019-11-01') & (full['date'] <= '2020-12-01')]
    colors = ['#D7193F' if (v is not None and v < 0) else '#00C781' for v in z['upi_growth_rate'].fillna(0)]
    fig = go.Figure(go.Bar(x=z['date'], y=z['upi_growth_rate'], marker_color=colors,
                           hovertemplate='%{x|%b %Y}: %{y:+.1f}%<extra></extra>'))
    fig.update_layout(title='Month-on-month change, Nov 2019 to Dec 2020', yaxis_title='% vs previous month',
                      margin=dict(l=10, r=10, t=50, b=10))
    return style_figure(fig)


def methods_indexed_chart(indexed):
    fig = go.Figure()
    for i, (name, series) in enumerate(indexed.items()):
        fig.add_trace(go.Scatter(x=series.index, y=series.values, name=name, mode='lines',
                                 line=dict(color=PALETTE[i % len(PALETTE)], width=3 if name == 'UPI' else 2),
                                 hovertemplate=name + ' %{x|%b %Y}: %{y:.0f}<extra></extra>'))
    fig.add_vrect(x0=pd.Timestamp('2020-03-01'), x1=pd.Timestamp('2020-05-31'), fillcolor='rgba(215,25,63,0.22)', line_width=0)
    fig.add_hline(y=100, line_dash='dot', line_color='rgba(242,240,245,0.5)')
    fig.update_yaxes(type='log', tickvals=[25, 50, 100, 200, 400, 800], ticktext=['25', '50', '100', '200', '400', '800'])
    return _base_layout(fig, 'All methods, indexed to Feb 2020 = 100 (log scale)', 'Index (Feb 2020 = 100)')


def method_drop_bar(table):
    t = table.sort_values('Drop vs pre-COVID peak (%)')
    fig = go.Figure(go.Bar(x=t['Drop vs pre-COVID peak (%)'], y=t['Method'], orientation='h',
                           marker_color=['#00C781' if m == 'UPI' else '#D7193F' for m in t['Method']],
                           text=[f'{v:.1f}%' for v in t['Drop vs pre-COVID peak (%)']], textposition='outside',
                           hovertemplate='%{y}: %{x:.1f}%<extra></extra>'))
    fig.update_layout(title='Lockdown drop by method', xaxis_title='% below pre-COVID peak',
                      margin=dict(l=10, r=10, t=50, b=10), showlegend=False)
    fig.update_xaxes(range=[min(t['Drop vs pre-COVID peak (%)']) * 1.3, 2])
    return style_figure(fig)


def anomaly_chart(d, column, label):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=d['date'], y=d['expected'], name='Expected (trend + season)', mode='lines',
                             line=dict(color='rgba(242,240,245,0.45)', width=2, dash='dot')))
    fig.add_trace(go.Scatter(x=d['date'], y=d[column], name='Actual', mode='lines', line=dict(color='#7138C8', width=2.5)))
    for status, color, size in [('Watch', '#D946A6', 10), ('Anomaly', '#D7193F', 14)]:
        p = d[d['status'] == status]
        fig.add_trace(go.Scatter(x=p['date'], y=p[column], mode='markers', name=status,
                                 marker=dict(color=color, size=size, line=dict(color='#F2F0F5', width=1)),
                                 customdata=p[['gap_pct', 'z_score']].values,
                                 hovertemplate='%{x|%b %Y}<br>Gap: %{customdata[0]:+.1f}%<br>Z: %{customdata[1]:.2f}<extra></extra>'))
    m = d[d['ml_flag'] & (d['status'] == 'Normal')]
    fig.add_trace(go.Scatter(x=m['date'], y=m[column], mode='markers', name='Isolation Forest only',
                             marker=dict(color='rgba(0,0,0,0)', size=13, line=dict(color='#00C781', width=2))))
    fig.update_yaxes(type='log', dtick=1)
    return _base_layout(fig, f'{label}: actual vs expected', label)


def anomaly_z_chart(d):
    colors = ['#D7193F' if s == 'Anomaly' else '#D946A6' if s == 'Watch' else '#292929' for s in d['status']]
    fig = go.Figure(go.Bar(x=d['date'], y=d['z_score'], marker_color=colors,
                           hovertemplate='%{x|%b %Y}: z = %{y:.2f}<extra></extra>'))
    for y in (3, -3):
        fig.add_hline(y=y, line_dash='dash', line_color='rgba(215,25,63,0.7)')
    for y in (2.5, -2.5):
        fig.add_hline(y=y, line_dash='dot', line_color='rgba(217,70,166,0.6)')
    fig.update_layout(title='How unusual each month was (z-score)', yaxis_title='Standard deviations from normal',
                      margin=dict(l=10, r=10, t=50, b=10), showlegend=False)
    return style_figure(fig)


CATEGORY_COLORS = {'P2P': '#7138C8', 'Retail': '#00C781', 'Utility': '#D946A6'}


def _norm(name):
    import re
    return re.sub(r'[^a-z]', '', str(name).lower().replace('&', 'and'))


def match_states(names, geo_names):
    lookup = {_norm(g): g for g in geo_names}
    out = {}
    for n in names:
        k = _norm(n)
        hit = (lookup.get(k)
               or next((g for gk, g in lookup.items() if gk.startswith(k) or k.startswith(gk)), None)
               or next((g for gk, g in lookup.items() if k in gk or gk in k), None))
        if hit:
            out[n] = hit
    return out


def state_map(df, value, label, geojson):
    geo_names = [f['properties']['ST_NM'] for f in geojson['features']]
    mapping = match_states(df['state'], geo_names)
    d = df.assign(geo=df['state'].map(mapping)).dropna(subset=['geo'])
    fig = go.Figure(go.Choropleth(geojson=geojson, featureidkey='properties.ST_NM', locations=d['geo'], z=d[value],
                                  colorscale=[[0, '#35165C'], [0.5, '#7138C8'], [1, '#D946A6']],
                                  marker_line_color='#090909', marker_line_width=0.6, customdata=d['state'],
                                  colorbar=dict(title=label, tickfont=dict(color=TEXT)),
                                  hovertemplate='%{customdata}: %{z:,.0f}<extra></extra>'))
    fig.update_geos(fitbounds='locations', visible=False, bgcolor=PANEL)
    fig.update_layout(height=620, margin=dict(l=0, r=0, t=40, b=0), title=f'{label} by state')
    return style_figure(fig)


def state_rank_bar(df, value, label, top=12):
    d = df.nlargest(top, value).sort_values(value)
    fig = go.Figure(go.Bar(x=d[value], y=d['state'], orientation='h', marker_color='#7138C8',
                           hovertemplate='%{y}: %{x:,.0f}<extra></extra>'))
    fig.update_layout(title=f'Top {top} states: {label}', margin=dict(l=10, r=10, t=50, b=10), height=520)
    return style_figure(fig)


def category_area(country):
    p = country.pivot_table(index='period', columns='category', values='count', aggfunc='sum').sort_index()
    share = p.div(p.sum(axis=1), axis=0) * 100
    fig = go.Figure()
    for c in share.columns:
        fig.add_trace(go.Scatter(x=share.index, y=share[c], name=c, stackgroup='one', mode='lines',
                                 line=dict(color=CATEGORY_COLORS.get(c, '#F2F0F5'), width=1),
                                 hovertemplate=c + ' %{x}: %{y:.1f}%<extra></extra>'))
    return _base_layout(fig, 'PhonePe transaction mix by type (share of count)', '% of transactions')


def state_category_bar(state_cat, period, states):
    d = state_cat[(state_cat['period'] == period) & state_cat['state'].isin(states)]
    p = d.pivot_table(index='state', columns='category', values='count', aggfunc='sum')
    p = p.div(p.sum(axis=1), axis=0).mul(100).sort_values('Retail') if 'Retail' in p else p
    fig = go.Figure()
    for c in p.columns:
        fig.add_trace(go.Bar(y=p.index, x=p[c], name=c, orientation='h', marker_color=CATEGORY_COLORS.get(c, '#F2F0F5'),
                             hovertemplate='%{y} ' + c + ': %{x:.1f}%<extra></extra>'))
    fig.update_layout(barmode='stack', title=f'Transaction type mix, top states ({period})', xaxis_title='% of transactions',
                      margin=dict(l=10, r=10, t=50, b=10), height=520)
    return style_figure(fig)


def crosscheck_chart(m):
    fig = go.Figure()
    fig.add_trace(go.Bar(x=m['period'], y=m['rbi_upi_lakh'], name='RBI: all UPI', marker_color='#35165C'))
    fig.add_trace(go.Bar(x=m['period'], y=m['phonepe_lakh'], name='PhonePe: all transactions', marker_color='#7138C8'))
    fig.add_trace(go.Scatter(x=m['period'], y=m['phonepe_share_pct'], name='PhonePe as % of RBI UPI', yaxis='y2',
                             mode='lines+markers', line=dict(color='#00C781', width=2.5)))
    fig.update_layout(barmode='overlay', title='PhonePe vs RBI, by quarter', yaxis_title='Lakh transactions',
                      yaxis2=dict(overlaying='y', side='right', title='%', range=[0, 100], showgrid=False),
                      margin=dict(l=10, r=10, t=50, b=10))
    return style_figure(fig)
