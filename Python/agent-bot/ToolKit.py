__name__ = "mtkit"
from typing import List, Literal
import MetaTrader5 as mt5
import numpy as np
import pandas as pd

ordr_dict = {'buy': 0,
             'sell': 1}
time_perid = {
    "1m":          mt5.TIMEFRAME_M1,
    '3m':          mt5.TIMEFRAME_M3,
    '5m':          mt5.TIMEFRAME_M5,
    '15m':         mt5.TIMEFRAME_M15,
    '30m':          mt5.TIMEFRAME_M30,
    "1min":          mt5.TIMEFRAME_M1,
    '3min':          mt5.TIMEFRAME_M3,
    '5min':          mt5.TIMEFRAME_M5,
    '15min':         mt5.TIMEFRAME_M15,
    '30min':          mt5.TIMEFRAME_M30,
    '16385min':      mt5.TIMEFRAME_H1,
    '1h':          mt5.TIMEFRAME_H1,
    '4h':         mt5.TIMEFRAME_H4,
    '1d':        mt5.TIMEFRAME_D1,
    '1w':       mt5.TIMEFRAME_W1,
      }




class NotRunError(Exception):
    def __init__(self) -> None:
        super().__init__()
        pass
    


# run = mt5.initialize() # type: ignore
# print( "mt5 Conncection Status: ",  mt5.last_error()[1]) # type: ignore
# if not mt5.initialize() : # type: ignore
#     raise NotRunError (f"MetaTRader can not Run,\ncheck installation or network Connection or {mt5.last_error()[1]}") # type: ignore






class OrderRequest:
    """
    I'm here to help you with your request
    """
    def __init__(self, request: dict) -> None:
        self.request = request

    def __repr__(self) -> str:
        return f"RequestRequest({self.request})"

    def __str__(self) -> str:
        return f"RequestRequest: {self.request}"
    def __getitem__(self, key: str) -> str:        
        """
        Get the value of the request by key
        """
        if key in self.request:
            return self.request[key]
        else:
            raise KeyError(f"Key {key} not found in request")

    def __getattr__(self, name: str) -> str:
        """
        Allow attribute-like access to dictionary keys
        """
        if name in self.request:
            return self.request[name]
        raise AttributeError(f"'OrderRequest' object has no attribute '{name}'")
    def keys(self) -> List[str]:
        """
        Get the keys of the request
        """
        return list(self.request.keys())
    def values(self) -> List[str]:
        """
        Get the values of the request
        """
        return list(self.request.values())



class OrderResult:
    """
    I'm here to help you with your order result
    """
    def __init__(self, order_result: dict) -> None:
        self.order_result = order_result

    def __repr__(self) -> str:
        return f"OrderResult({self.order_result})"

    def __str__(self) -> str:
        return f"OrderResult: {self.order_result}"
    
    def __getitem__(self, key: str) -> str:
        """
        Get the value of the order result by key
        """
        if key in self.order_result:
            return self.order_result[key]
        else:
            raise KeyError(f"Key {key} not found in order result")
    def __getattr__(self, name: str) -> str:
        """
        Allow attribute-like access to dictionary keys
        """
        if name in self.order_result:
            return self.order_result[name]
        raise AttributeError(f"'OrderResult' object has no attribute '{name}'")

    def keys(self) -> List[str]:
        """
        Get the keys of the order result
        """
        return list(self.order_result.keys())
    def values(self) -> List[str]:
        """
        Get the values of the order result
        """
        return list(self.order_result.values())


