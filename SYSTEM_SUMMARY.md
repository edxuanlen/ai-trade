# 交易回测系统 - 完整总结

## 系统概述

这是一个**基于Claude AI的加密货币交易回测系统**，设计用于评估AI驱动的交易策略。系统可以：

1. **处理实时数据流** - 从1分钟K线聚合为5分钟K线
2. **计算技术指标** - RSI、MACD、布林带、移动平均线、ATR等
3. **调用Claude API** - 每5分钟获取交易建议
4. **模拟交易执行** - 考虑手续费和滑点
5. **生成详细报告** - 性能指标、图表和交易记录

## 核心架构

```
数据流：
CSV (1分钟) → 数据预处理 → 5分钟K线 + 指标 → 回测引擎 → Claude API
                                                        ↓
                                                    执行交易
                                                        ↓
                                            账户更新 → 性能分析 → 报告 + 图表
```

## 模块说明

### 1. 数据预处理模块 (`data_processor.py`)

**职责**: 处理原始数据，计算技术指标

**关键功能**:
- 加载CSV文件
- 按币种筛选（BTC、ETH、SOL、BNB）
- 1分钟 → 5分钟重采样（OHLCV聚合）
- 计算5种技术指标：
  - **RSI**: 相对强弱指数（14周期）
  - **MACD**: 趋势指标（12/26/9）
  - **布林带**: 波动率指标（20周期，2σ）
  - **移动平均线**: MA5、MA10、MA20
  - **ATR**: 平均真实波幅（14周期）

**输入**: `baMinuteF.csv` (1分钟K线数据，3.5M条记录)

**输出**: `data_5m_indicators.csv` (5分钟K线 + 指标，127,876条记录)

**性能**: 数据处理 ~3.5秒，指标计算 ~0.25秒

### 2. 回测引擎 (`backtest_engine.py`)

**职责**: 管理账户、执行交易、跟踪头寸

**关键类**:
- `Position` - 单个头寸信息
- `Trade` - 交易记录
- `AccountSnapshot` - 账户快照
- `BacktestEngine` - 核心引擎

**核心功能**:
- 账户管理（现金、权益、持仓）
- 交易执行（含手续费和滑点计算）
- 头寸跟踪（均价、未实现盈亏等）
- 账户快照保存

**费用计算**:
```
滑点价格 = 市价 × (1 ± 滑点率)
手续费 = 交易额 × 手续费率
总成本 = 交易额 + 手续费
```

### 3. Claude API交互 (`claude_client.py`)

**职责**: 与Claude通信获取交易决策

**核心功能**:
- 构建市场上下文（价格、指标、账户状态）
- 调用Claude API
- 解析Claude回应为交易决策
- 将决策转换为具体交易指令

**Claude回应格式**:
```json
{
    "analysis": "市场分析说明",
    "decisions": [
        {
            "symbol": "BTC",
            "action": "BUY|SELL|HOLD|CLOSE",
            "target_allocation_pct": 30,
            "reason": "交易理由"
        }
    ],
    "overall_strategy": "整体策略描述"
}
```

**提示词设计**:
- 要求Claude分析趋势、动量、波动率
- 要求保留10-20%现金用于风险管理
- 指导仓位规模不超过100%

### 4. 回测运行器 (`backtest_runner.py`)

**职责**: 整合各模块，执行完整回测流程

**执行流程**:
1. 加载数据 (3.36秒)
2. 逐个5分钟周期迭代
3. 每个周期:
   - 更新市场价格
   - 调用Claude获取决策
   - 执行交易
   - 保存账户快照
4. 保存结果

**性能**: 100次迭代 ~42秒 (平均421ms/次)

**输出文件**:
- `backtest_results.csv` - 账户时间序列
- `trades.csv` - 交易记录
- `claude_decisions.json` - 决策日志
- `snapshots.json` - 详细快照
- `config.json` - 配置

### 5. 性能分析 (`performance_analyzer.py`)

**职责**: 计算KPI、生成报告和图表

**计算指标**:
- 总收益率
- 最大回撤
- 夏普比率（年化）
- 波动率（年化）
- 胜率和平均交易
- 手续费统计

**输出**:
- `report.txt` - 文字报告
- `equity_curve.png` - 权益曲线图
- `positions_allocation.png` - 仓位分配图

## 数据流详解

### 输入数据格式 (baMinuteF.csv)

```csv
timestamp,fsym,tsym,open,close,high,low,volume
2025-07-01 00:00:00,BTC,USDT,65000.00,65100.00,65150.00,64950.00,1500
2025-07-01 00:01:00,BTC,USDT,65100.00,65200.00,65250.00,65050.00,1600
```

### 处理过程

1. **加载** - 读取CSV，共3.5M条记录
2. **筛选** - 保留BTC/ETH/SOL/BNB，共639K条
3. **重采样** - 1分钟→5分钟，共127.8K条
4. **指标计算** - 添加19列指标数据

### 输出数据格式 (data_5m_indicators.csv)

```csv
timestamp,fsym,tsym,open,close,high,low,volume,rsi,macd,macd_signal,macd_histogram,bb_upper,bb_middle,bb_lower,ma_5,ma_10,ma_20,atr
2025-07-01 00:00:00,BTC,USDT,65000,65100,65150,64950,7500,55.2,0.125,-0.05,0.175,65500,65000,64500,65100,65050,65020,200
```

