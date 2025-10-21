#!/usr/bin/env python3
"""
快速测试脚本：验证回测系统的各个模块
"""

import os
import sys
import pandas as pd
import time
from datetime import datetime

# 添加项目路径
sys.path.insert(0, '/root/aiTrade')

def test_data_processor():
    """测试数据预处理"""
    print("\n" + "=" * 80)
    print("测试1: 数据预处理模块")
    print("=" * 80)

    from data_processor import DataProcessor

    start_time = time.time()

    processor = DataProcessor(
        '/root/aiTrade/baMinuteF.csv',
        symbols=['BTC', 'ETH', 'SOL', 'BNB']
    )

    processor.load_data()
    print(f"✓ 数据加载完成，耗时 {time.time() - start_time:.2f}s")

    start_time = time.time()
    processor.resample_to_5m()
    print(f"✓ 5分钟重采样完成，耗时 {time.time() - start_time:.2f}s")
    print(f"  重采样后数据行数: {len(processor.data_5m)}")

    start_time = time.time()
    processor.calculate_indicators()
    print(f"✓ 指标计算完成，耗时 {time.time() - start_time:.2f}s")

    data = processor.get_data()
    print(f"✓ 最终数据形状: {data.shape}")
    print(f"\n数据预览:")
    print(data.iloc[50:55][['timestamp', 'fsym', 'close', 'rsi', 'macd', 'bb_middle']].to_string())

    return processor


def test_backtest_engine():
    """测试回测引擎"""
    print("\n" + "=" * 80)
    print("测试2: 回测引擎模块")
    print("=" * 80)

    from backtest_engine import BacktestEngine, Position

    engine = BacktestEngine(
        initial_cash=10000.0,
        commission_rate=0.001,
        slippage_rate=0.0005
    )

    print(f"✓ 引擎初始化完成")
    print(f"  初始资金: ${engine.initial_cash:,.2f}")

    # 模拟交易
    now = datetime.now()
    prices = {'BTC': 65000, 'ETH': 3000, 'SOL': 200, 'BNB': 600}
    engine.update_prices(prices, now)
    print(f"✓ 价格更新完成")

    # 执行买入
    engine.execute_trade('BTC', 'BUY', 0.05, 65000, now)
    print(f"✓ 买入 0.05 BTC，成本 ~$3,250")

    engine.execute_trade('ETH', 'BUY', 1.0, 3000, now)
    print(f"✓ 买入 1.0 ETH，成本 ~$3,000")

    # 检查账户
    account_value = engine.get_account_value()
    print(f"✓ 账户总值: ${account_value:,.2f}")

    # 价格变化
    prices_2 = {'BTC': 66000, 'ETH': 3100, 'SOL': 210, 'BNB': 620}
    engine.update_prices(prices_2, now)
    positions = engine.positions
    print(f"\n未实现盈亏:")
    for symbol, pos in positions.items():
        if pos.quantity > 0:
            print(f"  {symbol}: ${pos.unrealized_pnl():,.2f}")

    summary = engine.get_portfolio_summary()
    print(f"\n账户摘要:")
    print(f"  总权益: ${summary['total_equity']:,.2f}")
    print(f"  收益: {summary['portfolio_return_pct']:.2f}%")

    return engine


def test_backtest_runner_mini():
    """测试回测运行器（小规模）"""
    print("\n" + "=" * 80)
    print("测试3: 回测运行器（100次迭代）")
    print("=" * 80)

    # 检查API密钥
    api_key = os.getenv('ANTHROPIC_AUTH_TOKEN')
    if not api_key:
        print("⚠ 警告: ANTHROPIC_AUTH_TOKEN 未设置，将跳过Claude集成测试")
        use_claude = False
    else:
        use_claude = True
        print("✓ API密钥已配置，将使用Claude")

    from backtest_runner import BacktestRunner

    runner = BacktestRunner(
        data_path='/root/aiTrade/baMinuteF.csv',
        initial_cash=10000.0,
        commission_rate=0.001,
        slippage_rate=0.0005,
        use_claude=use_claude,
        api_key=api_key
    )

    # 加载数据
    start_time = time.time()
    runner.load_and_prepare_data()
    load_time = time.time() - start_time
    print(f"✓ 数据加载耗时: {load_time:.2f}s")

    # 运行小规模回测
    start_time = time.time()
    runner.run_backtest(max_iterations=100)
    backtest_time = time.time() - start_time
    print(f"✓ 100次迭代耗时: {backtest_time:.2f}s (平均 {backtest_time/100*1000:.0f}ms/次)")

    # 保存结果
    runner.save_results('/tmp/backtest_test_results')
    print(f"✓ 结果已保存到 /tmp/backtest_test_results")

    # 打印摘要
    runner.print_summary()

    return runner


def test_performance_analyzer():
    """测试性能分析"""
    print("\n" + "=" * 80)
    print("测试4: 性能分析模块")
    print("=" * 80)

    import json

    results_dir = '/tmp/backtest_test_results'

    if not os.path.exists(f'{results_dir}/backtest_results.csv'):
        print("⚠ 跳过：没有回测结果文件")
        return

    from performance_analyzer import PerformanceAnalyzer

    analyzer = PerformanceAnalyzer(results_dir)
    analyzer.load_results()
    print(f"✓ 结果加载完成")

    analyzer.calculate_metrics()
    print(f"✓ 指标计算完成")

    print(f"\n性能指标摘要:")
    print(f"  总收益: ${analyzer.metrics['final_value'] - analyzer.metrics['initial_value']:,.2f}")
    print(f"  收益率: {analyzer.metrics['total_return_pct']:.2f}%")
    print(f"  最大回撤: {analyzer.metrics['max_drawdown_pct']:.2f}%")
    print(f"  夏普比率: {analyzer.metrics['sharpe_ratio']:.2f}")

    return analyzer


def main():
    """运行所有测试"""
    print("\n" + "=" * 80)
    print("加密货币交易回测系统 - 测试套件")
    print("=" * 80)

    tests = [
        ("数据预处理", test_data_processor),
        ("回测引擎", test_backtest_engine),
        ("回测运行器", test_backtest_runner_mini),
        ("性能分析", test_performance_analyzer),
    ]

    results = {}
    for test_name, test_func in tests:
        try:
            test_func()
            results[test_name] = "✓ 通过"
        except Exception as e:
            results[test_name] = f"✗ 失败: {str(e)}"
            import traceback
            traceback.print_exc()

    # 打印测试总结
    print("\n" + "=" * 80)
    print("测试总结")
    print("=" * 80)
    for test_name, result in results.items():
        print(f"{test_name}: {result}")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
