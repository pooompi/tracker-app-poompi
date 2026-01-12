import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import json

# Page config
st.set_page_config(page_title="Finance Tracker", page_icon="💰", layout="wide")

# Categories
CATEGORIES = [
    'Mortgage', 'Internet', 'Gas', 'Electricity', 'Water', 'Food', 'Petrol',
    'Phone', 'Car Insurance', 'Medical', 'Subscriptions', 'Gifts', 'Gym',
    'Activities', 'Clothes', 'Misc', 'Gamble', 'Trips', 'Home Maintenance',
    'Pets', 'Dining Out', 'Entertainment', 'Personal Care', 'Education',
    'Savings/Investments'
]

FREQUENCIES = ['Weekly', 'Fortnightly', 'Monthly', 'Quarterly', 'Yearly']

# Initialize session state
if 'settings' not in st.session_state:
    st.session_state.settings = {
        'partner1_name': 'Partner 1',
        'partner2_name': 'Partner 2',
        'partner1_fun_percent': 10,
        'partner2_fun_percent': 10
    }

if 'transactions' not in st.session_state:
    st.session_state.transactions = []

if 'scheduled' not in st.session_state:
    st.session_state.scheduled = []

# Helper functions
def add_transaction(transaction):
    st.session_state.transactions.insert(0, transaction)

def delete_transaction(idx):
    st.session_state.transactions.pop(idx)

def add_scheduled(scheduled):
    st.session_state.scheduled.append(scheduled)

def delete_scheduled(idx):
    st.session_state.scheduled.pop(idx)

def calculate_balances(time_period='all'):
    p1_savings = p2_savings = p1_personal = p2_personal = 0
    now = datetime.now()
    
    for t in st.session_state.transactions:
        t_date = datetime.fromisoformat(t['date'])
        include = True
        
        if time_period == '7days':
            include = t_date >= now - timedelta(days=7)
        elif time_period == '30days':
            include = t_date >= now - timedelta(days=30)
        elif time_period == '3months':
            include = t_date >= now - timedelta(days=90)
        elif time_period == '6months':
            include = t_date >= now - timedelta(days=180)
        elif time_period == '1year':
            include = t_date >= now - timedelta(days=365)
        
        if not include or t.get('is_sp', False):
            continue
            
        p1_amount = t['amount'] * t['partner1_split'] / 100
        p2_amount = t['amount'] * t['partner2_split'] / 100
        
        if t['type'] == 'income':
            p1_savings += p1_amount
            p2_savings += p2_amount
        else:
            if t['category'] == 'personal-partner1':
                p1_personal += t['amount']
                p1_savings -= t['amount']
            elif t['category'] == 'personal-partner2':
                p2_personal += t['amount']
                p2_savings -= t['amount']
            else:
                p1_savings -= p1_amount
                p2_savings -= p2_amount
    
    return {
        'p1_savings': p1_savings,
        'p2_savings': p2_savings,
        'p1_personal': p1_personal,
        'p2_personal': p2_personal,
        'p1_fun': p1_savings * st.session_state.settings['partner1_fun_percent'] / 100,
        'p2_fun': p2_savings * st.session_state.settings['partner2_fun_percent'] / 100
    }

# Sidebar
with st.sidebar:
    st.title("💰 Our Finances")
    page = st.radio("Navigation", ["Home", "Reports", "Settings"])

# Settings Page
if page == "Settings":
    st.header("⚙️ Settings")
    
    col1, col2 = st.columns(2)
    with col1:
        st.session_state.settings['partner1_name'] = st.text_input(
            "Partner 1 Name", 
            st.session_state.settings['partner1_name']
        )
        st.session_state.settings['partner1_fun_percent'] = st.slider(
            f"{st.session_state.settings['partner1_name']} Fun Money %",
            0, 50, st.session_state.settings['partner1_fun_percent']
        )
    
    with col2:
        st.session_state.settings['partner2_name'] = st.text_input(
            "Partner 2 Name",
            st.session_state.settings['partner2_name']
        )
        st.session_state.settings['partner2_fun_percent'] = st.slider(
            f"{st.session_state.settings['partner2_name']} Fun Money %",
            0, 50, st.session_state.settings['partner2_fun_percent']
        )
    
    st.success("Settings saved automatically!")

