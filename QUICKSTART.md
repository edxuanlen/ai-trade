# 快速开始指南

## 系统概述

这是一个基于Claude AI的加密货币交易回测系统。系统会：
1. 将你的CSV数据从1分钟级别转换为5分钟级别
2. 计算技术指标（RSI、MACD、布林带等）
3. 每5分钟调用一次Claude API获取交易建议
4. 模拟交易执行（包含手续费和滑点）
5. 生成详细的回测报告和图表

## 系统文件结构

```
/root/aiTrade/
├── baMinuteF.csv                 # 原始1分钟K线数据
├── data_processor.py             # 数据预处理模块
├── backtest_engine.py            # 回测引擎核心
├── claude_client.py              # Claude API交互
├── backtest_runner.py            # 回测运行器
├── performance_analyzer.py       # 性能分析工具
├── config.yaml                   # 配置文件
├── test_backtest.py              # 测试脚本
├── README.md                     # 完整文档
└── backtest_results/             # 输出结果目录
    ├── backtest_results.csv
    ├── trades.csv
    ├── claude_decisions.json
    ├── snapshots.json
    ├── config.json
    ├── report.txt
    ├── equity_curve.png
    └── positions_allocation.png
```

## 安装依赖

```bash
pip install pandas numpy matplotlib anthropic pyyaml
```

## 配置API密钥

```bash
export ANTHROPIC_AUTH_TOKEN=sk-ant-api03-...
```

## 方式1：完整回测（推荐用于最终测试）

```python
from backtest_runner import BacktestRunner
from performance_analyzer import PerformanceAnalyzer

# 创建回测运行器
runner = BacktestRunner(
    data_path='/root/aiTrade/baMinuteF.csv',
    initial_cash=10000.0,
    commission_rate=0.001,      # 0.1% 手续费
    slippage_rate=0.0005,       # 0.05% 滑点
    use_claude=True
)

# 执行回测
runner.load_and_prepare_data(
    processed_data_path='/root/aiTrade/data_5m_indicators.csv'
)
runner.run_backtest()  # 运行所有数据
runner.save_results()
runner.print_summary()

# 性能分析
analyzer = PerformanceAnalyzer('/root/aiTrade/backtest_results')
analyzer.load_results()
analyzer.calculate_metrics()
analyzer.generate_report()
analyzer.plot_equity_curve()
analyzer.plot_positions_allocation()
```

## 方式2：快速测试（推荐用于调试）

```python
from backtest_runner import BacktestRunner

runner = BacktestRunner(
    data_path='/root/aiTrade/baMinuteF.csv',
    initial_cash=10000.0,
    commission_rate=0.001,
    slippage_rate=0.0005,
    use_claude=True
)

runner.load_and_prepare_data()
runner.run_backtest(max_iterations=50)  # 只运行50次迭代（250分钟数据）
runner.save_results('/tmp/test_results')
runner.print_summary()
```

## 方式3：从命令行运行

```bash
# 运行完整测试套件
python /root/aiTrade/test_backtest.py

# 运行主回测脚本
python /root/aiTrade/backtest_runner.py
```

## 调整交易成本后重新计算

```python
from backtest_runner import BacktestRunner

# 用新的费用参数创建新的回测
runner = BacktestRunner(
    data_path='/root/aiTrade/baMinuteF.csv',
    initial_cash=10000.0,
    commission_rate=0.0005,    # 改为0.05%
    slippage_rate=0.001,       # 改为0.1%
    use_claude=True
)

runner.load_and_prepare_data()
runner.run_backtest()
runner.save_results('/root/aiTrade/backtest_results_new_costs')
```

## 输出文件说明

### backtest_results.csv
每个5分钟时间步的账户状态：
- `timestamp` - 时间戳
- `initial_cash` - 初始资金
- `current_cash` - 当前现金余额
- `positions_value` - 持仓总市值
- `total_equity` - 账户总权益
- `portfolio_return_pct` - 投资组合收益率（%）
- `realized_pnl` - 已实现盈亏
- `unrealized_pnl` - 未实现盈亏
- `positions_count` - 持仓数量