def Symbol_data(sym: str, time_frame: Literal['1m', '3m', '5m', '15m', '30m', '1min', '3min', '5min', '15min', '30min', '16385min', '1h', '4h', '1d', '1w'], 
                bar_range: int, method: Literal['all','time', 'open', 'high', 'low', 'close','volume'], Open_candle: bool = False) -> pd.DataFrame | pd.Timestamp | pd.Series:
    """
    excract SYMBOL datas such as:
    ----
    method: 't' or 'time' , 'o' or'open' , 'h' or 'high', 'l' or 'low', 'c' or 'close', 'v' or 'volume'

    open_candle : means should include current open candle or not
    """
    o = 0 if Open_candle else 1
    method = method.lower().strip() # type: ignore
    # sym = sym.upper()
    if time_frame not in time_perid.keys() :
        raise KeyError (f"Insert Wrong Time Frame, the correct are {time_perid.keys()}")
    bars = mt5.copy_rates_from_pos(sym, time_perid[time_frame], o, bar_range) # type: ignore
    # print(bars)
    # assert bars , "NO Symbol with This name detectected"
    # if not bars : raise KeyError ("NO Symbol with This name detectected")

    OHLC = {'t': 0, 'o': 1, 'h': 2, 'l': 3, 'c': 4, 'v': 5, 'all' : None,
            'time': 0, 'open': 1, 'high': 2, 'low': 3, 'close': 4, 'volume': 5}
    
    if method not in OHLC.keys(): 
        raise KeyError (f'Wrong OHLC key. Corrorects Are {OHLC.keys()}')

    temp_list = np.array([i for i in bars])

    if method == 'all':
        data = pd.DataFrame([list(temp_list[i]) for i in range(len(temp_list))],
                            columns= ['Date', 'Open', 'High', 'Low', 'Close', 'Volume', '0', '1'])
        # print(data)
        data['Date'] = pd.to_datetime(data['Date'], unit = 's' )
        data.drop(['0', '1'], axis = 1, inplace=True)
        return data
  
    elif method in OHLC:
        data = np.array([temp_list[i][OHLC[method]] for i in range(len(temp_list))])
        if OHLC in ['t', 'time']:
            return pd.Series(pd.to_datetime(data, unit = 's' ))
        else :
            return pd.Series(data)
        
    else:
        raise KeyError ('unvalid keyword')



def Symbol_info(s: str):
    """
    SYMBOLs can Have difrent pips and spreads.
    maybe I can help you with that.\nBTW rr is Risk/Reward Ratio
    -
    return: spread, point
    """
    DATA: dict = mt5.symbol_info(s)._asdict() # type: ignore
    if not DATA : 
        raise KeyError ("NO Symbol with This name detectected")
    spread = DATA['spread'] 
    pip = DATA['point']


    return spread * pip , pip


# ATR
def _Average_True_Range(symbol: str, time_frame: str, period: int, Open_candle: bool = False) -> float:
    high = Symbol_data(symbol, time_frame, period, "h", Open_candle) # type: ignore
    low = Symbol_data(symbol, time_frame, period, "l", Open_candle) # type: ignore
    close = Symbol_data(symbol, time_frame, period, "c", Open_candle) # type: ignore

    true_range = []
    for i in range(1, len(high) ): # type: ignore
        high_low = high[i] - low[i] # type: ignore
        high_close = abs(high[i] - close[i-1]) # type: ignore
        low_close = abs(low[i] - close[i-1]) # type: ignore
        true_range.append(max(high_low, high_close, low_close)) # type: ignore

    # Calculate AVERAGE
    atr = np.mean(true_range[-period:])
    return round(atr, 2) # type: ignore


class SUPPORT_RESISTANCE:
    """
    I'm goint to find some Supports/Resistenc for you.
    Use 'result' Methods for Exact Numbers
    """

    def __init__(self, symbol: str, time_frame, bar_range: int = 100, n1: int = 3, n2: int = 2, line: int = 60) -> None:
        self.n1 = n1
        self.n2 = n2
        self.l = line
        self.bars = mt5.copy_rates_from_pos(  # type: ignore
            symbol, time_perid[time_frame], 1, bar_range)
        temp_list = list()

        for i in self.bars:
            # Converting to tuple and then to array to fix an error.
            temp_list.append(list(i))
        self.bars = np.array(temp_list)

    def _support(self, line: int) -> int:
        "I'm giving you Supports lines, BUt for Find Real Lines use 'reslut' method"
        self.l = line
        # n1 n2 before and after candle l
        for i in range((self.l - self.n1 + 1), self.l + 1):
            if (self.bars[:, 3][i] > self.bars[:, 3][i-1]):
                # Compare 2 Lows  to eachother

                return 0
        for i in range(self.l + 1, self.l + self.n2+1):
            # Compare 2 Lows  to eachother:
            if (self.bars[:, 3][i] < self.bars[:, 3][i-1]):
                return 0
        return 1
    # OHLC

    def _resistance(self, line: int) -> int:
        "It's time to find Resistance lines, BUt for Find Real Lines use 'reslut' method"
        self.l = line
        # n1 n2 before and after candle l
        for i in range(self.l - self.n1 + 1, self.l + 1):
            if (self.bars[:, 2][i] < self.bars[:, 2][i-1]):
                return 0
        for i in range(self.l + 1, self.l + self.n2 + 1):
            if (self.bars[:, 2][i] > self.bars[:, 2][i-1]):
                return 0
        return 1

    def result(self):
        "I'm here to show you S/R Lins Values"
        S: list[float] = []
        R: list[float] = []
        for row in range(3, (len(self.bars) - self.n2)):
            if self._support(row):
                S.append(self.bars[:, 3][row])

            if self._resistance(row):
                R.append(self.bars[:, 2][row])
        return S, R

