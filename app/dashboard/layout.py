
import os
from dash import dcc, html
import dash_bootstrap_components as dbc
from dash_extensions import WebSocket
import plotly.graph_objects as go
from datetime import datetime
from typing import Dict, List

# =============================================================================
# CONFIGURATION
# =============================================================================

# WebSocket URL (Point to FastAPI)
WS_URL = "ws://localhost:8000/ws/signals"

# =============================================================================
# STYLES
# =============================================================================

COLORS = {
    "bg_dark": "#0a0a0f",
    "bg_card": "#12121a",
    "bg_table_header": "#1a1a2e",
    "bg_table_row": "#0f0f18",
    "bg_table_row_alt": "#14141f",
    "border": "#2a2a3a",
    "text_primary": "#ffffff",
    "text_secondary": "#8888aa",
    "accent_green": "#00ff88",
    "accent_red": "#ff4466",
    "accent_yellow": "#ffcc00",
    "accent_blue": "#00aaff",
    "accent_purple": "#aa66ff",
    "accent_orange": "#ff8844",
}

CARD_STYLE = {
    "backgroundColor": COLORS["bg_card"],
    "borderRadius": "12px",
    "border": f"1px solid {COLORS['border']}",
    "padding": "20px",
    "marginBottom": "16px",
}

TABLE_HEADER_STYLE = {
    "backgroundColor": COLORS["bg_table_header"],
    "padding": "12px 8px",
    "textAlign": "left",
    "color": COLORS["text_secondary"],
    "fontSize": "11px",
    "textTransform": "uppercase",
    "letterSpacing": "0.5px",
    "fontWeight": "600",
    "borderBottom": f"2px solid {COLORS['border']}",
}

TABLE_CELL_STYLE = {
    "padding": "10px 8px",
    "fontSize": "12px",
    "borderBottom": f"1px solid {COLORS['border']}",
}

# =============================================================================
# TABLE CONFIGURATION
# =============================================================================

PATTERNS_COLS = [
    {"header": "Time", "field": "timestamp", "format": "time"},
    {"header": "Instrument", "field": "instrument_key", "bold": True, "truncate": 12},
    {"header": "Pattern", "field": "pattern", "format": "pattern"},
    {"header": "Signal", "field": "signal", "format": "signal"},
    {"header": "OI Δ", "field": "oi_change", "format": "int"},
]

PANIC_COLS = [
    {"header": "Time", "field": "timestamp", "format": "time"},
    {"header": "Instrument", "field": "instrument_key", "bold": True, "truncate": 12},
    {"header": "Signal", "field": "signal", "format": "signal"},
    {"header": "Price %", "field": "price_change_pct", "format": "percent"},
    {"header": "OI Δ", "field": "oi_change", "format": "int"},
]

IMBALANCE_COLS = [
    {"header": "Time", "field": "timestamp", "format": "time"},
    {"header": "Instrument", "field": "instrument_key", "bold": True, "truncate": 12},
    {"header": "TBQ", "field": "tbq", "format": "int"},
    {"header": "TSQ", "field": "tsq", "format": "int"},
    {"header": "Ratio", "field": "imbalance_ratio", "format": "ratio"},
    {"header": "Signal", "field": "signal", "format": "signal"},
]

GREEKS_COLS = [
    {"header": "Time", "field": "timestamp", "format": "time"},
    {"header": "Instrument", "field": "instrument_key", "bold": True, "truncate": 12},
    {"header": "Score", "field": "momentum_score", "format": "score"},
    {"header": "Type", "field": "momentum_type", "truncate": 15},
    {"header": "Signal", "field": "signal", "format": "signal"},
]

WHALE_COLS = [
    {"header": "Time", "field": "timestamp", "format": "time"},
    {"header": "Instrument", "field": "instrument_key", "bold": True, "truncate": 12},
    {"header": "Whale", "field": "whale_type", "format": "whale"},
    {"header": "Alert", "field": "alert_type"},
    {"header": "Value", "field": "alert_value", "format": "int"},
]

