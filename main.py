# main.py
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
import asyncio
import uvicorn
import json
from bot_core import bot

app = FastAPI(title="Bybit Trading Bot API")

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# HTML для основного интерфейса
html = """
<!DOCTYPE html>
<html>
<head>
    <title>Bybit Trading Bot</title>
    <meta charset="utf-8">
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <style>
        body { 
            font-family: Arial, sans-serif; 
            margin: 0;
            padding: 20px; 
            background: #f0f2f5; 
            color: #333;
        }
        .container { 
            max-width: 1400px; 
            margin: 0 auto; 
        }
        .header { 
            background: linear-gradient(135deg, #667eea, #764ba2); 
            color: white; 
            padding: 20px; 
            border-radius: 10px; 
            text-align: center; 
            margin-bottom: 20px; 
        }
        .controls { 
            display: flex; 
            gap: 10px; 
            justify-content: center; 
            margin-bottom: 20px; 
            flex-wrap: wrap; 
        }
        .btn { 
            padding: 12px 24px; 
            border: none; 
            border-radius: 6px; 
            cursor: pointer; 
            font-weight: bold; 
            transition: all 0.3s; 
        }
        .btn-start { 
            background: #28a745; 
            color: white; 
        }
        .btn-stop { 
            background: #dc3545; 
            color: white; 
        }
        .btn-admin { 
            background: #6c757d; 
            color: white; 
        }
        .status-grid { 
            display: grid; 
            grid-template-columns: repeat(auto-fit, minmax(350px, 1fr)); 
            gap: 20px; 
            margin-bottom: 20px; 
        }
        .card { 
            background: white; 
            padding: 20px; 
            border-radius: 8px; 
            box-shadow: 0 2px 10px rgba(0,0,0,0.1); 
        }
        .card-header { 
            font-size: 1.2rem; 
            font-weight: bold; 
            margin-bottom: 15px; 
            color: #333; 
            border-bottom: 2px solid #e9ecef; 
            padding-bottom: 10px; 
        }
        .metrics { 
            display: grid; 
            grid-template-columns: 1fr 1fr; 
            gap: 15px; 
        }
        .metric { 
            text-align: center; 
            padding: 15px; 
            background: #f8f9fa; 
            border-radius: 6px; 
        }
        .metric-value { 
            font-size: 1.3rem; 
            font-weight: bold; 
            margin: 8px 0; 
        }
        .position-long { 
            color: #28a745; 
        }
        .position-short { 
            color: #dc3545; 
        }
        .position-neutral { 
            color: #6c757d; 
        }
        .error { 
            background: #f8d7da; 
            color: #721c24; 
            padding: 15px; 
            border-radius: 6px; 
            margin: 20px 0; 
        }
        .success { 
            background: #d4edda; 
            color: #155724; 
            padding: 15px; 
            border-radius: 6px; 
            margin: 20px 0; 
        }
        .warning { 
            background: #fff3cd; 
            color: #856404; 
            padding: 15px; 
            border-radius: 6px; 
            margin: 20px 0; 
        }
        .signal-positive { 
            color: #28a745; 
            font-weight: bold; 
        }
        .signal-negative { 
            color: #dc3545; 
            font-weight: bold; 
        }
        .signal-neutral { 
            color: #6c757d; 
            font-weight: bold; 
        }
        .trades { 
            max-height: 300px; 
            overflow-y: auto; 
        }
        .trade-item { 
            padding: 8px; 
            margin: 5px 0; 
            border-radius: 4px; 
            background: #f8f9fa; 
            display: flex; 
            justify-content: space-between; 
            font-size: 0.9rem; 
        }
        .trade-buy { 
            border-left: 4px solid #28a745; 
        }
        .trade-sell { 
            border-left: 4px solid #dc3545; 
        }
        .trade-order { 
            border-left: 4px solid #007bff; 
        }
        #status { 
            background: white; 
            padding: 20px; 
            border-radius: 8px; 
            box-shadow: 0 2px 10px rgba(0,0,0,0.1); 
            margin-top: 20px; 
        }
        .debug-info {
            background: #e9ecef;
            padding: 10px;
            border-radius: 4px;
            margin-top: 10px;
            font-size: 0.8rem;
        }
        .chart-container {
            height: 500px;
            margin-top: 20px;
        }
        .rsi-chart-container {
            height: 300px;
            margin-top: 20px;
        }
        .condition-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 15px;
            margin-top: 15px;
        }
        .condition-section {
            padding: 15px;
            border-radius: 6px;
            background: #f8f9fa;
        }
        .condition-section.buy {
            border-left: 4px solid #28a745;
        }
        .condition-section.sell {
            border-left: 4px solid #dc3545;
        }
        .condition-detail {
            margin: 8px 0;
            padding: 8px;
            background: white;
            border-radius: 4px;
            display: flex;
            justify-content: space-between;
        }
        .condition-ok {
            color: #28a745;
        }
        .condition-fail {
            color: #dc3545;
        }
        .condition-pending {
            color: #ffc107;
        }
        /* Модальное окно админки */
        .modal {
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0,0,0,0.5);
        }
        .modal-content {
            background-color: white;
            margin: 5% auto;
            padding: 20px;
            border-radius: 10px;
            width: 80%;
            max-width: 800px;
            max-height: 80vh;
            overflow-y: auto;
        }
        .close {
            color: #aaa;
            float: right;
            font-size: 28px;
            font-weight: bold;
            cursor: pointer;
        }
        .close:hover {
            color: black;
        }
        .config-form {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 15px;
        }
        .form-group {
            margin-bottom: 15px;
        }
        .form-group label {
            display: block;
            margin-bottom: 5px;
            font-weight: bold;
        }
        .form-group input, .form-group select {
            width: 100%;
            padding: 8px;
            border: 1px solid #ddd;
            border-radius: 4px;
            box-sizing: border-box;
        }
        .form-actions {
            grid-column: 1 / -1;
            text-align: center;
            margin-top: 20px;
        }
        .btn-save {
            background: #007bff;
            color: white;
            padding: 12px 24px;
            border: none;
            border-radius: 6px;
            cursor: pointer;
            font-weight: bold;
        }
        .btn-save:hover {
            background: #0056b3;
        }
        .password-modal {
            display: none;
            position: fixed;
            z-index: 1001;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0,0,0,0.5);
        }
        .password-content {
            background-color: white;
            margin: 15% auto;
            padding: 20px;
            border-radius: 10px;
            width: 300px;
            text-align: center;
        }
        .password-content input {
            width: 100%;
            padding: 10px;
            margin: 10px 0;
            border: 1px solid #ddd;
            border-radius: 4px;
            box-sizing: border-box;
        }
        .password-content button {
            padding: 10px 20px;
            background: #007bff;
            color: white;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            margin: 5px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🤖 Bybit Trading Bot - <span id="currentSymbol">SOLUSDT</span></h1>
            <p>Автоматическая торговля на фьючерсах Bybit</p>
        </div>
        
        <div class="controls">
            <button class="btn btn-start" onclick="startTrading()">▶️ ЗАПУСТИТЬ ТОРГОВЛЮ</button>
            <button class="btn btn-stop" onclick="stopTrading()">⏹️ ОСТАНОВИТЬ ТОРГОВЛЮ</button>
            <button class="btn btn-admin" onclick="showPasswordModal()">⚙️ АДМИН ПАНЕЛЬ</button>
            <button class="btn" style="background: #007bff; color: white;" onclick="refreshData()">🔄 ОБНОВИТЬ ДАННЫЕ</button>
        </div>
        
        <div id="status">
            <div class="warning">⏳ Ожидание подключения WebSocket...</div>
        </div>
    </div>

    <!-- Модальное окно пароля -->
    <div id="passwordModal" class="password-modal">
        <div class="password-content">
            <h3>🔐 Введите пароль администратора</h3>
            <input type="password" id="adminPassword" placeholder="Пароль">
            <br>
            <button onclick="checkPassword()">Войти</button>
            <button onclick="closePasswordModal()" style="background: #6c757d;">Отмена</button>
        </div>
    </div>

    <!-- Модальное окно админки -->
    <div id="adminModal" class="modal">
        <div class="modal-content">
            <span class="close" onclick="closeAdminPanel()">&times;</span>
            <h2>⚙️ Административная панель</h2>
            <form id="configForm" class="config-form">
                <div class="form-group">
                    <label for="symbol">Торговая пара (symbol):</label>
                    <select id="symbol">
                        <option value="SOLUSDT">SOL/USDT</option>
                        <option value="BTCUSDT">BTC/USDT</option>
                        <option value="ETHUSDT">ETH/USDT</option>
                        <option value="BNBUSDT">BNB/USDT</option>
                        <option value="XRPUSDT">XRP/USDT</option>
                        <option value="ADAUSDT">ADA/USDT</option>
                        <option value="DOGEUSDT">DOGE/USDT</option>
                        <option value="MATICUSDT">MATIC/USDT</option>
                        <option value="DOTUSDT">DOT/USDT</option>
                        <option value="LINKUSDT">LINK/USDT</option>
                        <option value="UNIUSDT">UNI/USDT</option>
                        <option value="LTCUSDT">LTC/USDT</option>
                        <option value="AVAXUSDT">AVAX/USDT</option>
                        <option value="ATOMUSDT">ATOM/USDT</option>
                        <option value="OPUSDT">OP/USDT</option>
                    </select>
                </div>
                <div class="form-group">
                    <label for="n_percent">Процент роста для продажи (n_percent):</label>
                    <input type="number" id="n_percent" step="0.1" min="0.1" max="100">
                </div>
                <div class="form-group">
                    <label for="k_percent">Процент падения для покупки (k_percent):</label>
                    <input type="number" id="k_percent" step="0.1" min="0.1" max="100">
                </div>
                <div class="form-group">
                    <label for="min_lot">Минимальный лот (min_lot):</label>
                    <input type="number" id="min_lot" step="0.01" min="0.01">
                </div>
                <div class="form-group">
                    <label for="max_pos">Максимальная позиция (max_pos):</label>
                    <input type="number" id="max_pos" step="0.1" min="0.1">
                </div>
                <div class="form-group">
                    <label for="price_offset">Отступ цены (price_offset %):</label>
                    <input type="number" id="price_offset" step="0.1" min="0.01" max="10">
                </div>
                <div class="form-group">
                    <label for="ema_fast_period">EMA быстрая (период):</label>
                    <input type="number" id="ema_fast_period" step="1" min="5" max="100">
                </div>
                <div class="form-group">
                    <label for="ema_slow_period">EMA медленная (период):</label>
                    <input type="number" id="ema_slow_period" step="1" min="10" max="200">
                </div>
                <div class="form-group">
                    <label for="rsi_period">RSI (период):</label>
                    <input type="number" id="rsi_period" step="1" min="5" max="100">
                </div>
                <div class="form-group">
                    <label for="rsi_overbought">RSI перекупленности:</label>
                    <input type="number" id="rsi_overbought" step="1" min="50" max="99">
                </div>
                <div class="form-group">
                    <label for="rsi_oversold">RSI перепроданности:</label>
                    <input type="number" id="rsi_oversold" step="1" min="1" max="50">
                </div>
                <div class="form-actions">
                    <button type="button" class="btn-save" onclick="saveConfig()">💾 СОХРАНИТЬ НАСТРОЙКИ</button>
                </div>
            </form>
        </div>
    </div>

    <script>
        let ws = null;
        let reconnectAttempts = 0;
        const maxReconnectAttempts = 10;
        let chart = null;
        let rsiChart = null;
        
        function connectWebSocket() {
            const wsUrl = `ws://${window.location.host}/ws`;
            console.log('Попытка подключения к WebSocket:', wsUrl);
            
            ws = new WebSocket(wsUrl);
            
            ws.onopen = function(event) {
                console.log('WebSocket подключен');
                reconnectAttempts = 0;
                document.getElementById('status').innerHTML = `
                    <div class="success">✅ WebSocket подключен. Ожидание данных...</div>
                `;
            };
            
            ws.onmessage = function(event) {
                try {
                    const data = JSON.parse(event.data);
                    console.log('Получены данные:', data);
                    renderStatus(data);
                    updateChart(data);
                    updateRsiChart(data);
                } catch (error) {
                    console.error('Ошибка обработки данных:', error);
                    document.getElementById('status').innerHTML = `
                        <div class="error">❌ Ошибка обработки данных: ${error.message}</div>
                    `;
                }
            };
            
            ws.onclose = function(event) {
                console.log('WebSocket отключен');
                document.getElementById('status').innerHTML = `
                    <div class="warning">⚠️ WebSocket отключен. Попытка переподключения...</div>
                `;
                
                if (reconnectAttempts < maxReconnectAttempts) {
                    reconnectAttempts++;
                    setTimeout(connectWebSocket, 3000);
                } else {
                    document.getElementById('status').innerHTML = `
                        <div class="error">❌ Не удалось подключиться к WebSocket после ${maxReconnectAttempts} попыток</div>
                    `;
                }
            };
            
            ws.onerror = function(error) {
                console.error('Ошибка WebSocket:', error);
                document.getElementById('status').innerHTML = `
                    <div class="error">❌ Ошибка WebSocket: ${error.message}</div>
                `;
            };
        }
        
        function startTrading() {
            fetch('/api/start', { method: 'POST' })
                .then(response => response.json())
                .then(data => {
                    console.log('Торговля запущена:', data);
                    alert(data.message);
                })
                .catch(error => {
                    console.error('Ошибка запуска торговли:', error);
                    alert('Ошибка: ' + error.message);
                });
        }
        
        function stopTrading() {
            fetch('/api/stop', { method: 'POST' })
                .then(response => response.json())
                .then(data => {
                    console.log('Торговля остановлена:', data);
                    alert(data.message);
                })
                .catch(error => {
                    console.error('Ошибка остановки торговли:', error);
                    alert('Ошибка: ' + error.message);
                });
        }
        
        function refreshData() {
            fetch('/api/status')
                .then(response => response.json())
                .then(data => {
                    console.log('Обновленные данные:', data);
                    renderStatus(data);
                    updateChart(data);
                    updateRsiChart(data);
                })
                .catch(error => {
                    console.error('Ошибка обновления данных:', error);
                    document.getElementById('status').innerHTML = `
                        <div class="error">❌ Ошибка обновления данных: ${error.message}</div>
                    `;
                });
        }
        
        function showPasswordModal() {
            document.getElementById('passwordModal').style.display = 'block';
            document.getElementById('adminPassword').focus();
        }
        
        function closePasswordModal() {
            document.getElementById('passwordModal').style.display = 'none';
            document.getElementById('adminPassword').value = '';
        }
        
        function checkPassword() {
            const password = document.getElementById('adminPassword').value;
            fetch('/api/check-password', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({password: password})
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    closePasswordModal();
                    openAdminPanel();
                } else {
                    alert('❌ Неверный пароль!');
                }
            })
            .catch(error => {
                console.error('Ошибка проверки пароля:', error);
                alert('Ошибка проверки пароля: ' + error.message);
            });
        }
        
        // Обработка Enter в поле пароля
        document.addEventListener('DOMContentLoaded', function() {
            document.getElementById('adminPassword').addEventListener('keypress', function(e) {
                if (e.key === 'Enter') {
                    checkPassword();
                }
            });
        });
        
        function openAdminPanel() {
            // Загружаем текущие настройки
            fetch('/api/status')
                .then(response => response.json())
                .then(data => {
                    const config = data.config || {};
                    document.getElementById('symbol').value = config.symbol || 'SOLUSDT';
                    document.getElementById('n_percent').value = config.n_percent || 5;
                    document.getElementById('k_percent').value = config.k_percent || 5;
                    document.getElementById('min_lot').value = config.min_lot || 0.1;
                    document.getElementById('max_pos').value = config.max_pos || 2;
                    document.getElementById('price_offset').value = config.price_offset || 0.3;
                    document.getElementById('ema_fast_period').value = config.ema_fast_period || 30;
                    document.getElementById('ema_slow_period').value = config.ema_slow_period || 60;
                    document.getElementById('rsi_period').value = config.rsi_period || 60;
                    document.getElementById('rsi_overbought').value = config.rsi_overbought || 65;
                    document.getElementById('rsi_oversold').value = config.rsi_oversold || 35;
                    document.getElementById('adminModal').style.display = 'block';
                })
                .catch(error => {
                    console.error('Ошибка загрузки настроек:', error);
                    alert('Ошибка загрузки настроек: ' + error.message);
                });
        }
        
        function closeAdminPanel() {
            document.getElementById('adminModal').style.display = 'none';
        }
        
        function saveConfig() {
            const config = {
                symbol: document.getElementById('symbol').value,
                n_percent: parseFloat(document.getElementById('n_percent').value),
                k_percent: parseFloat(document.getElementById('k_percent').value),
                min_lot: parseFloat(document.getElementById('min_lot').value),
                max_pos: parseFloat(document.getElementById('max_pos').value),
                price_offset: parseFloat(document.getElementById('price_offset').value),
                ema_fast_period: parseInt(document.getElementById('ema_fast_period').value),
                ema_slow_period: parseInt(document.getElementById('ema_slow_period').value),
                rsi_period: parseInt(document.getElementById('rsi_period').value),
                rsi_overbought: parseFloat(document.getElementById('rsi_overbought').value),
                rsi_oversold: parseFloat(document.getElementById('rsi_oversold').value)
            };
            
            fetch('/api/config', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(config)
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    alert('✅ Настройки успешно сохранены!');
                    closeAdminPanel();
                    refreshData();
                } else {
                    alert('❌ Ошибка сохранения: ' + data.error);
                }
            })
            .catch(error => {
                console.error('Ошибка сохранения настроек:', error);
                alert('Ошибка сохранения: ' + error.message);
            });
        }
        
        function renderStatus(data) {
            try {
                const updateTime = data.last_update ? new Date(data.last_update * 1000).toLocaleString('ru-RU') : 'Неизвестно';
                
                // Обновляем заголовок с текущим символом
                document.getElementById('currentSymbol').textContent = data.config?.symbol || 'SOLUSDT';
                
                let statusHtml = `
                    <div class="debug-info">
                        Debug: Получены данные в ${new Date().toLocaleTimeString('ru-RU')}
                    </div>
                `;
                
                if (data.error_message) {
                    statusHtml += `<div class="error"><strong>⚠️ Ошибка:</strong> ${data.error_message}</div>`;
                }
                
                statusHtml += data.trading_active ? 
                    `<div class="success">✅ Торговля АКТИВНА</div>` : 
                    `<div class="warning">⏸️ Торговля ОСТАНОВЛЕНА</div>`;
                
                // Проверяем наличие активных ордеров
                const hasActiveOrders = data.open_orders && data.open_orders.length > 0;
                
                statusHtml += `
                <div class="status-grid">
                    <div class="card">
                        <div class="card-header">📊 ОСНОВНЫЕ ПОКАЗАТЕЛИ</div>
                        <div class="metrics">
                            <div class="metric">
                                <div>💰 Текущая цена</div>
                                <div class="metric-value">${data.last_price ? '$' + parseFloat(data.last_price).toFixed(4) : '$0.0000'}</div>
                            </div>
                            <div class="metric">
                                <div>📊 Позиция</div>
                                <div class="metric-value ${getPositionClass(data.position)}">
                                    ${formatPosition(data.position, data.config?.symbol || 'SOLUSDT')}
                                </div>
                            </div>
                            <div class="metric">
                                <div>🎯 Цена отсчета</div>
                                <div class="metric-value">${data.reference_price ? '$' + parseFloat(data.reference_price).toFixed(4) : '$0.0000'}</div>
                            </div>
                            <div class="metric">
                                <div>💳 Баланс USDT</div>
                                <div class="metric-value">${data.balance ? '$' + parseFloat(data.balance).toFixed(2) : '$0.00'}</div>
                            </div>
                            <div class="metric">
                                <div>📈 PNL</div>
                                <div class="metric-value">${data.pnl ? '$' + parseFloat(data.pnl).toFixed(4) : '$0.0000'}</div>
                            </div>
                            <div class="metric">
                                <div>📊 Свечи</div>
                                <div class="metric-value">${data.candles ? data.candles.length : 0}</div>
                            </div>
                        </div>
                    </div>
                    
                    <div class="card">
                        <div class="card-header">📈 ТЕХНИЧЕСКИЕ ИНДИКАТОРЫ</div>
                        <div class="metrics">
                            <div class="metric">
                                <div>🟠 EMA${data.config ? data.config.ema_fast_period : 30}</div>
                                <div class="metric-value">${typeof data.ema30_val === 'number' ? data.ema30_val.toFixed(2) : (data.ema30_val ? parseFloat(data.ema30_val).toFixed(2) : '0.00')}</div>
                            </div>
                            <div class="metric">
                                <div>🔵 EMA${data.config ? data.config.ema_slow_period : 60}</div>
                                <div class="metric-value">${typeof data.ema60_val === 'number' ? data.ema60_val.toFixed(2) : (data.ema60_val ? parseFloat(data.ema60_val).toFixed(2) : '0.00')}</div>
                            </div>
                            <div class="metric">
                                <div>🔴 RSI (${data.config ? data.config.rsi_period : 60})</div>
                                <div class="metric-value">${typeof data.rsi_val === 'number' ? data.rsi_val.toFixed(2) : (data.rsi_val ? parseFloat(data.rsi_val).toFixed(2) : '50.00')}</div>
                            </div>
                            <div class="metric">
                                <div>🛒 Активный ордер</div>
                                <div class="metric-value">${hasActiveOrders ? '✅ Да' : '❌ Нет'}</div>
                            </div>
                            <div class="metric">
                                <div>🟢 Уровень покупки</div>
                                <div class="metric-value">${data.buy_price_level ? '$' + parseFloat(data.buy_price_level).toFixed(4) : '$0.0000'}</div>
                            </div>
                            <div class="metric">
                                <div>🔴 Уровень продажи</div>
                                <div class="metric-value">${data.sell_price_level ? '$' + parseFloat(data.sell_price_level).toFixed(4) : '$0.0000'}</div>
                            </div>
                        </div>
                    </div>
                    
                    <div class="card">
                        <div class="card-header">📡 ТОРГОВЫЕ СИГНАЛЫ</div>
                        <div class="condition-grid">
                            <div class="condition-section buy">
                                <h4>🟢 ПОКУПКА</h4>
                                <div><strong>Сигнал:</strong> <span class="${data.buy_signal ? 'signal-positive' : 'signal-negative'}">${data.buy_signal ? '✅ ДА' : '❌ НЕТ'}</span></div>
                                <div><strong>Лот:</strong> ${data.buy_lot ? parseFloat(data.buy_lot).toFixed(1) : '0.0'}</div>
                                
                                <h5 style="margin-top: 15px; border-bottom: 1px solid #ddd; padding-bottom: 5px;">Условия:</h5>
                                <div class="condition-detail">
                                    <span>Цена < ${data.buy_price_level ? parseFloat(data.buy_price_level).toFixed(4) : '0.0000'}</span>
                                    <span class="${data.buy_conditions && data.buy_conditions.price_condition ? 'condition-ok' : 'condition-fail'}">
                                        ${data.buy_conditions && data.buy_conditions.price_condition ? '✅' : '❌'}
                                    </span>
                                </div>
                                <div class="condition-detail">
                                    <span>EMA${data.config ? data.config.ema_fast_period : 30} > EMA${data.config ? data.config.ema_slow_period : 60} и цена > EMA${data.config ? data.config.ema_fast_period : 30}</span>
                                    <span class="${data.buy_conditions && data.buy_conditions.ema_condition ? 'condition-ok' : 'condition-fail'}">
                                        ${data.buy_conditions && data.buy_conditions.ema_condition ? '✅' : '❌'}
                                    </span>
                                </div>
                                <div class="condition-detail">
                                    <span>RSI < ${data.config ? data.config.rsi_oversold : 35}</span>
                                    <span class="${data.buy_conditions && data.buy_conditions.rsi_condition ? 'condition-ok' : 'condition-fail'}">
                                        ${data.buy_conditions && data.buy_conditions.rsi_condition ? '✅' : '❌'}
                                    </span>
                                </div>
                            </div>
                            
                            <div class="condition-section sell">
                                <h4>🔴 ПРОДАЖА</h4>
                                <div><strong>Сигнал:</strong> <span class="${data.sell_signal ? 'signal-positive' : 'signal-negative'}">${data.sell_signal ? '✅ ДА' : '❌ НЕТ'}</span></div>
                                <div><strong>Лот:</strong> ${data.sell_lot ? parseFloat(data.sell_lot).toFixed(1) : '0.0'}</div>
                                
                                <h5 style="margin-top: 15px; border-bottom: 1px solid #ddd; padding-bottom: 5px;">Условия:</h5>
                                <div class="condition-detail">
                                    <span>Цена > ${data.sell_price_level ? parseFloat(data.sell_price_level).toFixed(4) : '0.0000'}</span>
                                    <span class="${data.sell_conditions && data.sell_conditions.price_condition ? 'condition-ok' : 'condition-fail'}">
                                        ${data.sell_conditions && data.sell_conditions.price_condition ? '✅' : '❌'}
                                    </span>
                                </div>
                                <div class="condition-detail">
                                    <span>EMA${data.config ? data.config.ema_fast_period : 30} < EMA${data.config ? data.config.ema_slow_period : 60} и цена < EMA${data.config ? data.config.ema_fast_period : 30}</span>
                                    <span class="${data.sell_conditions && data.sell_conditions.ema_condition ? 'condition-ok' : 'condition-fail'}">
                                        ${data.sell_conditions && data.sell_conditions.ema_condition ? '✅' : '❌'}
                                    </span>
                                </div>
                                <div class="condition-detail">
                                    <span>RSI > ${data.config ? data.config.rsi_overbought : 65}</span>
                                    <span class="${data.sell_conditions && data.sell_conditions.rsi_condition ? 'condition-ok' : 'condition-fail'}">
                                        ${data.sell_conditions && data.sell_conditions.rsi_condition ? '✅' : '❌'}
                                    </span>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                
                <div class="status-grid">
                    <div class="card">
                        <div class="card-header">📋 ОТКРЫТЫЕ ОРДЕРА (${data.open_orders ? data.open_orders.length : 0})</div>
                        <div class="trades">
                            ${data.open_orders && data.open_orders.length > 0 ? 
                              data.open_orders.slice(0, 8).map(order => `
                                <div class="trade-item trade-order">
                                    <span><strong>${order.side === 'Buy' ? '🟢' : '🔴'} ${order.side}</strong></span>
                                    <span>$${parseFloat(order.price).toFixed(4)}</span>
                                    <span>${parseFloat(order.qty).toFixed(4)} ${(data.config?.symbol || 'SOLUSDT').replace('USDT', '')}</span>
                                </div>
                              `).join('') : 
                              '<p style="text-align: center; color: #6c757d;">Нет открытых ордеров</p>'}
                        </div>
                    </div>
                    
                    <div class="card">
                        <div class="card-header">📜 ИСТОРИЯ СДЕЛОК (${data.trade_history ? data.trade_history.length : 0})</div>
                        <div class="trades">
                            ${data.trade_history && data.trade_history.length > 0 ? 
                              data.trade_history.slice(0, 8).map(trade => {
                                  const execTime = trade.execTime ? new Date(parseInt(trade.execTime)).toLocaleTimeString('ru-RU') : 'Нет данных';
                                  return `
                                    <div class="trade-item trade-${trade.side === 'Buy' ? 'buy' : 'sell'}">
                                        <span><strong>${trade.side === 'Buy' ? '🟢' : '🔴'} ${trade.side}</strong></span>
                                        <span>$${parseFloat(trade.execPrice).toFixed(4)}</span>
                                        <span>${parseFloat(trade.execQty).toFixed(4)} ${(data.config?.symbol || 'SOLUSDT').replace('USDT', '')}</span>
                                        <span>${execTime}</span>
                                    </div>
                                  `;
                              }).join('') : 
                              '<p style="text-align: center; color: #6c757d;">Нет истории сделок</p>'}
                        </div>
                    </div>
                </div>
                
                <div class="card">
                    <div class="card-header">📊 ТЕХНИЧЕСКИЙ АНАЛИЗ</div>
                    <div id="chart" class="chart-container"></div>
                </div>
                
                <div class="card">
                    <div class="card-header">📊 ГРАФИК RSI</div>
                    <div id="rsiChart" class="rsi-chart-container"></div>
                </div>
                
                <div style="text-align: center; color: #6c757d; font-size: 0.9rem; margin-top: 10px;">
                    Последнее обновление: ${updateTime}
                </div>
                `;
                
                document.getElementById('status').innerHTML = statusHtml;
            } catch (error) {
                console.error('Ошибка рендеринга:', error);
                document.getElementById('status').innerHTML = `
                    <div class="error">❌ Ошибка рендеринга: ${error.message}</div>
                `;
            }
        }
        
        function updateChart(data) {
            if (!data.candles || data.candles.length < 10) return;
            
            try {
                // Подготовка данных для графика (берем последние 50 свечей)
                const candles = data.candles.slice(-50);
                const dates = candles.map(c => new Date(c.time));
                const opens = candles.map(c => c.open);
                const highs = candles.map(c => c.high);
                const lows = candles.map(c => c.low);
                const closes = candles.map(c => c.close);
                
                // Данные для уровней
                const buyLevel = data.buy_price_level || 0;
                const sellLevel = data.sell_price_level || 0;
                const referencePrice = data.reference_price || 0;
                
                // Создание трасс
                const candlestickTrace = {
                    x: dates,
                    open: opens,
                    high: highs,
                    low: lows,
                    close: closes,
                    type: 'candlestick',
                    name: data.config?.symbol || 'SOLUSDT',
                    increasing: {line: {color: '#00ff00', width: 2}}, // Ярко-зеленый
                    decreasing: {line: {color: '#ff0000', width: 2}}  // Ярко-красный
                };
                
                const traces = [candlestickTrace];
                
                // Добавляем уровни если они есть
                if (buyLevel > 0) {
                    traces.push({
                        x: [dates[0], dates[dates.length - 1]],
                        y: [buyLevel, buyLevel],
                        type: 'scatter',
                        mode: 'lines',
                        name: `Покупка (${parseFloat(buyLevel).toFixed(2)})`,
                        line: {color: '#00ff00', dash: 'dash', width: 2},
                        showlegend: true
                    });
                }
                
                if (sellLevel > 0) {
                    traces.push({
                        x: [dates[0], dates[dates.length - 1]],
                        y: [sellLevel, sellLevel],
                        type: 'scatter',
                        mode: 'lines',
                        name: `Продажа (${parseFloat(sellLevel).toFixed(2)})`,
                        line: {color: '#ff0000', dash: 'dash', width: 2},
                        showlegend: true
                    });
                }
                
                if (referencePrice > 0) {
                    traces.push({
                        x: [dates[0], dates[dates.length - 1]],
                        y: [referencePrice, referencePrice],
                        type: 'scatter',
                        mode: 'lines',
                        name: `Отсчет (${parseFloat(referencePrice).toFixed(2)})`,
                        line: {color: '#ffa500', dash: 'dot', width: 2},
                        showlegend: true
                    });
                }
                
                // Добавляем сделки на график
                if (data.trade_history && data.trade_history.length > 0) {
                    const buyTrades = data.trade_history.filter(t => t.side === 'Buy');
                    const sellTrades = data.trade_history.filter(t => t.side === 'Sell');
                    
                    if (buyTrades.length > 0) {
                        traces.push({
                            x: buyTrades.map(t => t.execTime ? new Date(parseInt(t.execTime)) : new Date()),
                            y: buyTrades.map(t => parseFloat(t.execPrice)),
                            mode: 'markers',
                            name: 'Покупки',
                            marker: {color: '#00ff00', size: 12, symbol: 'triangle-up'},
                            showlegend: true
                        });
                    }
                    
                    if (sellTrades.length > 0) {
                        traces.push({
                            x: sellTrades.map(t => t.execTime ? new Date(parseInt(t.execTime)) : new Date()),
                            y: sellTrades.map(t => parseFloat(t.execPrice)),
                            mode: 'markers',
                            name: 'Продажи',
                            marker: {color: '#ff0000', size: 12, symbol: 'triangle-down'},
                            showlegend: true
                        });
                    }
                }
                
                const layout = {
                    title: `Анализ цены ${data.config?.symbol || 'SOLUSDT'} (15-минутные свечи)`,
                    xaxis: {
                        title: 'Время',
                        type: 'date'
                    },
                    yaxis: {
                        title: 'Цена (USDT)',
                        fixedrange: true
                    },
                    template: 'plotly_dark',
                    height: 500,
                    margin: {t: 50, l: 50, r: 50, b: 50},
                    showlegend: true
                };
                
                const config = {
                    responsive: true,
                    displayModeBar: true
                };
                
                Plotly.newPlot('chart', traces, layout, config);
            } catch (error) {
                console.error('Ошибка обновления графика:', error);
            }
        }
        
        function updateRsiChart(data) {
            if (!data.rsi_history || data.rsi_history.length < 5) return;
            
            try {
                // Подготовка данных для графика RSI
                const rsiData = Array.isArray(data.rsi_history) ? data.rsi_history : [];
                const dates = rsiData.map(item => new Date(item.time));
                const rsiValues = rsiData.map(item => item.rsi);
                
                // Уровни перекупленности/перепроданности
                const overbought = data.config?.rsi_overbought || 65;
                const oversold = data.config?.rsi_oversold || 35;
                
                const traces = [
                    {
                        x: dates,
                        y: rsiValues,
                        type: 'scatter',
                        mode: 'lines',
                        name: 'RSI',
                        line: {color: '#00ffff', width: 2},
                        showlegend: true
                    },
                    {
                        x: [dates[0], dates[dates.length - 1]],
                        y: [overbought, overbought],
                        type: 'scatter',
                        mode: 'lines',
                        name: `Перекупленность (${overbought})`,
                        line: {color: '#ff0000', dash: 'dash', width: 1},
                        showlegend: true
                    },
                    {
                        x: [dates[0], dates[dates.length - 1]],
                        y: [oversold, oversold],
                        type: 'scatter',
                        mode: 'lines',
                        name: `Перепроданность (${oversold})`,
                        line: {color: '#00ff00', dash: 'dash', width: 1},
                        showlegend: true
                    },
                    {
                        x: [dates[0], dates[dates.length - 1]],
                        y: [50, 50],
                        type: 'scatter',
                        mode: 'lines',
                        name: 'Нейтральность (50)',
                        line: {color: '#ffff00', dash: 'dot', width: 1},
                        showlegend: true
                    }
                ];
                
                const layout = {
                    title: `RSI (${data.config?.rsi_period || 60}) - ${data.config?.symbol || 'SOLUSDT'}`,
                    xaxis: {
                        title: 'Время',
                        type: 'date'
                    },
                    yaxis: {
                        title: 'RSI',
                        range: [0, 100],
                        fixedrange: true
                    },
                    template: 'plotly_dark',
                    height: 300,
                    margin: {t: 50, l: 50, r: 50, b: 50},
                    showlegend: true
                };
                
                const config = {
                    responsive: true,
                    displayModeBar: false
                };
                
                Plotly.newPlot('rsiChart', traces, layout, config);
            } catch (error) {
                console.error('Ошибка обновления графика RSI:', error);
            }
        }
        
        function getPositionClass(position) {
            const pos = parseFloat(position) || 0;
            if (pos > 0) return 'position-long';
            if (pos < 0) return 'position-short';
            return 'position-neutral';
        }
        
        function formatPosition(position, symbol) {
            const pos = parseFloat(position) || 0;
            const asset = symbol ? symbol.replace('USDT', '') : 'SOL';
            if (pos > 0) return '🟢 LONG ' + Math.abs(pos).toFixed(4) + ' ' + asset;
            if (pos < 0) return '🔴 SHORT ' + Math.abs(pos).toFixed(4) + ' ' + asset;
            return '⚪ Нет позиции';
        }
        
        // Закрытие модального окна при клике вне его
        window.onclick = function(event) {
            const passwordModal = document.getElementById('passwordModal');
            const adminModal = document.getElementById('adminModal');
            if (event.target == passwordModal) {
                closePasswordModal();
            }
            if (event.target == adminModal) {
                closeAdminPanel();
            }
        }
        
        // Инициализация
        connectWebSocket();
    </script>
</body>
</html>
"""

