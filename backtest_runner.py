"""
回测运行器：整合所有模块，执行回测过程
"""

import pandas as pd
import numpy as np
from datetime import datetime
import json
import os
from typing import Dict, List
import sys

from data_processor import DataProcessor
from backtest_engine import BacktestEngine
from claude_client import ClaudeClient


class BacktestRunner:
    """回测运行器"""

    def __init__(
        self,
        data_path: str,
        initial_cash: float = 10000.0,
        commission_rate: float = 0.001,
        slippage_rate: float = 0.0005,
        use_claude: bool = True,
        api_key: str = None
    ):
        self.data_path = data_path
        self.initial_cash = initial_cash
        self.commission_rate = commission_rate
        self.slippage_rate = slippage_rate
        self.use_claude = use_claude

        # 初始化引擎
        self.engine = BacktestEngine(
            initial_cash=initial_cash,
            commission_rate=commission_rate,
            slippage_rate=slippage_rate
        )

        # 初始化Claude客户端（如果需要）
        self.claude_client = None
        if use_claude:
            self.claude_client = ClaudeClient(api_key=api_key)
        if self.claude_client is None:
            self.use_claude = False
            print("Claude client not initialized. Disabling Claude integration.")
            exit()
        else:
            print("Claude client initialized successfully.")
            print("Claude model: ", self.claude_client.model)

        # 数据相关
        self.data = None
        self.symbols = None
        self.backtest_results = []
        self.claude_decisions = []

    def load_and_prepare_data(self, processed_data_path: str = None):
        """加载和准备数据"""
        print("=" * 80)
        print("STEP 1: 数据加载和准备")
        print("=" * 80)

        if processed_data_path and os.path.exists(processed_data_path):
            print(f"Loading processed data from {processed_data_path}...")
            self.data = pd.read_csv(processed_data_path)
            self.data['timestamp'] = pd.to_datetime(self.data['timestamp'])
        else:
            print(f"Processing raw data from {self.data_path}...")
            processor = DataProcessor(self.data_path)
            processor.load_data().resample_to_5m().calculate_indicators()
            self.data = processor.get_data()

            if processed_data_path:
                processor.save_processed_data(processed_data_path)

        self.symbols = sorted(self.data['fsym'].unique().tolist())
        print(f"Symbols: {self.symbols}")
        print(f"Data shape: {self.data.shape}")
        print(f"Date range: {self.data['timestamp'].min()} to {self.data['timestamp'].max()}")

        return self

    def run_backtest(self, max_iterations: int = None):
        """运行回测"""
        print("\n" + "=" * 80)
        print("STEP 2: 回测执行")
        print("=" * 80)

        if self.data is None:
            raise ValueError("Data not loaded. Call load_and_prepare_data() first.")

        # 按时间分组
        grouped = self.data.groupby('timestamp')
        timestamps = sorted(grouped.groups.keys())

        if max_iterations:
            timestamps = timestamps[:max_iterations]

        print(f"Running backtest for {len(timestamps)} iterations...")

        for iteration, timestamp in enumerate(timestamps):
            if (iteration + 1) % 100 == 0:
                print(f"  Progress: {iteration + 1}/{len(timestamps)}")

            # 获取当前时间戳的所有数据
            current_data = grouped.get_group(timestamp)

            # 提取价格和指标
            current_prices = {}
            indicators_dict = {}

            for _, row in current_data.iterrows():
                symbol = row['fsym']
                current_prices[symbol] = row['close']

                # 提取指标
                indicators_dict[symbol] = {
                    'price': row['close'],
                    'open': row['open'],
                    'high': row['high'],
                    'low': row['low'],
                    'volume': row['volume'],
                    'rsi': row.get('rsi', np.nan),
                    'macd': row.get('macd', np.nan),
                    'macd_signal': row.get('macd_signal', np.nan),
                    'macd_histogram': row.get('macd_histogram', np.nan),
                    'bb_upper': row.get('bb_upper', np.nan),
                    'bb_middle': row.get('bb_middle', np.nan),
                    'bb_lower': row.get('bb_lower', np.nan),
                    'ma_5': row.get('ma_5', np.nan),
                    'ma_10': row.get('ma_10', np.nan),
                    'ma_20': row.get('ma_20', np.nan),
                    'atr': row.get('atr', np.nan),
                }

            # 更新价格
            self.engine.update_prices(current_prices, timestamp)

            # 获取Claude决策（如果启用）
            if self.use_claude and self.claude_client:
                try:
                    if (iteration + 1) % 50 == 0 or iteration < 5:
                        print(f"  [Iteration {iteration + 1}] Calling Claude API...")

                    account_value = self.engine.get_account_value()
                    positions_dict = {
                        symbol: {
                            'quantity': pos.quantity,
                            'entry_price': pos.entry_price,
                            'current_price': pos.current_price,
                            'market_value': pos.market_value(),
                            'unrealized_pnl': pos.unrealized_pnl()
                        }
                        for symbol, pos in self.engine.positions.items()
                    }

                    decision_result = self.claude_client.get_trading_decision(
                        timestamp=timestamp,
                        current_prices=current_prices,
                        indicators=indicators_dict,
                        account_value=account_value,
                        positions=positions_dict,
                        cash=self.engine.cash,
                        symbols=self.symbols
                    )

                    if decision_result['success']:
                        # 解析决策并执行交易
                        trades = self.claude_client.parse_decisions_to_trades(
                            decisions=decision_result['decisions'],
                            current_prices=current_prices,
                            positions=positions_dict,
                            account_value=account_value,
                            cash=self.engine.cash
                        )

                        if (iteration + 1) % 50 == 0 or iteration < 5:
                            print(f"  [Iteration {iteration + 1}] Claude suggested {len(trades)} trades")

                        # 执行交易
                        for trade in trades:
                            self.engine.execute_trade(
                                symbol=trade['symbol'],
                                action=trade['action'],
                                quantity=trade['quantity'],
                                price=trade['price'],
                                timestamp=timestamp
                            )

                        # 记录决策
                        self.claude_decisions.append({
                            'timestamp': timestamp.isoformat(),
                            'analysis': decision_result.get('analysis', ''),
                            'decisions': decision_result.get('decisions', []),
                            'trades_executed': len(trades),
                            'account_value': account_value
                        })
                    else:
                        print(f"  [Iteration {iteration + 1}] Claude API failed: {decision_result.get('error', 'Unknown error')}")

                except Exception as e:
                    print(f"  [Iteration {iteration + 1}] Exception in Claude decision: {str(e)}")
                    import traceback
                    traceback.print_exc()

            # 保存账户快照
            snapshot = self.engine.take_snapshot(timestamp)

            # 记录结果
            summary = self.engine.get_portfolio_summary()
            summary['timestamp'] = timestamp.isoformat()
            self.backtest_results.append(summary)

        print(f"Backtest completed for {len(timestamps)} iterations")
        return self

    def save_results(self, output_dir: str = '/root/aiTrade/backtest_results'):
        """保存结果"""
        print("\n" + "=" * 80)
        print("STEP 3: 保存结果")
        print("=" * 80)

        os.makedirs(output_dir, exist_ok=True)

        # 保存回测结果
        results_df = pd.DataFrame(self.backtest_results)
        results_path = os.path.join(output_dir, 'backtest_results.csv')
        results_df.to_csv(results_path, index=False)
        print(f"Backtest results saved to {results_path}")

        # 保存交易记录
        trades_df = self.engine.get_trades_dataframe()
        if not trades_df.empty:
            trades_path = os.path.join(output_dir, 'trades.csv')
            trades_df.to_csv(trades_path, index=False)
            print(f"Trades saved to {trades_path}")

        # 保存账户快照
        snapshots_df = self.engine.get_snapshots_dataframe()
        if not snapshots_df.empty:
            snapshots_path = os.path.join(output_dir, 'snapshots.json')
            with open(snapshots_path, 'w') as f:
                json.dump([s.to_dict() for s in self.engine.snapshots], f, indent=2, default=str)
            print(f"Snapshots saved to {snapshots_path}")

        # 保存Claude决策
        if self.claude_decisions:
            decisions_path = os.path.join(output_dir, 'claude_decisions.json')
            with open(decisions_path, 'w') as f:
                json.dump(self.claude_decisions, f, indent=2)
            print(f"Claude decisions saved to {decisions_path}")

        # 保存配置
        config = {
            'initial_cash': self.initial_cash,
            'commission_rate': self.commission_rate,
            'slippage_rate': self.slippage_rate,
            'symbols': self.symbols,
            'use_claude': self.use_claude
        }
        config_path = os.path.join(output_dir, 'config.json')
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        print(f"Config saved to {config_path}")

        return self

    def print_summary(self):
        """打印总结"""
        print("\n" + "=" * 80)
        print("回测总结")
        print("=" * 80)

        if not self.backtest_results:
            print("No results to display")
            return

        # 最终结果
        final_result = self.backtest_results[-1]
        initial_result = self.backtest_results[0]

        print(f"\n初始资金: ${initial_result['initial_cash']:,.2f}")
        print(f"最终账户价值: ${final_result['total_equity']:,.2f}")
        print(f"总收益: ${final_result['total_equity'] - initial_result['initial_cash']:,.2f}")
        print(f"收益率: {final_result['portfolio_return_pct']:.2f}%")

        # 交易统计
        trades_df = self.engine.get_trades_dataframe()
        if not trades_df.empty:
            print(f"\n交易统计:")
            print(f"  总交易数: {len(trades_df)}")
            print(f"  买入交易: {len(trades_df[trades_df['action'] == 'BUY'])}")
            print(f"  卖出交易: {len(trades_df[trades_df['action'] == 'SELL'])}")
            print(f"  总手续费: ${trades_df['fee'].sum():,.2f}")

        # Claude决策统计
        if self.claude_decisions:
            print(f"\nClaude决策统计:")
            print(f"  总决策数: {len(self.claude_decisions)}")
            total_trades_from_claude = sum(d.get('trades_executed', 0) for d in self.claude_decisions)
            print(f"  执行交易总数: {total_trades_from_claude}")

        print("\n" + "=" * 80)


if __name__ == "__main__":
    # 设置API密钥
    api_key = os.getenv('ANTHROPIC_AUTH_TOKEN')

    # 创建运行器
    runner = BacktestRunner(
        data_path='/root/aiTrade/baMinuteF.csv',
        initial_cash=10000.0,
        commission_rate=0.0004,
        slippage_rate=0.0002,
        use_claude=True,
        api_key=api_key
    )

    # 执行回测
    try:
        runner.load_and_prepare_data(
            processed_data_path='/root/aiTrade/data_5m_indicators.csv'
        )
        runner.run_backtest(max_iterations=100)  # 测试先运行100次迭代
        runner.save_results()
        runner.print_summary()
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
