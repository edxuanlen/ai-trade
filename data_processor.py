"""
数据预处理模块：处理分钟级数据到5分钟级别，计算技术指标
"""

import pandas as pd
import numpy as np
from datetime import datetime
import os

class DataProcessor:
    """数据处理器：加载、清理、聚合、计算指标"""

    def __init__(self, csv_path, symbols=None):
        self.csv_path = csv_path
        self.data = None
        self.data_5m = None
        self.symbols = symbols or ['BTC', 'ETH', 'SOL', 'BNB']

    def load_data(self):
        """加载CSV数据"""
        print(f"Loading data from {self.csv_path}...")
        self.data = pd.read_csv(self.csv_path)
        self.data['timestamp'] = pd.to_datetime(self.data['timestamp'])

        # 只保留指定的币种
        self.data = self.data[self.data['fsym'].isin(self.symbols)]
        self.data = self.data.sort_values('timestamp')
        print(f"Loaded {len(self.data)} records")
        print(f"Symbols: {sorted(self.data['fsym'].unique())}")
        print(f"Date range: {self.data['timestamp'].min()} to {self.data['timestamp'].max()}")
        return self

    def resample_to_5m(self):
        """将数据从1分钟级别重采样到5分钟级别"""
        print("Resampling to 5-minute intervals...")

        resampled_data = []

        # 按币种分组
        for symbol in self.data['fsym'].unique():
            symbol_data = self.data[self.data['fsym'] == symbol].copy()
            symbol_data = symbol_data.set_index('timestamp')

            # 定义OHLCV聚合规则
            agg_rules = {
                'open': 'first',
                'high': 'max',
                'low': 'min',
                'close': 'last',
                'volume': 'sum'
            }

            # 重采样
            symbol_5m = symbol_data.resample('5min').agg(agg_rules)

            # 删除缺失的K线（可能有数据缺口）
            symbol_5m = symbol_5m.dropna(subset=['close'])

            # 恢复timestamp列和symbol
            symbol_5m = symbol_5m.reset_index()
            symbol_5m['fsym'] = symbol
            symbol_5m['tsym'] = 'USDT'

            resampled_data.append(symbol_5m)

        self.data_5m = pd.concat(resampled_data, ignore_index=True)
        self.data_5m = self.data_5m.sort_values(['fsym', 'timestamp'])
        print(f"Resampled to {len(self.data_5m)} records (5-minute intervals)")
        return self

    def calculate_indicators(self):
        """计算技术指标"""
        print("Calculating technical indicators...")

        for symbol in self.data_5m['fsym'].unique():
            mask = self.data_5m['fsym'] == symbol
            idx = self.data_5m[mask].index

            df = self.data_5m.loc[idx, :].copy()

            # 1. RSI (14周期)
            close = df['close'].values
            delta = np.diff(close)
            gain = np.where(delta > 0, delta, 0)
            loss = np.where(delta < 0, -delta, 0)

            avg_gain = np.full(len(close), np.nan)
            avg_loss = np.full(len(close), np.nan)

            avg_gain[13] = gain[:14].mean()
            avg_loss[13] = loss[:14].mean()

            for i in range(14, len(close)):
                avg_gain[i] = (avg_gain[i-1] * 13 + gain[i-1]) / 14
                avg_loss[i] = (avg_loss[i-1] * 13 + loss[i-1]) / 14

            rs = np.where(avg_loss != 0, avg_gain / avg_loss, 0)
            rsi = 100 - (100 / (1 + rs))

            self.data_5m.loc[idx, 'rsi'] = rsi

            # 2. MACD
            exp1 = df['close'].ewm(span=12).mean()
            exp2 = df['close'].ewm(span=26).mean()
            macd_line = exp1 - exp2
            signal_line = macd_line.ewm(span=9).mean()
            histogram = macd_line - signal_line

            self.data_5m.loc[idx, 'macd'] = macd_line.values
            self.data_5m.loc[idx, 'macd_signal'] = signal_line.values
            self.data_5m.loc[idx, 'macd_histogram'] = histogram.values

            # 3. 布林带 (20周期, 2标准差)
            sma = df['close'].rolling(window=20).mean()
            std = df['close'].rolling(window=20).std()

            self.data_5m.loc[idx, 'bb_upper'] = (sma + 2 * std).values
            self.data_5m.loc[idx, 'bb_middle'] = sma.values
            self.data_5m.loc[idx, 'bb_lower'] = (sma - 2 * std).values

            # 4. 移动平均线
            self.data_5m.loc[idx, 'ma_5'] = df['close'].rolling(window=5).mean().values
            self.data_5m.loc[idx, 'ma_10'] = df['close'].rolling(window=10).mean().values
            self.data_5m.loc[idx, 'ma_20'] = df['close'].rolling(window=20).mean().values

            # 5. ATR (平均真实波幅, 14周期)
            tr1 = df['high'] - df['low']
            tr2 = np.abs(df['high'] - df['close'].shift(1))
            tr3 = np.abs(df['low'] - df['close'].shift(1))
            tr = np.maximum(tr1, np.maximum(tr2, tr3))

            atr = tr.rolling(window=14).mean()
            self.data_5m.loc[idx, 'atr'] = atr.values

        print("Indicators calculated successfully")
        return self

    def save_processed_data(self, output_path):
        """保存处理后的数据"""
        self.data_5m.to_csv(output_path, index=False)
        print(f"Processed data saved to {output_path}")
        return self

    def get_data(self):
        """获取处理后的数据"""
        return self.data_5m


if __name__ == "__main__":
    processor = DataProcessor('/root/aiTrade/baMinuteF.csv')
    processor.load_data().resample_to_5m().calculate_indicators()
    processor.save_processed_data('/root/aiTrade/data_5m_indicators.csv')

    print("\nData preview:")
    print(processor.get_data().head(100))
