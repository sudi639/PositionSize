import streamlit as st

st.set_page_config(
    page_title='Position Size & Kelly Criterion Calculator',
    page_icon='📈',
    layout='wide',
)

# Formatting helpers

def format_currency(value: float) -> str:
    return f'₹{value:,.0f}'


def format_percent(decimal_value: float) -> str:
    return f'{decimal_value * 100:.2f}%'


# App header
st.title('Position Size & Kelly Criterion Calculator')
st.markdown(
    'This app calculates optimal position sizing for your next trade using either a manual risk percentage or the Kelly Criterion. '
    'Provide your account size, historical edge, and trade setup to see risk metrics and exposure in real time.'
)

with st.sidebar:
    st.header('Account & Historical Data')
    account_size = st.number_input(
        'Total Trading Capital / Account Size (₹)',
        min_value=0.0,
        value=200000.0,
        step=1000.0,
        format='%.2f',
    )
    win_rate = st.slider(
        'Historical Win Rate (%)',
        min_value=0.0,
        max_value=100.0,
        value=50.0,
        step=0.5,
    )
    avg_win_amount = st.number_input(
        'Average Win Amount (₹)',
        min_value=0.0,
        value=3000.0,
        step=100.0,
        format='%.2f',
    )
    avg_loss_amount = st.number_input(
        'Average Loss Amount (₹)',
        min_value=0.0,
        value=1500.0,
        step=100.0,
        format='%.2f',
    )

    st.markdown('---')
    st.header('Trade Setup Data')
    instrument = st.selectbox(
        'Select Instrument',
        ('Nifty', 'Bank Nifty', 'Sensex'),
    )
    entry_price = st.number_input(
        'Entry / Buy Price (₹)',
        min_value=0.01,
        value=1200.0,
        step=1.0,
        format='%.2f',
    )
    stop_loss_price = st.number_input(
        'Stop-Loss Price (₹)',
        min_value=0.0,
        value=1150.0,
        step=1.0,
        format='%.2f',
    )
    use_manual = st.checkbox('Use Manual Risk % instead of Kelly Criterion', value=False)
    manual_risk_pct = st.number_input(
        'Manual Risk Percentage (%)',
        min_value=0.0,
        max_value=100.0,
        value=1.0,
        step=0.1,
        format='%.2f',
    )
    st.caption('Lot sizes: Nifty = 65, Bank Nifty = 30, Sensex = 20')
    st.markdown(
        "<style>div.stButton > button:first-child {background-color: #1f77b4; color: black; font-weight: 700;}</style>",
        unsafe_allow_html=True,
    )
    refresh_clicked = st.button('Refresh / Recalculate', key='refresh_button')

# Validate inputs and calculate metrics
if 'saved_results' not in st.session_state:
    st.session_state.saved_results = None
    st.session_state.has_calculated = False
if refresh_clicked or not st.session_state.has_calculated:
    st.session_state.has_calculated = True
    should_recalc = True
else:
    should_recalc = False


def compute_metrics():
    errors = []
    if avg_loss_amount <= 0:
        errors.append('Average Loss Amount must be greater than zero.')

    risk_reward_ratio = None
    if avg_loss_amount > 0:
        risk_reward_ratio = avg_win_amount / avg_loss_amount

    win_rate_decimal = win_rate / 100.0
    kelly_pct = 0.0
    if risk_reward_ratio and risk_reward_ratio > 0:
        kelly_pct = win_rate_decimal - ((1 - win_rate_decimal) / risk_reward_ratio)
        kelly_pct = max(kelly_pct, 0.0)

    risk_per_share = entry_price - stop_loss_price
    if risk_per_share <= 0:
        errors.append('Stop-Loss must be lower than Entry Price to calculate risk per share.')

    selected_risk_pct = manual_risk_pct / 100.0 if use_manual else kelly_pct
    capital_at_risk = account_size * selected_risk_pct

    position_size = 0
    if risk_per_share > 0:
        position_size = int(capital_at_risk // risk_per_share)

    total_exposure = position_size * entry_price

    lot_sizes = {'Nifty': 65, 'Bank Nifty': 30, 'Sensex': 20}
    lot_size = lot_sizes.get(instrument, 0)
    position_lots = 0
    position_quantity = 0
    if position_size > 0 and lot_size > 0:
        position_lots = position_size // lot_size
        position_quantity = position_lots * lot_size

    return {
        'errors': errors,
        'risk_reward_ratio': risk_reward_ratio,
        'kelly_pct': kelly_pct,
        'risk_per_share': risk_per_share,
        'capital_at_risk': capital_at_risk,
        'position_size': position_size,
        'total_exposure': total_exposure,
        'lot_size': lot_size,
        'position_lots': position_lots,
        'position_quantity': position_quantity,
    }

if should_recalc or st.session_state.saved_results is None:
    st.session_state.saved_results = compute_metrics()
results = st.session_state.saved_results

lot_size = results['lot_size']

# Output section
st.subheader('Strategy Edge')
edge_col1, edge_col2 = st.columns(2)
edge_col1.metric(
    'Risk-Reward Ratio (R)',
    f"{results['risk_reward_ratio']:.2f}" if results['risk_reward_ratio'] is not None else 'N/A',
)
edge_col2.metric(
    'Suggested Kelly Allocation',
    format_percent(results['kelly_pct']),
)

st.subheader('Next Trade Execution')
trade_col1, trade_col2, trade_col3, trade_col4 = st.columns(4)
trade_col1.metric('Total Capital at Risk', format_currency(results['capital_at_risk']))
trade_col2.metric(
    'Risk Per Share (Points)',
    f"{results['risk_per_share']:,.2f}" if results['risk_per_share'] > 0 else 'N/A',
)
trade_col3.metric('Position Size (Shares)', f"{results['position_size']:,}")
trade_col4.metric('Position Size (Lots)', f"{results['position_lots']:,}")

st.markdown(
    f"**Selected Instrument:** {instrument}  \n"
    f"**Lot Size:** {lot_size}  \n"
    f"**Quantity (Units):** {results['position_quantity']:,}"
)

st.markdown('---')

st.write('### Summary')
if results['errors']:
    for error in results['errors']:
        st.error(error)
    st.info('Correct the input values above and click Refresh / Recalculate to update the results.')
else:
    st.markdown(
        '- The Kelly Criterion allocation is capped at 0% when the edge is non-positive.  \n'
        '- The position size rounds down to a whole number because fractional shares/lots are not tradable.  \n'
        '- Use manual risk when you want to enforce a fixed portfolio risk percentage.  \n'
        f'- Active sizing method: **{"Manual Risk %" if use_manual else "Kelly Criterion K%"}**.'
    )
    st.markdown(
        f'- Estimated lot count for {instrument}: **{results["position_lots"]:,}** and total quantity **{results["position_quantity"]:,}** units.'
    )