# Home Page
elif page == "Home":
    st.header("🏠 Home")
    
    # Balance time period selector
    balance_period = st.selectbox(
        "Balance Time Period",
        ['all', '7days', '30days', '3months', '6months', '1year'],
        format_func=lambda x: {
            'all': 'All Time Balances',
            '7days': 'Last 7 Days',
            '30days': 'Last 30 Days',
            '3months': 'Last 3 Months',
            '6months': 'Last 6 Months',
            '1year': 'Last Year'
        }[x]
    )
    
    balances = calculate_balances(balance_period)
    
    # Balance cards
    col1, col2 = st.columns(2)
    with col1:
        st.metric(st.session_state.settings['partner1_name'], f"${balances['p1_savings']:.2f}")
        st.caption(f"Fun Money: ${balances['p1_fun']:.2f}")
        st.caption(f"Personal Spent: ${balances['p1_personal']:.2f}")
    
    with col2:
        st.metric(st.session_state.settings['partner2_name'], f"${balances['p2_savings']:.2f}")
        st.caption(f"Fun Money: ${balances['p2_fun']:.2f}")
        st.caption(f"Personal Spent: ${balances['p2_personal']:.2f}")
    
    st.divider()
    
    # Add transaction
    with st.expander("➕ Add Transaction", expanded=False):
        t_type = st.radio("Type", ["Income", "Expense"], horizontal=True)
        
        col1, col2 = st.columns(2)
        with col1:
            amount = st.number_input("Amount", min_value=0.0, step=0.01, format="%.2f")
            description = st.text_input("Description (optional)")
        
        with col2:
            if t_type == "Expense":
                category = st.selectbox("Category", ["Joint Expense", 
                    f"{st.session_state.settings['partner1_name']} Personal",
                    f"{st.session_state.settings['partner2_name']} Personal"])
                expense_type = st.selectbox("Expense Type", CATEGORIES)
            else:
                received_by = st.radio("Received By", 
                    [st.session_state.settings['partner1_name'], 
                     st.session_state.settings['partner2_name']], horizontal=True)
        
        if t_type == "Expense":
            if category == "Joint Expense":
                st.write("Split")
                p1_split = st.slider(f"{st.session_state.settings['partner1_name']} %", 0, 100, 50)
                p2_split = 100 - p1_split
                st.caption(f"{st.session_state.settings['partner2_name']}: {p2_split}%")
            
            paid_by = st.radio("Paid By",
                [st.session_state.settings['partner1_name'],
                 st.session_state.settings['partner2_name']], horizontal=True)
            
            is_sp = st.checkbox("Salary Packaging (SP) - Won't affect balances")
        
        if st.button("Add Transaction", type="primary"):
            if amount > 0:
                final_desc = description if description else (expense_type if t_type == "Expense" else "Income")
                
                transaction = {
                    'id': datetime.now().isoformat(),
                    'type': t_type.lower(),
                    'amount': amount,
                    'description': final_desc,
                    'date': datetime.now().isoformat()
                }
                
                if t_type == "Expense":
                    transaction['category'] = 'joint' if category == "Joint Expense" else (
                        'personal-partner1' if 'Partner 1' in category else 'personal-partner2'
                    )
                    transaction['expense_category'] = expense_type
                    transaction['paid_by'] = 'partner1' if paid_by == st.session_state.settings['partner1_name'] else 'partner2'
                    transaction['is_sp'] = is_sp
                    
                    if category == "Joint Expense":
                        transaction['partner1_split'] = p1_split
                        transaction['partner2_split'] = p2_split
                    else:
                        transaction['partner1_split'] = 100 if 'partner1' in transaction['category'] else 0
                        transaction['partner2_split'] = 0 if 'partner1' in transaction['category'] else 100
                else:
                    transaction['partner1_split'] = 100 if received_by == st.session_state.settings['partner1_name'] else 0
                    transaction['partner2_split'] = 0 if received_by == st.session_state.settings['partner1_name'] else 100
                
                add_transaction(transaction)
                st.success("Transaction added!")
                st.rerun()
    
    # Add recurring transaction
    with st.expander("🔄 Add Recurring Transaction", expanded=False):
        r_type = st.radio("Type", ["Income", "Expense"], horizontal=True, key="recurring_type")
        
        col1, col2 = st.columns(2)
        with col1:
            r_amount = st.number_input("Amount", min_value=0.0, step=0.01, format="%.2f", key="r_amount")
            r_description = st.text_input("Description (optional)", key="r_desc")
            frequency = st.selectbox("Frequency", FREQUENCIES)
            next_date = st.date_input("Next Date")
        
        with col2:
            if r_type == "Expense":
                r_category = st.selectbox("Category", ["Joint Expense",
                    f"{st.session_state.settings['partner1_name']} Personal",
                    f"{st.session_state.settings['partner2_name']} Personal"], key="r_cat")
                r_expense_type = st.selectbox("Expense Type", CATEGORIES, key="r_exp")
            else:
                r_received_by = st.radio("Received By",
                    [st.session_state.settings['partner1_name'],
                     st.session_state.settings['partner2_name']], horizontal=True, key="r_recv")
        
        if st.button("Add Recurring Transaction", type="primary"):
            if r_amount > 0:
                scheduled = {
                    'id': datetime.now().isoformat(),
                    'type': r_type.lower(),
                    'amount': r_amount,
                    'description': r_description if r_description else (r_expense_type if r_type == "Expense" else "Income"),
                    'frequency': frequency,
                    'next_date': next_date.isoformat()
                }
                add_scheduled(scheduled)
                st.success("Recurring transaction added!")
                st.rerun()
    
    # Scheduled transactions
    if st.session_state.scheduled:
        st.subheader("📅 Scheduled Transactions")
        for idx, s in enumerate(st.session_state.scheduled):
            col1, col2, col3 = st.columns([3, 2, 1])
            with col1:
                st.write(f"**{s['description']}**")
                st.caption(f"{s['frequency']} • Next: {s['next_date']}")
            with col2:
                st.write(f"${s['amount']:.2f}")
            with col3:
                if st.button("Delete", key=f"del_sched_{idx}"):
                    delete_scheduled(idx)
                    st.rerun()
    
    # Recent transactions
    st.subheader("📋 Recent Transactions")
    if not st.session_state.transactions:
        st.info("No transactions yet. Add your first one above!")
    else:
        for idx, t in enumerate(st.session_state.transactions[:20]):
            with st.container():
                col1, col2, col3 = st.columns([3, 2, 1])
                with col1:
                    sp_badge = " 🔵 SP" if t.get('is_sp', False) else ""
                    st.write(f"**{t['description']}**{sp_badge}")
                    if t['type'] == 'income':
                        st.caption("Income")
                    else:
                        category_text = t.get('expense_category', 'Other')
                        if t['category'] == 'joint':
                            category_text += f" • Joint ({t['partner1_split']}/{t['partner2_split']})"
                        elif 'partner1' in t['category']:
                            category_text += f" • {st.session_state.settings['partner1_name']} Personal"
                        else:
                            category_text += f" • {st.session_state.settings['partner2_name']} Personal"
                        st.caption(category_text)
                
                with col2:
                    color = "green" if t['type'] == 'income' else "red"
                    sign = "+" if t['type'] == 'income' else "-"
                    st.markdown(f":{color}[**{sign}${t['amount']:.2f}**]")
                
                with col3:
                    if st.button("Delete", key=f"del_{idx}"):
                        delete_transaction(idx)
                        st.rerun()
                
                st.divider()

