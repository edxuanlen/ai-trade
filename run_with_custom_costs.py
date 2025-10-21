#!/usr/bin/env python3
"""
示例脚本：如何用不同的费用参数运行回测并比较结果
"""

import os
import sys
import pandas as pd
from backtest_runner import BacktestRunner
from performance_analyzer import PerformanceAnalyzer

def run_backtest_with_costs(commission_rate, slippage_rate, output_dir, max_iterations=None):
    """运行回测并保存结果"""

    print(f"\n{'='*80}")
    print(f"运行回测: 手续费={commission_rate*100:.2f}%, 滑点={slippage_rate*100:.3f}%")
    print(f"{'='*80}")

    runner = BacktestRunner(
        data_path='/root/aiTrade/baMinuteF.csv',
        initial_cash=10000.0,
        commission_rate=commission_rate,
        slippage_rate=slippage_rate,
        use_claude=True,
        api_key=os.getenv('ANTHROPIC_AUTH_TOKEN')
    )

    runner.load_and_prepare_data()
    runner.run_backtest(max_iterations=max_iterations)
    runner.save_results(output_dir)
    runner.print_summary()

    return runner


def compare_results(results_dirs):
    """比较多个回测结果"""

    print(f"\n{'='*80}")
    print("结果对比")
    print(f"{'='*80}\n")

    comparison_data = []

    for desc, results_dir in results_dirs:
        try:
            analyzer = PerformanceAnalyzer(results_dir)
            analyzer.load_results()
            analyzer.calculate_metrics()

            comparison_data.append({
                '配置': desc,
                '最终价值': f"${analyzer.metrics['final_value']:,.2f}",
                '总收益': f"${analyzer.metrics['final_value'] - analyzer.metrics['initial_value']:,.2f}",
                '收益率%': f"{analyzer.metrics['total_return_pct']:.2f}%",
                '最大回撤%': f"{analyzer.metrics['max_drawdown_pct']:.2f}%",
                '夏普比率': f"{analyzer.metrics['sharpe_ratio']:.2f}",
                '交易数': analyzer.metrics['num_trades'],
                '总手续费': f"${analyzer.metrics['total_fees']:,.2f}"
            })
        except Exception as e:
            print(f"无法加载 {desc}: {str(e)}")

    if comparison_data:
        comparison_df = pd.DataFrame(comparison_data)
        print(comparison_df.to_string(index=False))
        print(f"\n{'='*80}\n")


def main():
    """主函数"""

    # 检查API密钥
    api_key = os.getenv('ANTHROPIC_AUTH_TOKEN')
    if not api_key:
        print("错误: ANTHROPIC_AUTH_TOKEN 未设置")
        sys.exit(1)

    # 场景1: 标准费用 (0.1% 手续费, 0.05% 滑点)
    print("\n场景1: 标准费用")
    runner1 = run_backtest_with_costs(
        commission_rate=0.001,
        slippage_rate=0.0005,
        output_dir='/root/aiTrade/backtest_results_standard',
        max_iterations=200
    )

    # 场景2: 低费用 (0.05% 手续费, 0.025% 滑点)
    print("\n场景2: 低费用（例如VIP用户）")
    runner2 = run_backtest_with_costs(
        commission_rate=0.0005,
        slippage_rate=0.00025,
        output_dir='/root/aiTrade/backtest_results_low_cost',
        max_iterations=200
    )

    # 场景3: 高费用 (0.2% 手续费, 0.1% 滑点)
    print("\n场景3: 高费用（更保守的估计）")
    runner3 = run_backtest_with_costs(
        commission_rate=0.002,
        slippage_rate=0.001,
        output_dir='/root/aiTrade/backtest_results_high_cost',
        max_iterations=200
    )

    # 比较结果
    compare_results([
        ('标准费用 (0.1% + 0.05%)', '/root/aiTrade/backtest_results_standard'),
        ('低费用 (0.05% + 0.025%)', '/root/aiTrade/backtest_results_low_cost'),
        ('高费用 (0.2% + 0.1%)', '/root/aiTrade/backtest_results_high_cost'),
    ])

    # 详细分析
    print("详细分析结果...")
    for desc, results_dir in [
        ('标准费用', '/root/aiTrade/backtest_results_standard'),
    ]:
        try:
            analyzer = PerformanceAnalyzer(results_dir)
            analyzer.load_results()
            analyzer.calculate_metrics()
            analyzer.generate_report(save_path=f'{results_dir}/report.txt')
            print(f"✓ {desc} 报告已生成")
        except Exception as e:
            print(f"✗ {desc} 报告生成失败: {str(e)}")


if __name__ == "__main__":
    main()
