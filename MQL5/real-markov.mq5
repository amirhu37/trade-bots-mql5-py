//+------------------------------------------------------------------+
//| Markov Chain Candle Predictor - MQL5 version                    |
//+------------------------------------------------------------------+
#property strict

#include <Trade/Trade.mqh>
CTrade trade;

//--- input parameters
input int      WindowSize      = 5; // Window Size
input double   Alpha           = 1.0; // laplace Smoothing
input double   tp_usd          = 1.0;      // Take Profit in USD
input double   sl_usd          = 1.0;      // Stop Loss in USD
input double   lot_size        = 0.1;      // Volume
input ulong    magic_number    = 6;  // Magic Number
input string   comment          = "RealMarkov-Expert"; // Comment
input bool     CloseAtBarEnd   = false;

MqlTick tick;
double pipValue;

//--- global variables
double counts[4] = {0.0, 0.0, 0.0, 0.0};
datetime last_bar_time = 0;

//--- function to determine candle state
int CandleState(double open, double close)
{
   return (close > open) ? 0 : 1; // 0=green, 1=red
}

//+------------------------------------------------------------------+
//| Expert initialization                                            |
//+------------------------------------------------------------------+
int OnInit()
{
   last_bar_time = 0;
   trade.SetExpertMagicNumber(magic_number);
   
      // Initialize pip value
   if(!UpdatePipValue())
   {
      Print("Error: Failed to initialize pip value for ", _Symbol);
      return(INIT_FAILED);
   }
   
   return(INIT_SUCCEEDED);
}
bool UpdatePipValue()
{
   if(!SymbolInfoTick(_Symbol, tick))
   {
      Print("Error: Failed to get tick data for ", _Symbol, ", error: ", GetLastError());
      return false;
   }
   pipValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   if(pipValue == 0)
   {
      Print("Error: Invalid pip value for ", _Symbol);
      return false;
   }
   return true;
}
//+------------------------------------------------------------------+
//| Expert tick function                                             |
//+------------------------------------------------------------------+
void OnTick()
{
   static double P[4];
   MqlRates rates[];
   ArraySetAsSeries(rates,true);

   //--- load bars
   if(CopyRates(_Symbol,PERIOD_CURRENT,0,WindowSize+2,rates) <= 0)
      return;

   //--- detect new bar
   if(rates[0].time == last_bar_time)
      return;
   last_bar_time = rates[0].time;

   //--- get current and previous candle states
   int curr_state = CandleState(rates[0].open, rates[0].close);
   int prev_state = CandleState(rates[1].open, rates[1].close);

   //--- update counts
   int idx = prev_state*2 + curr_state;
   counts[idx] += 1.0;

   //--- build transition probability matrix
   for(int i=0;i<2;i++)
   {
      double row_sum = counts[i*2] + counts[i*2+1] + 2*Alpha;
      double up_prob   = (counts[i*2]   + Alpha) / row_sum;
      double down_prob = (counts[i*2+1] + Alpha) / row_sum;
      P[i*2+0] = up_prob;
      P[i*2+1] = down_prob;
   }

   double prob_up   = P[curr_state*2 + 0];
   double prob_down = P[curr_state*2 + 1];

   //--- check current position
   long pos_dir = 0;

   // Convert USD to price levels
   float IDK;
   if (_Symbol == "XAUUSD") 
      {
      IDK = 1;
      }else{
      IDK = 1000;
      }
   double points_per_pip = 100.0 / SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE); // Adjust for pip size
   double tp_points = (tp_usd / IDK);// * points_per_pip;
   double sl_points = (sl_usd / IDK) ;//* points_per_pip;




   if(PositionSelect(_Symbol))
   {
      pos_dir = PositionGetInteger(POSITION_TYPE); // 0=buy, 1=sell
   }

   //--- signals
   if(prob_up > prob_down && !PositionSelect(_Symbol))
   {
  //    double sl = sl_usd * _Point * 100;   // adjust pip conversion
   //   double tp = tp_usd * _Point * 100; // adjust pip conversion

      double sl_price = tick.ask - sl_points - _Point;
      double tp_price = tick.ask + tp_points + _Point;

      
      if(trade.Buy(lot_size, _Symbol, tick.ask, sl_price, tp_price,comment)){ 
      Print("Buy order placed successfully, ticket: ", trade.ResultDeal());
      }
      else{
      Print("Buy order failed, error: ", trade.ResultRetcode(), ", comment: ", trade.ResultComment(), " " , tick.ask);
      }


   }
   else if(prob_down > prob_up && !PositionSelect(_Symbol))
   {
//      double sl = sl_usd * _Point * 100;
//      double tp = tp_usd * _Point * 100;

      double sl_price = tick.bid + sl_points + _Point;
      double tp_price = tick.bid - tp_points - _Point;

      if(trade.Sell(lot_size, _Symbol, tick.bid, sl_price, tp_price,comment))
      {
         Print("Sell order placed successfully, ticket: ", trade.ResultDeal()," ", SYMBOL_TRADE_TICK_SIZE);

      }
      else
      {
         Print("Sell order failed, error: ", trade.ResultRetcode(), ", comment: ", trade.ResultComment(),  " " , tick.bid );

      }

   }

   //--- close at bar end
   if(CloseAtBarEnd && PositionSelect(_Symbol))
   {
      trade.PositionClose(_Symbol);
   }
}