# Reports Page
elif page == "Reports":
    st.header("📊 Financial Reports")
    
    # Filters
    with st.expander("🔍 Filters", expanded=True):
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            report_partner = st.selectbox("View Data For", 
                ["Both Partners", st.session_state.settings['partner1_name'], 
                 st.session_state.settings['partner2_name']])
        with col2:
            report_period = st.selectbox("Time Period",
                ['all', '7days', '30days', '3months', '6months', '1year'],
                format_func=lambda x: {
                    'all': 'All Time', '7days': 'Last 7 Days', '30days': 'Last 30 Days',
                    '3months': 'Last 3 Months', '6months': 'Last 6 Months', '1year': 'Last Year'
                }[x])
        with col3:
            report_category = st.selectbox("Category", ['All Categories'] + CATEGORIES)
        with col4:
            report_sp = st.selectbox("Money Type", ['Regular Money Only', 'Salary Packaging Only', 'Both'])
    
    # Calculate report data
    filtered = []
    now = datetime.now()
    
    for t in st.session_state.transactions:
        # SP filter
        if report_sp == 'Regular Money Only' and t.get('is_sp', False):
            continue
        if report_sp == 'Salary Packaging Only' and not t.get('is_sp', False):
            continue
        
        # Date filter
        t_date = datetime.fromisoformat(t['date'])
        include = True
        if report_period == '7days':
            include = t_date >= now - timedelta(days=7)
        elif report_period == '30days':
            include = t_date >= now - timedelta(days=30)
        elif report_period == '3months':
            include = t_date >= now - timedelta(days=90)
        elif report_period == '6months':
            include = t_date >= now - timedelta(days=180)
        elif report_period == '1year':
            include = t_date >= now - timedelta(days=365)
        
        if not include:
            continue
        
        # Category filter
        if report_category != 'All Categories' and t['type'] == 'expense':
            if t.get('expense_category') != report_category:
                continue
        
        filtered.append(t)
    
    # Calculate totals
    total_income = sum(t['amount'] for t in filtered if t['type'] == 'income')
    total_expenses = sum(t['amount'] for t in filtered if t['type'] == 'expense' and not t.get('is_sp', False))
    total_sp = sum(t['amount'] for t in filtered if t['type'] == 'expense' and t.get('is_sp', False))
    
    # Summary cards
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Income", f"${total_income:.2f}", delta_color="normal")
    with col2:
        st.metric("Total Expenses", f"${total_expenses:.2f}", delta_color="inverse")
    
    if total_sp > 0:
        st.info(f"💼 Salary Packaging Spending: ${total_sp:.2f} (Not from your money)")
    
    # Net position
    st.metric("Net Position", f"${total_income - total_expenses:.2f}",
              delta=f"{((total_expenses / total_income * 100) if total_income > 0 else 0):.1f}% of income spent" if total_income > 0 else None)
    
    st.divider()
    
    # Category breakdown
    if filtered:
        st.subheader("Spending by Category")
        
        regular_cats = {}
        sp_cats = {}
        
        for t in filtered:
            if t['type'] == 'expense':
                cat = t.get('expense_category', 'Other')
                if t.get('is_sp', False):
                    sp_cats[cat] = sp_cats.get(cat, 0) + t['amount']
                else:
                    regular_cats[cat] = regular_cats.get(cat, 0) + t['amount']
        
        if report_sp != 'Salary Packaging Only' and regular_cats:
            st.write("**Regular Spending**")
            df_regular = pd.DataFrame(list(regular_cats.items()), columns=['Category', 'Amount'])
            df_regular = df_regular.sort_values('Amount', ascending=False)
            st.bar_chart(df_regular.set_index('Category'))
        
        if report_sp != 'Regular Money Only' and sp_cats:
            st.write("**Salary Packaging Spending**")
            df_sp = pd.DataFrame(list(sp_cats.items()), columns=['Category', 'Amount'])
            df_sp = df_sp.sort_values('Amount', ascending=False)
            st.bar_chart(df_sp.set_index('Category'))
    else:
        st.info("No transactions match the selected filters")

st.divider()