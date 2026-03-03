# DCF Valuation App - Streamlit Version
# 运行方式: streamlit run dcf_app.py

import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')

# Page config
st.set_page_config(page_title="DCF估值模型", page_icon="📊", layout="wide")

# Title
st.title("📊 DCF 三表 + 估值模型")
st.markdown("---")

# =====================================================
# 左侧边栏 - 参数设置
# =====================================================
with st.sidebar:
    st.header("⚙️ 参数设置")
    
    # 核心参数
    st.subheader("📌 核心参数")
    ticker = st.text_input("股票代码", value="AAPL")
    forecast_years = st.number_input("预测年数", 3, 15, 5)
    history_years = st.number_input("历史年数", 3, 15, 5)
    
    st.markdown("---")
    st.subheader("💰 WACC参数")
    
    # 使用数字输入框，明确显示数值
    col1, col2 = st.columns(2)
    with col1:
        rf = st.number_input("无风险利率 Rf", 0.0, 0.20, 0.04, 0.005, format="%.3f")
    with col2:
        erp = st.number_input("市场风险溢价 ERP", 0.0, 0.20, 0.06, 0.005, format="%.3f")
    
    col1, col2 = st.columns(2)
    with col1:
        beta = st.number_input("Beta", 0.1, 5.0, 1.20, 0.05, format="%.2f")
    with col2:
        kd = st.number_input("债务成本 Kd", 0.0, 0.30, 0.05, 0.005, format="%.3f")
    
    col1, col2 = st.columns(2)
    with col1:
        tax = st.number_input("税率", 0.0, 0.50, 0.21, 0.01, format="%.2f")
    with col2:
        dr = st.number_input("债务比例 D/(D+E)", 0.0, 1.0, 0.30, 0.05, format="%.2f")
    
    er = 1 - dr
    
    st.markdown("---")
    st.subheader("📈 运营参数")
    
    # 尝试从财报计算参数
    try:
        stock = yf.Ticker(ticker)
        income = stock.income_stmt
        cashflow = stock.cashflow
        
        # 毛利率 = 毛利润/收入 = (收入-成本)/收入
        if 'Gross Profit' in income.index and 'Total Revenue' in income.index:
            gross = income.loc['Gross Profit'].iloc[0]
            revenue = income.loc['Total Revenue'].iloc[0]
            if revenue > 0:
                calc_gm = gross / revenue
            else:
                calc_gm = 0.47
        else:
            calc_gm = 0.47
            
        # 运营费用率 = 运营费用/收入
        if 'Operating Expenses' in income.index and 'Total Revenue' in income.index:
            opex = income.loc['Operating Expenses'].iloc[0]
            revenue = income.loc['Total Revenue'].iloc[0]
            if revenue > 0:
                calc_ox = opex / revenue
            else:
                calc_ox = 0.14
        else:
            calc_ox = 0.14
            
        # 折旧率 = 折旧/收入
        if 'Depreciation' in cashflow.index and 'Total Revenue' in income.index:
            dep = cashflow.loc['Depreciation'].iloc[0]
            revenue = income.loc['Total Revenue'].iloc[0]
            if revenue > 0:
                calc_dep = abs(dep) / revenue
            else:
                calc_dep = 0.03
        else:
            calc_dep = 0.03
            
        # Capex率 = Capex/收入
        if 'Capital Expenditure' in cashflow.index and 'Total Revenue' in income.index:
            capex = cashflow.loc['Capital Expenditure'].iloc[0]
            revenue = income.loc['Total Revenue'].iloc[0]
            if revenue > 0:
                calc_cap = abs(capex) / revenue
            else:
                calc_cap = 0.03
        else:
            calc_cap = 0.03
            
        # 收入增长率 (从历史数据)
        if 'Total Revenue' in income.index:
            rev_series = income.loc['Total Revenue'].dropna()
            if len(rev_series) >= 2:
                calc_rg = (rev_series.iloc[0] / rev_series.iloc[1]) - 1
            else:
                calc_rg = 0.05
        else:
            calc_rg = 0.05
            
    except:
        calc_gm = 0.47
        calc_ox = 0.14
        calc_dep = 0.03
        calc_cap = 0.03
        calc_rg = 0.05
    
    # 保存到session_state供预测使用
    st.session_state['calc_gm'] = calc_gm
    st.session_state['calc_ox'] = calc_ox
    st.session_state['calc_dep'] = calc_dep
    st.session_state['calc_cap'] = calc_cap
    st.session_state['calc_rg'] = calc_rg
    
    # 显示参数说明
    with st.expander("📖 参数说明与公式"):
        st.markdown("""
        ### 运营参数说明
        
        | 参数 | 公式 | 说明 | 来源 |
        |------|------|------|------|
        | 毛利率 | (收入-成本)/收入 | 盈利能力 | 财报计算 |
        | 运营费用率 | 运营费用/收入 | 效率指标 | 财报计算 |
        | 折旧率 | 折旧/收入 | 资本密集度 | 财报计算 |
        | Capex率 | 资本支出/收入 | 投资强度 | 财报计算 |
        | 收入增长率 | (今年-去年)/去年 | 成长性 | 财报计算 |
        | 永续增长率 | 假设 | 长期增长 (通常2-3%) | 假设 |
        | 营运资本率 | Δ营运资本/Δ收入 | 运营效率 | 财报计算 |
        """)
    
    col1, col2 = st.columns(2)
    with col1:
        g = st.number_input("永续增长率 g", 0.0, 0.10, 0.025, 0.005, format="%.3f", help="长期增长假设，通常2-3%")
    with col2:
        rg = st.number_input("收入增长率", -1.0, 2.0, round(calc_rg, 2), 0.01, format="%.2f", help="从财报计算的历史增长率")
    
    col1, col2 = st.columns(2)
    with col1:
        gm = st.number_input("毛利率", -1.0, 1.0, round(calc_gm, 2), 0.01, format="%.2f", help="(收入-成本)/收入，从财报计算")
    with col2:
        ox = st.number_input("运营费用率", -1.0, 1.0, round(calc_ox, 2), 0.01, format="%.2f", help="运营费用/收入，从财报计算")
    
    col1, col2 = st.columns(2)
    with col1:
        dep_r = st.number_input("折旧率", 0.0, 0.50, round(calc_dep, 3), 0.005, format="%.3f", help="折旧/收入，从财报计算")
    with col2:
        cap_r = st.number_input("资本支出率", 0.0, 0.50, round(calc_cap, 3), 0.005, format="%.3f", help="Capex/收入，从财报计算")
    
    nwc_r = st.number_input("营运资本率", -0.50, 0.50, 0.01, 0.01, format="%.2f", help="ΔNWC/Δ收入")