SENTIMENT_COLS = [
    {"header": "Time", "field": "timestamp", "format": "time"},
    {"header": "Instrument", "field": "instrument_key", "bold": True, "truncate": 12},
    {"header": "Sentiment", "field": "sentiment", "format": "sentiment"},
    {"header": "Score", "field": "sentiment_score", "format": "score"},
    {"header": "Regime", "field": "market_regime", "truncate": 18},
]

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_sentiment_color(score: float) -> str:
    if score >= 60: return COLORS["accent_green"]
    elif score >= 20: return "#66ff99"
    elif score <= -60: return COLORS["accent_red"]
    elif score <= -20: return "#ff6688"
    return COLORS["accent_yellow"]

def get_pattern_color(pattern: str) -> str:
    pattern_colors = {
        "Long Buildup": COLORS["accent_green"],
        "Short Covering": COLORS["accent_green"],
        "Panic (Short Covering)": COLORS["accent_green"],
        "Short Buildup": COLORS["accent_red"],
        "Long Unwinding": COLORS["accent_red"],
        "Neutral": COLORS["accent_yellow"],
        "Low Volume": COLORS["text_secondary"],
    }
    return pattern_colors.get(pattern, COLORS["text_secondary"])

def get_signal_color(signal: str) -> str:
    signal = str(signal)
    if any(x in signal for x in ["Bullish", "BUY", "🚀", "🔥"]):
        return COLORS["accent_green"]
    elif any(x in signal for x in ["Bearish", "SELL"]):
        return COLORS["accent_red"]
    return COLORS["text_secondary"]

def format_timestamp(ts) -> str:
    if isinstance(ts, str):
        try:
            dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
            return dt.strftime('%H:%M:%S')
        except:
            return ts[:8] if len(ts) >= 8 else ts
    return str(ts)[:8]

def format_number(val, decimals=2) -> str:
    if val is None: return "-"
    try:
        num = float(val)
        if decimals == 0:
            return f"{int(num):+,}" if num != 0 else "0"
        return f"{num:+,.{decimals}f}" if num != 0 else f"{num:.{decimals}f}"
    except:
        return str(val)

def split_and_filter_data(data: List[Dict], limit: int = 10):
    """Split data into Calls and Puts, filtering for unique instruments."""
    calls = []
    puts = []
    seen_ce = set()
    seen_pe = set()
    
    for row in data:
        key = str(row.get('instrument_key', ''))
        if '_CE' in key or ('CE' in key and 'PE' not in key):
            if key not in seen_ce and len(calls) < limit:
                seen_ce.add(key)
                calls.append(row)
        elif '_PE' in key or ('PE' in key and 'CE' not in key):
            if key not in seen_pe and len(puts) < limit:
                seen_pe.add(key)
                puts.append(row)
    return calls, puts

