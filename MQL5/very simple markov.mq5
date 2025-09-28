#include <Trade/Trade.mqh>
CTrade trade;

// --- Inputs
// This Setting has:
//    Profit-factor : 1.03
//    Sharpe Ration: 0.23
//    Recovery-factor: 0.23
input int    window_size = 5;       // Window Size
input double thresh      = 0.9;      // Buy/Sell Threshold
input double tp_usd      = 9.0;      // Take Profit in USD
input double sl_usd      = 4.9;      // Stop Loss in USD
input double lot_size    = 0.1;      // Volume
input ulong  magic_number = 123456;  // Magic Number
input string comment = "Markov-Expert"; // Comment
// --- Global vars
MqlTick tick;
double pipValue;

//+------------------------------------------------------------------+
//| Expert initialization function                                     |
//+------------------------------------------------------------------+
int OnInit()
{
   // Set magic number for trade identification
   trade.SetExpertMagicNumber(magic_number);
   
   
   // Initialize pip value
   if(!UpdatePipValue())
   {
      Print("Error: Failed to initialize pip value for ", _Symbol);
      return(INIT_FAILED);
   }
   
   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Update pip value for the symbol                                   |
//+------------------------------------------------------------------+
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
//| Check if an EA position is open                                   |
//+------------------------------------------------------------------+
bool IsEAPositionOpen()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(PositionSelectByTicket(ticket))
      {
         if(PositionGetString(POSITION_SYMBOL) == _Symbol && 
            PositionGetInteger(POSITION_MAGIC) == magic_number)
         {
            return true;
         }
      }
   }
   return false;
}

//+------------------------------------------------------------------+
//| Expert tick function                                             |
//+------------------------------------------------------------------+
void OnTick()
{
   // Update tick data and pip value
   if(!UpdatePipValue()) return;

   // Check available bars
   int bars = iBars(_Symbol, PERIOD_CURRENT);
   if(bars < window_size + 1)
   {
      Print("Insufficient bars: ", bars, ", required: ", window_size + 1);
      return;
   }

   // Calculate Markov indicator
   double posCount = 0;
   double negCount = 0;

   for(int i = 1; i <= window_size; i++)
   {
      double close_now = iClose(_Symbol, PERIOD_CURRENT, i);
      double close_prev = iClose(_Symbol, PERIOD_CURRENT, i + 1);
      
      if(close_prev == 0)
      {
         Print("Warning: Zero close price at bar ", i + 1, " for ", _Symbol);
         continue;
      }

      double pct_change = close_now / close_prev - 1.0;
      if(pct_change > 0) posCount += 1;
      else if(pct_change < 0) negCount += 1;
   }

   double pos_frac = posCount / window_size;
   double neg_frac = negCount / window_size;
   double markov = pos_frac - neg_frac;

   bool longCond = (markov >= thresh);
   bool shortCond = (markov <= -thresh); // Use negative threshold for shorts

   // Skip if a position by this EA is already open
   if(IsEAPositionOpen()) return;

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

   // Normalize prices
   double digits = SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   
   if(longCond)
   {
      double sl_price = tick.ask - sl_points - _Point;
      double tp_price = tick.ask + tp_points + _Point;

      
      if(trade.Buy(lot_size, _Symbol, tick.ask, sl_price, tp_price,comment))
      {
         Print("Buy order placed successfully, ticket: ", trade.ResultDeal());

      }
      else
      {
         Print("Buy order failed, error: ", trade.ResultRetcode(), ", comment: ", trade.ResultComment(), " " , tick.ask);

      }
   }
   else if(shortCond)
   {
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
}