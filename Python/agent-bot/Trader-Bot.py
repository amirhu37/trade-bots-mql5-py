
# # Imports
import zoneinfo
from pandas.core.frame import DataFrame


import ta
import ta.momentum
import ta.trend
import ta.volume
from pathlib import Path

# General imports
import csv
import json
import os
from time import sleep
from datetime import datetime, time, timezone

# use for connecting to MetaTrader 5
import MetaTrader5 as mt5
import pandas as pd

# toolkits we need
import ToolKit as tk
import torch
import torch.nn.functional as F

# import model structure
from Policy_Network_Structure import PolicyNetwork
from torch.distributions import Categorical

if not mt5.initialize(): # type: ignore
	Exception("initialize() failed, error code =",mt5.last_error()) # type: ignore
else:
	print( "mt5 Conncection Status: ",  mt5.last_error()[1]) # type: ignore


device = torch.device("cpu")


# gmtime_market = time.strftime("%H:%M", time.gmtime())


london_market = "08:00"
NYC_market = "13:00"

market_time = [london_market, NYC_market]



# مسیر پوشه جاری پروژه
base_path = Path(__file__).resolve().parent

# to string
base_path = str(base_path)
print(f'Base Path: \n{base_path}')


# # symbols and setting


symbol = "EURUSD"
symbol_info = mt5.symbol_info(symbol)._asdict()  # type: ignore # Check if the symbol is available
date = datetime.now().date().strftime("%Y-%m-%d")
timefrmame_as_int = 5 # 5 minutes t.imeframe
time_frame_as_str = '5m'  # 5 minutes timeframe as string
# Check if the symbol is available
if not symbol_info or not symbol_info['visible']:
	print(f"Symbol {symbol} is not available or not visible.")
	
one_positions_at_a_time = True  # Only one position at a time

order = {
	0 : 'buy',
	1: 'sell',
	2: 'hold'
}

valid_times = [
	"00", '05' ,"15",'20','25' ,"30", "45"
]


# Load the configuration for the model
# Assuming the configuration is stored in a JSON file named 'config.json'
with open(fr"{base_path}\config.json", "r") as f:
	config = json.load(f)

# Load the saved model
model_dict = torch.load(fr'{base_path}\saved-trade-model.pt', map_location=torch.device("cpu"))
# Load the model structure
model = PolicyNetwork(**config)
model.load_state_dict(model_dict)
# Set the model to evaluation mode
model.to(device)
model.eval()


# # Order Book & Trade Book


OrderBookHeader =\
	['action', 
	'magic', 
	'order', 
	'symbol', 
	'volume', 
	'price', 
	'stoplimit', 
	'sl', 
	'tp', 
	'deviation', 
	'type', 
	'type_filling', 
	'type_time', 
	'expiration', 
	'comment', 
	'position', 
	'position_by']

with open(f"order-book-{date}.csv", "w", newline='') as f:
	writer = csv.DictWriter(f, fieldnames=OrderBookHeader)
	writer.writeheader()
	
TradeBookHeader = \
	['retcode',
	'deal',
	'order',
	'volume',
	'price',
	'bid',
	'ask',
	'comment',
	'request_id',
	'retcode_external',
	'request']

with open(f"trade-book-{date}.csv", "w", newline='') as f:
	writer = csv.DictWriter(f, fieldnames=TradeBookHeader)
	writer.writeheader()


# # functions
def save_order(request, result):
	"""Save the order request and result to CSV files.
	Args:
		request (dict): The order request data.
		result (dict): The order result data.
	"""
	with open(f"order-book-{date}.csv", "a", newline='') as f:
		writer = csv.DictWriter(f, fieldnames=OrderBookHeader) # type: ignore
		# writer.writeheader()
		writer.writerow(request)


	with open(f"trade-book-{date}.csv", "w", newline='') as f:
		writer = csv.DictWriter(f, fieldnames=TradeBookHeader) # type: ignore
		# writer.writeheader()
		writer.writerow(result) # type: ignore


