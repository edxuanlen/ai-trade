"""
回测引擎模块：管理账户、执行交易、模拟交易过程
"""

import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
import json


@dataclass
class Position:
    """头寸信息"""
    symbol: str
    quantity: float = 0.0
    entry_price: float = 0.0
    entry_time: datetime = None
    current_price: float = 0.0

    def market_value(self) -> float:
        """头寸市值"""
        return self.quantity * self.current_price

    def unrealized_pnl(self) -> float:
        """未实现盈亏"""
        if self.quantity == 0:
            return 0.0
        return (self.current_price - self.entry_price) * self.quantity


@dataclass
class Trade:
    """交易记录"""
    timestamp: datetime
    symbol: str
    action: str  # 'BUY' or 'SELL'
    quantity: float
    price: float
    fee: float
    commission_rate: float
    slippage_rate: float

    def total_cost(self) -> float:
        """交易总成本（包括手续费）"""
        return self.quantity * self.price + self.fee

    def to_dict(self):
        return {
            'timestamp': self.timestamp.isoformat(),
            'symbol': self.symbol,
            'action': self.action,
            'quantity': self.quantity,
            'price': self.price,
            'fee': self.fee,
            'commission_rate': self.commission_rate,
            'slippage_rate': self.slippage_rate,
            'total_cost': self.total_cost()
        }


@dataclass
class AccountSnapshot:
    """账户快照"""
    timestamp: datetime
    cash: float
    positions: Dict[str, Position] = field(default_factory=dict)
    total_equity: float = 0.0
    portfolio_value: float = 0.0

    def to_dict(self):
        return {
            'timestamp': self.timestamp.isoformat(),
            'cash': self.cash,
            'total_equity': self.total_equity,
            'portfolio_value': self.portfolio_value,
            'positions': {k: v.to_dict() if hasattr(v, 'to_dict') else
                          {'symbol': v.symbol, 'quantity': v.quantity,
                           'entry_price': v.entry_price, 'current_price': v.current_price,
                           'market_value': v.market_value(), 'unrealized_pnl': v.unrealized_pnl()}
                          for k, v in self.positions.items()}
        }

    def to_dict_position(self, pos: Position):
        return {
            'symbol': pos.symbol,
            'quantity': pos.quantity,
            'entry_price': pos.entry_price,
            'current_price': pos.current_price,
            'market_value': pos.market_value(),
            'unrealized_pnl': pos.unrealized_pnl()
        }