# Page navigation
page = st.sidebar.radio("导航", ["📐 模型原理", "📈 K线图", "🏢 公司介绍", "📊 假设输入区", "📈 财务预测", "💰 DCF估值", "🎯 敏感性分析", "📋 财务报表"])

# =====================================================
# 0. 模型原理介绍
# =====================================================
if page == "📐 模型原理":
    st.header("📐 DCF估值模型原理")
    st.markdown("---")
    
    st.markdown("""
    ## 什么是DCF估值？
    
    **DCF (Discounted Cash Flow)** 折现现金流估值法是一种基本面分析方法，
    核心思想是：**公司的价值等于其未来现金流的现值总和**。
    
    ---
    
    ## 估值流程
    
    ### 1️⃣ 预测未来现金流
    基于历史财务数据和假设，预测公司未来N年的**自由现金流 (FCFF)**
    
    ### 2️⃣ 确定折现率
    使用**WACC (加权平均资本成本)** 作为折现率，反映公司整体资本成本
    
    ### 3️⃣ 计算终值
    假设公司永续经营，预测期后的价值
    
    ### 4️⃣ 桥接到股权价值
    从企业价值(EV)减去净债务，得到股权价值
    
    ### 5️⃣ 计算每股价值
    股权价值除以流通股数
    """)
    
    st.markdown("---")
    st.subheader("📊 核心公式")
    
    # CAPM
    st.markdown("""
    ### 1. CAPM (资本资产定价模型)
    
    用于计算**股权成本 (Ke)**：
    
    $$K_e = R_f + \\beta (R_m - R_f)$$
    
    | 符号 | 含义 |
    |------|------|
    | $K_e$ | 股权成本 |
    | $R_f$ | 无风险利率 (如10年期国债) |
    | $\\beta$ | Beta，系统风险系数 |
    | $R_m - R_f$ | 市场风险溢价 |
    """)
    
    # WACC
    st.markdown("""
    ### 2. WACC (加权平均资本成本)
    
    用于折现未来现金流：
    
    $$WACC = \\frac{E}{D+E}K_e + \\frac{D}{D+E}K_d(1-T)$$
    
    | 符号 | 含义 |
    |------|------|
    | $E$ | 股权市场价值 |
    | $D$ | 债务市场价值 |
    | $K_e$ | 股权成本 |
    | $K_d$ | 债务成本 |
    | $T$ | 税率 |
    """)
    
    # FCFF
    st.markdown("""
    ### 3. FCFF (自由现金流)
    
    公司可分配给所有投资者的现金流：
    
    $$FCFF = NOPAT + D\\&A - Capex - \\Delta NWC$$
    
    | 符号 | 含义 |
    |------|------|
    | $NOPAT$ | 税后营业利润 = $EBIT(1-T)$ |
    | $D\\&A$ | 折旧与摊销 |
    | $Capex$ | 资本支出 |
    | $\\Delta NWC$ | 营运资本变化 |
    """)
    
    # 参数说明
    st.markdown("""
    ---
    
    **参数说明：**
    
    | 参数 | 公式 | 说明 |
    |------|------|------|
    | 毛利率 | (收入-成本)/收入 | 用于计算毛利润 |
    | 运营费用率 | 运营费用/收入 | 用于计算运营费用 |
    | 折旧率 | 折旧/收入 | 用于计算折旧 |
    | Capex率 | Capex/收入 | 用于计算资本支出 |
    | 营运资本率 | ΔNWC/Δ收入 | 用于计算NWC变化 |
    
    **计算示例：**
    ```
    收入 = 100亿
    毛利率 = 20% → 毛利润 = 20亿
    运营费用率 = 10% → 运营费用 = 10亿
    折旧率 = 5% → 折旧 = 5亿
    EBIT = 20 - 10 - 5 = 5亿
    NOPAT = 5 × (1-21%) = 3.95亿
    Capex率 = 8% → Capex = 8亿
    FCFF = 3.95 + 5 - 8 = 0.95亿
    ```
    """)
    
    # Terminal Value
    st.markdown("""
    ### 4. Terminal Value (终值)
    
    预测期后公司的永续价值：
    
    $$TV = \\frac{FCFF_{n+1}}{WACC - g}$$
    
    | 符号 | 含义 |
    |------|------|
    | $FCFF_{n+1}$ | 预测期后第一年现金流 |
    | $WACC$ | 加权平均资本成本 |
    | $g$ | 永续增长率 (通常2-3%) |
    """)
    
    # Enterprise Value
    st.markdown("""
    ### 5. Enterprise Value (企业价值)
    
    $$EV = \\sum_{t=1}^{n} \\frac{FCFF_t}{(1+WACC)^t} + \\frac{TV}{(1+WACC)^n}$$
    
    **解释**：预测期现金流现值 + 终值现值
    """)
    
    # Equity Bridge
    st.markdown("""
    ### 6. 股权价值桥接
    
    $$Equity = EV - NetDebt$$
    
    $$Price = \\frac{Equity}{Shares_{outstanding}}$$
    """)
    
    st.markdown("---")
    st.subheader("💡 关键参数说明")
    
    st.markdown("""
    | 参数 | 典型值 | 说明 |
    |------|--------|------|
    | 无风险利率 Rf | 3-5% | 10年期国债收益率 |
    | 市场风险溢价 | 5-7% | 股票超额回报 |
    | Beta | 0.8-1.5 | 系统风险 |
    | 永续增长率 g | 2-3% | 长期增长假设 |
    | WACC | 8-12% | 资本成本 |
    """)
    
    st.info("💡 **提示**：WACC越低，公司估值越高；永续增长率g越高，估值也越高")
    
    st.markdown("---")
    st.caption("📚 参考资料: Damodaran估值课程, 投行建模标准")
    
    st.stop()

