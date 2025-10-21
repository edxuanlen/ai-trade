"""
Claude API 交互模块：与Claude通信获取交易建议
"""

import os
import json
from typing import Dict, List, Optional
from datetime import datetime
from anthropic import Anthropic


class ClaudeClient:
    """Claude API客户端"""

    def __init__(self, api_key: Optional[str] = None, model: str = "claude-haiku-4-5-20251001"):
        """初始化Claude客户端

        推荐模型：
        - claude-haiku-4-5-20251001 (推荐): 最新Haiku，快速且便宜
        - claude-3-5-sonnet-20241022: 更强但更贵
        """
        if api_key is None:
            # 优先使用ANTHROPIC_API_KEY，其次使用ANTHROPIC_AUTH_TOKEN
            api_key = os.getenv('ANTHROPIC_API_KEY') or os.getenv('ANTHROPIC_AUTH_TOKEN')

        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY or ANTHROPIC_AUTH_TOKEN environment variable not set")

        self.client = Anthropic(api_key=api_key)
        self.model = model
        self.conversation_history = []
        print(f"✓ Claude client initialized")
        print(f"  Model: {self.model}")

    def build_market_context(
        self,
        timestamp: datetime,
        current_prices: Dict[str, float],
        indicators: Dict[str, Dict[str, float]],
        account_value: float,
        positions: Dict[str, Dict],
        cash: float
    ) -> str:
        """构建市场上下文"""

        context = f"""
## 当前市场数据 (时间: {timestamp.isoformat()})

### 账户状态
- 账户总值: ${account_value:,.2f}
- 可用现金: ${cash:,.2f}
- 持仓数量: {len([p for p in positions.values() if p['quantity'] > 0])}

### 当前价格
"""
        for symbol, price in current_prices.items():
            context += f"- {symbol}: ${price:,.2f}\n"

        context += "\n### 技术指标\n"
        for symbol, symbol_indicators in indicators.items():
            context += f"\n#### {symbol}\n"
            for indicator_name, value in symbol_indicators.items():
                if isinstance(value, float):
                    context += f"  - {indicator_name}: {value:.2f}\n"
                else:
                    context += f"  - {indicator_name}: {value}\n"

        context += "\n### 当前持仓\n"
        if positions:
            for symbol, pos in positions.items():
                if pos['quantity'] > 0:
                    context += f"- {symbol}: {pos['quantity']:.4f} 单位 (成本价: ${pos['entry_price']:.2f}, 现价: ${pos['current_price']:.2f}, 未实现PnL: ${pos['unrealized_pnl']:.2f})\n"
        else:
            context += "- 无持仓\n"

        return context

    def get_trading_decision(
        self,
        timestamp: datetime,
        current_prices: Dict[str, float],
        indicators: Dict[str, Dict[str, float]],
        account_value: float,
        positions: Dict[str, Dict],
        cash: float,
        symbols: List[str]
    ) -> Dict:
        """获取交易决策"""

        market_context = self.build_market_context(
            timestamp, current_prices, indicators, account_value, positions, cash
        )

        # 构建系统提示
        system_prompt = """你是一个专业的加密货币交易顾问。你的任务是根据市场数据和技术指标提供交易建议。

你应该分析以下方面：
1. 趋势方向（使用MA和MACD）
2. 动量（使用RSI）
3. 波动率和支撑阻力（使用布林带）
4. 风险管理（不要过度杠杆，保留足够现金）

你的回应必须是以下JSON格式，不要包含其他文本：
{
    "analysis": "简洁的市场分析（最多50字）",
    "decisions": [
        {
            "symbol": "BTC",
            "action": "HOLD",
            "target_allocation_pct": 30,
            "reason": "简洁的理由（最多30字）"
        }
    ],
    "overall_strategy": "当前整体策略简述（最多80字）"
}

IMPORTANT:
- 保持简洁！analysis最多50字，reason最多30字，overall_strategy最多80字
- 必须返回完整有效的JSON，确保所有引号和括号都正确闭合
- 每个决策中的target_allocation_pct表示该资产应占账户总值的百分比
- 可用的action有：BUY（增加持仓）、SELL（减少持仓）、HOLD（保持持仓）、CLOSE（平仓）
- 确保所有allocation加起来不超过100%（保留10-20%现金用于机会和风险管理）"""

        user_message = f"""
基于以下市场数据，请提供交易决策：

{market_context}

请注意：
- 初始账户资金为 $10,000
- 考虑风险管理和头寸规模管理
- 只提供 JSON 格式的回应
"""

        # 添加到对话历史
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=2048,  # 增加到2048以确保JSON完整
                system=system_prompt,
                messages=self.conversation_history
            )

            assistant_message = response.content[0].text

            # 添加助手回应到历史
            self.conversation_history.append({
                "role": "assistant",
                "content": assistant_message
            })

            # 解析JSON回应（处理可能的markdown代码块）
            json_text = assistant_message.strip()
            # 移除可能的 ```json 和 ``` 标记
            if json_text.startswith('```json'):
                json_text = json_text[7:]  # 移除 ```json
            if json_text.startswith('```'):
                json_text = json_text[3:]  # 移除 ```
            if json_text.endswith('```'):
                json_text = json_text[:-3]  # 移除结尾的 ```
            json_text = json_text.strip()

            try:
                decision_data = json.loads(json_text)
            except json.JSONDecodeError:
                # 尝试修复不完整的JSON（添加缺失的引号和括号）
                if not json_text.endswith('}'):
                    # 尝试找到最后一个完整的字段
                    # 简单修复：如果overall_strategy未闭合，尝试补全
                    if '"overall_strategy":' in json_text and not json_text.rstrip().endswith('"}'):
                        # 截断到最后一个完整的decisions项
                        if '"decisions":' in json_text:
                            # 找到decisions数组的结束位置
                            last_bracket = json_text.rfind(']')
                            if last_bracket > 0:
                                json_text = json_text[:last_bracket+1]
                                json_text += '\n}'

                decision_data = json.loads(json_text)

            return {
                'success': True,
                'timestamp': timestamp.isoformat(),
                'analysis': decision_data.get('analysis', ''),
                'decisions': decision_data.get('decisions', []),
                'overall_strategy': decision_data.get('overall_strategy', ''),
                'raw_response': assistant_message
            }

        except json.JSONDecodeError as e:
            # 保存失败的响应到文件以便调试
            import os
            os.makedirs('debug_logs', exist_ok=True)
            error_log_path = f'debug_logs/parse_error_{timestamp.strftime("%Y%m%d_%H%M%S")}.txt'
            with open(error_log_path, 'w', encoding='utf-8') as f:
                f.write(f"=== JSON Parse Error ===\n")
                f.write(f"Error: {str(e)}\n")
                f.write(f"Timestamp: {timestamp}\n\n")
                f.write(f"=== Original Response ===\n")
                f.write(assistant_message)
                f.write(f"\n\n=== Processed JSON Text ===\n")
                f.write(json_text)

            print(f"  [DEBUG] Parse error logged to {error_log_path}")

            return {
                'success': False,
                'timestamp': timestamp.isoformat(),
                'error': f"Failed to parse Claude response: {str(e)}",
                'raw_response': assistant_message
            }
        except Exception as e:
            return {
                'success': False,
                'timestamp': timestamp.isoformat(),
                'error': f"API call failed: {str(e)}"
            }

    def parse_decisions_to_trades(
        self,
        decisions: List[Dict],
        current_prices: Dict[str, float],
        positions: Dict[str, Dict],
        account_value: float,
        cash: float
    ) -> List[Dict]:
        """将Claude的决策转换为具体的交易指令"""

        trades = []

        for decision in decisions:
            symbol = decision.get('symbol')
            action = decision.get('action')
            target_allocation_pct = decision.get('target_allocation_pct', 0)

            if symbol not in current_prices:
                continue

            price = current_prices[symbol]
            current_position = positions.get(symbol, {'quantity': 0, 'market_value': 0})
            current_value = current_position.get('market_value', 0)
            target_value = account_value * (target_allocation_pct / 100)

            if action == 'BUY':
                # 如果目标价值 > 当前价值，则买入
                if target_value > current_value:
                    buy_value = target_value - current_value
                    quantity = buy_value / price
                    if quantity > 0:
                        trades.append({
                            'symbol': symbol,
                            'action': 'BUY',
                            'quantity': quantity,
                            'price': price,
                            'target_allocation_pct': target_allocation_pct,
                            'reason': decision.get('reason', '')
                        })

            elif action == 'SELL':
                # 如果目标价值 < 当前价值，则卖出
                if target_value < current_value and current_position['quantity'] > 0:
                    sell_value = current_value - target_value
                    quantity = min(sell_value / price, current_position['quantity'])
                    if quantity > 0:
                        trades.append({
                            'symbol': symbol,
                            'action': 'SELL',
                            'quantity': quantity,
                            'price': price,
                            'target_allocation_pct': target_allocation_pct,
                            'reason': decision.get('reason', '')
                        })

            elif action == 'CLOSE':
                # 平仓
                if current_position['quantity'] > 0:
                    trades.append({
                        'symbol': symbol,
                        'action': 'SELL',
                        'quantity': current_position['quantity'],
                        'price': price,
                        'target_allocation_pct': 0,
                        'reason': decision.get('reason', '')
                    })

            elif action == 'HOLD':
                # 不操作
                pass

        return trades

    def clear_history(self):
        """清除对话历史（重新开始对话）"""
        self.conversation_history = []

    def get_conversation_history(self) -> List[Dict]:
        """获取对话历史"""
        return self.conversation_history


