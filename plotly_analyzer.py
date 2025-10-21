"""
Plotly 可视化分析工具：生成交互式回测分析图表和计算详细指标
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json
from datetime import datetime
from typing import Dict, List


class PlotlyAnalyzer:
    """Plotly 交互式分析器"""

    def __init__(self, results_dir: str = 'backtest_results'):
        self.results_dir = results_dir
        self.load_data()

    def load_data(self):
        """加载回测结果数据"""
        # 加载回测结果
        self.results_df = pd.read_csv(f'{self.results_dir}/backtest_results.csv')
        self.results_df['timestamp'] = pd.to_datetime(self.results_df['timestamp'])

        # 加载交易记录
        self.trades_df = pd.read_csv(f'{self.results_dir}/trades.csv')
        self.trades_df['timestamp'] = pd.to_datetime(self.trades_df['timestamp'])

        # 加载快照
        with open(f'{self.results_dir}/snapshots.json', 'r') as f:
            self.snapshots = json.load(f)

        # 加载配置
        with open(f'{self.results_dir}/config.json', 'r') as f:
            self.config = json.load(f)

        print(f"✓ 已加载数据：{len(self.results_df)} 个时间点，{len(self.trades_df)} 笔交易")

    def calculate_metrics(self) -> Dict:
        """计算详细的回测指标"""
        df = self.results_df
        trades = self.trades_df

        # 基础指标
        initial_capital = df['initial_cash'].iloc[0]
        final_equity = df['total_equity'].iloc[-1]
        total_return = (final_equity - initial_capital) / initial_capital

        # 时间跨度（转换为年）
        time_span = (df['timestamp'].iloc[-1] - df['timestamp'].iloc[0]).total_seconds() / (365.25 * 24 * 3600)

        # 年化收益率
        annualized_return = (1 + total_return) ** (1 / time_span) - 1 if time_span > 0 else 0

        # 计算日收益率（用于计算波动率和Sharpe）
        df['returns'] = df['total_equity'].pct_change().fillna(0)

        # 波动率（年化）
        volatility = df['returns'].std() * np.sqrt(365.25 * 24 * 12)  # 5分钟数据，每天288个数据点

        # Sharpe Ratio（假设无风险利率为0）
        sharpe_ratio = (annualized_return / volatility) if volatility > 0 else 0

        # 最大回撤
        cumulative = (1 + df['returns']).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = drawdown.min()

        # 最大回撤持续时间
        drawdown_duration = 0
        current_duration = 0
        for dd in drawdown:
            if dd < 0:
                current_duration += 1
                drawdown_duration = max(drawdown_duration, current_duration)
            else:
                current_duration = 0

        # 交易统计
        total_trades = len(trades)
        buy_trades = len(trades[trades['action'] == 'BUY'])
        sell_trades = len(trades[trades['action'] == 'SELL'])

        # 交易成本
        total_fees = trades['fee'].sum()
        avg_fee_per_trade = total_fees / total_trades if total_trades > 0 else 0
        fee_pct_of_capital = total_fees / initial_capital * 100

        # 胜率（计算盈利的交易比例）
        sell_trades_df = trades[trades['action'] == 'SELL'].copy()
        if len(sell_trades_df) > 0:
            # 简化：根据卖出价格是否高于整体均价判断盈亏
            avg_entry = trades[trades['action'] == 'BUY']['price'].mean()
            profitable_trades = len(sell_trades_df[sell_trades_df['price'] > avg_entry])
            win_rate = profitable_trades / len(sell_trades_df)
        else:
            win_rate = 0

        # 平均持仓时间
        if len(trades) > 1:
            trade_intervals = trades['timestamp'].diff().dropna()
            avg_holding_time = trade_intervals.mean()
        else:
            avg_holding_time = pd.Timedelta(0)

        # Calmar Ratio（年化收益率 / 最大回撤）
        calmar_ratio = abs(annualized_return / max_drawdown) if max_drawdown != 0 else 0

        # Sortino Ratio（只考虑下行波动率）
        downside_returns = df['returns'][df['returns'] < 0]
        downside_volatility = downside_returns.std() * np.sqrt(365.25 * 24 * 12)
        sortino_ratio = (annualized_return / downside_volatility) if downside_volatility > 0 else 0

        return {
            # 收益指标
            'initial_capital': initial_capital,
            'final_equity': final_equity,
            'total_return_pct': total_return * 100,
            'annualized_return_pct': annualized_return * 100,

            # 风险指标
            'volatility_pct': volatility * 100,
            'max_drawdown_pct': max_drawdown * 100,
            'max_drawdown_duration': drawdown_duration,

            # 风险调整收益指标
            'sharpe_ratio': sharpe_ratio,
            'sortino_ratio': sortino_ratio,
            'calmar_ratio': calmar_ratio,

            # 交易指标
            'total_trades': total_trades,
            'buy_trades': buy_trades,
            'sell_trades': sell_trades,
            'win_rate_pct': win_rate * 100,

            # 成本指标
            'total_fees': total_fees,
            'avg_fee_per_trade': avg_fee_per_trade,
            'fee_pct_of_capital': fee_pct_of_capital,

            # 时间指标
            'time_span_days': time_span * 365.25,
            'avg_holding_time': str(avg_holding_time),
        }

    def create_comprehensive_chart(self, price_data_path: str = 'baMinuteF.csv'):
        """创建综合分析图表"""

        # 加载价格数据
        price_df = pd.read_csv(price_data_path)
        price_df['timestamp'] = pd.to_datetime(price_df['timestamp'])

        # 创建symbol列（从fsym）
        price_df['symbol'] = price_df['fsym']

        # 筛选回测时间段的价格数据
        start_time = self.results_df['timestamp'].min()
        end_time = self.results_df['timestamp'].max()
        price_df = price_df[(price_df['timestamp'] >= start_time) & (price_df['timestamp'] <= end_time)]

        # 创建子图
        fig = make_subplots(
            rows=4, cols=1,
            subplot_titles=(
                '账户净值曲线 (Account Equity Curve)',
                '持仓价值 vs 现金 (Position Value vs Cash)',
                '资产价格对比 (Normalized Asset Prices)',
                '累计盈亏 (Cumulative P&L)'
            ),
            vertical_spacing=0.08,
            row_heights=[0.3, 0.25, 0.25, 0.2]
        )

        # ========== 第1行：账户净值曲线 ==========
        fig.add_trace(
            go.Scatter(
                x=self.results_df['timestamp'],
                y=self.results_df['total_equity'],
                mode='lines',
                name='账户净值',
                line=dict(color='#2E86DE', width=2),
                hovertemplate='时间: %{x}<br>净值: $%{y:,.2f}<extra></extra>'
            ),
            row=1, col=1
        )

        # 添加初始资金参考线
        fig.add_hline(
            y=self.config['initial_cash'],
            line_dash="dash",
            line_color="gray",
            annotation_text="初始资金",
            row=1, col=1
        )

        # 标记买入点
        buy_trades = self.trades_df[self.trades_df['action'] == 'BUY']
        if len(buy_trades) > 0:
            # 为买入点找到对应的账户净值
            buy_values = []
            for ts in buy_trades['timestamp']:
                equity = self.results_df[self.results_df['timestamp'] <= ts]['total_equity'].iloc[-1]
                buy_values.append(equity)

            fig.add_trace(
                go.Scatter(
                    x=buy_trades['timestamp'],
                    y=buy_values,
                    mode='markers',
                    name='买入',
                    marker=dict(color='green', size=8, symbol='triangle-up'),
                    hovertemplate='买入<br>时间: %{x}<br>净值: $%{y:,.2f}<extra></extra>'
                ),
                row=1, col=1
            )

        # 标记卖出点
        sell_trades = self.trades_df[self.trades_df['action'] == 'SELL']
        if len(sell_trades) > 0:
            sell_values = []
            for ts in sell_trades['timestamp']:
                equity = self.results_df[self.results_df['timestamp'] <= ts]['total_equity'].iloc[-1]
                sell_values.append(equity)

            fig.add_trace(
                go.Scatter(
                    x=sell_trades['timestamp'],
                    y=sell_values,
                    mode='markers',
                    name='卖出',
                    marker=dict(color='red', size=8, symbol='triangle-down'),
                    hovertemplate='卖出<br>时间: %{x}<br>净值: $%{y:,.2f}<extra></extra>'
                ),
                row=1, col=1
            )

        # ========== 第2行：持仓价值 vs 现金 ==========
        fig.add_trace(
            go.Scatter(
                x=self.results_df['timestamp'],
                y=self.results_df['positions_value'],
                mode='lines',
                name='持仓价值',
                line=dict(color='#FF6B6B', width=2),
                stackgroup='one',
                hovertemplate='持仓: $%{y:,.2f}<extra></extra>'
            ),
            row=2, col=1
        )

        fig.add_trace(
            go.Scatter(
                x=self.results_df['timestamp'],
                y=self.results_df['current_cash'],
                mode='lines',
                name='现金',
                line=dict(color='#4ECDC4', width=2),
                stackgroup='one',
                hovertemplate='现金: $%{y:,.2f}<extra></extra>'
            ),
            row=2, col=1
        )

        # ========== 第3行：资产价格对比（标准化） ==========
        symbols = self.config['symbols']
        colors = {'BTC': '#F7931A', 'ETH': '#627EEA', 'SOL': '#00D4AA', 'BNB': '#F3BA2F'}

        for symbol in symbols:
            symbol_data = price_df[price_df['symbol'] == symbol].copy()
            if len(symbol_data) > 0:
                # 标准化价格（起始点=100）
                symbol_data['normalized_price'] = (symbol_data['close'] / symbol_data['close'].iloc[0]) * 100

                fig.add_trace(
                    go.Scatter(
                        x=symbol_data['timestamp'],
                        y=symbol_data['normalized_price'],
                        mode='lines',
                        name=f'{symbol} 价格',
                        line=dict(color=colors.get(symbol, '#95A5A6'), width=1.5),
                        hovertemplate=f'{symbol}<br>标准化价格: %{{y:.2f}}<br>实际价格: $%{{customdata:,.2f}}<extra></extra>',
                        customdata=symbol_data['close']
                    ),
                    row=3, col=1
                )

        # 添加基准线
        fig.add_hline(y=100, line_dash="dash", line_color="gray", row=3, col=1)

        # ========== 第4行：累计盈亏 ==========
        fig.add_trace(
            go.Scatter(
                x=self.results_df['timestamp'],
                y=self.results_df['total_pnl'],
                mode='lines',
                name='累计盈亏',
                line=dict(color='#A29BFE', width=2),
                fill='tozeroy',
                hovertemplate='累计盈亏: $%{y:,.2f}<extra></extra>'
            ),
            row=4, col=1
        )

        # 添加零线
        fig.add_hline(y=0, line_dash="dash", line_color="gray", row=4, col=1)

        # 更新布局
        fig.update_layout(
            title={
                'text': '加密货币交易回测分析 - 交互式仪表板',
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 20, 'color': '#2C3E50'}
            },
            height=1400,
            showlegend=True,
            hovermode='x unified',
            template='plotly_white',
            font=dict(family="Arial, sans-serif", size=12),
        )

        # 更新 x 轴
        fig.update_xaxes(title_text="时间", row=4, col=1)

        # 更新 y 轴
        fig.update_yaxes(title_text="净值 ($)", row=1, col=1)
        fig.update_yaxes(title_text="金额 ($)", row=2, col=1)
        fig.update_yaxes(title_text="标准化价格 (起始=100)", row=3, col=1)
        fig.update_yaxes(title_text="盈亏 ($)", row=4, col=1)

        return fig

    def create_metrics_table(self, metrics: Dict):
        """创建指标表格可视化"""

        # 准备表格数据
        categories = []
        metric_names = []
        values = []

        # 收益指标
        categories.extend(['收益指标'] * 4)
        metric_names.extend(['初始资金', '最终净值', '总收益率', '年化收益率'])
        values.extend([
            f"${metrics['initial_capital']:,.2f}",
            f"${metrics['final_equity']:,.2f}",
            f"{metrics['total_return_pct']:.2f}%",
            f"{metrics['annualized_return_pct']:.2f}%"
        ])

        # 风险指标
        categories.extend(['风险指标'] * 3)
        metric_names.extend(['年化波动率', '最大回撤', '最大回撤持续'])
        values.extend([
            f"{metrics['volatility_pct']:.2f}%",
            f"{metrics['max_drawdown_pct']:.2f}%",
            f"{metrics['max_drawdown_duration']} 个周期"
        ])

        # 风险调整收益
        categories.extend(['风险调整收益'] * 3)
        metric_names.extend(['Sharpe Ratio', 'Sortino Ratio', 'Calmar Ratio'])
        values.extend([
            f"{metrics['sharpe_ratio']:.3f}",
            f"{metrics['sortino_ratio']:.3f}",
            f"{metrics['calmar_ratio']:.3f}"
        ])

        # 交易指标
        categories.extend(['交易指标'] * 4)
        metric_names.extend(['总交易次数', '买入次数', '卖出次数', '胜率'])
        values.extend([
            f"{metrics['total_trades']}",
            f"{metrics['buy_trades']}",
            f"{metrics['sell_trades']}",
            f"{metrics['win_rate_pct']:.2f}%"
        ])

        # 成本指标
        categories.extend(['成本指标'] * 3)
        metric_names.extend(['总手续费', '平均每笔手续费', '手续费占比'])
        values.extend([
            f"${metrics['total_fees']:.2f}",
            f"${metrics['avg_fee_per_trade']:.2f}",
            f"{metrics['fee_pct_of_capital']:.2f}%"
        ])

        # 创建表格
        fig = go.Figure(data=[go.Table(
            header=dict(
                values=['<b>类别</b>', '<b>指标</b>', '<b>数值</b>'],
                fill_color='#2E86DE',
                align='left',
                font=dict(color='white', size=14)
            ),
            cells=dict(
                values=[categories, metric_names, values],
                fill_color=[['#F8F9FA', '#FFFFFF'] * 20],
                align='left',
                font=dict(color='#2C3E50', size=12),
                height=30
            )
        )])

        fig.update_layout(
            title='回测性能指标汇总',
            height=800,
            margin=dict(l=20, r=20, t=50, b=20)
        )

        return fig

    def generate_report(self, output_dir: str = 'backtest_results'):
        """生成完整的分析报告"""
        print("\n" + "=" * 80)
        print("生成回测分析报告")
        print("=" * 80)

        # 计算指标
        print("\n[1/4] 计算回测指标...")
        metrics = self.calculate_metrics()

        # 打印指标
        print("\n" + "-" * 80)
        print("回测性能指标")
        print("-" * 80)
        print(f"\n【收益指标】")
        print(f"  初始资金:        ${metrics['initial_capital']:,.2f}")
        print(f"  最终净值:        ${metrics['final_equity']:,.2f}")
        print(f"  总收益率:        {metrics['total_return_pct']:.2f}%")
        print(f"  年化收益率:      {metrics['annualized_return_pct']:.2f}%")

        print(f"\n【风险指标】")
        print(f"  年化波动率:      {metrics['volatility_pct']:.2f}%")
        print(f"  最大回撤:        {metrics['max_drawdown_pct']:.2f}%")
        print(f"  最大回撤持续:    {metrics['max_drawdown_duration']} 个周期")

        print(f"\n【风险调整收益】")
        print(f"  Sharpe Ratio:    {metrics['sharpe_ratio']:.3f}")
        print(f"  Sortino Ratio:   {metrics['sortino_ratio']:.3f}")
        print(f"  Calmar Ratio:    {metrics['calmar_ratio']:.3f}")

        print(f"\n【交易指标】")
        print(f"  总交易次数:      {metrics['total_trades']}")
        print(f"  买入次数:        {metrics['buy_trades']}")
        print(f"  卖出次数:        {metrics['sell_trades']}")
        print(f"  胜率:            {metrics['win_rate_pct']:.2f}%")

        print(f"\n【成本指标】")
        print(f"  总手续费:        ${metrics['total_fees']:.2f}")
        print(f"  平均每笔手续费:  ${metrics['avg_fee_per_trade']:.2f}")
        print(f"  手续费占初始资金: {metrics['fee_pct_of_capital']:.2f}%")

        print(f"\n【时间指标】")
        print(f"  回测时长:        {metrics['time_span_days']:.2f} 天")
        print(f"  平均持仓时间:    {metrics['avg_holding_time']}")

        # 生成综合图表
        print("\n[2/4] 生成综合分析图表...")
        fig_main = self.create_comprehensive_chart()
        main_chart_path = f'{output_dir}/interactive_analysis.html'
        fig_main.write_html(main_chart_path)
        print(f"  ✓ 综合图表已保存: {main_chart_path}")

        # 生成指标表格
        print("\n[3/4] 生成指标表格...")
        fig_table = self.create_metrics_table(metrics)
        table_path = f'{output_dir}/metrics_table.html'
        fig_table.write_html(table_path)
        print(f"  ✓ 指标表格已保存: {table_path}")

        # 保存指标到JSON
        print("\n[4/4] 保存指标数据...")
        metrics_path = f'{output_dir}/metrics.json'
        with open(metrics_path, 'w') as f:
            json.dump(metrics, f, indent=2, default=str)
        print(f"  ✓ 指标数据已保存: {metrics_path}")

        print("\n" + "=" * 80)
        print("✓ 报告生成完成！")
        print("=" * 80)
        print(f"\n打开以下文件查看分析结果:")
        print(f"  - 交互式分析图表: {main_chart_path}")
        print(f"  - 指标表格:       {table_path}")
        print(f"  - 指标数据JSON:   {metrics_path}")
        print()

        return metrics


def main():
    """主函数"""
    analyzer = PlotlyAnalyzer(results_dir='backtest_results')
    metrics = analyzer.generate_report(output_dir='backtest_results')


if __name__ == '__main__':
    main()