class BacktestEngine:
    """回测引擎"""

    def __init__(
        self,
        initial_cash: float = 10000.0,
        commission_rate: float = 0.001,  # 0.1%
        slippage_rate: float = 0.0005,   # 0.05%
    ):
        self.initial_cash = initial_cash
        self.cash = initial_cash
        self.positions: Dict[str, Position] = {}
        self.trades: List[Trade] = []
        self.snapshots: List[AccountSnapshot] = []
        self.commission_rate = commission_rate
        self.slippage_rate = slippage_rate
        self.total_realized_pnl = 0.0

    def update_prices(self, price_dict: Dict[str, float], timestamp: datetime):
        """更新所有头寸的当前价格"""
        for symbol, price in price_dict.items():
            if symbol in self.positions and self.positions[symbol].quantity > 0:
                # 只更新有持仓的价格
                self.positions[symbol].current_price = price

    def get_position(self, symbol: str) -> Position:
        """获取或创建头寸"""
        if symbol not in self.positions:
            self.positions[symbol] = Position(symbol=symbol)
        return self.positions[symbol]

    def execute_trade(
        self,
        symbol: str,
        action: str,  # 'BUY' or 'SELL'
        quantity: float,
        price: float,
        timestamp: datetime
    ) -> bool:
        """执行交易"""
        if quantity <= 0:
            return False

        # 计算滑点和手续费
        slippage_price = price * (1 + (self.slippage_rate if action == 'BUY' else -self.slippage_rate))

        fee = quantity * slippage_price * self.commission_rate
        total_cost = quantity * slippage_price + fee

        if action == 'BUY':
            if self.cash < total_cost:
                print(f"Warning: Insufficient cash. Required: {total_cost}, Available: {self.cash}")
                return False

            self.cash -= total_cost
            pos = self.get_position(symbol)
            if pos.quantity > 0:
                # 加仓：更新均价
                pos.entry_price = (pos.entry_price * pos.quantity + slippage_price * quantity) / (pos.quantity + quantity)
            else:
                # 新建头寸
                pos.entry_price = slippage_price
                pos.entry_time = timestamp
            pos.quantity += quantity
            pos.current_price = slippage_price

        elif action == 'SELL':
            pos = self.get_position(symbol)
            if pos.quantity < quantity:
                print(f"Warning: Insufficient position. Have: {pos.quantity}, Sell: {quantity}")
                return False

            # DEBUG: 打印卖出信息
            if False:  # 设为True启用debug
                print(f"  SELL {symbol}: qty={quantity:.8f}, price={price:.2f}, slippage_price={slippage_price:.2f}")
                print(f"       before: pos.qty={pos.quantity:.8f}, pos.current_price={pos.current_price:.2f}")

            self.cash += quantity * slippage_price - fee
            realized_pnl = (slippage_price - pos.entry_price) * quantity
            self.total_realized_pnl += realized_pnl
            pos.quantity -= quantity

            if pos.quantity == 0:
                # 平仓后重置所有数据
                pos.entry_price = 0.0
                pos.entry_time = None
                pos.current_price = 0.0
            else:
                # 还有持仓则更新当前价格
                pos.current_price = slippage_price

            # DEBUG
            if False:  # 设为True启用debug
                print(f"       after: pos.qty={pos.quantity:.8f}, pos.current_price={pos.current_price:.2f}")

        # 记录交易
        trade = Trade(
            timestamp=timestamp,
            symbol=symbol,
            action=action,
            quantity=quantity,
            price=price,
            fee=fee,
            commission_rate=self.commission_rate,
            slippage_rate=self.slippage_rate
        )
        self.trades.append(trade)
        return True

    def get_account_value(self) -> float:
        """获取账户总值（现金 + 持仓市值）"""
        positions_value = sum(pos.market_value() for pos in self.positions.values())
        return self.cash + positions_value

    def take_snapshot(self, timestamp: datetime):
        """保存账户快照"""
        positions_copy = {k: Position(
            symbol=v.symbol,
            quantity=v.quantity,
            entry_price=v.entry_price,
            entry_time=v.entry_time,
            current_price=v.current_price
        ) for k, v in self.positions.items()}

        snapshot = AccountSnapshot(
            timestamp=timestamp,
            cash=self.cash,
            positions=positions_copy,
            total_equity=self.get_account_value(),
            portfolio_value=self.get_account_value()
        )
        self.snapshots.append(snapshot)
        return snapshot

    def get_portfolio_summary(self) -> Dict:
        """获取投资组合摘要"""
        total_equity = self.get_account_value()
        portfolio_return = (total_equity - self.initial_cash) / self.initial_cash * 100
        unrealized_pnl = sum(pos.unrealized_pnl() for pos in self.positions.values())

        return {
            'timestamp': datetime.now().isoformat(),
            'initial_cash': self.initial_cash,
            'current_cash': self.cash,
            'positions_value': total_equity - self.cash,
            'total_equity': total_equity,
            'portfolio_return_pct': portfolio_return,
            'realized_pnl': self.total_realized_pnl,
            'unrealized_pnl': unrealized_pnl,
            'total_pnl': self.total_realized_pnl + unrealized_pnl,
            'positions_count': len([p for p in self.positions.values() if p.quantity > 0])
        }

    def set_commission_rate(self, rate: float):
        """设置手续费率"""
        self.commission_rate = rate

    def set_slippage_rate(self, rate: float):
        """设置滑点率"""
        self.slippage_rate = rate

    def get_trades_dataframe(self) -> pd.DataFrame:
        """获取交易记录数据框"""
        if not self.trades:
            return pd.DataFrame()
        return pd.DataFrame([t.to_dict() for t in self.trades])

    def get_snapshots_dataframe(self) -> pd.DataFrame:
        """获取账户快照数据框"""
        if not self.snapshots:
            return pd.DataFrame()
        return pd.DataFrame([s.to_dict() for s in self.snapshots])