def _amount_sl(sym,  type, percent_equity = 1):
    pe = percent_equity / 100
    # sym = sym.upper()
    type_ = type.lower()
    Buyyers : float = mt5.symbol_info_tick(sym)._asdict()['bid'] # Buyyers  # type: ignore
    Sellers : float = mt5.symbol_info_tick(sym)._asdict()['ask'] # Sellers # type: ignore
    equity = mt5.account_info()._asdict()["equity"]  # type: ignore
    amount = equity * pe
    spread, pip = Symbol_info(sym)
    spread *= pip
    # print(amount)
    if type_ == 'buy':

        sl = Buyyers - amount  

    elif type_ == 'sell':
        sl = Sellers + amount 
    else:
        raise KeyError('KeyWord UnRecugnized !')
    # print(Buyyers, sl, amount)
    return sl

def _amount_tp(sym, type, percent_equity = 1):
    pe = percent_equity / 100
    # sym = sym.upper()
    type = type.lower()
    Buyyers : float = mt5.symbol_info_tick(sym)._asdict()['bid'] # Buyyers # type: ignore
    Sellers : float = mt5.symbol_info_tick(sym)._asdict()['ask'] # Sellers # type: ignore
    equity = mt5.account_info()._asdict()["equity"] # type: ignore
    spread, pip = Symbol_info(sym)
    amount = equity * pe

    spread *= pip
    if type == 'buy':
        tp = Buyyers + amount 

    elif type == 'sell':
        tp = Sellers - amount 
    else:
        raise KeyError('KeyWord UnRecugnized !')
    
    return tp

def _pip_sl(sym,  type, pip_grade = 1):
    # sym = sym.upper()
    type_ = type.lower()
    Buyyers : float = mt5.symbol_info_tick(sym)._asdict()['bid'] # Buyyers # type: ignore
    Sellers : float = mt5.symbol_info_tick(sym)._asdict()['ask'] # Sellers  # type: ignore
    spread, pip = Symbol_info(sym)
    spread *= pip
    # print(amount)
    if type_ == 'buy':
        sl = Buyyers -  (pip * pip_grade)

    elif type_ == 'sell':
        sl = Sellers + (pip * pip_grade)
    else:
        raise KeyError('KeyWord UnRecugnized !')
    # print(Buyyers, sl, amount)
    return sl

def _pip_tp(sym, type, pip_grade = 1):
    # sym = sym.upper()
    type = type.lower()
    Buyyers : float = mt5.symbol_info_tick(sym)._asdict()['bid'] # Buyyers # type: ignore
    Sellers : float = mt5.symbol_info_tick(sym)._asdict()['ask'] # Sellers # type: ignore
    # if not Buyyers : raise KeyError ("NO Symbol with This name detectected")
    # if not Sellers : raise KeyError ("NO Symbol with This name detectected")
    spread, pip = Symbol_info(sym)


    spread *= pip
    if type == 'buy':
        tp = Sellers + (pip * pip_grade)
    elif type == 'sell':
        tp = Buyyers -  (pip * pip_grade)
    else:
        raise KeyError('KeyWord UnRecugnized !')
    
    return tp

# print(pip_sl('XAUUSD', 'buy'))

def _spread_sl(sym,  type, percent = 1):
    # sym = sym.upper()
    type_ = type.lower()
    Buyyers : float = mt5.symbol_info_tick(sym)._asdict()['bid'] # Buyyers # type: ignore
    Sellers : float = mt5.symbol_info_tick(sym)._asdict()['ask'] # Sellers # type: ignore

    spread, pip = Symbol_info(sym)

    if type_ == 'buy':

        sl = Buyyers -    (spread *  percent)

    elif type_ == 'sell':
        sl = Sellers +   (spread *  percent)
    else:
        raise KeyError('KeyWord UnRecugnized !')
    # print(Buyyers, sl, amount)
    return sl

