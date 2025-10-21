# 加密货币交易回测系统

一个基于Claude AI的加密货币交易回测系统，用于评估AI驱动的交易策略。

## 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                     回测系统架构                                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ 1. 数据预处理模块 (data_processor.py)                      │   │
│  │    - 加载CSV数据                                          │   │
│  │    - 1分钟 → 5分钟K线重采样                                │   │
│  │    - 计算技术指标 (RSI, MACD, 布林带等)                     │   │
│  └──────────────────────────────────────────────────────────┘   │
│                            ↓                                     │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ 2. 回测引擎 (backtest_engine.py)                          │   │
│  │    - 账户和头寸管理                                       │   │
│  │    - 交易执行模拟（含滑点、手续费）                         │   │
│  │    - 交易记录跟踪                                         │   │
│  └──────────────────────────────────────────────────────────┘   │
│                            ↓                                     │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ 3. Claude API交互模块 (claude_client.py)                 │   │
│  │    - 构建市场上下文                                       │   │
│  │    - 调用Claude获取交易建议                               │   │
│  │    - 解析决策并转换为交易指令                              │   │
│  └──────────────────────────────────────────────────────────┘   │
│                            ↓                                     │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ 4. 性能分析模块 (performance_analyzer.py)                 │   │
│  │    - 计算性能指标（收益率、夏普比等）                       │   │
│  │    - 生成图表和报告                                       │   │
│  │    - 支持动态调整费用重新计算                              │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

## 快速开始

### 前置条件

1. Python 3.8+
2. 安装依赖：
```bash
pip install pandas numpy matplotlib anthropic
```

3. 设置Claude API密钥：
```bash
export ANTHROPIC_AUTH_TOKEN=your_api_key_here
```

### 运行回测

#### 方式1：完整回测（所有数据）

```bash
python backtest_runner.py
```

#### 方式2：测试运行（部分数据）

编辑 `backtest_runner.py`，修改最后的 `max_iterations` 参数：

```python
runner.run_backtest(max_iterations=100)  # 只运行100次迭代（500分钟数据）
```

#### 方式3：分步运行

```python
from backtest_runner import BacktestRunner

runner = BacktestRunner(
    data_path='/root/aiTrade/baMinuteF.csv',
    initial_cash=10000.0,
    commission_rate=0.001,
    slippage_rate=0.0005,
    use_claude=True
)

# 1. 加载和处理数据
runner.load_and_prepare_data(processed_data_path='/root/aiTrade/data_5m_indicators.csv')

# 2. 运行回测
runner.run_backtest(max_iterations=100)

# 3. 保存结果
runner.save_results()

# 4. 打印摘要
runner.print_summary()
```

## 结果输出

回测完成后，结果将保存到 `/root/aiTrade/backtest_results/` 目录：

- `backtest_results.csv` - 每个时间步的账户快照
- `trades.csv` - 所有执行的交易记录
- `claude_decisions.json` - Claude的决策日志
- `snapshots.json` - 详细的账户快照（包括头寸信息）
- `config.json` - 回测配置
- `report.txt` - 性能报告（运行分析后生成）
- `equity_curve.png` - 权益曲线图表
- `positions_allocation.png` - 仓位分配图表

## 性能分析

运行分析和生成图表：

```python
from performance_analyzer import PerformanceAnalyzer

analyzer = PerformanceAnalyzer('/root/aiTrade/backtest_results')
analyzer.load_results()
analyzer.calculate_metrics()
analyzer.generate_report(save_path='/root/aiTrade/backtest_results/report.txt')
analyzer.plot_equity_curve(save_path='/root/aiTrade/backtest_results/equity_curve.png')
analyzer.plot_positions_allocation(save_path='/root/aiTrade/backtest_results/positions_allocation.png')
```

## 调整交易成本

修改以下参数来调整手续费和滑点：

```python
runner = BacktestRunner(
    data_path='/root/aiTrade/baMinuteF.csv',
    initial_cash=10000.0,
    commission_rate=0.0005,  # 改为0.05%
    slippage_rate=0.001,     # 改为0.1%
    use_claude=True
)
```

然后重新运行回测。结果中的 `account_value` 和 `pnl` 会自动反映新的费用。

## 数据格式

### 输入数据 (baMinuteF.csv)

```
timestamp,fsym,tsym,open,close,high,low,volume
2025-07-01 00:00:00,BTC,USDT,65000.00,65100.00,65150.00,64950.00,1500
2025-07-01 00:01:00,BTC,USDT,65100.00,65200.00,65250.00,65050.00,1600
...
```

### 处理后数据 (data_5m_indicators.csv)

```
timestamp,fsym,tsym,open,close,high,low,volume,rsi,macd,macd_signal,macd_histogram,bb_upper,bb_middle,bb_lower,ma_5,ma_10,ma_20,atr
2025-07-01 00:00:00,BTC,USDT,65000.00,65100.00,65150.00,64950.00,7500,55.2,0.125,-0.050,0.175,65500,65000,64500,65100,65050,65020,200
...
```

## 技术指标说明

- **RSI** (相对强弱指数): 衡量动量，值域0-100，> 70超买，< 30超卖
- **MACD**: 趋势跟踪指标，由MACD线、信号线和柱状图组成
- **布林带**: 由上轨、中轨(SMA)和下轨组成，显示波动率和支撑阻力
- **移动平均线** (MA): 用于识别趋势方向（5/10/20周期）
- **ATR** (平均真实波幅): 衡量波动率大小

## Claude 提示词设计

系统自动生成提示词，让Claude根据市场数据做出交易决策。Claude的回应格式为：

```json
{
    "analysis": "市场分析",
    "decisions": [
        {
            "symbol": "BTC",
            "action": "BUY",
            "target_allocation_pct": 30,
            "reason": "因为..."
        }
    ],
    "overall_strategy": "当前策略"
}
```

## 常见问题

### Q: 如何处理数据缺口？
A: 数据预处理模块会自动删除包含缺失数据的K线。

### Q: 交易成本是如何计算的？
A:
- 手续费 = 成交额 × 手续费率
- 滑点 = 价格 × 滑点率（买入时价格上升，卖出时价格下降）
- 总成本 = 成交额 + 手续费 + 滑点影响

### Q: 如何解释负的夏普比率？
A: 负的夏普比率表示策略平均收益低于风险无资产的回报率，说明策略表现不佳。

### Q: 最大回撤是什么意思？
A: 从峰值到谷值的最大百分比下降，反映了策略最坏的亏损情况。

## 扩展功能

未来可以添加的功能：
- [ ] 多时间框架分析
- [ ] 更复杂的头寸管理规则
- [ ] 风险限制（最大头寸、杠杆限制等）
- [ ] 参数优化
- [ ] 实时交易功能
- [ ] 更多的技术指标
- [ ] 机器学习模型集成

## 免责声明

这是一个教育性工具，用于回测和研究。过去的表现不代表未来的结果。不要用于实盘交易决策。

## 许可证

MIT
