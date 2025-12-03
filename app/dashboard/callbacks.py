
import json
import dash
from dash import Input, Output, State, html, dcc
from dash.exceptions import PreventUpdate
from datetime import datetime
import os
from dotenv import set_key

# Import Layout Helpers
from app.dashboard.layout import (
    create_table, create_sentiment_gauge, create_call_put_chart, split_and_filter_data,
    PATTERNS_COLS, PANIC_COLS, IMBALANCE_COLS, GREEKS_COLS, WHALE_COLS, SENTIMENT_COLS,
    COLORS, CARD_STYLE
)

# Import Core Services (Direct Integration)
from app.core.service_manager import service_manager

def register_callbacks(app):
    
    # =============================================================================
    # WEBSOCKET & DATA PROCESSING
    # =============================================================================
    
    @app.callback(
        Output('metrics-store', 'data'),
        Output('ws-status', 'children'),
        Output('last-update', 'children'),
        Input('ws', 'message'),
        Input('init-interval', 'n_intervals'),
        State('metrics-store', 'data')
    )
    def process_updates(message, n_intervals, current_data):
        ctx = dash.callback_context
        trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
        
        # 1. Initial Load (Placeholder for now, or fetch from DB)
        if trigger_id == 'init-interval':
            # In a real scenario, fetch history from DB here
            return current_data or {}, dash.no_update, "Initialized"

        # 2. WebSocket Updates
        if message is None:
            raise PreventUpdate

        try:
            data = json.loads(message['data'])
            msg_type = data.get('type', 'pattern') # Default to pattern if missing
            
            # If the message is just the signal payload (from signal_generator), 
            # we need to infer type or wrap it. 
            # signal_generator sends: {timestamp, instrument_key, pattern, signal, metrics: {...}}
            # Let's assume it's a 'pattern' type for now if not specified.
            
            new_metrics = current_data or {}
            
            # Helper to prepend and limit
            def update_list(key, item, limit=50):
                if key not in new_metrics: new_metrics[key] = []
                new_metrics[key].insert(0, item)
                new_metrics[key] = new_metrics[key][:limit]

            # Logic to categorize incoming signals
            # This depends on how signal_generator sends data. 
            # Currently it sends EVERYTHING in one channel 'trade_signals'.
            # We can categorize based on the content.
            
            if 'whale_type' in data:
                update_list('whales', data)
            elif 'imbalance_ratio' in data:
                update_list('imbalance', data)
            elif 'delta_velocity' in data:
                update_list('greeks', data)
            elif 'sentiment' in data:
                update_list('sentiment', data)
                # Update avg sentiment
                sentiments = [float(s.get('sentiment_score', 0)) for s in new_metrics.get('sentiment', [])]
                new_metrics['avg_sentiment'] = sum(sentiments) / len(sentiments) if sentiments else 0
            elif data.get('is_panic', False):
                 update_list('panic', data)
            else:
                # Default Pattern
                update_list('patterns', data)
                # Update pattern summary
                pattern_counts = new_metrics.get('pattern_summary', {})
                pat = data.get('pattern', 'Unknown')
                pattern_counts[pat] = pattern_counts.get(pat, 0) + 1
                new_metrics['pattern_summary'] = pattern_counts

            status = [
                html.Span("●", style={"color": COLORS["accent_green"], "marginRight": "6px", "animation": "pulse 1s infinite"}),
                html.Span("Live", style={"color": COLORS["accent_green"], "fontSize": "12px"})
            ]
            
            timestamp = datetime.now().strftime('%H:%M:%S')
            update_text = f"Updated: {timestamp}"
            
            return new_metrics, status, update_text
            
        except Exception as e:
            print(f"WebSocket message error: {e}")
            raise PreventUpdate

    @app.callback(
        Output('ws-status', 'children', allow_duplicate=True),
        Input('ws', 'state'),
        prevent_initial_call=True
    )
    def update_ws_state(state):
        if state is None: raise PreventUpdate
        if state.get('readyState') == 1:
            return [html.Span("●", style={"color": COLORS["accent_green"], "marginRight": "6px"}), html.Span("Connected", style={"color": COLORS["accent_green"], "fontSize": "12px"})]
        elif state.get('readyState') == 0:
            return [html.Span("●", style={"color": COLORS["accent_yellow"], "marginRight": "6px"}), html.Span("Connecting...", style={"color": COLORS["accent_yellow"], "fontSize": "12px"})]
        else:
            return [html.Span("●", style={"color": COLORS["accent_red"], "marginRight": "6px"}), html.Span("Disconnected", style={"color": COLORS["accent_red"], "fontSize": "12px"})]

    # =============================================================================
    # UI UPDATES (CHARTS & TABLES)
    # =============================================================================

    @app.callback(
        Output('sentiment-gauge', 'figure'),
        Output('pattern-chart', 'figure'),
        Output('stat-patterns', 'children'),
        Output('stat-panic', 'children'),
        Output('stat-whales', 'children'),
        Input('metrics-store', 'data')
    )
    def update_summary(data):
        if not data: return create_sentiment_gauge(0, "No Data"), create_call_put_chart({}), "--", "--", "--"
        
        avg_score = data.get('avg_sentiment', 0)
        sentiment_label = "Bullish" if avg_score > 20 else "Bearish" if avg_score < -20 else "Neutral"
        
        pattern_summary = data.get('pattern_summary', {})
        total_patterns = sum(pattern_summary.values()) if pattern_summary else 0
        panic_count = len(data.get('panic', []))
        whale_count = len(data.get('whales', []))
        
        return create_sentiment_gauge(avg_score, sentiment_label), create_call_put_chart(data), str(total_patterns), str(panic_count), str(whale_count)

    # Generic Table Updater Factory
    def make_table_callback(output_ce, output_pe, output_count, data_key, cols, empty_msg):
        @app.callback(
            Output(output_ce, 'children'),
            Output(output_pe, 'children'),
            Output(output_count, 'children'),
            Input('metrics-store', 'data')
        )
        def update_tables(data):
            if not data: return create_table([], cols), create_table([], cols), "0 signals"
            items = data.get(data_key, [])
            calls, puts = split_and_filter_data(items, limit=10)
            return create_table(calls, cols, f"No Call {empty_msg}"), create_table(puts, cols, f"No Put {empty_msg}"), f"{len(items)} signals"
        return update_tables

    make_table_callback('patterns-table-ce', 'patterns-table-pe', 'patterns-count', 'patterns', PATTERNS_COLS, "patterns")
    make_table_callback('panic-table-ce', 'panic-table-pe', 'panic-count', 'panic', PANIC_COLS, "panic")
    make_table_callback('imbalance-table-ce', 'imbalance-table-pe', 'imbalance-count', 'imbalance', IMBALANCE_COLS, "imbalance")
    make_table_callback('greeks-table-ce', 'greeks-table-pe', 'greeks-count', 'greeks', GREEKS_COLS, "greeks")
    make_table_callback('whale-table-ce', 'whale-table-pe', 'whale-count', 'whales', WHALE_COLS, "whales")
    make_table_callback('sentiment-table-ce', 'sentiment-table-pe', 'sentiment-count', 'sentiment', SENTIMENT_COLS, "sentiment")

    # =============================================================================
    # SETTINGS & CONTROLS
    # =============================================================================

    @app.callback(
        Output('settings-panel', 'style'),
        Input('settings-btn', 'n_clicks'),
        prevent_initial_call=True
    )
    def toggle_settings(n_clicks):
        if n_clicks and n_clicks % 2 == 1:
            return {**CARD_STYLE, "margin": "16px", "display": "block"}
        return {**CARD_STYLE, "margin": "16px", "display": "none"}

    @app.callback(
        Output('token-status', 'children'),
        Input('generate-token-btn', 'n_clicks'),
        State('api-key-input', 'value'),
        State('api-secret-input', 'value'),
        prevent_initial_call=True
    )
    def save_credentials(n_clicks, api_key, api_secret):
        if not api_key or not api_secret:
            return html.Span("❌ Please enter API Key and Secret", style={"color": COLORS["accent_red"]})
        try:
            env_path = os.path.join(os.getcwd(), ".env")
            set_key(env_path, "UPSTOX_API_KEY", api_key)
            set_key(env_path, "UPSTOX_API_SECRET", api_secret)
            return html.Span("✅ Credentials saved to .env!", style={"color": COLORS["accent_green"]})
        except Exception as e:
            return html.Span(f"❌ Error: {str(e)}", style={"color": COLORS["accent_red"]})

    @app.callback(
        Output('ingestion-status', 'children'),
        Input('start-ingestion-btn', 'n_clicks'),
        Input('stop-ingestion-btn', 'n_clicks'),
        State('expiry-date-input', 'value'),
        State('strike-price-input', 'value'),
        prevent_initial_call=True
    )
    def control_ingestion(start_clicks, stop_clicks, expiry_date, strike_price):
        ctx = dash.callback_context
        if not ctx.triggered: raise PreventUpdate
        button_id = ctx.triggered[0]['prop_id'].split('.')[0]

        if button_id == 'start-ingestion-btn':
            if not expiry_date or not strike_price:
                return html.Span("❌ Please enter Expiry Date and Strike Price", style={"color": COLORS["accent_red"]})
            
            # Save configs
            env_path = os.path.join(os.getcwd(), ".env")
            set_key(env_path, "TRADING_EXPIRY", expiry_date)
            set_key(env_path, "TRADING_STRIKE", str(strike_price))
            
            # Start Service
            try:
                service_manager.start_ingestion()
                return html.Span("✅ Ingestion started!", style={"color": COLORS["accent_green"]})
            except Exception as e:
                return html.Span(f"❌ Error: {str(e)}", style={"color": COLORS["accent_red"]})

        elif button_id == 'stop-ingestion-btn':
            try:
                service_manager.stop_ingestion()
                return html.Span("⏹️ Ingestion stopped", style={"color": COLORS["accent_yellow"]})
            except Exception as e:
                return html.Span(f"❌ Error: {str(e)}", style={"color": COLORS["accent_red"]})