def create_table(data: List[Dict], columns: List[Dict], empty_msg: str = "No data") -> html.Div:
    """Generic table creator."""
    if not data:
        return html.Div(empty_msg, style={
            "color": COLORS["text_secondary"], 
            "padding": "20px", 
            "textAlign": "center"
        })
    
    headers = [col["header"] for col in columns]
    rows = []
    for i, row in enumerate(data[:10]):
        bg_color = COLORS["bg_table_row"] if i % 2 == 0 else COLORS["bg_table_row_alt"]
        cells = []
        for col in columns:
            value = row.get(col["field"], "-")
            style = {**TABLE_CELL_STYLE}
            
            if col.get("format") == "time":
                value = format_timestamp(value)
                style["color"] = COLORS["text_secondary"]
            elif col.get("format") == "number":
                value = format_number(value, col.get("decimals", 2))
                style["textAlign"] = "right"
            elif col.get("format") == "int":
                value = format_number(value, 0)
                style["textAlign"] = "right"
            elif col.get("format") == "pattern":
                style["color"] = get_pattern_color(str(value))
            elif col.get("format") == "signal":
                style["color"] = get_signal_color(str(value))
            elif col.get("format") == "sentiment":
                style["color"] = get_sentiment_color(float(row.get("sentiment_score", 0)))
            elif col.get("format") == "score":
                score = float(value) if value else 0
                style["color"] = COLORS["accent_green"] if score > 65 else COLORS["accent_red"] if score < 35 else COLORS["accent_yellow"]
                style["fontWeight"] = "bold"
                style["textAlign"] = "center"
            elif col.get("format") == "ratio":
                ratio = float(value) if value else 0
                style["color"] = COLORS["accent_green"] if ratio > 0.2 else COLORS["accent_red"] if ratio < -0.2 else COLORS["text_secondary"]
                style["fontWeight"] = "bold"
                style["textAlign"] = "right"
                value = f"{ratio:+.3f}"
            elif col.get("format") == "currency":
                value = f"₹{float(value):,.2f}" if value else "-"
            elif col.get("format") == "percent":
                value = f"{float(value):+.2f}%" if value else "-"
                style["color"] = COLORS["accent_green"] if float(row.get(col["field"], 0) or 0) > 0 else COLORS["accent_red"]
            elif col.get("format") == "whale":
                whale_type = str(value)
                icon = "🐋" if "Mega" in whale_type else "🐳" if "Large" in whale_type else "🐬"
                value = f"{icon} {whale_type}"
                style["color"] = COLORS["accent_blue"]
            
            if col.get("bold"): style["fontWeight"] = "bold"
            if col.get("truncate"): value = str(value)[:col["truncate"]]
            
            cells.append(html.Td(value, style=style))
        rows.append(html.Tr(cells, style={"backgroundColor": bg_color}))
    
    return html.Table([
        html.Thead(html.Tr([html.Th(h, style=TABLE_HEADER_STYLE) for h in headers])),
        html.Tbody(rows)
    ], style={"width": "100%", "borderCollapse": "collapse"})

def create_sentiment_gauge(score: float, sentiment: str) -> go.Figure:
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={'text': sentiment, 'font': {'size': 14, 'color': COLORS["text_primary"]}},
        number={'font': {'size': 32, 'color': get_sentiment_color(score)}},
        gauge={
            'axis': {'range': [-100, 100], 'tickcolor': COLORS["text_secondary"]},
            'bar': {'color': get_sentiment_color(score)},
            'bgcolor': COLORS["bg_dark"],
            'borderwidth': 0,
            'steps': [
                {'range': [-100, -60], 'color': 'rgba(255,68,102,0.3)'},
                {'range': [-60, -20], 'color': 'rgba(255,102,136,0.2)'},
                {'range': [-20, 20], 'color': 'rgba(255,204,0,0.2)'},
                {'range': [20, 60], 'color': 'rgba(102,255,153,0.2)'},
                {'range': [60, 100], 'color': 'rgba(0,255,136,0.3)'},
            ],
        }
    ))
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font={'color': COLORS["text_primary"]},
        height=180,
        margin=dict(l=20, r=20, t=30, b=10)
    )
    return fig