### trades.csv
执行的所有交易：
- `timestamp` - 交易时间
- `symbol` - 币种符号
- `action` - 买入/卖出
- `quantity` - 交易数量
- `price` - 交易价格
- `fee` - 手续费
- `commission_rate` - 手续费率
- `slippage_rate` - 滑点率
- `total_cost` - 总成本

### claude_decisions.json
Claude每次决策的详细记录：
```json
{
  "timestamp": "2025-07-01T00:05:00",
  "analysis": "市场分析",
  "decisions": [
    {
      "symbol": "BTC",
      "action": "BUY",
      "target_allocation_pct": 30,
      "reason": "看涨信号"
    }
  ],
  "trades_executed": 1,
  "account_value": 10000
}
```

### report.txt
性能报告总结，包括：
- 收益率和最大回撤
- 夏普比率和波动率
- 交易统计
- 费用配置

## 关键性能指标（KPI）

| 指标 | 说明 | 解读 |
|-----|------|------|
| **总收益率** | 最终价值 / 初始价值 | 正数越大越好 |
| **最大回撤** | 从峰值到谷值的最大跌幅 | 负数绝对值越小越好 |
| **夏普比率** | 风险调整后收益 | > 1 表示不错，> 2 表示很好 |
| **波动率** | 收益的标准差 | 越小越稳定 |
| **胜率** | 赚钱交易 / 总交易数 | > 50% 表示盈利 |

## 常见问题

### Q: 回测需要多长时间？
A: 取决于数据量和Claude API调用速度。100次迭代约需1分钟，完整数据（127,876个5分钟周期）需要多个小时。建议先用 `max_iterations` 做小规模测试。

### Q: Claude的决策是否实时执行？
A: 不是。系统记录Claude的建议，但执行可能会因为：
- 资金不足
- 持仓不足（卖出时）
- API调用失败

### Q: 如何理解account value的变化？
A:
```
账户总值 = 现金 + 所有头寸的市值
账户总值增加来自：
1. 已实现盈亏（关闭头寸时的利润）
2. 未实现盈亏（持仓价格变动）
账户总值减少来自：
1. 手续费（每笔交易）
2. 滑点损失（买入价格高于市价，卖出价格低于市价）
```

### Q: 为什么Claude可能不执行建议？
A:
- 账户现金不足以执行买入
- 持仓数量不足以执行卖出
- `target_allocation_pct` 加总超过100%

## 高级用法

### 自定义技术指标参数

编辑 `data_processor.py` 中的指标计算部分：

```python
# RSI参数
rsi = calculate_rsi(close, period=21)  # 改为21周期

# MACD参数
macd_line = exp1 - exp2  # exp1 span=12, exp2 span=26
```

### 调整Claude提示词

编辑 `claude_client.py` 中的 `system_prompt`：

```python
system_prompt = """
你是一个专业的加密货币交易顾问...
# 可以添加更具体的交易规则
"""
```

### 添加新的技术指标

在 `data_processor.py` 的 `calculate_indicators()` 方法中添加：

```python
# 例如：KDJ指标
self.data_5m.loc[idx, 'kdj_k'] = kdj_k.values
self.data_5m.loc[idx, 'kdj_d'] = kdj_d.values
```

## 故障排查

### 错误：ModuleNotFoundError
```bash
pip install -r requirements.txt
```

### 错误：ANTHROPIC_AUTH_TOKEN not set
```bash
export ANTHROPIC_AUTH_TOKEN=your_token_here
```

### 错误：Insufficient cash / position
这是正常的警告。系统会跳过无法执行的交易。

### Claude API超时
增加重试次数或使用模型 `claude-3-haiku` 以获得更快的响应。

## 下一步

1. **小规模测试** - 用100-500次迭代测试系统
2. **分析结果** - 查看图表和报告
3. **调整参数** - 修改手续费、滑点或Claude提示词
4. **完整回测** - 运行整个数据集
5. **优化策略** - 根据结果改进交易规则

## 支持

如有问题，请参考：
- `/root/aiTrade/README.md` - 完整文档
- `/root/aiTrade/test_backtest.py` - 工作示例
- Claude文档 - https://docs.anthropic.com
