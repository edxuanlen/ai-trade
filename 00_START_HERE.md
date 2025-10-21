# 🚀 从这里开始

欢迎使用**加密货币交易回测系统**！这个指南会帮助你快速上手。

## 📋 5分钟快速开始

### 第1步：查看系统概览（1分钟）

```bash
cat GET_STARTED.txt
```

你将看到：
- 系统能做什么
- 快速安装说明
- 常见问题答案

### 第2步：安装依赖（1分钟）

```bash
pip install pandas numpy matplotlib anthropic pyyaml
```

### 第3步：设置API密钥（1分钟）

```bash
export ANTHROPIC_AUTH_TOKEN=sk-ant-api03-...
```

### 第4步：运行测试（2分钟）

```bash
cd /root/aiTrade
python test_backtest.py
```

预期输出：
```
✓ 数据预处理: 通过
✓ 回测引擎: 通过
✓ 回测运行器: 通过
✓ 性能分析: 通过
```

完成！系统已准备就绪。

---

## 🎯 下一步该做什么？

### 选项A：快速测试（推荐）
想立即看到效果？运行50次迭代的快速回测：

```bash
python << 'EOF'
from backtest_runner import BacktestRunner

runner = BacktestRunner(data_path='/root/aiTrade/baMinuteF.csv')
runner.load_and_prepare_data()
runner.run_backtest(max_iterations=50)
runner.save_results()
runner.print_summary()
EOF
```

耗时：~40秒

### 选项B：调整费用后对比
想看费用如何影响结果？

```bash
python run_with_custom_costs.py
```

会自动对比3个成本场景。

### 选项C：完整回测
想要最终结果？

```bash
python << 'EOF'
from backtest_runner import BacktestRunner

runner = BacktestRunner(data_path='/root/aiTrade/baMinuteF.csv')
runner.load_and_prepare_data()
runner.run_backtest()  # 运行所有数据
runner.save_results()
runner.print_summary()
EOF
```

耗时：~8-10小时（可以在夜间运行）

---

## 📚 文档导航

| 文件 | 适合场景 |
|-----|--------|
| **GET_STARTED.txt** | 需要快速参考 |
| **README.md** | 了解完整功能 |
| **QUICKSTART.md** | 想要代码示例 |
| **SYSTEM_SUMMARY.md** | 理解系统设计 |

---

## 💡 常见问题

**Q: 系统需要多久才能运行？**
A: 100次迭代约42秒。完整回测需要8-10小时。

**Q: 我可以调整手续费吗？**
A: 可以！修改 `BacktestRunner` 中的 `commission_rate` 和 `slippage_rate`。

**Q: 输出文件在哪里？**
A: `/root/aiTrade/backtest_results/` 目录中。

**Q: 如果Claude API失败怎么办？**
A: 系统会记录警告并继续运行。检查你的API密钥是否正确。

---

## 🎯 我的建议

1. **立即做**：运行 `test_backtest.py` 验证系统（2分钟）
2. **然后做**：运行50次迭代快速测试（40秒）
3. **最后做**：查看生成的图表和报告（1秒）
4. **可选做**：调整参数并重新运行

---

## 📁 重要文件位置

```
系统数据:           /root/aiTrade/baMinuteF.csv
主程序:             /root/aiTrade/backtest_runner.py
测试脚本:           /root/aiTrade/test_backtest.py
回测结果:           /root/aiTrade/backtest_results/
```

---

## 🚨 遇到问题？

### 错误：ModuleNotFoundError
```bash
pip install pandas numpy matplotlib anthropic
```

### 错误：ANTHROPIC_AUTH_TOKEN not set
```bash
export ANTHROPIC_AUTH_TOKEN=your_token_here
```

### 其他问题
查看完整文档：
```bash
cat README.md
```

---

## ✅ 系统检查清单

- [ ] 依赖已安装
- [ ] API密钥已设置
- [ ] `test_backtest.py` 测试通过
- [ ] 快速回测已运行（选项A）
- [ ] 结果已查看

完成上述检查后，你就可以开始使用系统了！

---

## 🎓 学习路径

```
初学者 → 运行测试 → 快速回测 → 查看结果 → 调整参数 → 完整回测
新手   → 2分钟   → 40秒    → 1秒      → 2分钟    → 8-10小时
```

---

**祝你的回测顺利！** 🚀

有任何问题，随时查看相关文档。系统已经为你准备好了！