@app.get("/")
async def get():
    return HTMLResponse(html)

@app.get("/api/status")
async def get_status():
    """Получить текущий статус через REST API"""
    status = bot.get_status()
    # Преобразуем deque в список для сериализации
    status_data = status.copy()
    status_data['candles'] = list(status_data['candles'])
    status_data['rsi_history'] = list(status_data['rsi_history'])
    return status_data

@app.post("/api/start")
async def start_trading():
    """Запустить торговлю"""
    bot.set_trading_status(True)
    return {"status": "started", "message": "✅ Торговля запущена"}

@app.post("/api/stop")
async def stop_trading():
    """Остановить торговлю"""
    bot.set_trading_status(False)
    return {"status": "stopped", "message": "⚠️ Торговля остановлена"}

@app.post("/api/config")
async def update_config(config: dict):
    """Обновить конфигурацию"""
    try:
        if bot.update_config(config):
            return {"success": True, "message": "✅ Конфигурация обновлена"}
        else:
            return {"success": False, "error": "❌ Ошибка обновления конфигурации"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@app.post("/api/check-password")
async def check_password(data: dict):
    """Проверить пароль администратора"""
    password = data.get('password', '')
    if password == bot.admin_password:
        return {"success": True}
    else:
        return {"success": False}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint для реал-тайм обновлений"""
    await websocket.accept()
    bot.add_websocket_listener(websocket)

    try:
        # Отправляем начальный статус
        status = bot.get_status()
        status['candles'] = list(status['candles'])
        status['rsi_history'] = list(status['rsi_history'])
        await websocket.send_json(status)
        print(f"Отправлены начальные данные клиенту")

        # Держим соединение открытым
        while True:
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        print("Клиент WebSocket отключен")
        bot.remove_websocket_listener(websocket)
    except Exception as e:
        print(f"Ошибка WebSocket: {e}")
        bot.remove_websocket_listener(websocket)

# Запуск торгового цикла в фоне
@app.on_event("startup")
async def startup_event():
    """Запуск торгового цикла при старте приложения"""
    print("Запуск торгового цикла...")
    # Запускаем торговый цикл в фоновом режиме
    asyncio.create_task(bot.run_trading_cycle())

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
