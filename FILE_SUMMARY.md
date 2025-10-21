# 项目文件总结

## 📦 项目结构

```
/root/aiTrade/
├── 📄 文档
│   ├── README.md                      (8.9 KB) 完整使用文档
│   ├── QUICKSTART.md                  (7.4 KB) 快速开始指南
│   ├── SYSTEM_SUMMARY.md              (9.1 KB) 系统详细说明
│   ├── IMPLEMENTATION_COMPLETE.md     (8.2 KB) 实现总结
│   ├── GET_STARTED.txt                (3.5 KB) 快速上手指南
│   ├── FILE_SUMMARY.md                (本文件)
│   └── config.yaml                    (772 B)  配置文件
│
├── 🐍 核心模块
│   ├── data_processor.py              (5.5 KB) 数据预处理和指标计算
│   ├── backtest_engine.py             (8.3 KB) 回测引擎核心
│   ├── claude_client.py               (8.5 KB) Claude API交互
│   ├── backtest_runner.py             (12 KB)  回测运行器
│   ├── performance_analyzer.py        (9.4 KB) 性能分析和可视化
│   │
│   └── 工具脚本
│       ├── test_backtest.py           (6.0 KB) 完整测试套件
│       └── run_with_custom_costs.py   (4.1 KB) 费用对比脚本
│
├── 📊 数据
│   ├── baMinuteF.csv                  (247 MB) 原始1分钟K线数据
│   ├── data_5m_indicators.csv         (生成)   5分钟K线+指标
│   │
│   └── backtest_results/ (生成)
│       ├── backtest_results.csv
│       ├── trades.csv
│       ├── claude_decisions.json
│       ├── snapshots.json
│       ├── config.json
│       ├── report.txt
│       ├── equity_curve.png
│       └── positions_allocation.png
│
└── 参考文件
    ├── expected.md                    示例格式
    └── data_processor.ipynb           原始脚本
```

## 📖 文档指南

| 文件 | 何时阅读 |
|------|--------|
| **GET_STARTED.txt** | 首先阅读这个 |
| **README.md** | 了解功能和参数 |
| **QUICKSTART.md** | 想要立即运行 |
| **SYSTEM_SUMMARY.md** | 理解系统原理 |

## 🐍 代码模块

### data_processor.py
- 加载CSV文件
- 1分钟→5分钟重采样
- 计算技术指标（RSI/MACD/布林带/MA/ATR）

### backtest_engine.py
- 管理账户和交易
- 计算手续费和滑点
- 头寸跟踪和快照

### claude_client.py
- Claude API集成
- 构建市场上下文
- 决策解析

### backtest_runner.py
- 整合所有模块
- 执行回测循环
- 保存结果

### performance_analyzer.py
- 计算KPI
- 生成报告和图表

## ⚡ 快速命令

```bash
# 测试系统
python test_backtest.py

# 运行回测
python << 'EOF'
from backtest_runner import BacktestRunner
runner = BacktestRunner(data_path='/root/aiTrade/baMinuteF.csv')
runner.load_and_prepare_data()
runner.run_backtest(max_iterations=100)
runner.save_results()
EOF
```

## 📊 文件大小

| 文件 | 大小 |
|------|------|
| baMinuteF.csv | 247 MB |
| data_processor.py | 5.5 KB |
| backtest_engine.py | 8.3 KB |
| claude_client.py | 8.5 KB |
| backtest_runner.py | 12 KB |
| performance_analyzer.py | 9.4 KB |

## ✅ 系统状态

- [x] 所有模块完成
- [x] 测试通过
- [x] 文档完整
- [x] 可投入使用