def _spread_tp(sym, type, percent = 1):
    # sym = sym.upper()
    type = type.lower()
    Buyyers : float = mt5.symbol_info_tick(sym)._asdict()['bid'] # Buyyers # type: ignore
    Sellers : float = mt5.symbol_info_tick(sym)._asdict()['ask'] # Sellers # type: ignore

    spread, pip = Symbol_info(sym)

    # print(Buyyers + (spread * percent) )
    # spread *= pip
    if type == 'buy':
        tp = Sellers + (spread * percent) 

    elif type == 'sell':
        tp = Buyyers - (spread * percent) 
    else:
        raise KeyError('KeyWord UnRecugnized !')
    
    return tp


def _candle_sl(sym,  type, time_frame, candle_count = 1):

    # sym = sym.upper()
    type_ = type.lower()

    highs = Symbol_data(sym, time_frame , candle_count, 'h') # type: ignore
    lows = Symbol_data(sym, time_frame , candle_count, 'l') # type: ignore


    spread, pip = Symbol_info(sym)
    spread *= pip
    # print(amount)
    if type_ == 'buy':
        sl = np.mean(lows)  # type: ignore
    elif type_ == 'sell':
        sl = np.mean(highs)  # type: ignore
    else:
        raise KeyError('Sl KeyWord UnRecugnized !')

    return sl


def _candle_tp(sym, type, time_frame, candle_count = 1):

    # sym = sym.upper()
    type = type.lower()
    # sym = sym.upper()
    # type_ = type.lower()

    highs = Symbol_data(sym, time_frame , candle_count, 'h') # type: ignore
    lows = Symbol_data(sym, time_frame , candle_count, 'l') # type: ignore

    spread, pip = Symbol_info(sym)


    spread *= pip
    if type == 'buy':
        tp = np.mean(highs)  # type: ignore

    elif type == 'sell':
        tp = np.mean(lows)   # type: ignore
    else:
        raise KeyError('KeyWord UnRecugnized !')
    
    return tp


def market_order(*, symbol: str, time_frame: Literal['1m', '3m', '5m', '15m', '30m', '1h', '4h', '1d', '1w'],
                 volume: float, order_type: Literal['buy', 'sell'], deviation: int = 1, 
                 sl:  Literal['step', 'atr', 'amount', "candle", 'spread', 'pip'] | float | None = "step" ,
                 tp:  Literal['step', 'atr', 'amount', "candle", 'spread', 'pip'] | float | None = "step" ,
                 tp_rate: float = 1,
                 sl_rate: float = 1,

                 comment: str = "") -> tuple[OrderRequest, OrderResult] :
    """
    I'm responsiable to Open Deals
    -------
    if 'sl' or 'tp' is equal to -1.0, automated 'tp' and 'sl' will generate base on your 'RATIO' value.

    default value is '0.0' which means NO 'sl' or 'tp' is set.

    when you put sl and tp on auto generate: 
    `step`:
        tp_rate : 
            how much $ you want to bet on `take profit`
        sl_rate : 
            how much $ you want to bet on `sell stop`
    `step`:
        `sl_rate`:
            what precente of your euidity you want to bet for stopLoss
        `tp_rate`:
            what precente of your euidity you want to bet for takeprofit
    """
    order_type = order_type.lower().strip() # type: ignore
    if order_type not in ['buy', 'sell']:
        raise KeyError ("Order Type is Not support")
    
    tick = mt5.symbol_info_tick(symbol) # type: ignore

    SPREAD, POINT = Symbol_info(symbol)

    order_dict = {'buy': 0, 'sell': 1}
    price_dict = {'buy': tick.ask, 'sell': tick.bid}
    SPREAD *= POINT
    POINT *= 100

    buy_sl = {
        None : 0.0,
        sl : sl,
        "amount": _amount_sl(symbol, order_type, sl_rate), # type: ignore
        "step"   : price_dict[order_type]  - (POINT* sl_rate)  - SPREAD,
        "atr"   : price_dict[order_type] - _Average_True_Range(symbol , time_frame, sl_rate), # type: ignore
        "candle" : _candle_sl(symbol, order_type, time_frame, sl_rate), # type: ignore
        'spread' : _spread_sl(symbol, order_type, sl_rate), # type: ignore
        'pip'   : _pip_sl(symbol, order_type, sl_rate) # type: ignore
    }
    buy_tp = {
        None : 0.0,
        tp : tp,
        "amount":  _amount_tp(symbol, order_type, tp_rate), # type: ignore
        "step": price_dict[order_type]  + (POINT* tp_rate)  + SPREAD,
        "atr" :  price_dict[order_type] + _Average_True_Range(symbol , time_frame, tp_rate), # type: ignore
        "candle" : _candle_tp(symbol, order_type, time_frame, tp_rate), # type: ignore
        'spread' : _spread_tp(symbol, order_type, sl_rate), # type: ignore
        'pip'   : _pip_tp(symbol, order_type, sl_rate) # type: ignore


    }
    
    sell_sl = {
        None : 0.0,
        sl : sl,
        "amount": _amount_sl(symbol, order_type, sl_rate), # type: ignore
        "step": price_dict[order_type] + SPREAD + (POINT * sl_rate),
        "atr" : price_dict[order_type] + _Average_True_Range(symbol , time_frame, sl_rate), # type: ignore
        "candle" : _candle_sl(symbol, order_type, time_frame, sl_rate), # type: ignore
        'spread' : _spread_sl(symbol, order_type, sl_rate), # type: ignore
        'pip'    : _pip_sl(symbol, order_type, tp_rate) # type: ignore


    }
    sell_tp = {
        None : 0.0,
        tp : tp,
        "amount": _amount_tp(symbol,  order_type, tp_rate), # type: ignore
        "step":price_dict[order_type] - (tp_rate * POINT) + SPREAD,
        "atr"  : price_dict[order_type] - _Average_True_Range(symbol , time_frame, tp_rate), # type: ignore
        "candle" : _candle_tp(symbol, order_type, time_frame, tp_rate), # type: ignore
        'spread' : _spread_tp(symbol, order_type, sl_rate), # type: ignore
        'pip'    : _pip_tp(symbol, order_type, tp_rate) # type: ignore

    }
    # BUY
    if order_type == 'buy' :
        sl = buy_sl[sl]
        tp = buy_tp[tp]

    # SELL
    elif order_type == 'sell':
        sl = sell_sl[sl]
        tp = sell_tp[tp]


    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": symbol,
        "volume": volume,
        "type": order_dict[order_type],
        "price": price_dict[order_type],
        "sl": sl ,
        "tp": tp ,
        "deviation": deviation,
        "magic": 379,
        "comment": comment,
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_FOK, }

    try:
        order_result: dict = mt5.order_send(request)._asdict() # type: ignore
        request_result: dict = (order_result['request'])._asdict() # type: ignore
                
        return OrderRequest(request_result),  OrderResult(order_result) # type: ignore
    except Exception as _:
        return OrderRequest({'comment' : mt5.last_error()}), OrderResult({'comment' : mt5.last_error()}) # type: ignore