def create_call_put_chart(data: Dict[str, List[Dict]]) -> go.Figure:
    metrics = ['Patterns', 'Panic', 'Imbalance', 'Greeks', 'Whale']
    call_counts = []
    put_counts = []

    def is_buy_signal(signal_str: str) -> bool:
        signal = str(signal_str).upper()
        return any(x in signal for x in ['BULLISH', 'BUY', 'STRONG BUY', '🚀', '🔥'])

    def count_signals(data_list: List[Dict], limit: int = 20) -> tuple:
        ce_keys = set()
        pe_keys = set()
        latest_data = data_list[:limit] if data_list else []
        for item in latest_data:
            key = str(item.get('instrument_key', ''))
            signal = item.get('signal', '')
            if is_buy_signal(signal):
                if '_CE' in key or ('CE' in key and 'PE' not in key): ce_keys.add(key)
                elif '_PE' in key or ('PE' in key and 'CE' not in key): pe_keys.add(key)
        return len(ce_keys), len(pe_keys)

    for key in ['patterns', 'panic', 'imbalance', 'greeks', 'whales']:
        ce, pe = count_signals(data.get(key, []), limit=20)
        call_counts.append(ce)
        put_counts.append(pe)

    fig = go.Figure(data=[
        go.Bar(name='Calls (CE)', x=metrics, y=call_counts, marker_color=COLORS["accent_green"], text=call_counts, textposition='outside'),
        go.Bar(name='Puts (PE)', x=metrics, y=put_counts, marker_color=COLORS["accent_red"], text=put_counts, textposition='outside')
    ])
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font={'color': COLORS["text_primary"], 'size': 10},
        height=180,
        margin=dict(l=20, r=20, t=10, b=40),
        xaxis={'tickfont': {'size': 10}, 'fixedrange': True, 'showgrid': False},
        yaxis={'showgrid': True, 'gridcolor': COLORS["border"], 'fixedrange': True, 'title': 'Unique Instruments'},
        barmode='group', bargap=0.15, bargroupgap=0.1,
        legend={'orientation': 'h', 'yanchor': 'bottom', 'y': 1.02, 'xanchor': 'right', 'x': 1},
        autosize=True
    )
    return fig

def create_split_section(title: str, icon: str, base_id: str, color: str = None):
    return html.Div([
        html.Div([
            html.Span(icon, style={"fontSize": "18px", "marginRight": "10px"}),
            html.H3(title, style={"color": color or COLORS["text_primary"], "margin": "0", "fontSize": "14px", "fontWeight": "600"}),
            html.Div(id=f"{base_id}-count", style={"marginLeft": "auto", "backgroundColor": COLORS["bg_dark"], "padding": "4px 10px", "borderRadius": "12px", "fontSize": "11px", "color": COLORS["text_secondary"]})
        ], style={"display": "flex", "alignItems": "center", "marginBottom": "16px", "paddingBottom": "12px", "borderBottom": f"1px solid {COLORS['border']}"}),
        html.Div([
            html.Div([
                html.Div("CALLS (CE)", style={"color": COLORS["accent_green"], "fontSize": "12px", "fontWeight": "bold", "marginBottom": "8px", "textAlign": "center", "borderBottom": f"1px solid {COLORS['accent_green']}", "paddingBottom": "4px"}),
                html.Div(id=f"{base_id}-table-ce")
            ], style={"flex": "1", "marginRight": "12px"}),
            html.Div([
                html.Div("PUTS (PE)", style={"color": COLORS["accent_red"], "fontSize": "12px", "fontWeight": "bold", "marginBottom": "8px", "textAlign": "center", "borderBottom": f"1px solid {COLORS['accent_red']}", "paddingBottom": "4px"}),
                html.Div(id=f"{base_id}-table-pe")
            ], style={"flex": "1"})
        ], style={"display": "flex"})
    ], style={**CARD_STYLE, "minHeight": "300px"})

# =============================================================================
# LAYOUT CREATION
# =============================================================================

