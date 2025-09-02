# bot_core.py
import os
import time
import pandas as pd
import numpy as np
from pybit.unified_trading import HTTP
from ta.trend import EMAIndicator
from ta.momentum import RSIIndicator
from collections import deque
from dotenv import load_dotenv
import asyncio
import json
from typing import Dict, Any, List

# Загрузка переменных окружения
load_dotenv()

class BybitBot:
    def __init__(self):
        # Конфигурация (по умолчанию)
        self.api_key = os.getenv('API_KEY', 'gFJSaCX63ufEsfPdxI')
        self.api_secret = os.getenv('API_SECRET', 'jGxCCmDZXUdSi4jrTjrp6Eqk6jZG47lvJtQa')
        self.admin_password = os.getenv('ADMIN_PASSWORD', 'admin123')
        self.symbol = 'SOLUSDT'  # По умолчанию SOLUSDT
        self.n_percent = 5.0  # процент роста для продажи
        self.k_percent = 5.0  # процент падения для покупки
        self.min_lot = 0.1
        self.max_pos = 2.0
        self.price_offset = 0.3  # offset для limit ордера (в процентах)
        self.ema_fast_period = 30
        self.ema_slow_period = 60
        self.rsi_period = 60
        self.rsi_overbought = 65
        self.rsi_oversold = 35

        # Состояние бота
        self.trading_active = False
        self.reference_price = 0  # Цена отсчета для роста/просадки
        self.shared_data = {
            'last_price': 0,
            'position': 0,
            'position_side': '',
            'avg_price': 0,
            'balance': 0,
            'pnl': 0,
            'active_order': None,
            'ema30_val': 0,
            'ema60_val': 0,
            'rsi_val': 50,
            'last_update': time.time(),
            'candles': deque(maxlen=200),  # Увеличиваем для графика 15-минутных свечей
            'error_message': '',
            'trading_active': False,
            'reference_price': 0,
            'buy_signal': False,
            'sell_signal': False,
            'buy_price_level': 0,
            'sell_price_level': 0,
            'buy_lot': 0,
            'sell_lot': 0,
            'open_orders': [],  # Открытые ордера
            'trade_history': [],  # История сделок
            'rsi_history': [],  # История RSI для графика
            # Детали условий для визуализации
            'buy_conditions': {
                'price_condition': False,
                'ema_condition': False,
                'rsi_condition': False
            },
            'sell_conditions': {
                'price_condition': False,
                'ema_condition': False,
                'rsi_condition': False
            },
            # Параметры для админки
            'config': {
                'symbol': self.symbol,
                'n_percent': self.n_percent,
                'k_percent': self.k_percent,
                'min_lot': self.min_lot,
                'max_pos': self.max_pos,
                'price_offset': self.price_offset,
                'ema_fast_period': self.ema_fast_period,
                'ema_slow_period': self.ema_slow_period,
                'rsi_period': self.rsi_period,
                'rsi_overbought': self.rsi_overbought,
                'rsi_oversold': self.rsi_oversold
            }
        }

        # Подключение к Bybit
        try:
            self.session = HTTP(
                testnet=False,
                api_key=self.api_key,
                api_secret=self.api_secret
            )
            print("✅ Подключение к Bybit установлено")
        except Exception as e:
            print(f"❌ Ошибка подключения к Bybit: {e}")
            self.session = None

        # Слушатели WebSocket для обновлений
        self.websocket_listeners = set()

    def add_websocket_listener(self, websocket):
        """Добавить слушателя WebSocket"""
        self.websocket_listeners.add(websocket)

    def remove_websocket_listener(self, websocket):
        """Удалить слушателя WebSocket"""
        self.websocket_listeners.discard(websocket)

    async def broadcast_update(self):
        """Отправить обновление всем слушателям"""
        if not self.websocket_listeners:
            return

        data = self.get_status()
        # Преобразуем deque в список для сериализации
        data['candles'] = list(data['candles'])
        data['rsi_history'] = list(data['rsi_history'])

        disconnected = set()
        for websocket in self.websocket_listeners:
            try:
                await websocket.send_json(data)
            except Exception:
                disconnected.add(websocket)

        # Удаляем отключенных слушателей
        for websocket in disconnected:
            self.remove_websocket_listener(websocket)

    def get_status(self) -> Dict[str, Any]:
        """Получить текущий статус"""
        return self.shared_data.copy()

    def set_trading_status(self, active: bool):
        """Установить статус торговли"""
        self.trading_active = active
        self.shared_data['trading_active'] = active

        # Устанавливаем цену отсчета при запуске
        if active and self.reference_price == 0 and self.shared_data['last_price'] > 0:
            self.reference_price = self.shared_data['last_price']
            self.shared_data['reference_price'] = self.reference_price
            print(f"🎯 Цена отсчета установлена: {self.reference_price}")

        print(f"{'✅' if active else '⏸️'} Торговля {'запущена' if active else 'остановлена'}")

    def update_config(self, config: Dict[str, Any]):
        """Обновить конфигурацию"""
        try:
            # Проверяем, изменился ли символ
            new_symbol = config.get('symbol', self.symbol)
            if new_symbol != self.symbol:
                print(f"🔄 Изменение символа с {self.symbol} на {new_symbol}")
                self.symbol = new_symbol
                # Сбрасываем данные при смене символа
                self.shared_data['candles'].clear()
                self.shared_data['rsi_history'].clear()
                self.reference_price = 0
                self.shared_data['reference_price'] = 0
                # Переинициализируем данные для нового символа
                self.init_symbol_data()

            self.n_percent = float(config.get('n_percent', self.n_percent))
            self.k_percent = float(config.get('k_percent', self.k_percent))
            self.min_lot = float(config.get('min_lot', self.min_lot))
            self.max_pos = float(config.get('max_pos', self.max_pos))
            self.price_offset = float(config.get('price_offset', self.price_offset))
            self.ema_fast_period = int(config.get('ema_fast_period', self.ema_fast_period))
            self.ema_slow_period = int(config.get('ema_slow_period', self.ema_slow_period))
            self.rsi_period = int(config.get('rsi_period', self.rsi_period))
            self.rsi_overbought = float(config.get('rsi_overbought', self.rsi_overbought))
            self.rsi_oversold = float(config.get('rsi_oversold', self.rsi_oversold))

            # Обновляем конфиг в shared_data
            self.shared_data['config'] = {
                'symbol': self.symbol,
                'n_percent': self.n_percent,
                'k_percent': self.k_percent,
                'min_lot': self.min_lot,
                'max_pos': self.max_pos,
                'price_offset': self.price_offset,
                'ema_fast_period': self.ema_fast_period,
                'ema_slow_period': self.ema_slow_period,
                'rsi_period': self.rsi_period,
                'rsi_overbought': self.rsi_overbought,
                'rsi_oversold': self.rsi_oversold
            }

            print(f"⚙️ Конфигурация обновлена: symbol={self.symbol}, n_percent={self.n_percent}, k_percent={self.k_percent}")
            return True
        except Exception as e:
            print(f"❌ Ошибка обновления конфигурации: {e}")
            return False

    def init_symbol_data(self):
        """Инициализация данных для текущего символа"""
        if not self.session:
            return

        try:
            # Получение начальных свечей (больше данных для индикаторов)
            response = self.session.get_kline(
                category="linear",
                symbol=self.symbol,
                interval="15",  # 15-минутные свечи
                limit=max(100, self.ema_slow_period + 20, self.rsi_period + 20)
            )
            if response['result']['list']:
                self.shared_data['candles'].clear()
                for item in response['result']['list']:
                    self.shared_data['candles'].append({
                        'time': int(item[0]),
                        'open': float(item[1]),
                        'high': float(item[2]),
                        'low': float(item[3]),
                        'close': float(item[4]),
                    })
                self.shared_data['last_price'] = float(response['result']['list'][0][4])
                print(f"📈 Начальная цена {self.symbol}: {self.shared_data['last_price']}")

                # Устанавливаем цену отсчета если еще не установлена
                if self.reference_price == 0:
                    self.reference_price = self.shared_data['last_price']
                    self.shared_data['reference_price'] = self.reference_price
                    print(f"🎯 Цена отсчета установлена: {self.reference_price}")
            else:
                print(f"📭 Нет данных о свечах для {self.symbol}")
        except Exception as e:
            print(f"❌ Ошибка получения свечей для {self.symbol}: {e}")

    def init_data(self):
        """Инициализация данных"""
        if not self.session:
            self.shared_data['error_message'] = "Нет подключения к Bybit"
            return False

        try:
            print("🔄 Инициализация данных...")

            # Получение позиции
            try:
                pos_info = self.session.get_positions(category="linear", symbol=self.symbol)
                print(f"📊 Позиции: {pos_info}")
                if pos_info['result']['list']:
                    pos_data = pos_info['result']['list'][0]
                    position = float(pos_data['size']) if pos_data['size'] else 0
                    position_side = pos_data.get('side', '')
                    # Корректируем знак позиции в зависимости от стороны
                    if position_side == 'Sell' and position > 0:
                        position = -position
                    self.shared_data['position'] = position
                    self.shared_data['position_side'] = position_side
                    self.shared_data['avg_price'] = float(pos_data['avgPrice']) if pos_data['avgPrice'] else 0
                    self.shared_data['pnl'] = float(pos_data['unrealisedPnl']) if pos_data['unrealisedPnl'] else 0
                    print(f"✅ Позиция загружена: {self.shared_data['position']} {self.symbol} по цене {self.shared_data['avg_price']}")
                else:
                    print(f"📭 Нет открытых позиций для {self.symbol}")
            except Exception as e:
                print(f"❌ Ошибка получения позиции: {e}")
                self.shared_data['error_message'] = f"Ошибка позиции: {e}"

            # Получение баланса
            try:
                wallet_info = self.session.get_wallet_balance(accountType="UNIFIED")
                print(f"💳 Баланс: {wallet_info}")
                if wallet_info['result']['list']:
                    for coin in wallet_info['result']['list'][0]['coin']:
                        if coin['coin'] == 'USDT':
                            self.shared_data['balance'] = float(coin['walletBalance']) if coin['walletBalance'] else 0
                            print(f"✅ Баланс USDT: {self.shared_data['balance']}")
                            break
                else:
                    print("📭 Нет данных о балансе")
            except Exception as e:
                print(f"❌ Ошибка получения баланса: {e}")
                self.shared_data['error_message'] = f"Ошибка баланса: {e}"

            # Получение начальных свечей
            self.init_symbol_data()

            # Получение открытых ордеров
            self.fetch_open_orders()

            # Получение истории сделок
            self.fetch_trade_history()

            # Рассчитываем индикаторы сразу
            self.calculate_indicators()

            self.shared_data['last_update'] = time.time()
            self.shared_data['error_message'] = ''
            print("✅ Инициализация завершена")
            return True
        except Exception as e:
            error_msg = f"❌ Критическая ошибка инициализации: {e}"
            print(error_msg)
            self.shared_data['error_message'] = error_msg
            return False

    def fetch_candle(self):
        """Получение свечи"""
        if not self.session:
            return

        try:
            response = self.session.get_kline(
                category="linear",
                symbol=self.symbol,
                interval="15",  # 15-минутные свечи
                limit=5
            )
            if response['result']['list']:
                # Добавляем новые свечи
                for item in response['result']['list']:
                    # Проверяем, есть ли уже такая свеча
                    existing_times = [candle['time'] for candle in self.shared_data['candles']]
                    if int(item[0]) not in existing_times:
                        self.shared_data['candles'].append({
                            'time': int(item[0]),
                            'open': float(item[1]),
                            'high': float(item[2]),
                            'low': float(item[3]),
                            'close': float(item[4]),
                        })
                self.shared_data['last_price'] = float(response['result']['list'][0][4])
                print(f"📈 Цена {self.symbol} обновлена: {self.shared_data['last_price']}")
            self.shared_data['error_message'] = ''
        except Exception as e:
            error_msg = f"❌ Ошибка получения свечи: {e}"
            print(error_msg)
            self.shared_data['error_message'] = error_msg

    def calculate_indicators(self):
        """Расчет индикаторов"""
        candles_list = list(self.shared_data['candles'])
        required_candles = max(self.ema_slow_period, self.rsi_period) + 10

        if len(candles_list) < required_candles:
            print(f"⚠️ Недостаточно данных для индикаторов: {len(candles_list)}/{required_candles} свечей")
            return False

        try:
            df = pd.DataFrame(candles_list[-max(100, self.ema_slow_period, self.rsi_period):])
            if len(df) < max(self.ema_slow_period, self.rsi_period) + 5:
                return False

            df['ema_fast'] = EMAIndicator(df['close'], window=self.ema_fast_period).ema_indicator()
            df['ema_slow'] = EMAIndicator(df['close'], window=self.ema_slow_period).ema_indicator()
            df['rsi'] = RSIIndicator(df['close'], window=self.rsi_period).rsi()

            self.shared_data['ema30_val'] = float(df['ema_fast'].iloc[-1]) if not pd.isna(df['ema_fast'].iloc[-1]) else 0
            self.shared_data['ema60_val'] = float(df['ema_slow'].iloc[-1]) if not pd.isna(df['ema_slow'].iloc[-1]) else 0
            self.shared_data['rsi_val'] = float(df['rsi'].iloc[-1]) if not pd.isna(df['rsi'].iloc[-1]) else 50

            # Сохраняем историю RSI для графика (последние 50 значений)
            if len(df) >= 50:
                rsi_history = []
                for i in range(len(df)-50, len(df)):
                    if not pd.isna(df['rsi'].iloc[i]):
                        rsi_history.append({
                            'time': df.iloc[i]['time'] if 'time' in df.columns else candles_list[i]['time'],
                            'rsi': float(df['rsi'].iloc[i])
                        })
                self.shared_data['rsi_history'] = deque(rsi_history, maxlen=50)

            # Рассчитываем уровни покупки и продажи
            if self.reference_price > 0:
                self.shared_data['buy_price_level'] = self.reference_price * (1 - self.k_percent / 100)
                self.shared_data['sell_price_level'] = self.reference_price * (1 + self.n_percent / 100)
            else:
                self.shared_data['buy_price_level'] = 0
                self.shared_data['sell_price_level'] = 0

            # Рассчитываем лоты с проверкой на минимальную сумму ($5)
            self.shared_data['buy_lot'] = self.min_lot
            if abs(self.shared_data['position']) < self.min_lot:
                self.shared_data['buy_lot'] = 2 * self.min_lot

            self.shared_data['sell_lot'] = min(
                abs(self.shared_data['position']) * (self.n_percent / 100),
                abs(self.shared_data['position'])
            )
            if self.shared_data['sell_lot'] < self.min_lot:
                self.shared_data['sell_lot'] = abs(self.shared_data['position'])

            # Проверка минимальной суммы сделки ($5)
            if self.shared_data['last_price'] > 0:
                buy_amount = self.shared_data['buy_lot'] * self.shared_data['last_price']
                sell_amount = self.shared_data['sell_lot'] * self.shared_data['last_price']

                if buy_amount < 5:
                    # Увеличиваем лот чтобы достичь $5
                    self.shared_data['buy_lot'] = 5 / self.shared_data['last_price']

                if sell_amount < 5:
                    # Увеличиваем лот чтобы достичь $5
                    self.shared_data['sell_lot'] = 5 / self.shared_data['last_price']

            print(f"📊 Индикаторы: EMA{self.ema_fast_period}={self.shared_data['ema30_val']:.2f}, EMA{self.ema_slow_period}={self.shared_data['ema60_val']:.2f}, RSI={self.shared_data['rsi_val']:.2f}")
            self.shared_data['error_message'] = ''
            return True
        except Exception as e:
            error_msg = f"❌ Ошибка расчета индикаторов: {e}"
            print(error_msg)
            self.shared_data['error_message'] = error_msg
            return False

    def check_signals(self):
        """Проверка торговых сигналов с детализацией условий"""
        # Условия для покупки
        price_condition_buy = (
                self.shared_data['position'] <= 0 or
                (self.shared_data['avg_price'] > 0 and self.shared_data['last_price'] < self.shared_data['avg_price'] * (1 - self.k_percent / 100))
        )

        ema_condition_buy = (
                self.shared_data['ema30_val'] > self.shared_data['ema60_val'] and
                self.shared_data['last_price'] > self.shared_data['ema30_val']
        )

        # Исправленная логика RSI для покупки
        rsi_condition_buy = self.shared_data['rsi_val'] < self.rsi_oversold  # Ниже 35 для покупки

        # Сохраняем детали условий
        self.shared_data['buy_conditions'] = {
            'price_condition': bool(price_condition_buy),
            'ema_condition': bool(ema_condition_buy),
            'rsi_condition': bool(rsi_condition_buy)
        }

        self.shared_data['buy_signal'] = bool(price_condition_buy and ema_condition_buy and rsi_condition_buy)

        # Условия для продажи
        price_condition_sell = (
                self.shared_data['position'] > 0 and
                self.shared_data['avg_price'] > 0 and
                self.shared_data['last_price'] > self.shared_data['avg_price'] * (1 + self.n_percent / 100)
        )

        ema_condition_sell = (
                self.shared_data['ema30_val'] < self.shared_data['ema60_val'] and
                self.shared_data['last_price'] < self.shared_data['ema30_val']
        )

        # Исправленная логика RSI для продажи
        rsi_condition_sell = self.shared_data['rsi_val'] > self.rsi_overbought  # Выше 65 для продажи

        # Сохраняем детали условий
        self.shared_data['sell_conditions'] = {
            'price_condition': bool(price_condition_sell),
            'ema_condition': bool(ema_condition_sell),
            'rsi_condition': bool(rsi_condition_sell)
        }

        self.shared_data['sell_signal'] = bool(price_condition_sell and ema_condition_sell and rsi_condition_sell)

        print(f"📡 Сигналы: Покупка={'✅' if self.shared_data['buy_signal'] else '❌'}, Продажа={'✅' if self.shared_data['sell_signal'] else '❌'}")
        print(f"📊 Условия покупки: Цена={price_condition_buy}, EMA={ema_condition_buy}, RSI={rsi_condition_buy} ({self.shared_data['rsi_val']:.2f} < {self.rsi_oversold})")
        print(f"📊 Условия продажи: Цена={price_condition_sell}, EMA={ema_condition_sell}, RSI={rsi_condition_sell} ({self.shared_data['rsi_val']:.2f} > {self.rsi_overbought})")

    def trade_logic(self):
        """Логика торговли"""
        if not self.session:
            return

        if not self.calculate_indicators():
            return

        self.check_signals()

        # Проверка активного ордера - проверяем по API, а не по внутреннему состоянию
        try:
            orders = self.session.get_open_orders(
                category="linear",
                symbol=self.symbol
            )
            if orders['result']['list']:
                # Есть открытые ордера
                self.shared_data['active_order'] = True
            else:
                self.shared_data['active_order'] = False
        except Exception as e:
            print(f"❌ Ошибка проверки активных ордеров: {e}")
            self.shared_data['active_order'] = None

        # Если торговля не активна, то не выставляем ордера
        if not self.trading_active:
            return

        # Покупка
        if self.shared_data['buy_signal'] and abs(self.shared_data['position']) <= self.max_pos - self.min_lot:
            qty = round(self.shared_data['buy_lot'], 1)  # Округляем до 1 знака после запятой

            # Рассчитываем цену с offset для limit ордера
            order_price = self.shared_data['last_price'] * (1 - self.price_offset / 100)

            try:
                print(f"🛒 Попытка покупки: {qty} {self.symbol} по цене {order_price}")
                order = self.session.place_order(
                    category="linear",
                    symbol=self.symbol,
                    side="Buy",
                    orderType="Limit",
                    qty=str(round(qty, 4)),
                    price=str(round(order_price, 4)),
                    timeInForce="GTC",
                    positionIdx=0
                )
                print(f"📈 Ордер на покупку: {order}")
                if 'result' in order and 'orderId' in order['result']:
                    print(f"✅ Ордер на покупку размещен: {order['result']['orderId']}")
            except Exception as e:
                error_msg = f"❌ Ошибка покупки: {e}"
                print(error_msg)
                self.shared_data['error_message'] = error_msg

        # Продажа
        elif self.shared_data['sell_signal'] and abs(self.shared_data['position']) >= self.min_lot:
            qty = round(self.shared_data['sell_lot'], 1)  # Округляем до 1 знака после запятой

            # Рассчитываем цену с offset для limit ордера
            order_price = self.shared_data['last_price'] * (1 + self.price_offset / 100)

            try:
                print(f"💰 Попытка продажи: {qty} {self.symbol} по цене {order_price}")
                order = self.session.place_order(
                    category="linear",
                    symbol=self.symbol,
                    side="Sell",
                    orderType="Limit",
                    qty=str(round(qty, 4)),
                    price=str(round(order_price, 4)),
                    timeInForce="GTC",
                    positionIdx=0
                )
                print(f"📉 Ордер на продажу: {order}")
                if 'result' in order and 'orderId' in order['result']:
                    print(f"✅ Ордер на продажу размещен: {order['result']['orderId']}")
            except Exception as e:
                error_msg = f"❌ Ошибка продажи: {e}"
                print(error_msg)
                self.shared_data['error_message'] = error_msg

    def fetch_open_orders(self):
        """Получение открытых ордеров"""
        if not self.session:
            return

        try:
            orders = self.session.get_open_orders(
                category="linear",
                symbol=self.symbol
            )
            if orders['result']['list']:
                self.shared_data['open_orders'] = orders['result']['list']
                print(f"📋 Открытые ордера: {len(self.shared_data['open_orders'])}")
            else:
                self.shared_data['open_orders'] = []
        except Exception as e:
            print(f"❌ Ошибка получения открытых ордеров: {e}")

    def fetch_trade_history(self):
        """Получение истории сделок"""
        if not self.session:
            return

        try:
            trades = self.session.get_executions(
                category="linear",
                symbol=self.symbol,
                limit=20
            )
            if trades['result']['list']:
                self.shared_data['trade_history'] = trades['result']['list'][:15]  # Берем последние 15
                print(f"📜 История сделок: {len(self.shared_data['trade_history'])}")
            else:
                self.shared_data['trade_history'] = []
        except Exception as e:
            print(f"❌ Ошибка получения истории сделок: {e}")

    def update_position_status(self):
        """Обновление статуса позиции"""
        if not self.session:
            return

        try:
            # Получение позиции
            pos_info = self.session.get_positions(category="linear", symbol=self.symbol)
            if pos_info['result']['list']:
                pos_data = pos_info['result']['list'][0]
                raw_position = float(pos_data['size']) if pos_data['size'] else 0
                position_side = pos_data.get('side', '')
                # Корректируем знак позиции в зависимости от стороны
                if position_side == 'Sell' and raw_position > 0:
                    self.shared_data['position'] = -raw_position
                elif position_side == 'Buy' and raw_position > 0:
                    self.shared_data['position'] = raw_position
                else:
                    self.shared_data['position'] = raw_position
                self.shared_data['position_side'] = position_side
                self.shared_data['avg_price'] = float(pos_data['avgPrice']) if pos_data['avgPrice'] else 0
                self.shared_data['pnl'] = float(pos_data['unrealisedPnl']) if pos_data['unrealisedPnl'] else 0
                print(f"📊 Позиция обновлена: {self.shared_data['position']} {self.symbol} по цене {self.shared_data['avg_price']}")

            # Получение баланса
            wallet_info = self.session.get_wallet_balance(accountType="UNIFIED")
            if wallet_info['result']['list']:
                for coin in wallet_info['result']['list'][0]['coin']:
                    if coin['coin'] == 'USDT':
                        self.shared_data['balance'] = float(coin['walletBalance']) if coin['walletBalance'] else 0
                        print(f"💳 Баланс обновлен: {self.shared_data['balance']} USDT")
                        break

            # Обновляем открытые ордера и историю сделок
            self.fetch_open_orders()
            self.fetch_trade_history()

            self.shared_data['last_update'] = time.time()
            print(f"✅ Статус обновлен: позиция={self.shared_data['position']}, баланс={self.shared_data['balance']}, цена={self.shared_data['last_price']}")
            self.shared_data['error_message'] = ''
        except Exception as e:
            error_msg = f"❌ Ошибка обновления статуса: {e}"
            print(error_msg)
            self.shared_data['error_message'] = error_msg

    async def run_trading_cycle(self):
        """Запуск торгового цикла"""
        print("🚀 Запуск торгового бота")
        if not self.init_data():
            print("❌ Не удалось инициализировать бота")
            return

        print("✅ Бот инициализирован, запуск основного цикла")

        while True:
            try:
                print("=" * 50)
                print("🔄 Выполнение торгового цикла")
                self.fetch_candle()
                self.trade_logic()
                self.update_position_status()
                await self.broadcast_update()  # Отправляем обновление через WebSocket
                print("=" * 50)
                await asyncio.sleep(60)
            except Exception as e:
                error_msg = f"❌ Критическая ошибка в основном цикле: {e}"
                print(error_msg)
                self.shared_data['error_message'] = error_msg
                await asyncio.sleep(60)

# Создаем экземпляр бота
bot = BybitBot()