if __name__ == "__main__":
    """简单测试Claude API连接"""
    import os
    from datetime import datetime

    print("=" * 80)
    print("Claude API 连接测试")
    print("=" * 80)

    # 检查API密钥
    api_key = os.getenv('ANTHROPIC_API_KEY') or os.getenv('ANTHROPIC_AUTH_TOKEN')
    if not api_key:
        print("\n✗ 错误: API密钥未设置")
        print("请运行: export ANTHROPIC_AUTH_TOKEN=your_key_here")
        exit(1)

    print(f"\n✓ API密钥已找到: {api_key[:30]}...")

    try:
        # 创建客户端
        print("\n步骤1: 初始化Claude客户端...")
        client = ClaudeClient()

        # 测试简单调用
        print("\n步骤2: 测试简单API调用...")
        test_prices = {'BTC': 65000, 'ETH': 3000, 'SOL': 200, 'BNB': 600}
        test_indicators = {
            'BTC': {
                'price': 65000, 'open': 64900, 'high': 65100, 'low': 64800, 'volume': 1500,
                'rsi': 55.2, 'macd': 120.5, 'macd_signal': 100.3, 'macd_histogram': 20.2,
                'bb_upper': 66000, 'bb_middle': 65000, 'bb_lower': 64000,
                'ma_5': 64950, 'ma_10': 64900, 'ma_20': 64800, 'atr': 500
            },
            'ETH': {
                'price': 3000, 'open': 2990, 'high': 3010, 'low': 2980, 'volume': 5000,
                'rsi': 58.5, 'macd': 8.2, 'macd_signal': 6.5, 'macd_histogram': 1.7,
                'bb_upper': 3050, 'bb_middle': 3000, 'bb_lower': 2950,
                'ma_5': 2995, 'ma_10': 2990, 'ma_20': 2985, 'atr': 50
            },
            'SOL': {
                'price': 200, 'open': 199, 'high': 201, 'low': 198, 'volume': 10000,
                'rsi': 52.3, 'macd': -1.5, 'macd_signal': -2.0, 'macd_histogram': 0.5,
                'bb_upper': 205, 'bb_middle': 200, 'bb_lower': 195,
                'ma_5': 199.5, 'ma_10': 199, 'ma_20': 198.5, 'atr': 5
            },
            'BNB': {
                'price': 600, 'open': 598, 'high': 602, 'low': 597, 'volume': 2000,
                'rsi': 50.0, 'macd': 0.5, 'macd_signal': 0.3, 'macd_histogram': 0.2,
                'bb_upper': 610, 'bb_middle': 600, 'bb_lower': 590,
                'ma_5': 599, 'ma_10': 598, 'ma_20': 597, 'atr': 10
            }
        }

        result = client.get_trading_decision(
            timestamp=datetime.now(),
            current_prices=test_prices,
            indicators=test_indicators,
            account_value=10000,
            positions={},
            cash=10000,
            symbols=['BTC', 'ETH', 'SOL', 'BNB']
        )

        print("\n步骤3: 检查API响应...")
        if result['success']:
            print("\n" + "=" * 80)
            print("✓✓✓ API测试成功！")
            print("=" * 80)
            print(f"\nClaude分析: {result['analysis']}")
            print(f"\n决策数量: {len(result['decisions'])}")
            print("\n决策详情:")
            for i, decision in enumerate(result['decisions'], 1):
                print(f"  {i}. {decision['symbol']}: {decision['action']} "
                      f"(目标仓位: {decision['target_allocation_pct']}%)")
                print(f"     理由: {decision['reason']}")
            print("\n总体策略: " + result['overall_strategy'])
            print("\n" + "=" * 80)
            print("✓ Claude API工作正常，可以开始回测！")
            print("=" * 80)
        else:
            print("\n" + "=" * 80)
            print("✗✗✗ API调用失败")
            print("=" * 80)
            print(f"错误信息: {result.get('error', 'Unknown error')}")
            if 'raw_response' in result:
                print(f"原始响应: {result['raw_response']}")
            print("\n可能的原因:")
            print("  1. API密钥无效或过期")
            print("  2. 网络连接问题")
            print("  3. API配额已用完")
            print("\n请检查: https://console.anthropic.com/")

    except Exception as e:
        print("\n" + "=" * 80)
        print("✗✗✗ 测试失败")
        print("=" * 80)
        print(f"异常: {str(e)}")
        import traceback
        traceback.print_exc()
        print("\n请检查:")
        print("  1. anthropic库是否已安装: pip install anthropic")
        print("  2. API密钥是否正确设置")
        print("  3. 网络连接是否正常")