## 关键设计决策

### 1. 为什么是5分钟周期？
- 平衡交易频率和数据量
- Claude API响应时间约1秒，5分钟可容纳多个API调用
- 足够的历史数据用于技术指标计算

### 2. 为什么这些技术指标？
- **RSI**: 衡量过买/过卖
- **MACD**: 识别趋势反转
- **布林带**: 显示支撑/阻力
- **MA**: 确认趋势方向
- **ATR**: 评估风险规模

### 3. 为什么保留10-20%现金？
- 风险管理：应对意外情况
- 交易灵活性：有机会时快速入场
- 遵循专业交易规则

### 4. 手续费和滑点的处理
- **可配置**: 支持任意费率调整
- **模拟真实**: 包括交易成本的完整模拟
- **可比较**: 轻松对比不同成本场景

## 性能指标解释

| 指标 | 公式 | 解读 |
|-----|------|------|
| **总收益率** | (final - initial) / initial | 策略盈利能力 |
| **最大回撤** | (valley - peak) / peak | 最坏亏损情况 |
| **夏普比率** | (mean_return / std) × √periods | 风险调整收益 |
| **波动率** | std(returns) × √periods | 收益波动程度 |

## 使用场景

### 场景1: 快速原型验证
```python
runner.run_backtest(max_iterations=100)  # 500分钟数据，~1分钟完成
```

### 场景2: 策略调整测试
```python
# 调整Claude提示词后重新回测
runner.run_backtest(max_iterations=500)  # 2500分钟数据
```

### 场景3: 费用敏感性分析
```python
# 运行3个场景，比较结果
run_with_custom_costs(0.001, 0.0005)  # 标准
run_with_custom_costs(0.0005, 0.00025)  # 低费用
run_with_custom_costs(0.002, 0.001)  # 高费用
```

### 场景4: 完整回测
```python
runner.run_backtest()  # 所有127,876次迭代，需要数小时
```

## 可配置参数

### 交易成本 (回测_runner.py)
```python
BacktestRunner(
    commission_rate=0.001,    # 0.1% 手续费
    slippage_rate=0.0005,     # 0.05% 滑点
)
```

### 技术指标 (data_processor.py)
```python
# RSI参数
avg_gain[i] = (avg_gain[i-1] * 13 + gain[i-1]) / 14  # 改14为其他值

# MACD参数
exp1 = df['close'].ewm(span=12).mean()  # 改为其他值
exp2 = df['close'].ewm(span=26).mean()  # 改为其他值
```

### Claude提示词 (claude_client.py)
```python
system_prompt = """
# 可以自定义提示词，添加特定的交易规则
# 例如：
# - 只在特定时间段交易
# - 限制单笔交易大小
# - 添加特定的风险规则
"""
```

## 扩展可能性

### 短期（实现简单）
- [ ] 添加更多技术指标（KDJ、OBV等）
- [ ] 支持多时间框架
- [ ] 参数优化工具
- [ ] 实时数据源集成

### 中期（需要重构）
- [ ] 期货交易支持（杠杆、做空）
- [ ] 风险管理模块（止损、止盈）
- [ ] 投资组合优化
- [ ] 机器学习模型集成

### 长期（需要新系统）
- [ ] 实时交易执行
- [ ] 多交易所支持
- [ ] 跨资产类别交易
- [ ] 完整风控系统

## 已知限制

1. **不支持期货** - 仅限现货交易
2. **无止损止盈** - 完全由Claude控制
3. **忽略资金利率** - 期货特有
4. **无滑点预测** - 用固定率而非动态
5. **无市场影响** - 假设大额交易无影响

## 文件清单

| 文件 | 行数 | 说明 |
|------|------|------|
| `data_processor.py` | ~200 | 数据预处理 |
| `backtest_engine.py` | ~350 | 回测引擎 |
| `claude_client.py` | ~250 | API交互 |
| `backtest_runner.py` | ~300 | 运行器 |
| `performance_analyzer.py` | ~250 | 分析工具 |
| `test_backtest.py` | ~200 | 测试脚本 |
| `run_with_custom_costs.py` | ~150 | 费用对比 |
| **总计** | **~1,700** | |

## 测试覆盖

✓ 数据预处理 - 加载、重采样、指标计算
✓ 回测引擎 - 交易执行、账户管理、头寸跟踪
✓ Claude交互 - API调用、决策解析
✓ 完整流程 - 端到端回测运行
✓ 性能分析 - 指标计算、报告生成

## 快速参考

### 安装
```bash
pip install pandas numpy matplotlib anthropic
export ANTHROPIC_AUTH_TOKEN=your_token
```

### 运行
```python
from backtest_runner import BacktestRunner
runner = BacktestRunner(data_path='/root/aiTrade/baMinuteF.csv')
runner.load_and_prepare_data()
runner.run_backtest(max_iterations=100)
runner.save_results()
runner.print_summary()
```

### 分析
```python
from performance_analyzer import PerformanceAnalyzer
analyzer = PerformanceAnalyzer('/root/aiTrade/backtest_results')
analyzer.load_results()
analyzer.calculate_metrics()
analyzer.generate_report()
analyzer.plot_equity_curve()
```

## 许可和免责

- 教育目的使用
- 不代表投资建议
- 过往表现不代表未来结果
- 需自行承担交易风险