def create_layout():
    return html.Div([
        # WebSocket Connection
        WebSocket(id="ws", url=WS_URL),
        
        # Data Store
        dcc.Store(id='metrics-store', data={}),
        dcc.Interval(id='init-interval', interval=1000, n_intervals=0, max_intervals=1),
        
        # Header
        html.Div([
            html.Div([
                html.H1("🐋 WHALE HUNTER", style={"margin": "0", "fontSize": "24px", "fontWeight": "bold"}),
                html.Span("Real-time • WebSocket", style={"color": COLORS["text_secondary"], "fontSize": "12px", "marginLeft": "12px"})
            ], style={"display": "flex", "alignItems": "baseline"}),

            html.Div([
                html.Button("⚙️ Settings", id="settings-btn", n_clicks=0, style={"backgroundColor": COLORS["bg_dark"], "color": COLORS["text_primary"], "border": f"1px solid {COLORS['border']}", "borderRadius": "6px", "padding": "6px 12px", "fontSize": "12px", "cursor": "pointer", "marginRight": "16px"}),
                html.Div(id="ws-status", children=[
                    html.Span("●", style={"color": COLORS["accent_yellow"], "marginRight": "6px"}),
                    html.Span("Connecting...", style={"fontSize": "12px"})
                ]),
                html.Div(id="last-update", style={"color": COLORS["text_secondary"], "fontSize": "11px", "marginLeft": "16px"})
            ], style={"display": "flex", "alignItems": "center"})
        ], style={"display": "flex", "justifyContent": "space-between", "alignItems": "center", "padding": "16px 20px", "backgroundColor": COLORS["bg_card"], "borderBottom": f"1px solid {COLORS['border']}", "position": "sticky", "top": "0", "zIndex": "100"}),

        # Settings Panel
        html.Div(id="settings-panel", children=[
            html.Div([
                html.Div([
                    html.H3("🔐 Token Generation", style={"fontSize": "14px", "marginBottom": "12px", "color": COLORS["accent_blue"]}),
                    html.Div([
                        html.Div([
                            html.Label("API Key:", style={"fontSize": "11px", "color": COLORS["text_secondary"], "marginBottom": "4px"}),
                            dcc.Input(id="api-key-input", type="text", placeholder="Enter Upstox API Key", style={"width": "100%", "padding": "8px", "backgroundColor": COLORS["bg_dark"], "border": f"1px solid {COLORS['border']}", "borderRadius": "4px", "color": COLORS["text_primary"], "fontSize": "12px"})
                        ], style={"marginBottom": "10px"}),
                        html.Div([
                            html.Label("API Secret:", style={"fontSize": "11px", "color": COLORS["text_secondary"], "marginBottom": "4px"}),
                            dcc.Input(id="api-secret-input", type="password", placeholder="Enter Upstox API Secret", style={"width": "100%", "padding": "8px", "backgroundColor": COLORS["bg_dark"], "border": f"1px solid {COLORS['border']}", "borderRadius": "4px", "color": COLORS["text_primary"], "fontSize": "12px"})
                        ], style={"marginBottom": "10px"}),
                        html.Button("Save Credentials", id="generate-token-btn", n_clicks=0, style={"backgroundColor": COLORS["accent_blue"], "color": COLORS["text_primary"], "border": "none", "borderRadius": "4px", "padding": "8px 16px", "fontSize": "12px", "cursor": "pointer", "fontWeight": "600"}),
                        html.Div(id="token-status", style={"marginTop": "8px", "fontSize": "11px"}),
                    ])
                ], style={"flex": "1", "marginRight": "16px"}),

                html.Div([
                    html.H3("📡 Ingestion Config", style={"fontSize": "14px", "marginBottom": "12px", "color": COLORS["accent_green"]}),
                    html.Div([
                        html.Div([
                            html.Label("Expiry Date:", style={"fontSize": "11px", "color": COLORS["text_secondary"], "marginBottom": "4px"}),
                            dcc.Input(id="expiry-date-input", type="text", placeholder="YYYY-MM-DD", style={"width": "100%", "padding": "8px", "backgroundColor": COLORS["bg_dark"], "border": f"1px solid {COLORS['border']}", "borderRadius": "4px", "color": COLORS["text_primary"], "fontSize": "12px"})
                        ], style={"marginBottom": "10px"}),
                        html.Div([
                            html.Label("Strike Price (ATM):", style={"fontSize": "11px", "color": COLORS["text_secondary"], "marginBottom": "4px"}),
                            dcc.Input(id="strike-price-input", type="number", placeholder="e.g. 24000", style={"width": "100%", "padding": "8px", "backgroundColor": COLORS["bg_dark"], "border": f"1px solid {COLORS['border']}", "borderRadius": "4px", "color": COLORS["text_primary"], "fontSize": "12px"})
                        ], style={"marginBottom": "10px"}),
                        html.Button("Start Ingestion", id="start-ingestion-btn", n_clicks=0, style={"backgroundColor": COLORS["accent_green"], "color": COLORS["text_primary"], "border": "none", "borderRadius": "4px", "padding": "8px 16px", "fontSize": "12px", "cursor": "pointer", "fontWeight": "600", "marginRight": "8px"}),
                        html.Button("Stop Ingestion", id="stop-ingestion-btn", n_clicks=0, style={"backgroundColor": COLORS["accent_red"], "color": COLORS["text_primary"], "border": "none", "borderRadius": "4px", "padding": "8px 16px", "fontSize": "12px", "cursor": "pointer", "fontWeight": "600"}),
                        html.Div(id="ingestion-status", style={"marginTop": "8px", "fontSize": "11px"})
                    ])
                ], style={"flex": "1"})
            ], style={"display": "flex"})
        ], style={**CARD_STYLE, "margin": "16px", "display": "none"}),
        
        # Main Content
        html.Div([
            html.Div([
                html.Div([
                    html.Div("📊 Sentiment", style={"fontSize": "13px", "marginBottom": "10px"}),
                    dcc.Graph(id='sentiment-gauge', config={'displayModeBar': False}, style={'height': '200px'})
                ], style={**CARD_STYLE, "flex": "0.8", "marginRight": "12px", "padding": "15px"}),
                
                html.Div([
                    html.Div("📈 Call vs Put Buy Signals (Unique)", style={"fontSize": "13px", "marginBottom": "10px"}),
                    dcc.Graph(id='pattern-chart', config={'displayModeBar': False}, style={'height': '200px'})
                ], style={**CARD_STYLE, "flex": "1.5", "marginRight": "12px", "padding": "15px"}),
                
                html.Div([
                    html.Div("⚡ Quick Stats", style={"fontSize": "13px", "marginBottom": "15px"}),
                    html.Div([
                        html.Div([
                            html.Div("Patterns", style={"color": COLORS["text_secondary"], "fontSize": "10px"}),
                            html.Div("--", id='stat-patterns', style={"fontSize": "22px", "fontWeight": "bold", "color": COLORS["accent_blue"]})
                        ], style={"textAlign": "center", "flex": "1"}),
                        html.Div([
                            html.Div("Panic", style={"color": COLORS["text_secondary"], "fontSize": "10px"}),
                            html.Div("--", id='stat-panic', style={"fontSize": "22px", "fontWeight": "bold", "color": COLORS["accent_red"]})
                        ], style={"textAlign": "center", "flex": "1"}),
                        html.Div([
                            html.Div("Whales", style={"color": COLORS["text_secondary"], "fontSize": "10px"}),
                            html.Div("--", id='stat-whales', style={"fontSize": "22px", "fontWeight": "bold", "color": COLORS["accent_purple"]})
                        ], style={"textAlign": "center", "flex": "1"}),
                    ], style={"display": "flex"})
                ], style={**CARD_STYLE, "flex": "0.8", "padding": "15px"})
            ], style={"display": "flex", "marginBottom": "12px"}),
            
            create_split_section("Market Patterns", "📊", "patterns", COLORS["accent_blue"]),
            create_split_section("Panic Signals", "🚨", "panic", COLORS["accent_red"]),
            create_split_section("Order Imbalance", "📖", "imbalance", COLORS["accent_orange"]),
            create_split_section("Greeks Momentum", "Δ", "greeks", COLORS["accent_purple"]),
            create_split_section("Whale Activity", "🐋", "whale", COLORS["accent_blue"]),
            create_split_section("Market Sentiment", "🎯", "sentiment", COLORS["accent_green"]),
            
        ], style={"padding": "16px"})
        
    ], style={"backgroundColor": COLORS["bg_dark"], "minHeight": "100vh", "fontFamily": "'Inter', sans-serif", "color": COLORS["text_primary"]})
