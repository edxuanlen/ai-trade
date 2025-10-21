"""
性能分析和可视化模块
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import json
import os
from datetime import datetime
from typing import Dict, List


class PerformanceAnalyzer:
    """性能分析器"""

    def __init__(self, results_dir: str):
        self.results_dir = results_dir
        self.results_df = None
        self.trades_df = None
        self.config = None
        self.metrics = {}

    def load_results(self):
        """加载结果文件"""
        results_path = os.path.join(self.results_dir, 'backtest_results.csv')
        self.results_df = pd.read_csv(results_path)
        self.results_df['timestamp'] = pd.to_datetime(self.results_df['timestamp'])

        trades_path = os.path.join(self.results_dir, 'trades.csv')
        if os.path.exists(trades_path):
            self.trades_df = pd.read_csv(trades_path)
            self.trades_df['timestamp'] = pd.to_datetime(self.trades_df['timestamp'])

        config_path = os.path.join(self.results_dir, 'config.json')
        with open(config_path, 'r') as f:
            self.config = json.load(f)

        return self

    def calculate_metrics(self):
        """计算性能指标"""
        if self.results_df is None:
            raise ValueError("Results not loaded")

        df = self.results_df

        # 基本指标
        initial_value = df['initial_cash'].iloc[0]
        final_value = df['total_equity'].iloc[-1]
        total_return = (final_value - initial_value) / initial_value
        total_return_pct = total_return * 100

        # 日收益率
        df['returns'] = df['total_equity'].pct_change()

        # 累计收益
        df['cumulative_return'] = (1 + df['returns']).cumprod() - 1

        # 最大回撤
        df['cumulative_max'] = df['total_equity'].cummax()
        df['drawdown'] = (df['total_equity'] - df['cumulative_max']) / df['cumulative_max']
        max_drawdown = df['drawdown'].min()

        # 夏普比率（年化）
        periods_per_year = 365.25 * 24 * 12  # 5分钟周期
        mean_return = df['returns'].mean()
        std_return = df['returns'].std()
        sharpe_ratio = (mean_return / std_return) * np.sqrt(periods_per_year) if std_return != 0 else 0

        # 胜率（如果有交易记录）
        win_rate = 0
        avg_win = 0
        avg_loss = 0
        if self.trades_df is not None and len(self.trades_df) > 0:
            sells = self.trades_df[self.trades_df['action'] == 'SELL']
            if len(sells) > 0:
                # 简化：根据价格变化判断盈亏
                # TODO: 更精确的方法是跟踪每笔交易对应的买入价格
                pass

        # 波动率（年化）
        volatility = std_return * np.sqrt(periods_per_year) * 100

        self.metrics = {
            'initial_value': initial_value,
            'final_value': final_value,
            'total_return': total_return,
            'total_return_pct': total_return_pct,
            'max_drawdown': max_drawdown,
            'max_drawdown_pct': max_drawdown * 100,
            'sharpe_ratio': sharpe_ratio,
            'volatility_pct': volatility,
            'num_trades': len(self.trades_df) if self.trades_df is not None else 0,
            'avg_trade_size': self.trades_df['total_cost'].mean() if self.trades_df is not None and len(self.trades_df) > 0 else 0,
            'total_fees': self.trades_df['fee'].sum() if self.trades_df is not None else 0,
            'commission_rate': self.config['commission_rate'],
            'slippage_rate': self.config['slippage_rate']
        }

        return self

    def plot_equity_curve(self, save_path: str = None):
        """绘制权益曲线"""
        if self.results_df is None:
            raise ValueError("Results not loaded")

        fig, axes = plt.subplots(3, 1, figsize=(14, 12))

        # 权益曲线
        axes[0].plot(self.results_df['timestamp'], self.results_df['total_equity'], label='Total Equity', linewidth=2)
        axes[0].axhline(y=self.metrics['initial_value'], color='gray', linestyle='--', label='Initial Value')
        axes[0].set_title('Equity Curve', fontsize=14, fontweight='bold')
        axes[0].set_xlabel('Time')
        axes[0].set_ylabel('Account Value ($)')
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)

        # 回撤
        axes[1].fill_between(self.results_df['timestamp'], self.results_df['drawdown'] * 100, 0,
                              color='red', alpha=0.3, label='Drawdown')
        axes[1].set_title('Drawdown', fontsize=14, fontweight='bold')
        axes[1].set_xlabel('Time')
        axes[1].set_ylabel('Drawdown (%)')
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)

        # 累计收益率
        axes[2].plot(self.results_df['timestamp'], self.results_df['cumulative_return'] * 100,
                     label='Cumulative Return', linewidth=2, color='green')
        axes[2].axhline(y=0, color='gray', linestyle='--')
        axes[2].set_title('Cumulative Return', fontsize=14, fontweight='bold')
        axes[2].set_xlabel('Time')
        axes[2].set_ylabel('Return (%)')
        axes[2].legend()
        axes[2].grid(True, alpha=0.3)

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"Equity curve saved to {save_path}")
        else:
            plt.show()

        return self

    def plot_positions_allocation(self, save_path: str = None):
        """绘制仓位分配"""
        if self.results_df is None:
            raise ValueError("Results not loaded")

        # 这里需要从snapshots中读取仓位信息
        snapshots_path = os.path.join(self.results_dir, 'snapshots.json')
        if not os.path.exists(snapshots_path):
            print("No snapshots file found")
            return self

        with open(snapshots_path, 'r') as f:
            snapshots = json.load(f)

        # 构建仓位时间序列
        timestamps = []
        positions_data = {symbol: [] for symbol in self.config['symbols']}

        for snapshot in snapshots:
            timestamps.append(pd.to_datetime(snapshot['timestamp']))
            positions = snapshot.get('positions', {})

            for symbol in self.config['symbols']:
                if symbol in positions and 'market_value' in positions[symbol]:
                    positions_data[symbol].append(positions[symbol]['market_value'])
                else:
                    positions_data[symbol].append(0)

        # 绘图
        fig, ax = plt.subplots(figsize=(14, 6))

        # 堆叠区域图
        positions_df = pd.DataFrame(positions_data, index=timestamps)
        positions_df.plot(kind='area', stacked=True, ax=ax, alpha=0.7)

        ax.set_title('Portfolio Allocation Over Time', fontsize=14, fontweight='bold')
        ax.set_xlabel('Time')
        ax.set_ylabel('Position Value ($)')
        ax.legend(title='Symbols', loc='upper left')
        ax.grid(True, alpha=0.3)

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"Positions allocation saved to {save_path}")
        else:
            plt.show()

        return self

    def generate_report(self, save_path: str = None):
        """生成性能报告"""
        if not self.metrics:
            self.calculate_metrics()

        report = f"""
{'=' * 80}
回测性能报告
{'=' * 80}