def close_order(ticket, deviation: int = 20) -> dict:
    """
    I'm responsiable to Close Deals
    --
    function to close an order base don ticket id
    """
    positions = mt5.positions_get(ticket=ticket) # type: ignore

    for pos in positions:
        tick = mt5.symbol_info_tick(pos.symbol) # type: ignore
        # 0 represents buy, 1 represents sell - inverting order_type to close the position
        type_dict = {0: 1, 1: 0}
        price_dict = {0: tick.ask, 1: tick.bid}

        if pos.ticket == ticket:
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "position": pos.ticket,
                "symbol": pos.symbol,
                "volume": pos.volume,
                "type": type_dict[pos.type],
                "price": price_dict[pos.type],
                "deviation": deviation,
                "magic": 100,
                "comment": "python close order",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }

            order_result = mt5.order_send(request) # type: ignore

            return order_result

    return 'Ticket does not exist' # type: ignore


def close_all_by_symbol(symbol):
    tick = mt5.symbol_info_tick(symbol) # type: ignore
    position = mt5.positions_get(symbol=symbol) # type: ignore

    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "position": position[0][0],
        "symbol": symbol,
        "volume": position[0][9],
        "type": mt5.ORDER_TYPE_BUY if position[0][5] == 1 else mt5.ORDER_TYPE_SELL,
        "price": tick.ask if position[0][5] == 1 else tick.bid,
        "deviation": 20,
        "magic": 101,
        "comment": "python close order",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_FOK,
    }
    res = mt5.order_send(request) # type: ignore
    return res


def close_all_by_ticket(ticket):
    position = mt5.positions_get(ticket=ticket) # type: ignore
    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "position": position[0][0],
        "symbol": position[0][2],
        "volume": position[0][9],
        "type": mt5.ORDER_TYPE_BUY if position[0][5] == 1 else mt5.ORDER_TYPE_SELL,
        "price": position[0][4],
        "deviation": 20,
        "magic": 101,
        "comment": "python close order",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_FOK,
    }
    res = mt5.order_send(request) # type: ignore
    return res



def kill_mt5():
    mt5.shut_down() # type: ignore
######### END ############