def predict(state: torch.Tensor) -> int:
	"""
	Predict the action based on the input data using the model.
	
	Args:
		data (torch.Tensor): Input data for prediction.
		
	Returns:
		int: Predicted action.
	"""

	with torch.no_grad():
		probs  = F.softmax(model(state), dim=-1) 
		m = Categorical(probs)
		action: int | float | bool = m.sample().squeeze(0).item()
	return action # type: ignore




def create_data(data: pd.DataFrame) -> pd.DataFrame:
	data['cmf'] = ta.volume.chaikin_money_flow(data['High'], data['Low'], data['Close'], 
											   data['Volume'], window=20, fillna=True)
	data['awesome'] = ta.momentum.awesome_oscillator(data['High'], data['Low'], 
													 window1=5, window2=34, fillna=True)
	data['MovAvg'] = ta.trend.sma_indicator(data['Close'], window=14, fillna=True)

	return data

def get_data():
# # data we need
	bar_range = config['win_size'] 
	data_now = tk.Symbol_data(sym=symbol, time_frame= time_frame_as_str,bar_range=bar_range, method='all', Open_candle=False) # type: ignore
	# data_daily = tk.Symbol_data(sym=symbol, time_frame="1d", bar_range=bar_range, method='all', Open_candle=False)
	# data_daily['Pivot'] = (data_daily['High'] + data_daily['Low'] + data_daily['Close']) / 3 # type: ignore
	data: DataFrame = create_data(data_now) # type: ignore
	# data = pd.concat([data_now, data_daily['Pivot']], axis=1).fillna(0) # type: ignore
	data.drop('Date', axis=1, inplace=True)  # Drop the 'time' column if it exists
	data_tensor = torch.tensor(data.values, dtype=torch.float32)#.unsqueeze(0)  # Add batch dimension
	return data_tensor



def chech_if_determin_bot():
	# ساعت فعلی به وقت GMT
	now = datetime.now(timezone.utc).time()
	
	dst = datetime.now(zoneinfo.ZoneInfo(key='America/New_York')).dst()
	# target time end of NYC market - 21:00 SummerTime or 22:00 WinterTime
	target = time(21, 0) if bool(dst) else time(22, 0)

	# check if current time is past target time
	if now >= target:
		print("NYV Session Has Ended bot will now Shutdown and Kill in Progress order(s)!")
		if mt5.positions_get(symbol) is not None: # type: ignore
			print("Closing all positions...")
			tk.close_all_by_symbol(symbol=symbol)
			print("All positions closed.")
		mt5.shutdown() # type: ignore
		exit()



# # Run Bot 
Flag = True

while Flag:
	current_minute = datetime.now().time().strftime("%M")
	gmt_time = datetime.now(timezone.utc).time().strftime("%H:%M")
	print(f"GMT Time: {gmt_time}")
	chech_if_determin_bot()
	if gmt_time in market_time:
		if current_minute in valid_times :
			data_tensor = get_data()
			action: int = predict(data_tensor)
			print(f"Action: {action}, Order: {order[action]}")  # type: ignore
			if action == 2:  # If the action is 'hold', skip the order
				print("Holding position, no order placed.")
				sleep(60 * timefrmame_as_int)  # Sleep for 5 minutes before the next prediction
				continue
			else:
				if not (one_positions_at_a_time and mt5.positions_total()): # pyright: ignore[reportAttributeAccessIssue]
					request_result, order_result =\
												tk.market_order(symbol=symbol,time_frame=time_frame_as_str,  # type: ignore
												volume=0.01,
												order_type= order[action], # type: ignore
												sl='step', # Pecentage of amount
												tp='step', # Pecentage of amount
												comment='agent-bot')
					print(f"Request: {order[request_result.type]}, Result: {order_result.comment}")  # type: ignore

					save_order(request=request_result.request, result=order_result.order_result)
					sleep(60 * timefrmame_as_int)  # Sleep for 5 minutes before the next prediction
					continue
				else:
					print("Position already exists, skipping order placement.")
					sleep(60 * timefrmame_as_int)
		else:
			print(f"Current minute {current_minute} not in valid times {valid_times}. Waiting...")
			sleep(3)
			os.system('cls' if os.name == 'nt' else 'clear')

	else:
		print(f"Current time {gmt_time} not in market times {market_time}. Waiting...")
		sleep(3)
		os.system('cls' if os.name == 'nt' else 'clear')