# =====================================================
# =====================================================
# 1. K线图
# =====================================================
if page == "📈 K线图":
    st.header("📈 K线图")
    
    try:
        # 获取数据 - 使用Ticker对象
        stock = yf.Ticker(ticker)
        hist = stock.history(period="1y")
        
        if hist is not None and len(hist) > 0:
            stock_data = hist
        else:
            st.warning("无法获取股价数据")
            st.stop()
    except Exception as e:
        st.error(f"获取数据失败: {e}")
        st.stop()
    
    try:
        # 创建K线图
        fig, ax = plt.subplots(figsize=(14, 7), facecolor='white')
        ax.set_facecolor('white')
        
        # 绘制K线
        for idx in range(len(stock_data)):
            row = stock_data.iloc[idx]
            open_p = float(row['Open'])
            close_p = float(row['Close'])
            high_p = float(row['High'])
            low_p = float(row['Low'])
            
            if close_p >= open_p:
                color = 'red'
            else:
                color = 'green'
            
            # 上下影线
            ax.plot([idx, idx], [low_p, high_p], color=color, linewidth=0.8)
            # 开盘收盘价
            ax.plot([idx-0.3, idx+0.3], [open_p, open_p], color=color, linewidth=1)
            ax.plot([idx-0.3, idx+0.3], [close_p, close_p], color=color, linewidth=1)
        
        # x轴标签
        x_ticks = range(0, len(stock_data), max(1, len(stock_data)//6))
        x_labels = [stock_data.index[i].strftime('%Y-%m-%d') for i in x_ticks]
        ax.set_xticks(x_ticks)
        ax.set_xticklabels(x_labels, rotation=45)
        
        ax.set_xlabel('Date', fontsize=12)
        ax.set_ylabel('Price (USD)', fontsize=12)
        ax.set_title(f'{ticker} K-Line Chart (Last 1 Year)', fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3)
        
        # Current Price
        current_p = float(stock_data['Close'].iloc[-1])
        ax.axhline(y=current_p, color='blue', linestyle='--', alpha=0.5)
        ax.annotate(f'当前: ${current_p:.2f}', xy=(len(stock_data)-1, current_p), 
                   xytext=(10, 0), textcoords='offset points', fontsize=10)
        
        plt.tight_layout()
        st.pyplot(fig)
        
        # 统计信息
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Current Price", f"${current_p:.2f}")
        with col2:
            high_52w = float(stock_data['High'].max())
            st.metric("52W High", f"${high_52w:.2f}")
        with col3:
            low_52w = float(stock_data['Low'].min())
            st.metric("52W Low", f"${low_52w:.2f}")
        with col4:
            first_close = float(stock_data['Close'].iloc[0])
            change = (current_p - first_close) / first_close * 100
            st.metric("1Y Change", f"{change:+.1f}%")
            
    except Exception as e:
        st.error(f"绘制图表失败: {e}")
    
    st.stop()

# =====================================================
if page == "📈 K线图":
    st.header("📈 K线图")
    
    try:
        # 获取数据
        stock_data = yf.download(ticker, period="1y", progress=False)
        
        # 确保是DataFrame
        if hasattr(stock_data, 'empty') and not stock_data.empty:
            # 创建K线图
            fig, ax = plt.subplots(figsize=(14, 7), facecolor='white')
            ax.set_facecolor('white')
            
            # 绘制K线
            for idx, (date, row) in enumerate(stock_data.iterrows()):
                open_p = row['Open']
                close_p = row['Close']
                high_p = row['High']
                low_p = row['Low']
                
                if close_p >= open_p:
                    color = 'red'
                else:
                    color = 'green'
                
                # 上下影线
                ax.plot([idx, idx], [low_p, high_p], color=color, linewidth=0.8)
                # 开盘价
                ax.plot([idx-0.3, idx+0.3], [open_p, open_p], color=color, linewidth=1)
                # 收盘价
                ax.plot([idx-0.3, idx+0.3], [close_p, close_p], color=color, linewidth=1)
            
            # x轴标签
            x_ticks = range(0, len(stock_data), max(1, len(stock_data)//6))
            x_labels = [stock_data.index[i].strftime('%Y-%m-%d') for i in x_ticks]
            ax.set_xticks(x_ticks)
            ax.set_xticklabels(x_labels, rotation=45)
            
            ax.set_xlabel('Date', fontsize=12)
            ax.set_ylabel('Price (USD)', fontsize=12)
            ax.set_title(f'{ticker} K-Line Chart (Last 1 Year)', fontsize=14, fontweight='bold')
            ax.grid(True, alpha=0.3)
            
            # Current Price
            current_p = stock_data['Close'].iloc[-1]
            ax.axhline(y=current_p, color='blue', linestyle='--', alpha=0.5)
            ax.annotate(f'当前: ${current_p:.2f}', xy=(len(stock_data)-1, current_p), 
                       xytext=(10, 0), textcoords='offset points', fontsize=10)
            
            plt.tight_layout()
            st.pyplot(fig)
            
            # 显示统计信息
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Current Price", f"${current_p:.2f}")
            with col2:
                high_52w = stock_data['High'].max()
                st.metric("52W High", f"${high_52w:.2f}")
            with col3:
                low_52w = stock_data['Low'].min()
                st.metric("52W Low", f"${low_52w:.2f}")
            with col4:
                change = (current_p - stock_data['Close'].iloc[0]) / stock_data['Close'].iloc[0] * 100
                st.metric("1Y Change", f"{change:+.1f}%")
                
        else:
            st.warning("无法获取股价数据")
            
    except Exception as e:
        st.error(f"获取数据失败: {e}")
    
    st.stop()

# =====================================================
# 2. 公司介绍
# =====================================================
if page == "🏢 公司介绍":
    st.header("🏢 公司介绍")

try:
    stock = yf.Ticker(ticker)
    info = stock.info
    
    col1, col2, col3 = st.columns(3)
    with col1:
        company_name = info.get('companyName', info.get('longName', 'N/A'))
        st.metric("公司名称", company_name[:30] if len(company_name) > 30 else company_name)
    with col2:
        sector = info.get('sector', 'N/A')
        st.metric("所属行业", sector[:20] if sector else 'N/A')
    with col3:
        market_cap = info.get('marketCap', None)
        if market_cap:
            st.metric("市值", f"${market_cap/1e9:.1f}B")
    
    # 业务描述
    business = info.get('businessSummary', info.get('longBusinessSummary', None))
    if business:
        with st.expander("📝 主营业务", expanded=False):
            st.write(business[:1000])
    
    # 财务指标
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        pe = info.get('trailingPE', None)
        if pe: st.metric("市盈率 (PE)", f"{pe:.2f}")
    with col2:
        pb = info.get('priceToBook', None)
        if pb: st.metric("市净率 (PB)", f"{pb:.2f}")
    with col3:
        profit = info.get('profitMargins', None)
        if profit: st.metric("净利润率", f"{profit*100:.1f}%")
    with col4:
        price = info.get('currentPrice', None)
        if price: st.metric("当前股价", f"${price:.2f}")
        
except Exception as e:
    st.warning(f"公司信息获取失败: {e}")

st.markdown("---")

# =====================================================
# 3. 假设输入区
# =====================================================
if page == "📊 假设输入区":
    st.header("📊 假设输入区")

# 计算WACC
ke = rf + beta * erp
wacc = er * ke + dr * kd * (1 - tax)

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("股权成本 (Ke)", f"{ke*100:.2f}%", help="CAPM: Rf + Beta × ERP")
with col2:
    st.metric("WACC", f"{wacc*100:.2f}%", help="加权平均资本成本")
with col3:
    st.metric("永续增长率", f"{g*100:.1f}%", help="长期增长假设")

# 参数来源说明
    with st.expander("📋 参数数据来源说明"):
        st.markdown("""
        ### 参数来源分类
        
        | 来源 | 含义 | 例子 |
        |------|------|------|
        | **Academic (学术)** | 学术研究通用数值 | 无风险利率、市场风险溢价、永续增长率 |
        | **Market (市场)** | 从市场数据获取 | Beta、股价、市值 |
        | **Financial (财报)** | 从公司财务报表计算 | 毛利率、折旧率、税率 |
        | **Assumption (假设)** | 分析师主观假设 | 收入增长率、债务比例 |
        
        **说明**：
        - Academic参数通常采用学术界的标准值
        - Market参数直接从市场获取，可能每天变化
        - Financial参数从公司财报计算，反映历史表现
        - Assumption参数需要分析师根据行业判断
        """)
    
    # 详细参数表
params_df = pd.DataFrame({
    '参数': ['无风险利率 Rf', '市场风险溢价 ERP', 'Beta', '债务成本 Kd', '税率', '债务比例 D/(D+E)', 
             '永续增长率 g', '收入增长率', '毛利率', '运营费用率', '折旧率', '资本支出率', '营运资本率'],
    '数值': [f"{rf*100:.1f}%", f"{erp*100:.1f}%", f"{beta:.2f}", f"{kd*100:.1f}%", 
             f"{tax*100:.1f}%", f"{dr*100:.0f}%", f"{g*100:.1f}%", f"{rg*100:.0f}%", 
             f"{gm*100:.0f}%", f"{ox*100:.0f}%", f"{dep_r*100:.1f}%", f"{cap_r*100:.1f}%", f"{nwc_r*100:.0f}%"],
    '类型': ['Academic', 'Academic', 'Market', 'Assumption', 'Financial', 'Assumption',
             'Academic', 'Assumption', 'Financial', 'Financial', 'Financial', 'Financial', 'Financial']
})
st.dataframe(params_df, use_container_width=True, hide_index=True)

st.markdown("---")

# =====================================================
# 4. 财务预测
# =====================================================
if page == "📈 财务预测":
    st.header("📈 财务预测")

try:
    stock = yf.Ticker(ticker)
    income = stock.income_stmt
    balance = stock.balance_sheet
    
    # 获取历史收入
    if 'Total Revenue' in income.index:
        rev_hist = income.loc['Total Revenue'].dropna().iloc[-history_years:][::-1]
        base_revenue = rev_hist.iloc[-1] / 1e9
    else:
        base_revenue = 100
    
    # 预测 - 使用自动计算的参数
    # 获取之前计算的参数
    calc_gm = st.session_state.get('calc_gm', 0.47)
    calc_ox = st.session_state.get('calc_ox', 0.14)
    calc_dep = st.session_state.get('calc_dep', 0.03)
    calc_cap = st.session_state.get('calc_cap', 0.03)
    calc_rg = st.session_state.get('calc_rg', 0.05)
    
    forecast_data = []
    for i in range(1, forecast_years + 1):
        year = 2025 + i
        # 使用计算得到的参数
        r = base_revenue * ((1 + calc_rg) ** i)  # 使用计算的收入增长率
        ebit = r * calc_gm - r * calc_ox - r * calc_dep  # 使用计算的毛利率和费用率
        ni = ebit * (1 - tax)
        fcf = ni + r * calc_dep - r * calc_cap - r * nwc_r
        forecast_data.append({
            'Year': year,
            'Revenue': r * 1000,
            'EBIT': ebit * 1000,
            'NetIncome': ni * 1000,
            'FCFF': fcf * 1000
        })
    
    forecast_df = pd.DataFrame(forecast_data)
    
    # 显示表格
    st.dataframe(forecast_df.style.format({
        'Revenue': '${:,.0f}M',
        'EBIT': '${:,.0f}M',
        '净利润': '${:,.0f}M',
        'FCFF': '${:,.0f}M'
    }), use_container_width=True)
    

    # FCFF计算过程说明 - 每一年详细计算
    with st.expander("📊 FCFF计算过程详解"):
        for idx, row in forecast_df.iterrows():
            year = int(row['Year'])
            revenue = row['Revenue']
            ebit = row['EBIT']
            net_income = row['NetIncome']
            fcf = row['FCFF']
            
            # Calculate components
            gross_profit = revenue * calc_gm
            opex = revenue * calc_ox
            dep = revenue * calc_dep
            nopat = ebit * (1 - tax)
            capex = revenue * calc_cap
            nwc = revenue * nwc_r
            
            st.markdown(f"""
### {year}年 FCFF 计算

| 项目 | 计算 | 结果 |
|------|------|------|
| 收入 | - | {revenue:.1f}亿 |
| 毛利率 | {revenue:.1f} × {calc_gm:.1%} | {gross_profit:.1f}亿 |
| 运营费用 | {revenue:.1f} × {calc_ox:.1%} | {opex:.1f}亿 |
| 折旧 | {revenue:.1f} × {calc_dep:.1%} | {dep:.1f}亿 |
| **EBIT** | 毛利润-费用-折旧 | **{ebit:.1f}亿** |
| NOPAT | {ebit:.1f} × (1-{tax:.0%}) | {nopat:.1f}亿 |
| Capex | {revenue:.1f} × {calc_cap:.1%} | {capex:.1f}亿 |
| NWC变化 | {revenue:.1f} × {nwc_r:.1%} | {nwc:.1f}亿 |
| **FCFF** | NOPAT+折旧-Capex-NWC | **{fcf:.1f}亿** |
            """)
            st.markdown("---")
    fig, ax = plt.subplots(figsize=(10, 5), facecolor='white')
    ax.set_facecolor('white')
    bars = ax.bar(forecast_df['Year'], forecast_df['FCFF']/1000, color='#3498db', edgecolor='#2980b9', linewidth=1.5)
    ax.set_xlabel('Year', fontsize=12)
    ax.set_ylabel('FCFF (Billion USD)', fontsize=12)
    ax.set_title(f'{ticker} Free Cash Flow Forecast', fontsize=14, fontweight='bold')
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    
    # 添加数值标签
    for bar in bars:
        height = bar.get_height()
        ax.annotate(f'${height:.1f}B',
                    xy=(bar.get_x() + bar.get_width()/2, height),
                    xytext=(0, 3), textcoords="offset points",
                    ha='center', va='bottom', fontsize=10)
    
    plt.tight_layout()
    st.pyplot(fig)
    
except Exception as e:
    st.error(f"财务预测失败: {e}")

st.markdown("---")

# =====================================================
# 5. DCF估值
# =====================================================
if page == "💰 DCF估值":
    st.header("💰 DCF估值结果")

try:
    fcf_values = forecast_df['FCFF'].values / 1000
    
    # 折现
    pv_fcf = sum(fcf_values[i] / ((1 + wacc) ** (i + 1)) for i in range(forecast_years))
    
    # 终值
    final_fcf = fcf_values[-1]
    terminal_value = final_fcf * (1 + g) / (wacc - g)
    pv_terminal = terminal_value / ((1 + wacc) ** forecast_years)
    
    # 企业价值
    ev = pv_fcf + pv_terminal
    
    # 净债务
    try:
        debt = balance.loc['Total Debt'].iloc[0] / 1e9 if 'Total Debt' in balance.index else 20
        cash = balance.loc['Cash And Cash Equivalents'].iloc[0] / 1e9 if 'Cash And Cash Equivalents' in balance.index else 10
        net_debt = debt - cash
    except:
        net_debt = 15
    
    # 股权价值
    equity_value = ev - net_debt
    
    # 流通股
    try:
        shares = balance.loc['Ordinary Shares Number'].iloc[0] / 1e9 if 'Ordinary Shares Number' in balance.index else 15
    except:
        shares = 15
    
    # 每股价值
    price = equity_value / shares
    
    # Current Price
    current_price = info.get('currentPrice', None)
    
    # 显示结果
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("预测期FCF现值", f"${pv_fcf:.1f}B")
    with col2:
        st.metric("终值现值", f"${pv_terminal:.1f}B")
    with col3:
        st.metric("企业价值 (EV)", f"${ev:.1f}B")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("净债务", f"${net_debt:.1f}B")
    with col2:
        st.metric("股权价值", f"${equity_value:.1f}B")
    with col3:
        if current_price:
            upside = (price - current_price) / current_price * 100
            st.metric("隐含股价", f"${price:.2f}", delta=f"{upside:.1f}%")
        else:
            st.metric("隐含股价", f"${price:.2f}")
    
    # 估值桥接图
    fig, ax = plt.subplots(figsize=(8, 4), facecolor='white')
    ax.set_facecolor('white')
    
    labels = ['PV(FCFF)', 'PV(Terminal)', 'Net Debt', 'Equity']
    values = [pv_fcf, pv_terminal, -net_debt, equity_value]
    colors = ['#3498db', '#9b59b6', '#e74c3c', '#27ae60']
    
    bars = ax.barh(labels, values, color=colors)
    ax.axvline(x=0, color='black', linewidth=0.5)
    
    for bar, val in zip(bars, values):
        width = bar.get_width()
        ax.annotate(f'${val:.1f}B',
                    xy=(width, bar.get_y() + bar.get_height()/2),
                    xytext=(5, 0), textcoords="offset points",
                    ha='left', va='center', fontsize=11, fontweight='bold')
    
    ax.set_xlabel('Value (Billion USD)', fontsize=11)
    ax.set_title(f'{ticker} DCF Valuation Bridge', fontsize=13, fontweight='bold')
    ax.grid(axis='x', alpha=0.3, linestyle='--')
    
    plt.tight_layout()
    st.pyplot(fig)
    
except Exception as e:
    st.error(f"估值计算失败: {e}")

st.markdown("---")

# =====================================================
# 6. 敏感性分析
# =====================================================
if page == "🎯 敏感性分析":
    st.header("🎯 敏感性分析")

try:
    wacc_range = [wacc - 0.02, wacc - 0.01, wacc, wacc + 0.01, wacc + 0.02]
    g_range = [g - 0.01, g - 0.005, g, g + 0.005, g + 0.01]
    
    sens_data = []
    for gg in g_range:
        row = []
        for ww in wacc_range:
            if ww > gg:
                pv = sum(fcf_values[i]/((1+ww)**(i+1)) for i in range(forecast_years))
                tv_val = fcf_values[-1]*(1+gg)/(ww-gg)
                pvtv = tv_val/((1+ww)**forecast_years)
                price_val = (pv + pvtv - net_debt) / shares
                row.append(price_val)
            else:
                row.append(0)
        sens_data.append(row)
    
    sens_df = pd.DataFrame(sens_data, 
                          index=[f"g={x*100:.1f}%" for x in g_range],
                          columns=[f"WACC={x*100:.1f}%" for x in wacc_range])
    
    # 热力图样式
    st.dataframe(sens_df.style.background_gradient(cmap='RdYlGn', axis=None)
                                .format("${:.2f}"), use_container_width=True)
    
    st.caption("* 绿色表示高估值，红色表示低估值")
    
except Exception as e:
    st.error(f"敏感性分析失败: {e}")

# =====================================================
# 7. 三张财务报表
# =====================================================
if page == "📋 财务报表":
    st.header("📋 三张财务报表")
    try:
        stock = yf.Ticker(ticker)
        income = stock.income_stmt
        balance = stock.balance_sheet
        cashflow = stock.cashflow
        
        st.subheader("损益表 (Income Statement)")
        st.dataframe(income.head(10))
        
        st.subheader("资产负债表 (Balance Sheet)")
        st.dataframe(balance.head(10))
        
        st.subheader("现金流量表 (Cash Flow)")
        st.dataframe(cashflow.head(10))
        
    except Exception as e:
        st.warning(f"财务报表获取失败: {e}")

# =====================================================
# 页脚
# =====================================================
st.markdown("---")
st.caption("📌 本模型仅供研究参考，不构成投资建议 | 数据来源: Yahoo Finance")