## 基本信息
- 回测期间: {self.results_df['timestamp'].min()} 至 {self.results_df['timestamp'].max()}
- 交易品种: {', '.join(self.config['symbols'])}
- 初始资金: ${self.metrics['initial_value']:,.2f}

## 收益指标
- 最终账户价值: ${self.metrics['final_value']:,.2f}
- 总收益: ${self.metrics['final_value'] - self.metrics['initial_value']:,.2f}
- 总收益率: {self.metrics['total_return_pct']:.2f}%
- 最大回撤: {self.metrics['max_drawdown_pct']:.2f}%

## 风险指标
- 夏普比率: {self.metrics['sharpe_ratio']:.2f}
- 波动率（年化）: {self.metrics['volatility_pct']:.2f}%

## 交易统计
- 总交易数: {self.metrics['num_trades']}
- 平均交易金额: ${self.metrics['avg_trade_size']:,.2f}
- 总手续费: ${self.metrics['total_fees']:,.2f}

## 交易成本配置
- 手续费率: {self.metrics['commission_rate'] * 100:.2f}%
- 滑点率: {self.metrics['slippage_rate'] * 100:.3f}%

{'=' * 80}
"""

        print(report)

        if save_path:
            with open(save_path, 'w', encoding='utf-8') as f:
                f.write(report)
            print(f"Report saved to {save_path}")

        return self

    def update_with_new_costs(self, new_commission_rate: float = None, new_slippage_rate: float = None):
        """根据新的成本参数重新计算收益（不重新运行回测）"""
        # TODO: 实现根据新费率重新计算交易成本和账户价值
        # 这需要读取原始交易记录，重新计算每笔交易的成本，然后更新账户净值
        print("功能开发中：将支持动态更新手续费和滑点后重新计算PnL")
        pass


if __name__ == "__main__":
    analyzer = PerformanceAnalyzer('/root/aiTrade/backtest_results')
    analyzer.load_results()
    analyzer.calculate_metrics()
    analyzer.generate_report(save_path='/root/aiTrade/backtest_results/report.txt')
    analyzer.plot_equity_curve(save_path='/root/aiTrade/backtest_results/equity_curve.png')
    analyzer.plot_positions_allocation(save_path='/root/aiTrade/backtest_results/positions_allocation.png')
